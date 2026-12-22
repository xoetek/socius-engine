"""D53-T3 integration: build wheel+sdist and run a clean-venv wheel quickstart (mock)."""

from __future__ import annotations

import asyncio
import contextlib
import os
import shutil
import subprocess
import tarfile
import zipfile
from pathlib import Path
from typing import Any

from socius_engine.graph import Neo4jConnection
from socius_engine.graph.maintenance import reset_world

ROOT = Path(__file__).resolve().parents[2]


def _uv_executable() -> str:
    found = shutil.which("uv")
    if found:
        return found
    bundled = ROOT / ".runtime" / "bin" / "uv"
    if bundled.exists():
        return str(bundled)
    raise AssertionError("uv executable not found for the wheel build/quickstart test")


def _writable_cache(tmp_path: Path) -> Path | None:
    cache_env = os.environ.get("UV_CACHE_DIR")
    if not cache_env:
        return None
    source = Path(cache_env)
    try:
        source.mkdir(parents=True, exist_ok=True)
        probe = source / ".d53-write-probe"
        probe.write_text("x", encoding="utf-8")
        probe.unlink()
        return None
    except OSError:
        pass
    if not source.is_dir():
        return tmp_path / "uv-cache"
    target = tmp_path / "uv-cache"
    shutil.copytree(source, target)
    for item in [target, *target.rglob("*")]:
        with contextlib.suppress(OSError):
            item.chmod(item.stat().st_mode | 0o200)
    return target


def _env_with_uv_cache(tmp_path: Path) -> tuple[dict[str, str], Path | None]:
    env = os.environ.copy()
    cache = _writable_cache(tmp_path)
    if cache is not None:
        env["UV_CACHE_DIR"] = str(cache)
    return env, cache


def test_wheel_and_sdist_contents_and_clean_venv_quickstart(
    neo4j_container: Any, tmp_path: Path
) -> None:
    uv = _uv_executable()
    env, _cache = _env_with_uv_cache(tmp_path)
    dist = tmp_path / "dist"
    build = subprocess.run(
        [uv, "build", "--offline", "--out-dir", str(dist)],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
    )
    assert build.returncode == 0, build.stdout + build.stderr
    wheels = sorted(dist.glob("socius_engine-*.whl"))
    sdists = sorted(dist.glob("socius_engine-*.tar.gz"))
    assert len(wheels) == 1 and len(sdists) == 1
    wheel, sdist = wheels[0], sdists[0]

    with zipfile.ZipFile(wheel) as archive:
        names = set(archive.namelist())
        assert "socius_engine/py.typed" in names
        assert "socius_engine/migrations/V001_constraints.cypher" in names
        assert "socius_engine/migrations/V008_turn_idempotency.cypher" in names
        assert "socius_engine/world/demo_v1.json" in names
        assert "socius_engine/graph/cypher/write/T2_speak.cypher" in names
        assert "socius_engine/api/engine.py" in names
        assert any(name.endswith("dist-info/licenses/LICENSE") for name in names)
        metadata_name = next(name for name in names if name.endswith("dist-info/METADATA"))
        metadata = archive.read(metadata_name).decode("utf-8")
        assert "License: MIT" in metadata
        assert "Provides-Extra: dev" in metadata
        assert "Project-URL: Repository, https://github.com/xoetek/socius-engine" in metadata

    assert sdist.stat().st_size < 5 * 1024 * 1024
    with tarfile.open(sdist, "r:gz") as archive:
        members = archive.getnames()
    assert any(name.endswith("/src/socius_engine/py.typed") for name in members)
    assert any(name.endswith("/migrations/V001_constraints.cypher") for name in members)
    assert any(name.endswith("/world/demo_v1.json") for name in members)
    assert any(name.endswith("/LICENSE") for name in members)
    forbidden = (".venv", ".runtime/", "traces/", "benchmarks/results/", ".git/", "__pycache__")
    assert not any(fragment in name for name in members for fragment in forbidden), members[:20]

    # Clean venv: locked runtime dependencies only (no project source), then install the wheel
    # with --no-deps so the wheel's own files/data are what get imported. Offline-safe.
    project = tmp_path / "consumer"
    project.mkdir()
    shutil.copy2(ROOT / "pyproject.toml", project / "pyproject.toml")
    shutil.copy2(ROOT / "uv.lock", project / "uv.lock")
    sync = subprocess.run(
        [uv, "sync", "--frozen", "--no-dev", "--no-install-project", "--offline"],
        cwd=project,
        env=env,
        capture_output=True,
        text=True,
    )
    assert sync.returncode == 0, sync.stdout + sync.stderr
    venv = project / ".venv"
    python = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    assert python.exists()
    install = subprocess.run(
        [uv, "pip", "install", "--python", str(python), "--offline", "--no-deps", str(wheel)],
        cwd=project,
        env=env,
        capture_output=True,
        text=True,
    )
    assert install.returncode == 0, install.stdout + install.stderr

    script = project / "quickstart.py"
    script.write_text(
        "import asyncio, sys\n"
        "from socius_engine.api import create_engine, seed_world, run_reference_host_loop\n"
        "from socius_engine.orchestrator.intent_rules import default_intent_rules\n"
        "\n"
        "async def main():\n"
        "    assert len(default_intent_rules()) > 0, 'wheel fixture path for intent rules failed'\n"
        "    await seed_world(scenario='demo', seed=42, reset=True)\n"
        "    engine = await create_engine(adapter='scripted', scenario='demo', seed=42,\n"
        "                                 mock=True, trace_path=sys.argv[1])\n"
        "    async with engine:\n"
        "        assert len(engine.tick_engine.ambient_beats) > 0, 'wheel demo fixture path failed'\n"
        "        report = await engine.run_tick()\n"
        "        assert report.status == 'COMMIT'\n"
        "        assert engine.reports == (report,)\n"
        "    reports = await run_reference_host_loop(ticks=1, seed=42, scenario='demo',\n"
        "                                             trace_path=sys.argv[2])\n"
        "    assert reports and reports[-1].status == 'COMMIT'\n"
        "    assert (reports[-1].graph_version_after or 0) > 0\n"
        "    print('WHEEL_QUICKSTART_OK', reports[-1].deterministic_digest()[:16])\n"
        "\n"
        "asyncio.run(main())\n",
        encoding="utf-8",
    )

    async def _cleanup_world() -> None:
        admin = Neo4jConnection(neo4j_container.get_connection_url(), "neo4j", "testpass")
        try:
            await reset_world(admin.driver)
        finally:
            await admin.close()

    run_env = env.copy()
    run_env.update(
        {
            "NEO4J_URI": neo4j_container.get_connection_url(),
            "NEO4J_USER": "neo4j",
            "NEO4J_PASSWORD": "testpass",
            "NEO4J_DATABASE": "neo4j",
            "NEO4J_READ_USER": "socius_ro",
            "NEO4J_READ_PASSWORD": "socius_ro",
            "NEO4J_WRITE_USER": "socius_rw",
            "NEO4J_WRITE_PASSWORD": "socius_rw",
            "PYTHONPATH": "",
        }
    )
    quickstart = subprocess.run(
        [
            str(python),
            str(script),
            str(project / "api-trace.jsonl"),
            str(project / "loop-trace.jsonl"),
        ],
        cwd=project,
        env=run_env,
        capture_output=True,
        text=True,
    )
    assert quickstart.returncode == 0, quickstart.stdout + quickstart.stderr
    assert "WHEEL_QUICKSTART_OK" in quickstart.stdout
    assert (project / "api-trace.jsonl").exists()
    assert (project / "loop-trace.jsonl").exists()

    # The installed console script also resolves the wheel data paths (scenario demo fixture).
    socius = venv / ("Scripts/socius.exe" if os.name == "nt" else "bin/socius")
    cli_run = subprocess.run(
        [
            str(socius),
            "run",
            "--scenario",
            "demo",
            "--ticks",
            "1",
            "--seed",
            "42",
            "--mock",
            "--out",
            str(project / "cli-out"),
        ],
        cwd=project,
        env=run_env,
        capture_output=True,
        text=True,
    )
    assert cli_run.returncode == 0, cli_run.stdout + cli_run.stderr
    trace = project / "cli-out" / "demo-42" / "trace.jsonl"
    assert trace.exists()
    assert len([line for line in trace.read_text(encoding="utf-8").splitlines() if line]) == 1
    asyncio.run(_cleanup_world())
