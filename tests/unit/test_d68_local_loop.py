"""D68: human-first local loop tooling (tools/doctor.py + Makefile static checks)."""

from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
DOCTOR_PATH = ROOT / "tools" / "doctor.py"
AUDIT_PATH = ROOT / "tools" / "audit_repo.py"

REQUIRED_ENV = {
    "NEO4J_URI": "bolt://127.0.0.1:1",
    "NEO4J_USER": "neo4j",
    "NEO4J_PASSWORD": "NOT_A_REAL_SECRET_PASSWORD_123",
    "NEO4J_DATABASE": "neo4j",
    "LLM_BASE_URL": "http://localhost:8080",
    "LLM_MODEL_ALIAS": "sys1-q4_k_m",
    "LLM_SYSTEM2_BASE_URL": "http://localhost:8081",
    "LLM_SYSTEM2_MODEL_ALIAS": "sys2-q4_k_m",
}


def _load(name: str, path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


doctor = _load("d68_doctor_tool", DOCTOR_PATH)
audit_repo = _load("d68_audit_repo_tool", AUDIT_PATH)


def _write_env(root: Path, values: dict[str, str]) -> Path:
    path = root / ".env"
    text = "\n".join(f"{key}={value}" for key, value in values.items()) + "\n"
    path.write_text(text, encoding="utf-8")
    return path


def _refused_connection(*args: Any, **kwargs: Any) -> Any:
    raise OSError("connection refused in unit test")


def _proc(returncode: int = 0, stdout: str = "", stderr: str = "") -> Any:
    return SimpleNamespace(returncode=returncode, stdout=stdout, stderr=stderr)


def _git_runner(responses: dict[tuple[str, ...], Any]) -> Any:
    def run(argv: list[str], **kwargs: Any) -> Any:
        return responses.get(tuple(argv[3:]), _proc(1))

    return run


def test_doctor_missing_env_reports_missing_fix_and_nonzero_exit(tmp_path: Path) -> None:
    check = doctor.check_env(tmp_path)
    assert check.name == ".env"
    assert check.required is True
    assert check.status == doctor.MISSING
    line = check.line()
    assert line.startswith("MISSING")
    assert "(required)" in line
    assert "fix:" in line
    assert "cp .env.example .env" in line
    assert "make bootstrap" in line
    assert doctor.exit_code([check]) != 0


def test_doctor_env_missing_keys_names_keys_without_values(tmp_path: Path) -> None:
    values = {
        "NEO4J_URI": "bolt://127.0.0.1:1",
        "NEO4J_USER": "neo4j",
        "NEO4J_PASSWORD": "TOPSECRET_PASSWORD_VALUE",
        "NEO4J_DATABASE": "neo4j",
        "LLM_BASE_URL": "http://localhost:8080",
        "LLM_MODEL_ALIAS": "",
        "LLM_SYSTEM2_BASE_URL": "http://localhost:8081",
    }
    _write_env(tmp_path, values)
    check = doctor.check_env(tmp_path)
    line = check.line()
    assert check.required is True
    assert check.status == doctor.MISSING
    assert "LLM_MODEL_ALIAS" in line
    assert "LLM_SYSTEM2_MODEL_ALIAS" in line
    assert "TOPSECRET_PASSWORD_VALUE" not in line
    assert "fix:" in line


def test_doctor_never_prints_env_secret_values(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    password = "TOPSECRET_NEO4J_PASSWORD_DO_NOT_PRINT"
    api_key = "TOPSECRET_LLM_API_KEY_DO_NOT_PRINT"
    values = dict(REQUIRED_ENV)
    values["NEO4J_PASSWORD"] = password
    values["LLM_API_KEY"] = api_key
    _write_env(tmp_path, values)
    env_values = doctor.parse_env_file(tmp_path / ".env")
    checks = [
        doctor.check_env(tmp_path),
        doctor.check_neo4j(
            tmp_path,
            env={"PATH": ""},
            env_values=env_values,
            connect=_refused_connection,
        ),
    ]
    rendered = "\n".join(check.line() for check in checks)
    assert password not in rendered
    assert api_key not in rendered
    monkeypatch.setattr(doctor, "run_checks", lambda root, **kwargs: checks)
    code = doctor.main(["--root", str(tmp_path)])
    output = capsys.readouterr().out
    assert code == 0  # required OK; only optional Neo4j is missing
    assert "MISSING" in output
    assert "Neo4j" in output
    assert password not in output
    assert api_key not in output


def test_doctor_optional_missing_alone_exits_zero(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    checks = [
        doctor.Check("uv/runtime", True, doctor.OK, "uv 0.0"),
        doctor.Check("venv synced", True, doctor.OK, ".venv synced"),
        doctor.Check(".env", True, doctor.OK, "keys present"),
        doctor.Check("git worktree", True, doctor.OK, "branch main; clean"),
        doctor.Check("Neo4j", False, doctor.MISSING, "not reachable", "make up"),
        doctor.Check("Docker", False, doctor.MISSING, "missing", "start Docker Desktop"),
        doctor.Check("node toolchain", False, doctor.MISSING, "missing", "install Node 22"),
    ]
    assert doctor.exit_code(checks) == 0
    monkeypatch.setattr(doctor, "run_checks", lambda root, **kwargs: checks)
    assert doctor.main([]) == 0
    output = capsys.readouterr().out
    for name in ("Neo4j", "Docker", "node toolchain"):
        assert any(line.startswith("MISSING") and name in line for line in output.splitlines())


def test_doctor_required_missing_makes_main_nonzero(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    checks = [doctor.Check(".env", True, doctor.MISSING, ".env not found", "cp .env.example .env")]
    monkeypatch.setattr(doctor, "run_checks", lambda root, **kwargs: checks)
    assert doctor.main(["--root", "/tmp/does-not-matter"]) == 1
    output = capsys.readouterr().out
    assert "MISSING" in output
    assert "fix:" in output


def test_makefile_local_loop_targets_are_declared_and_phony() -> None:
    makefile = (ROOT / "Makefile").read_text(encoding="utf-8")
    targets = audit_repo.makefile_targets(makefile)
    phony = audit_repo.makefile_phony_targets(makefile)
    for name in ("bootstrap", "doctor", "test-fast", "test-full", "logs"):
        assert name in targets
        assert name in phony
    assert targets <= phony
    report = audit_repo.Report()
    audit_repo.check_makefile_phony(report)
    assert [item for item in report.items if item[0] == audit_repo.FAIL] == []


def test_parse_env_file_handles_comments_export_quotes_and_missing(tmp_path: Path) -> None:
    env_path = tmp_path / ".env"
    env_path.write_text(
        "\ufeff# comment\n"
        "NEO4J_URI=bolt://localhost:7687\n"
        'export LLM_MODEL_ALIAS="alias"\n'
        "LLM_SYSTEM2_MODEL_ALIAS='single'\n"
        "NOT_A_PAIR\n"
        "=empty-key\n"
        'QUOTED_EMPTY=""\n',
        encoding="utf-8",
    )
    values = doctor.parse_env_file(env_path)
    assert values["NEO4J_URI"] == "bolt://localhost:7687"
    assert values["LLM_MODEL_ALIAS"] == "alias"
    assert values["LLM_SYSTEM2_MODEL_ALIAS"] == "single"
    assert values["QUOTED_EMPTY"] == ""
    assert "NOT_A_PAIR" not in values
    assert "" not in values
    assert doctor.parse_env_file(tmp_path / "missing.env") == {}


def test_neo4j_target_and_loopback_helpers() -> None:
    assert doctor._neo4j_target("bolt://localhost:7687") == ("localhost", 7687)
    assert doctor._neo4j_target("localhost") == ("localhost", 7687)
    assert doctor._neo4j_target("bolt://") is None
    assert doctor._neo4j_target("bolt://[::1") is None
    assert doctor._neo4j_target("bolt://host:notaport") is None
    for host in ("localhost", "127.0.0.1", "127.9.8.7", "::1"):
        assert doctor._is_loopback(host)
    assert not doctor._is_loopback("neo4j.example")


def test_check_neo4j_optional_branches(tmp_path: Path) -> None:
    missing = doctor.check_neo4j(tmp_path, env={}, env_values={})
    assert missing.required is False
    assert missing.status == doctor.MISSING
    assert "NEO4J_URI not configured" in missing.detail
    bad = doctor.check_neo4j(tmp_path, env={}, env_values={"NEO4J_URI": "bolt://"})
    assert bad.status == doctor.MISSING
    assert "no usable host:port" in bad.detail
    remote = doctor.check_neo4j(
        tmp_path,
        env={},
        env_values={"NEO4J_URI": "bolt://neo4j.example:7687"},
        connect=_refused_connection,
    )
    assert remote.status == doctor.OK
    assert "non-local probe skipped" in remote.detail

    class _Socket:
        closed = False

        def close(self) -> None:
            self.closed = True

    created: list[_Socket] = []

    def connect(*args: Any, **kwargs: Any) -> _Socket:
        sock = _Socket()
        created.append(sock)
        return sock

    reachable = doctor.check_neo4j(
        tmp_path,
        env={},
        env_values={"NEO4J_URI": "bolt://localhost:7687"},
        connect=connect,
    )
    assert reachable.status == doctor.OK
    assert "reachable at localhost:7687" in reachable.detail
    assert created and created[0].closed


def test_docker_endpoint_resolution_and_check(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(doctor.sys, "platform", "linux")
    assert doctor.default_docker_endpoint({}) == ("unix", "/var/run/docker.sock")
    monkeypatch.setattr(doctor.sys, "platform", "darwin")
    assert doctor.default_docker_endpoint({}) == (
        "unix",
        os.path.expanduser("~/.docker/run/docker.sock"),
    )
    monkeypatch.setattr(doctor.sys, "platform", "win32")
    assert doctor.default_docker_endpoint({}) == ("npipe", "//./pipe/docker_engine")
    assert doctor.default_docker_endpoint({"DOCKER_HOST": "unix:///tmp/docker.sock"}) == (
        "unix",
        "/tmp/docker.sock",
    )
    assert doctor.default_docker_endpoint({"DOCKER_HOST": "npipe:////./pipe/docker_engine"}) == (
        "npipe",
        "//./pipe/docker_engine",
    )
    assert doctor.default_docker_endpoint({"DOCKER_HOST": "tcp://127.0.0.1:2375"}) == (
        "tcp",
        "127.0.0.1:2375",
    )
    assert doctor.default_docker_endpoint({"DOCKER_HOST": "tcp://"}) == ("tcp", "")
    assert doctor.default_docker_endpoint({"DOCKER_HOST": "ssh://host"}) == ("unknown", "")

    sock = tmp_path / "docker.sock"
    sock.write_text("", encoding="utf-8")
    assert doctor._docker_endpoint_present("unix", str(sock))
    assert not doctor._docker_endpoint_present("unix", str(tmp_path / "missing.sock"))
    assert doctor._docker_endpoint_present("tcp", "docker.example:2375")
    assert not doctor._docker_endpoint_present("tcp", "bad")
    monkeypatch.setattr(doctor.sys, "platform", "darwin")
    assert doctor._docker_endpoint_present("npipe", "//./pipe/docker_engine")
    assert not doctor._docker_endpoint_present("npipe", "")
    assert not doctor._docker_endpoint_present("unknown", "x")

    monkeypatch.setattr(doctor.socket, "create_connection", _refused_connection)
    assert not doctor._docker_endpoint_present("tcp", "127.0.0.1:2375")

    missing = doctor.check_docker(
        tmp_path,
        env={"DOCKER_HOST": f"unix://{tmp_path / 'missing.sock'}"},
        which=lambda name: None,
    )
    assert missing.required is False
    assert missing.status == doctor.MISSING
    assert "docker CLI not found on PATH" in missing.detail
    assert "endpoint not available" in missing.detail
    present = doctor.check_docker(
        tmp_path,
        env={"DOCKER_HOST": f"unix://{sock}"},
        which=lambda name: "/usr/bin/docker",
    )
    assert present.status == doctor.OK
    assert "unix endpoint" in present.detail


def test_check_uv_and_venv_branches(tmp_path: Path) -> None:
    missing_uv = doctor.check_uv(tmp_path, env={"PATH": ""}, which=lambda name: None)
    assert missing_uv.status == doctor.MISSING
    assert "uv not found" in missing_uv.detail
    runtime = tmp_path / ".runtime" / "bin"
    runtime.mkdir(parents=True)
    (runtime / "uv").write_text("", encoding="utf-8")
    bundled = doctor.check_uv(
        tmp_path,
        env={"PATH": ""},
        which=lambda name: "/should/not/be/used",
        runner=lambda argv, **kwargs: _proc(0, "uv 0.13.5\n"),
    )
    assert bundled.status == doctor.OK
    assert ".runtime" in bundled.detail
    assert "uv 0.13.5" in bundled.detail
    other = tmp_path / "other"
    other.mkdir()
    fallback = doctor.check_uv(
        other,
        env={"PATH": ""},
        which=lambda name: "/usr/bin/uv",
        runner=lambda argv, **kwargs: _proc(0, "uv 0.13.5\n"),
    )
    assert fallback.status == doctor.OK
    assert "/usr/bin/uv" in fallback.detail

    missing_venv = doctor.check_venv(tmp_path)
    assert missing_venv.status == doctor.MISSING
    assert "no Python in .venv" in missing_venv.detail
    venv_bin = tmp_path / ".venv" / "bin"
    venv_bin.mkdir(parents=True)
    (venv_bin / "python").write_text("", encoding="utf-8")
    ok = doctor.check_venv(tmp_path, runner=lambda argv, **kwargs: _proc(0, ""))
    assert ok.status == doctor.OK
    assert "core imports OK" in ok.detail
    failed = doctor.check_venv(tmp_path, runner=lambda argv, **kwargs: _proc(1))
    assert failed.status == doctor.MISSING
    assert "core imports failed" in failed.detail

    def boom(argv: list[str], **kwargs: Any) -> Any:
        raise OSError("python failed")

    errored = doctor.check_venv(tmp_path, runner=boom)
    assert errored.status == doctor.MISSING
    assert "core imports failed" in errored.detail


def test_check_node_ok_partial_and_missing() -> None:
    missing = doctor.check_node(env={"PATH": ""}, which=lambda name: None)
    assert missing.required is False
    assert missing.status == doctor.MISSING
    assert "node and npm not found" in missing.detail
    runner = lambda argv, **kwargs: _proc(0, "v22.0.0\n")  # noqa: E731
    ok = doctor.check_node(env={"PATH": ""}, which=lambda name: f"/usr/bin/{name}", runner=runner)
    assert ok.status == doctor.OK
    assert "node v22.0.0" in ok.detail
    assert "npm v22.0.0" in ok.detail
    partial = doctor.check_node(
        env={"PATH": ""},
        which=lambda name: "/usr/bin/node" if name == "node" else None,
        runner=runner,
    )
    assert partial.status == doctor.MISSING
    assert "npm not found on PATH" in partial.detail

    def failing_runner(argv: list[str], **kwargs: Any) -> Any:
        raise OSError("version failed")

    no_version = doctor.check_node(
        env={"PATH": ""},
        which=lambda name: f"/usr/bin/{name}",
        runner=failing_runner,
    )
    assert no_version.status == doctor.OK
    assert "node /usr/bin/node" in no_version.detail


def test_check_git_reports_branch_clean_dirty_and_failures(tmp_path: Path) -> None:
    missing = doctor.check_git(tmp_path, env={"PATH": ""}, which=lambda name: None)
    assert missing.status == doctor.MISSING
    assert "git not found" in missing.detail
    which = lambda name: "/usr/bin/git"  # noqa: E731
    clean_runner = _git_runner(
        {
            ("rev-parse", "--is-inside-work-tree"): _proc(0, "true\n"),
            ("branch", "--show-current"): _proc(0, "main\n"),
            ("status", "--porcelain"): _proc(0, ""),
        }
    )
    clean = doctor.check_git(tmp_path, env={"PATH": ""}, which=which, runner=clean_runner)
    assert clean.status == doctor.OK
    assert "branch main; clean" in clean.detail
    dirty_runner = _git_runner(
        {
            ("rev-parse", "--is-inside-work-tree"): _proc(0, "true\n"),
            ("branch", "--show-current"): _proc(0, "main\n"),
            ("status", "--porcelain"): _proc(0, " M Makefile\n?? new\n"),
        }
    )
    dirty = doctor.check_git(tmp_path, env={"PATH": ""}, which=which, runner=dirty_runner)
    assert dirty.status == doctor.OK
    assert "2 uncommitted change(s)" in dirty.detail
    outside_runner = _git_runner({("rev-parse", "--is-inside-work-tree"): _proc(0, "false\n")})
    outside = doctor.check_git(tmp_path, env={"PATH": ""}, which=which, runner=outside_runner)
    assert outside.status == doctor.MISSING
    assert "not inside a git worktree" in outside.detail
    detached_runner = _git_runner(
        {
            ("rev-parse", "--is-inside-work-tree"): _proc(0, "true\n"),
            ("branch", "--show-current"): _proc(1),
            ("symbolic-ref", "--short", "HEAD"): _proc(1),
        }
    )
    detached = doctor.check_git(tmp_path, env={"PATH": ""}, which=which, runner=detached_runner)
    assert detached.status == doctor.MISSING
    assert "HEAD is detached" in detached.detail
    symbolic_runner = _git_runner(
        {
            ("rev-parse", "--is-inside-work-tree"): _proc(0, "true\n"),
            ("branch", "--show-current"): _proc(1),
            ("symbolic-ref", "--short", "HEAD"): _proc(0, "feature/x\n"),
            ("status", "--porcelain"): _proc(0, ""),
        }
    )
    symbolic = doctor.check_git(tmp_path, env={"PATH": ""}, which=which, runner=symbolic_runner)
    assert symbolic.status == doctor.OK
    assert "branch feature/x; clean" in symbolic.detail
    status_fail_runner = _git_runner(
        {
            ("rev-parse", "--is-inside-work-tree"): _proc(0, "true\n"),
            ("branch", "--show-current"): _proc(0, "main\n"),
            ("status", "--porcelain"): _proc(1),
        }
    )
    status_fail = doctor.check_git(
        tmp_path, env={"PATH": ""}, which=which, runner=status_fail_runner
    )
    assert status_fail.status == doctor.MISSING
    assert "git status failed" in status_fail.detail


def test_run_checks_reports_all_prerequisites(tmp_path: Path) -> None:
    checks = doctor.run_checks(tmp_path, env={}, which=lambda name: None)
    assert [check.name for check in checks] == [
        "uv/runtime",
        "venv synced",
        ".env",
        "Neo4j",
        "Docker",
        "node toolchain",
        "git worktree",
    ]
    assert all(check.status == doctor.MISSING for check in checks)
    assert doctor.exit_code(checks) == 1
