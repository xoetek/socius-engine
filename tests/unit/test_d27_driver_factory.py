"""D27-A1..A3: shared async driver factory, repo shape and notification-logger hygiene."""

from __future__ import annotations

import ast
import importlib
import logging
import os
from pathlib import Path
from typing import Any

import pytest

from socius_engine.graph import connection

REPO_ROOT = Path(__file__).resolve().parents[2]
FACTORY_MODULE = Path("src") / "socius_engine" / "graph" / "connection.py"
EXCLUDED_DIRS = {
    ".git",
    ".venv",
    ".runtime",
    ".worktrees",
    "__pycache__",
    ".mypy_cache",
    ".ruff_cache",
    ".pytest_cache",
}


class _FakeDriver:
    pass


def test_create_async_driver_forces_off_preserves_auth_and_config(monkeypatch) -> None:
    """A1: the factory forces OFF and preserves auth plus arbitrary config kwargs."""
    fake = _FakeDriver()
    calls: list[tuple[tuple[Any, ...], dict[str, Any]]] = []

    def fake_driver(*args: Any, **kwargs: Any) -> _FakeDriver:
        calls.append((args, kwargs))
        return fake

    monkeypatch.setattr(connection.AsyncGraphDatabase, "driver", fake_driver)

    result = connection.create_async_driver(
        "bolt://example:7687",
        auth=("socius_ro", "secret"),
        max_connection_pool_size=7,
    )

    assert result is fake
    assert len(calls) == 1
    args, kwargs = calls[0]
    assert args == ("bolt://example:7687",)
    assert kwargs == {
        "auth": ("socius_ro", "secret"),
        "notifications_min_severity": "OFF",
        "max_connection_pool_size": 7,
    }


def test_neo4j_connection_uses_factory_with_off(monkeypatch) -> None:
    """A1: Neo4jConnection delegates to the factory and therefore also passes OFF."""
    fake = _FakeDriver()
    calls: list[tuple[tuple[Any, ...], dict[str, Any]]] = []

    def fake_driver(*args: Any, **kwargs: Any) -> _FakeDriver:
        calls.append((args, kwargs))
        return fake

    monkeypatch.setattr(connection.AsyncGraphDatabase, "driver", fake_driver)

    conn = connection.Neo4jConnection("bolt://example:7687", "socius_rw", "secret")

    assert conn.driver is fake
    assert len(calls) == 1
    args, kwargs = calls[0]
    assert args == ("bolt://example:7687",)
    assert kwargs == {
        "auth": ("socius_rw", "secret"),
        "notifications_min_severity": "OFF",
    }


def test_raw_driver_calls_only_in_factory_module() -> None:
    """A2: no raw driver construction exists outside the factory module."""
    offenders: list[str] = []
    for dirpath, dirnames, filenames in os.walk(REPO_ROOT):
        dirnames[:] = sorted(name for name in dirnames if name not in EXCLUDED_DIRS)
        for filename in sorted(filenames):
            if not filename.endswith(".py"):
                continue
            path = Path(dirpath) / filename
            relative = path.relative_to(REPO_ROOT)
            if relative == FACTORY_MODULE:
                continue
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(relative))
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                func = node.func
                if not isinstance(func, ast.Attribute) or func.attr != "driver":
                    continue
                value = func.value
                if isinstance(value, ast.Name) and value.id == "AsyncGraphDatabase":
                    offenders.append(f"{relative}:{node.lineno}")

    assert offenders == []


def test_notification_logger_is_error_after_import_and_factory_call(monkeypatch) -> None:
    """A3: only the notification logger is silenced and logging is not globally disabled."""
    importlib.reload(connection)
    notification = logging.getLogger("neo4j.notifications")
    unrelated = logging.getLogger("socius.unrelated")

    assert notification.level == logging.ERROR

    notification.setLevel(logging.WARNING)
    unrelated.setLevel(logging.WARNING)

    monkeypatch.setattr(
        connection.AsyncGraphDatabase, "driver", lambda *args, **kwargs: _FakeDriver()
    )
    connection.create_async_driver("bolt://example:7687")

    assert notification.level >= logging.ERROR
    assert unrelated.level == logging.WARNING
    assert logging.root.manager.disable == 0


@pytest.mark.parametrize("severity", ["WARNING", "INFO"])
def test_factory_overrides_caller_notification_severity(monkeypatch, severity: str) -> None:
    """A1: a caller-supplied severity cannot weaken the OFF guarantee."""
    captured: dict[str, Any] = {}

    def fake_driver(*args: Any, **kwargs: Any) -> _FakeDriver:
        captured.update(kwargs)
        return _FakeDriver()

    monkeypatch.setattr(connection.AsyncGraphDatabase, "driver", fake_driver)

    connection.create_async_driver("bolt://example:7687", notifications_min_severity=severity)

    assert captured["notifications_min_severity"] == "OFF"
