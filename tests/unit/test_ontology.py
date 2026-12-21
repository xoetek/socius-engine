"""Ontology helpers: key grammar, slugging, diacritic normalisation, fixture schema."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from socius_engine.domain import (
    WorldFixture,
    slug,
    strip_diacritics,
    validate_key,
)

WORLD = Path(__file__).resolve().parents[2] / "world" / "demo_v1.json"


def test_slug_ascii():
    assert slug("Karczma") == "karczma"
    assert slug("Stare Miasto") == "stare_miasto"


def test_slug_strips_polish_diacritics():
    assert slug("Łódź") == "lodz"
    assert slug("Święty Mikołaj") == "swiety_mikolaj"


def test_strip_diacritics_lookup_only():
    assert strip_diacritics("MA_DŁUG") == "MA_DLUG"
    assert strip_diacritics("ma_dług") == "ma_dlug"


def test_validate_key_accepts_seed_keys():
    for key in ("kael", "barris", "f_seed_debt", "t_seed_roof", "i_noz", "e_seed_01"):
        assert validate_key(key) == key


@pytest.mark.parametrize("bad", ["Kael", "has space", "x", "1start", "zażółć"])
def test_validate_key_rejects(bad):
    with pytest.raises(ValueError):
        validate_key(bad)


def test_demo_fixture_loads_and_validates():
    raw = json.loads(WORLD.read_text(encoding="utf-8"))
    fixture = WorldFixture.model_validate(raw)
    assert fixture.world.seed == 1337
    assert [a.key for a in fixture.agents] == ["kael", "barris", "marta"]
    assert [loc.key for loc in fixture.locations] == ["karczma", "rynek"]
    assert len(fixture.facts) == 8
    assert len(fixture.tasks) == 3
    assert len(fixture.events) == 2
    assert len(fixture.items) == 4
    assert [item.key for item in fixture.items] == ["i_noz", "i_list", "i_mieszec", "i_ziola"]


def test_demo_fixture_predicates_whitelisted():
    fixture = WorldFixture.model_validate(json.loads(WORLD.read_text(encoding="utf-8")))
    for fact in fixture.facts:  # FactSeed validates predicate on construction
        assert fact.predicate
