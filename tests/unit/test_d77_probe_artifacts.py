"""D77-T1/T4: committed verification-probe artefacts (pure artifact shape checks).

The closing run-quality probe reuses the D71 baseline arms and records two fresh 40-tick post
arms at protocol v2 with D75's pacing cap (cognitive_budget 8). These tests pin the committed
artefacts without any provider, Neo4j or clock: baseline arms are untouched, post arms are
complete/honest, and the matrix summary aggregates both arms serially.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
EXTERNAL = ROOT / "benchmarks" / "results" / "external"
D71 = EXTERNAL / "d71-scale-probe"
D77 = EXTERNAL / "d77-scale-probe"

D71_SHA256 = {
    "matrix-spec.json": "30ea9e656e9a14d2e3a9422b9b36f4ef054f04a9cbb2336696b8b1a3148aaa77",
    "matrix-summary.json": "cb7c58f5f329a456cf3ff4b1d8691a5d89fb01eb6afa393bd65a438f228cadcf",
    "B_d71_s42/summary.json": "9c923d42728a16e0bfce4e030883c0106e39823b6b90a283ec4a1bb491a0d068",
    "B_d71_s43/summary.json": "fe77326397a6bf0fd5fd6ccc954b758ea0fcf953e54ee090e195736cd59fcc22",
}


def _load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_d71_baseline_arms_are_untouched() -> None:
    for relative, expected in D71_SHA256.items():
        assert _sha256(D71 / relative) == expected, relative

    for seed in (42, 43):
        summary = _load(D71 / f"B_d71_s{seed}" / "summary.json")
        assert summary["seed"] == seed
        assert summary["ticks_requested"] == 40
        assert summary["ticks_completed"] == 36
        assert summary["incomplete"] is True
        assert summary["budget_ok"] is False
        assert summary["dirty"] is False
        assert summary["commit"] == "b58261c911fdbad1a9b4c04c58f35c951f336f99"
        assert summary["model_resolved"]["name"] == "DeepSeek-V4.1-Flash"


def test_d77_matrix_spec_is_the_protocol_v2_pacing_probe() -> None:
    spec = _load(D77 / "matrix-spec.json")
    assert [arm["arm"] for arm in spec] == ["B_d77_s42", "B_d77_s43"]
    assert [arm["seed"] for arm in spec] == [42, 43]
    for arm in spec:
        assert arm["ticks"] == 40
        assert arm["planner"] is True
        assert arm["s2"] is True
        assert arm["system2_every"] == 5
        assert arm["cognitive_budget"] == 8
        assert arm["database"] == "neo4j"


def test_d77_post_arms_are_complete_clean_and_within_budget() -> None:
    for seed in (42, 43):
        summary = _load(D77 / f"B_d77_s{seed}" / "summary.json")
        assert summary["arm"] == f"B_d77_s{seed}"
        assert summary["seed"] == seed
        assert summary["ticks_requested"] == 40
        assert summary["ticks_completed"] == 40
        assert summary["incomplete"] is False
        assert summary["incomplete_reason"] is None
        assert summary["budget_ok"] is True
        assert summary["declared_budget_tokens"] == 2_600_000
        assert 0 < summary["budget_tokens_used"] <= 2_600_000
        assert summary["dirty"] is False
        assert summary["batch_size"] == 16
        assert summary["system2_every"] == 5
        assert summary["pause_s"] == 0
        assert summary["database"] == "neo4j"
        assert summary["scenario"] == f"scale-20-{seed}"
        assert summary["model"] == "deepseek-flash"
        assert summary["model_resolved"]["name"] == "DeepSeek-V4.1-Flash"
        assert summary["activation_scheduler"]["cognitive_budget"] == 8
        assert summary["activation_scheduler"]["max_active_observed"] <= 8
        assert "--cognitive-budget 8" in summary["command"]
        assert "--workers 1" in summary["command"]
        assert "--pause 0" in summary["command"]


def test_d77_matrix_summary_aggregates_both_arms_serially() -> None:
    matrix = _load(D77 / "matrix-summary.json")
    assert matrix["workers"] == 1
    assert matrix["completed"] == 2
    assert matrix["failed"] == 0
    assert [entry["arm"] for entry in matrix["arms"]] == ["B_d77_s42", "B_d77_s43"]
    for entry in matrix["arms"]:
        assert entry["status"] == "completed"
        assert entry["incomplete"] is False
        assert entry["database"] == "neo4j"
        assert entry["cognitive_budget"] == 8
    assert [row["seed"] for row in matrix["evaluation"]["rows"]] == [42, 43]
