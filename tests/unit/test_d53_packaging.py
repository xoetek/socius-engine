"""D53-T3/T4: packaging metadata, resource paths, env completeness, compose and Makefile riders."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

from socius_engine.config import Settings
from socius_engine.graph import demo_fixture_path, migrations_dir
from socius_engine.orchestrator import intent_rules, tick_engine

ROOT = Path(__file__).resolve().parents[2]


def _pyproject() -> dict:
    return tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))


def test_p1_packaging_files_metadata_and_extras() -> None:
    assert (ROOT / "LICENSE").is_file()
    license_text = (ROOT / "LICENSE").read_text(encoding="utf-8")
    assert "MIT License" in license_text
    assert "Marcin Nisio" in license_text
    py_typed = ROOT / "src" / "socius_engine" / "py.typed"
    assert py_typed.is_file()
    assert py_typed.read_bytes() == b""

    data = _pyproject()
    project = data["project"]
    assert project["license"] == {"text": "MIT"}
    assert project["requires-python"] == ">=3.11"
    assert set(project["urls"]) == {"Homepage", "Repository", "Issues"}
    assert all(url.startswith("https://") for url in project["urls"].values())

    core = set(project["dependencies"])
    assert core == {
        "pydantic>=2.7,<3",
        "pydantic-settings>=2.2,<3",
        "neo4j>=5.20,<6",
        "typer>=0.12,<1",
        "rich>=13.7,<14",
        "httpx>=0.27,<1",
        "python-dotenv>=1.0,<2",
    }
    assert "dev" in project["optional-dependencies"]
    extras = {re.split(r"[<>=!\[]", item)[0] for item in project["optional-dependencies"]["dev"]}
    assert {"pytest", "pytest-asyncio", "hypothesis", "ruff", "mypy", "testcontainers"} <= extras
    assert "dev" in data["dependency-groups"]
    classifiers = project["classifiers"]
    assert "Programming Language :: Python :: 3.11" in classifiers
    assert "Topic :: Software Development :: Libraries" in classifiers

    wheel_include = data["tool"]["hatch"]["build"]["targets"]["wheel"]["force-include"]
    assert wheel_include["migrations"] == "socius_engine/migrations"
    assert wheel_include["world/demo_v1.json"] == "socius_engine/world/demo_v1.json"
    sdist_include = set(data["tool"]["hatch"]["build"]["targets"]["sdist"]["only-include"])
    assert {"src", "migrations", "world", "tests", "README.md", "LICENSE"} <= sdist_include
    assert ".venv" not in sdist_include and ".runtime" not in sdist_include


def test_p1_resource_paths_resolve_consistently() -> None:
    assert migrations_dir().is_dir()
    assert migrations_dir() == ROOT / "migrations"
    assert demo_fixture_path().is_file()
    assert demo_fixture_path() == ROOT / "world" / "demo_v1.json"
    assert demo_fixture_path() == tick_engine._DEMO_FIXTURE_PATH
    assert demo_fixture_path() == intent_rules._DEMO_FIXTURE_PATH


def test_env_example_completeness_matches_settings() -> None:
    env_keys: dict[str, str] = {}
    for raw in (ROOT / ".env.example").read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        env_keys[key.strip()] = value.strip()
    settings_keys = {name.upper() for name in Settings.model_fields}
    assert set(env_keys) == settings_keys
    for role_key in (
        "NEO4J_READ_USER",
        "NEO4J_READ_PASSWORD",
        "NEO4J_WRITE_USER",
        "NEO4J_WRITE_PASSWORD",
    ):
        assert role_key in env_keys
    assert env_keys["NEO4J_READ_USER"] == "socius_ro"
    assert env_keys["NEO4J_WRITE_USER"] == "socius_rw"


def test_makefile_typecheck_widened_and_viewer_points_at_trace_viewer() -> None:
    makefile = (ROOT / "Makefile").read_text(encoding="utf-8")
    assert "mypy --strict src/socius_engine\n" in makefile or (
        "mypy --strict src/socius_engine" in makefile and "src/socius_engine/domain" not in makefile
    )
    viewer_line = next(line for line in makefile.splitlines() if line.startswith("viewer:"))
    assert "tools/watch_trace.py" in viewer_line
    assert "ui/" not in viewer_line
    assert "ui/" not in makefile
    assert "build:" in makefile


def _compose_service_blocks(text: str) -> dict[str, str]:
    lines = text.splitlines()
    blocks: dict[str, list[str]] = {}
    current: str | None = None
    in_services = False
    for line in lines:
        if line.strip() == "services:":
            in_services = True
            continue
        if in_services and line and not line.startswith(" "):
            in_services = False
            current = None
        if not in_services:
            continue
        match = re.match(r"^  ([A-Za-z0-9_-]+):\s*$", line)
        if match:
            current = match.group(1)
            blocks[current] = []
            continue
        if current is not None:
            blocks[current].append(line)
    return {name: "\n".join(body) for name, body in blocks.items()}


def test_p4_compose_app_profile_is_worker_only_with_healthcheck_and_shutdown() -> None:
    compose = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    services = _compose_service_blocks(compose)
    assert set(services) == {"neo4j", "llama-cpp", "llama-cpp-s2", "worker"}
    worker = services["worker"]
    assert 'profiles: ["app"]' in worker
    assert "python -m socius_engine.api.worker" in worker
    assert "healthcheck:" in worker
    assert "socius-worker.ready" in worker
    assert "stop_grace_period:" in worker
    assert "condition: service_healthy" in worker
    assert "UV_PROJECT_ENVIRONMENT" in worker

    for name in ("worker",):
        assert 'profiles: ["provider"]' not in services[name]
    for forbidden in ("ui", "server", "api", "viewer"):
        assert forbidden not in services
    assert "ui/" not in compose
    assert "uv-cache:" in compose


def test_p4_worker_only_app_profile_has_no_external_server_dependency() -> None:
    compose = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    services = _compose_service_blocks(compose)
    assert 'profiles: ["app"]' in services["worker"]
    assert "uvicorn" not in compose.lower()
    assert "fastapi" not in compose.lower()
    assert "vite" not in compose.lower()
