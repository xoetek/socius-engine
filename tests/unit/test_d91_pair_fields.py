"""D91-D6: additive S2 evidence fields in the recorded arm's ``s2.committed`` rows.

Pure unit tests (no Neo4j, no network, no LLM): the committed-row helper reports the reflecting
agent key, whether the canonical 400-char bound applied an explicit ellipsis cut, and the stored
bounded summary text next to the existing proposal fields.
"""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from benchmarks.harness.ab_external import _s2_committed_rows

from socius_engine.domain.prompts_pl import S2_SUMMARY_MAX_CHARS, bound_s2_summary

SHORT_SUMMARY = "REFLECTION: kael noticed the lantern in the well."
LONG_SUMMARY = ("REFLECTION: " + ("barris remembers the argument by the mill. " * 25))[:900]


def _proposal(
    proposal_id: str,
    kind: str,
    tick: int,
    summary: str,
    agent_id: Any = None,
) -> SimpleNamespace:
    return SimpleNamespace(
        proposal_id=proposal_id,
        kind=kind,
        produced_at_tick=tick,
        summary=summary,
        agent_id=agent_id,
    )


def _fake_synthesizer() -> SimpleNamespace:
    long_summary = LONG_SUMMARY
    assert len(long_summary) == 900
    assert len(SHORT_SUMMARY) <= S2_SUMMARY_MAX_CHARS
    return SimpleNamespace(
        committed=[
            _proposal("p-short", "REFLECTION", 4, SHORT_SUMMARY, agent_id="kael"),
            _proposal("p-long", "REFLECTION", 7, long_summary, agent_id="barris"),
            _proposal("p-rel", "RELATIONSHIP_DELTA", 9, "marta trusts kael", agent_id="marta"),
        ]
    )


def test_agent_id_present_per_row() -> None:
    rows = _s2_committed_rows(_fake_synthesizer())
    assert [row["agent_id"] for row in rows] == ["kael", "barris", "marta"]
    assert [row["proposal_id"] for row in rows] == ["p-short", "p-long", "p-rel"]
    assert [row["kind"] for row in rows] == [
        "REFLECTION",
        "REFLECTION",
        "RELATIONSHIP_DELTA",
    ]
    assert [row["tick"] for row in rows] == [4, 7, 9]


def test_short_summary_is_stored_verbatim() -> None:
    rows = _s2_committed_rows(_fake_synthesizer())
    short = rows[0]
    assert short["summary_stored"] == SHORT_SUMMARY
    assert short["summary_cut"] is False
    assert short["summary_chars"] == len(SHORT_SUMMARY)
    assert short["summary"] == SHORT_SUMMARY


def test_long_summary_is_cut_with_explicit_ellipsis() -> None:
    rows = _s2_committed_rows(_fake_synthesizer())
    long_row = rows[1]
    assert long_row["summary_cut"] is True
    assert long_row["summary_chars"] <= S2_SUMMARY_MAX_CHARS
    assert long_row["summary_chars"] == len(long_row["summary_stored"])
    assert long_row["summary_stored"].endswith("…")
    assert long_row["summary_stored"] == bound_s2_summary(LONG_SUMMARY)
    assert long_row["summary"] == LONG_SUMMARY[:300]


def test_existing_summary_field_is_first_300_raw_chars() -> None:
    rows = _s2_committed_rows(_fake_synthesizer())
    for row, raw in zip(rows, (SHORT_SUMMARY, LONG_SUMMARY, "marta trusts kael"), strict=True):
        assert row["summary"] == raw[:300]
        assert row["proposal_id"]
        assert row["kind"] in {"REFLECTION", "RELATIONSHIP_DELTA"}
        assert set(row) == {
            "proposal_id",
            "kind",
            "tick",
            "summary",
            "agent_id",
            "summary_stored",
            "summary_cut",
            "summary_chars",
        }


def test_missing_agent_id_defaults_to_none() -> None:
    synthesizer = SimpleNamespace(
        committed=[_proposal("p-1", "REFLECTION", 1, SHORT_SUMMARY, agent_id=None)]
    )
    rows = _s2_committed_rows(synthesizer)
    assert rows[0]["agent_id"] is None


def test_none_synthesizer_and_missing_committed_return_empty() -> None:
    assert _s2_committed_rows(None) == []
    assert _s2_committed_rows(SimpleNamespace()) == []
    assert _s2_committed_rows(SimpleNamespace(committed=[])) == []
