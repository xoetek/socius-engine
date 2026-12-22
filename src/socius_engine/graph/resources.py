"""Packaged-resource resolution for migrations and the demo world fixture.

Installed wheels ship ``migrations/`` and ``world/demo_v1.json`` inside the ``socius_engine``
package (hatch force-include); a source checkout keeps them at the repository root. Both paths are
resolved here so callers never hard-code ``Path(__file__).parents[...]``.
"""

from __future__ import annotations

from importlib.resources import files
from importlib.resources.abc import Traversable
from pathlib import Path

__all__ = ["demo_fixture_path", "migrations_dir"]


def _filesystem_path(candidate: Traversable, *, expect_dir: bool) -> Path | None:
    """Return ``candidate`` as a real filesystem ``Path`` when it exists, else ``None``.

    Only filesystem-backed resources (e.g. an unpacked wheel or editable install) can be used as
    ``Path`` objects; zipped/opaque ``Traversable`` implementations are refused so the caller can
    fall back to the source-checkout path.
    """
    try:
        exists = candidate.is_dir() if expect_dir else candidate.is_file()
    except Exception:
        return None
    if not exists:
        return None
    try:
        path = Path(str(candidate))
        matches = path.is_dir() if expect_dir else path.is_file()
    except Exception:
        return None
    return path if matches else None


def migrations_dir() -> Path:
    """Resolve the ``migrations/`` directory from the package or the source checkout."""
    try:
        candidate = files("socius_engine").joinpath("migrations")
        resolved = _filesystem_path(candidate, expect_dir=True)
    except Exception:
        resolved = None
    if resolved is not None:
        return resolved
    return Path(__file__).resolve().parents[3] / "migrations"


def demo_fixture_path() -> Path:
    """Resolve the bundled ``world/demo_v1.json`` fixture."""
    try:
        candidate = files("socius_engine").joinpath("world").joinpath("demo_v1.json")
        resolved = _filesystem_path(candidate, expect_dir=False)
    except Exception:
        resolved = None
    if resolved is not None:
        return resolved
    return Path(__file__).resolve().parents[3] / "world" / "demo_v1.json"
