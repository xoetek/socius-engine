"""Predicate whitelist and hop-type maps."""

from __future__ import annotations

from socius_engine.domain import (
    DIRECTIONAL_TYPES,
    FUNCTIONAL_PREDICATES,
    HOP1_TYPES,
    HOP_TYPES_BY_LABEL,
    MA_DLUG,
    MATERIALIZED_PREDICATES,
    PRACUJE_W,
    is_whitelisted,
    normalize_predicate,
)


def test_normalize_predicate_strips_diacritics_and_uppercases():
    assert normalize_predicate("ma_dług") == "MA_DŁUG"
    assert normalize_predicate("MA_DLUG") == "MA_DŁUG"
    assert normalize_predicate("pracuje_w") == "PRACUJE_W"


def test_whitelist():
    assert is_whitelisted("MA_DŁUG")
    assert is_whitelisted("MA_DLUG")  # lookup normalisation, storage keeps diacritics
    assert is_whitelisted("PRACUJE_W")
    assert not is_whitelisted("CYPHER")
    assert not is_whitelisted("RUN_QUERY")


def test_functional_and_materialized():
    assert MA_DLUG in FUNCTIONAL_PREDICATES
    assert PRACUJE_W in FUNCTIONAL_PREDICATES
    assert MA_DLUG in MATERIALIZED_PREDICATES
    assert PRACUJE_W not in MATERIALIZED_PREDICATES


def test_hop_maps_are_static():
    assert "LOCATED_IN" in HOP1_TYPES
    assert "KNOWS_ABOUT" in HOP1_TYPES
    assert HOP_TYPES_BY_LABEL["Fact"] == "SUPERSEDES"
    assert "KNOWS_ABOUT" in DIRECTIONAL_TYPES
    assert "LOCATED_IN" not in DIRECTIONAL_TYPES  # traversed both ways for co-location
