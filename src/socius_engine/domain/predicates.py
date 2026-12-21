"""Predicate whitelist and static GraphRAG hop-type maps.

Only predicates in :data:`PREDICATES` may reach Cypher (INV-06). ``ZNA_SIE_Z`` is *derived*
from ``KNOWS`` edges and is never stored as a Fact — storing it would create a second, competing
truth (ADR-04, A §1.2.8).
"""

from __future__ import annotations

__all__ = [
    "DERIVED_PREDICATES",
    "DIRECTIONAL_TYPES",
    "DIRECTIONAL_TYPE_LIST",
    "EXPANDABLE_LABELS",
    "FUNCTIONAL_PREDICATES",
    "HOP1_TYPES",
    "HOP1_TYPE_LIST",
    "HOP_TYPES_BY_LABEL",
    "HOP_TYPE_LISTS_BY_LABEL",
    "LUBI",
    "MATERIALIZED_PREDICATES",
    "MA_DLUG",
    "PRACUJE_W",
    "PREDICATES",
    "UKRYWA",
    "ZNA_SIE_Z",
    "is_whitelisted",
    "normalize_predicate",
]

MA_DLUG = "MA_DŁUG"
PRACUJE_W = "PRACUJE_W"
LUBI = "LUBI"
UKRYWA = "UKRYWA"
ZNA_SIE_Z = "ZNA_SIE_Z"

PREDICATES: tuple[str, ...] = (MA_DLUG, PRACUJE_W, LUBI, UKRYWA, ZNA_SIE_Z)

# Functional predicates: at most one *active* Fact per (subject, predicate). Writing a new one
# supersedes the previous active Fact in the same transaction (INV-12).
FUNCTIONAL_PREDICATES: frozenset[str] = frozenset({MA_DLUG, PRACUJE_W})

# Materialized predicates are projections of active Facts onto a relationship edge; the edge
# exists iff the active Fact exists (INV-11).
MATERIALIZED_PREDICATES: frozenset[str] = frozenset({MA_DLUG})

# Derived predicates are computed from state edges, never stored as Facts.
DERIVED_PREDICATES: frozenset[str] = frozenset({ZNA_SIE_Z})

# Static traversal maps for the ego-subgraph query (A §1.5(b)). The query text is a static file;
# these maps are bound as parameters, never interpolated.
HOP1_TYPES: str = "LOCATED_IN|KNOWS|KNOWS_ABOUT|ASSIGNED_TO|PARTICIPATED_IN|OWNS|MA_DŁUG"

HOP_TYPES_BY_LABEL: dict[str, str] = {
    "Fact": "SUPERSEDES",
    "Task": "REQUIRES|ASSIGNED_TO|UPDATES",
    "Event": "OCCURRED_AT|PRODUCED|PARTICIPATED_IN",
    "Location": "LOCATED_IN|OCCURRED_AT|CONNECTS",
}

# List forms for binding as Cypher parameters (``type(r) IN $hop_types``).
HOP1_TYPE_LIST: tuple[str, ...] = tuple(HOP1_TYPES.split("|"))

HOP_TYPE_LISTS_BY_LABEL: dict[str, tuple[str, ...]] = {
    label: tuple(types.split("|")) for label, types in HOP_TYPES_BY_LABEL.items()
}

# Relationship types traversed outwards only, so a shared Fact cannot leak another agent's
# knowledge through its own KNOWS_ABOUT edge (A §1.5(b)).
DIRECTIONAL_TYPES: frozenset[str] = frozenset(
    {"KNOWS_ABOUT", "ASSIGNED_TO", "PARTICIPATED_IN", "OCCURRED_AT", "PRODUCED"}
)

DIRECTIONAL_TYPE_LIST: tuple[str, ...] = tuple(sorted(DIRECTIONAL_TYPES))

EXPANDABLE_LABELS: frozenset[str] = frozenset(HOP_TYPES_BY_LABEL)


# ASCII-stripped, uppercased spelling -> canonical (diacritics preserved).
_STRIP = str.maketrans(
    {
        "ą": "A",
        "ć": "C",
        "ę": "E",
        "ł": "L",
        "ń": "N",
        "ó": "O",
        "ś": "S",
        "ź": "Z",
        "ż": "Z",
        "Ą": "A",
        "Ć": "C",
        "Ę": "E",
        "Ł": "L",
        "Ń": "N",
        "Ó": "O",
        "Ś": "S",
        "Ź": "Z",
        "Ż": "Z",
    }
)


def _ascii_upper(predicate: str) -> str:
    return predicate.translate(_STRIP).upper()


_CANONICAL_BY_ASCII = {_ascii_upper(p): p for p in PREDICATES}


def normalize_predicate(predicate: str) -> str:
    """Return the canonical (diacritics-preserved) spelling for *lookup only*.

    ``MA_DLUG`` and ``ma_dług`` both resolve to ``MA_DŁUG``; storage always keeps the canonical
    form, never the stripped one.
    """
    ascii_upper = _ascii_upper(predicate)
    return _CANONICAL_BY_ASCII.get(ascii_upper, ascii_upper)


def is_whitelisted(predicate: str) -> bool:
    return _ascii_upper(predicate) in _CANONICAL_BY_ASCII
