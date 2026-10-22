"""M7-T2/T3: replay verifies digests, rejects tampering; view renders read-only."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from socius_engine.cli.commands.replay import ReplayMismatch, replay_trace
from socius_engine.cli.commands.view import load_trace, render_overview, render_tick
from socius_engine.domain import AgentTurnReport, TickReport


def _report(tick: int, *, degraded: bool = False) -> TickReport:
    report = TickReport(
        session_id="s",
        tick_id=tick,
        status="COMMIT",
        degraded=degraded,
        rng_seed=42,
        graph_version_before=tick,
        graph_version_after=tick + 1,
        agents=(
            AgentTurnReport(agent_id="kael", action_type="WAIT", attempts=1, context_tokens=400),
        ),
        trace_id=f"s:{tick}",
        started_at=datetime.now(UTC),
        finished_at=datetime.now(UTC),
    )
    return report.model_copy(update={"recorded_digest": report.deterministic_digest()})


def _write(tmp_path: Path, reports: list[TickReport]) -> Path:
    path = tmp_path / "trace.jsonl"
    path.write_text(
        "\n".join(json.dumps(r.model_dump(mode="json"), ensure_ascii=False) for r in reports)
        + "\n",
        encoding="utf-8",
    )
    return path


def test_replay_verifies_untouched_trace(tmp_path):
    path = _write(tmp_path, [_report(t) for t in range(5)])
    reports = replay_trace(path)
    assert [r.tick_id for r in reports] == [0, 1, 2, 3, 4]


def test_replay_detects_mutation(tmp_path):
    path = _write(tmp_path, [_report(t) for t in range(5)])
    lines = path.read_text().splitlines()
    record = json.loads(lines[2])
    record["degraded"] = True  # flip a field
    lines[2] = json.dumps(record)
    path.write_text("\n".join(lines) + "\n")
    with pytest.raises(ReplayMismatch) as exc:
        replay_trace(path)
    assert exc.value.tick == 2


def test_replay_respects_tick_range(tmp_path):
    path = _write(tmp_path, [_report(t) for t in range(10)])
    reports = replay_trace(path, from_tick=4, to_tick=6)
    assert [r.tick_id for r in reports] == [4, 5, 6]


def test_replay_skips_verification_on_request(tmp_path):
    path = _write(tmp_path, [_report(0)])
    lines = path.read_text().splitlines()
    record = json.loads(lines[0])
    record["degraded"] = True
    path.write_text(json.dumps(record) + "\n")
    assert len(replay_trace(path, verify=False)) == 1


def test_view_loads_and_renders(tmp_path, capsys):
    path = _write(tmp_path, [_report(t) for t in range(3)])
    reports = load_trace(path)
    assert len(reports) == 3
    render_overview(reports, limit=2)
    render_tick(reports[0])
    out = capsys.readouterr().out
    assert "tick 0" in out and "kael" in out
