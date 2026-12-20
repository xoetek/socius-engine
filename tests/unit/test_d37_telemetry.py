"""D37-T5: ``TraceWriter`` append, JSON conversion and close semantics."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from socius_engine.domain import AgentTurnReport
from socius_engine.telemetry.tracing import TraceWriter, _to_jsonable


def test_trace_writer_appends_without_truncating(tmp_path: Path) -> None:
    path = tmp_path / "trace.jsonl"
    writer = TraceWriter(path)
    writer.write({"tick": 0})
    writer.write({"tick": 1})
    writer.close()

    reopened = TraceWriter(path)
    reopened.write({"tick": 2})
    reopened.close()

    lines = path.read_text(encoding="utf-8").splitlines()
    assert [json.loads(line) for line in lines] == [{"tick": 0}, {"tick": 1}, {"tick": 2}]


def test_to_jsonable_converts_nested_models_in_dict_list_and_tuple() -> None:
    model = AgentTurnReport(agent_id="kael", action_type="WAIT", attempts=1)
    dumped = model.model_dump(mode="json")

    assert _to_jsonable(model) == dumped
    assert _to_jsonable({"agent": model}) == {"agent": dumped}
    assert _to_jsonable([model, {"inner": [model]}]) == [dumped, {"inner": [dumped]}]
    assert _to_jsonable((model, {"agent": model})) == [dumped, {"agent": dumped}]
    assert _to_jsonable({"plain": 7, "flag": True}) == {"plain": 7, "flag": True}


def test_trace_writer_close_and_write_after_close(tmp_path: Path) -> None:
    writer = TraceWriter(tmp_path / "trace.jsonl")
    writer.write({"tick": 0})
    writer.close()

    assert writer._file.closed is True
    with pytest.raises(ValueError):
        writer.write({"tick": 1})


def test_trace_writer_context_manager_closes_file(tmp_path: Path) -> None:
    path = tmp_path / "trace.jsonl"
    with TraceWriter(path) as writer:
        writer.write({"tick": 0})
        assert writer._file.closed is False

    assert writer._file.closed is True
    assert json.loads(path.read_text(encoding="utf-8").strip()) == {"tick": 0}
