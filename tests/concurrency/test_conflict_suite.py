"""M3 acceptance: the six race scenarios × 20 repeats, zero anomalies (requires Neo4j)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from socius_engine.domain import WorldFixture
from socius_engine.graph import MigrationRunner
from socius_engine.orchestrator.conflict_suite import SCENARIOS, run_suite

WORLD = Path(__file__).resolve().parents[2] / "world" / "demo_v1.json"


@pytest.mark.parametrize("name", sorted(SCENARIOS))
async def test_race_scenario(seeded, name, repeat=20):
    fixture = WorldFixture.model_validate(json.loads(WORLD.read_text(encoding="utf-8")))
    await MigrationRunner(seeded).apply()
    results = await run_suite(seeded, [name], seed=42, repeat=repeat, fixture=fixture)
    assert results[name]["failures"] == 0, f"{name}: {results[name]}"
