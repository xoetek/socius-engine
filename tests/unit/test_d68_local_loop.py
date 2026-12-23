"""D68: human-first local loop tooling (tools/doctor.py + Makefile static checks)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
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
