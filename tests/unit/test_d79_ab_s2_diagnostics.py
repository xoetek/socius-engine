"""D79-T2: per-kind rejected S2 diagnostics inside the recorded arm summary (pure unit tests).

The summary's ``s2`` block carries the additive D79 ``rejected_by_kind`` map (sorted keys,
sanitised to ``str -> int``) next to the D76 ``committed_by_kind``/``committed_count``/
``rejected_count`` diagnostics and the existing
``calls``/``skipped``/``barrier_skipped``/``committed``/``rejected``/``rejection_reasons``
fields, with no Neo4j, no network and no clock.
"""

from __future__ import annotations

import argparse
import sys
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from benchmarks.harness.ab_external import (
    _summary_metrics,
    _summary_result,
)

from socius_engine.domain import (
    AgentTurnReport,
    RoutineRecord,
    TickReport,
)

S2_EXISTING_KEYS = {
    "enabled",
    "endpoint",
    "model",
    "model_resolved",
    "every_n_ticks",
    "calls",
    "skipped",
    "barrier_skipped",
    "committed",
    "committed_by_kind",
    "committed_count",
    "rejected",
    "rejected_count",
    "rejection_reasons",
    "last_rejection",
    "id_leakage",
}


class _FakeMeter:
    """Minimal usage meter exposing only ``snapshot()`` (no provider, no network)."""

    def __init__(self, total_tokens: int | None, *, calls: int = 1) -> None:
        self._total_tokens = total_tokens
        self._calls = calls

    def snapshot(self) -> dict[str, Any]:
        return {
            "calls": self._calls,
            "attempts": self._calls,
            "prompt_tokens": None,
            "completion_tokens": None,
            "total_tokens": self._total_tokens,
            "tokens_reported": self._total_tokens is not None,
        }


def _report() -> TickReport:
    return TickReport(
        session_id="d79-summary",
        tick_id=0,
        status="COMMIT",
        rng_seed=42,
        graph_version_before=0,
        graph_version_after=1,
        agents=(AgentTurnReport(agent_id="agent_0000", action_type="WAIT"),),
        routine=(
            RoutineRecord(
                tick_id=0,
                agent_id="agent_0001",
                routine_kind="rest",
            ),
        ),
        cognitive_active=1,
        deferred_turns=1,
        activation_ratio=0.5,
        tick_duration_ms=5,
        trace_id="trace-d79-summary",
        started_at=datetime(2026, 1, 1, tzinfo=UTC),
        finished_at=datetime(2026, 1, 1, tzinfo=UTC),
    )


def _summary(
    *,
    s2_committed: list[dict[str, Any]],
    synthesizer: Any,
) -> dict[str, Any]:
    report = _report()
    metrics = _summary_metrics([report])
    args = argparse.Namespace(
        arm="B_d79",
        ticks=1,
        seed=42,
        s2=True,
        context_tokens=1200,
        ttft_deadline_ms=30_000,
        pause=0.0,
        planner=True,
    )
    settings = SimpleNamespace(
        llm_base_url="https://api.deepseek.com/v1",
        llm_system2_base_url="https://api.deepseek.com/v1",
        llm_max_retries=2,
        llm_timeout_ms=60_000,
    )
    caps = SimpleNamespace(
        model="deepseek-flash",
        supports_json_schema=True,
        supports_json_object=False,
        supports_grammar=False,
    )
    s2_caps = SimpleNamespace(
        model="deepseek-flash-s2",
        supports_json_schema=True,
        supports_json_object=False,
        supports_grammar=False,
    )
    return _summary_result(
        args=args,
        settings=settings,
        caps=caps,
        s2_caps=s2_caps,
        model_resolved={"id": "deepseek-v4.1-flash", "name": "DeepSeek-V4.1-Flash"},
        s2_resolved={"id": "deepseek-v4.1-flash", "name": "DeepSeek-V4.1-Flash"},
        s2_committed=s2_committed,
        synthesizer=synthesizer,
        reports=[report],
        dialogue=[],
        capture=False,
        capture_prompts=False,
        excerpt_chars=0,
        reset_verified=True,
        wall=12.345,
        database="neo4j",
        trace_path=Path("trace.jsonl"),
        metrics=metrics,
        meters=[_FakeMeter(50)],
        commit="a" * 40,
        dirty=False,
        command="cmd",
        timestamp="2026-01-01T00:00:00+00:00",
        agents=["agent_0000", "agent_0001"],
        scenario="scale-20-42",
        batch_size=16,
        declared_budget_tokens=100,
    )


def test_summary_s2_reports_sorted_per_kind_rejected_counts() -> None:
    committed = [
        {"proposal_id": "p1", "kind": "REFLECTION", "tick": 1, "summary": "s1"},
        {"proposal_id": "p2", "kind": "RELATIONSHIP_DELTA", "tick": 2, "summary": "s2"},
    ]
    rejected = [
        "E_EVIDENCE_UNRESOLVED",
        "E_REF_UNKNOWN_AGENT",
        "E_REF_UNKNOWN_AGENT",
        "E_UNSUPPORTED_KIND",
    ]
    synthesizer = SimpleNamespace(
        calls=6,
        skipped=140,
        barrier_skipped=75,
        rejected=rejected,
        rejection_reasons={
            "E_EVIDENCE_UNRESOLVED": 1,
            "E_REF_UNKNOWN_AGENT": 2,
            "E_UNSUPPORTED_KIND": 1,
        },
        # Deliberately unsorted insertion order; the summary must sort the keys.
        rejected_by_kind={"UNKNOWN": 1, "REFLECTION": 2, "RELATIONSHIP_DELTA": 1},
        last_rejection=None,
    )
    summary = _summary(s2_committed=committed, synthesizer=synthesizer)
    s2 = summary["s2"]

    assert set(s2) >= S2_EXISTING_KEYS
    assert s2["rejected_by_kind"] == {
        "REFLECTION": 2,
        "RELATIONSHIP_DELTA": 1,
        "UNKNOWN": 1,
    }
    assert list(s2["rejected_by_kind"]) == ["REFLECTION", "RELATIONSHIP_DELTA", "UNKNOWN"]
    # Existing D76/legacy fields keep their values and meanings.
    assert s2["committed"] == committed
    assert s2["committed_by_kind"] == {"REFLECTION": 1, "RELATIONSHIP_DELTA": 1}
    assert s2["committed_count"] == 2
    assert s2["rejected"] == rejected
    assert s2["rejected_count"] == 4
    assert s2["rejection_reasons"] == {
        "E_EVIDENCE_UNRESOLVED": 1,
        "E_REF_UNKNOWN_AGENT": 2,
        "E_UNSUPPORTED_KIND": 1,
    }
    assert s2["calls"] == 6
    # Existing meaning: skipped = synthesizer.skipped + synthesizer.barrier_skipped.
    assert s2["skipped"] == 215
    assert s2["barrier_skipped"] == 75


def test_summary_s2_rejected_by_kind_matches_rejected_list_sum_in_fixture() -> None:
    synthesizer = SimpleNamespace(
        calls=2,
        skipped=0,
        barrier_skipped=0,
        rejected=[
            "E_EVIDENCE_UNRESOLVED",
            "E_UNSUPPORTED_KIND",
            "E_UNSUPPORTED_KIND",
        ],
        rejection_reasons={"E_EVIDENCE_UNRESOLVED": 1, "E_UNSUPPORTED_KIND": 2},
        rejected_by_kind={"TASK_CREATION": 2, "TRUTH_FACT": 1},
        last_rejection=None,
    )
    summary = _summary(s2_committed=[], synthesizer=synthesizer)
    s2 = summary["s2"]

    assert s2["rejected_count"] == len(synthesizer.rejected) == 3
    assert sum(s2["rejected_by_kind"].values()) == s2["rejected_count"]
    assert s2["rejected_by_kind"] == {"TASK_CREATION": 2, "TRUTH_FACT": 1}
    assert s2["committed_by_kind"] == {}
    assert s2["committed_count"] == 0


def test_summary_s2_rejected_by_kind_falls_back_when_attribute_missing() -> None:
    synthesizer = SimpleNamespace(
        calls=3,
        skipped=10,
        barrier_skipped=5,
        rejected=["E_EVIDENCE_UNRESOLVED"],
        rejection_reasons={"E_EVIDENCE_UNRESOLVED": 1},
        last_rejection=None,
    )
    summary = _summary(s2_committed=[], synthesizer=synthesizer)
    s2 = summary["s2"]

    assert set(s2) >= S2_EXISTING_KEYS
    assert "rejected_by_kind" in s2
    assert s2["rejected_by_kind"] == {}
    assert s2["rejected_count"] == 1
    assert s2["calls"] == 3
    assert s2["skipped"] == 15


def test_summary_s2_rejected_by_kind_empty_without_synthesizer() -> None:
    summary = _summary(s2_committed=[], synthesizer=None)
    s2 = summary["s2"]

    assert set(s2) >= S2_EXISTING_KEYS
    assert s2["rejected_by_kind"] == {}
    assert s2["committed_by_kind"] == {}
    assert s2["committed_count"] == 0
    assert s2["rejected"] == []
    assert s2["rejected_count"] == 0
    assert s2["rejection_reasons"] == {}
    assert s2["calls"] == 0
    assert s2["skipped"] == 0
    assert s2["barrier_skipped"] == 0
