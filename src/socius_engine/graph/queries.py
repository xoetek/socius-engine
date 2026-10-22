"""Static Cypher query registry and parameter builders.

Query text lives in ``graph/cypher/{read,checks,write}/*.cypher`` and is loaded verbatim; nothing
from user/LLM input is ever interpolated into it (INV-07, AC-DL-10). Parameters are bound at
execution time; the only "dynamic" value is the traversal depth, validated against ``{1,2,3}``
and selected from pre-generated ``ego_vis_d1/d2/d3.cypher`` files.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from ..domain import (
    DIRECTIONAL_TYPE_LIST,
    EXPANDABLE_LABELS,
    HOP1_TYPE_LIST,
    HOP_TYPE_LISTS_BY_LABEL,
)

__all__ = [
    "CHECK_QUERIES",
    "EGO_DEPTHS",
    "RAW_LIMIT_BY_DEPTH",
    "READ_QUERIES",
    "WRITE_QUERIES",
    "check_query",
    "ego_subgraph_params",
    "read_query",
    "write_query",
]

_CYPHER_DIR = Path(__file__).resolve().parent / "cypher"

EGO_DEPTHS: tuple[int, ...] = (1, 2, 3)
RAW_LIMIT_BY_DEPTH: dict[int, int] = {1: 300, 2: 600, 3: 1500}


def _load(directory: Path) -> dict[str, str]:
    if not directory.is_dir():
        return {}
    return {p.stem: p.read_text(encoding="utf-8") for p in sorted(directory.glob("*.cypher"))}


READ_QUERIES: dict[str, str] = _load(_CYPHER_DIR / "read")
CHECK_QUERIES: dict[str, str] = _load(_CYPHER_DIR / "checks")
WRITE_QUERIES: dict[str, str] = _load(_CYPHER_DIR / "write")


def read_query(name: str) -> str:
    try:
        return READ_QUERIES[name]
    except KeyError:
        raise KeyError(f"unknown read query: {name!r} (have {sorted(READ_QUERIES)})") from None


def check_query(name: str) -> str:
    try:
        return CHECK_QUERIES[name]
    except KeyError:
        raise KeyError(f"unknown check query: {name!r} (have {sorted(CHECK_QUERIES)})") from None


def write_query(name: str) -> str:
    try:
        return WRITE_QUERIES[name]
    except KeyError:
        raise KeyError(f"unknown write query: {name!r} (have {sorted(WRITE_QUERIES)})") from None


def ego_subgraph_params(
    agent_key: str,
    tick: int,
    allowed_visibility: Iterable[str],
    *,
    depth: int = 2,
    group_keys: Iterable[str] = (),
    raw_limit: int | None = None,
) -> dict[str, object]:
    """Build the bound parameters for ``ego_vis_d{1,2,3}.cypher``."""
    if depth not in EGO_DEPTHS:
        raise ValueError(f"traversal depth must be one of {EGO_DEPTHS}, got {depth!r}")

    return {
        "agent_key": agent_key,
        "tick": tick,
        "allowed_visibility": list(allowed_visibility),
        "group_keys": list(group_keys),
        "hop1_types": list(HOP1_TYPE_LIST),
        "hop2_types": dict(HOP_TYPE_LISTS_BY_LABEL),
        "hop3_types": dict(HOP_TYPE_LISTS_BY_LABEL),
        "directional": list(DIRECTIONAL_TYPE_LIST),
        "expandable": list(EXPANDABLE_LABELS),
        "raw_limit": raw_limit or RAW_LIMIT_BY_DEPTH[depth],
    }
