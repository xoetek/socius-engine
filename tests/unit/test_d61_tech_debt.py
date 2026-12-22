"""D61 revert tests: every deleted dead symbol/guard stays deleted.

These assertions fail if the corresponding D61 deletion/decision in ``TECH_DEBT.md`` is reverted
(the symbol, field, guard line or registry entry comes back).
"""

from __future__ import annotations

import ast
import inspect
from pathlib import Path

import pytest

from socius_engine.graph import GraphRepository
from socius_engine.graph.queries import READ_QUERIES
from socius_engine.orchestrator.context_builder import ContextBuilder
from socius_engine.orchestrator.gatekeeper import _base_actions
from socius_engine.orchestrator.synthesizer import MemorySynthesizer, validated_actions_for
from socius_engine.orchestrator.tick_engine import TickEngine
from socius_engine.orchestrator.validators import memory_proposal_rejection
from socius_engine.simulation import ScriptedAdapter

_ROOT = Path(__file__).resolve().parents[2]


def _read(rel: str) -> str:
    return (_ROOT / rel).read_text(encoding="utf-8")


def _top_level_raises(fn: object) -> list[ast.Raise]:
    tree = ast.parse(inspect.getsource(fn))  # type: ignore[arg-type]
    func = next(node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef))
    return [stmt for stmt in func.body if isinstance(stmt, ast.Raise)]


@pytest.mark.parametrize(
    ("td", "rel", "needle"),
    [
        (
            "TD-031",
            "src/socius_engine/orchestrator/synthesizer.py",
            "if outcome is None and isinstance(result, WriteOutcome):",
        ),
        (
            "TD-047",
            "src/socius_engine/graph/writer.py",
            '"task_id",',
        ),
        (
            "TD-015",
            "src/socius_engine/simulation/scripted.py",
            "self._event_cursor",
        ),
        (
            "TD-015-seed",
            "src/socius_engine/simulation/scripted.py",
            "self._seed",
        ),
    ],
    ids=[
        "TD-031",
        "TD-047",
        "TD-015-cursor",
        "TD-015-seed",
    ],
)
def test_removed_dead_guards_and_fields_stay_deleted(td: str, rel: str, needle: str) -> None:
    assert td
    assert needle not in _read(rel)


def test_td_037_memory_proposal_rejection_has_no_unreachable_kind_guard() -> None:
    source = inspect.getsource(memory_proposal_rejection)
    assert "E_UNSUPPORTED_KIND" not in source
    assert "MemoryProposalKind.OBSERVATION}:" not in source


def test_td_053_commit_staged_has_no_unreachable_fresh_none_guard() -> None:
    source = inspect.getsource(MemorySynthesizer.commit_staged)
    assert "if fresh is not None:" not in source
    assert "ctx = fresh" in source


def test_td_051_ambient_beat_has_no_dead_gatekeeper_none_guard() -> None:
    source = inspect.getsource(TickEngine._ambient_beat)
    assert "if gatekeeper is None:" not in source


def test_td_033_gatekeeper_has_no_unsupported_kind_fallback() -> None:
    source = inspect.getsource(_base_actions)
    assert "E_UNSUPPORTED_KIND" not in source
    assert _top_level_raises(_base_actions) == []


def test_td_038_synthesizer_has_no_final_unsupported_kind_fallback() -> None:
    assert _top_level_raises(validated_actions_for) == []


def test_td_034_context_builder_authorised_helper_is_gone() -> None:
    assert not hasattr(ContextBuilder, "_authorised")
    assert "def _authorised" not in _read("src/socius_engine/orchestrator/context_builder.py")


def test_td_043_neighbours_s2_reader_and_cypher_file_are_gone() -> None:
    assert not hasattr(GraphRepository, "neighbours_s2")
    assert "neighbours_s2" not in READ_QUERIES
    assert not (
        _ROOT / "src" / "socius_engine" / "graph" / "cypher" / "read" / "neighbours_s2.cypher"
    ).exists()


def test_td_014_world_fixture_payload_is_gone() -> None:
    assert not hasattr(ScriptedAdapter, "world_fixture_payload")
    assert "world_fixture_payload" not in _read("src/socius_engine/simulation/scripted.py")


def test_td_015_scripted_adapter_has_no_write_only_seed_or_cursor_fields() -> None:
    adapter = ScriptedAdapter()
    assert not hasattr(adapter, "_seed")
    assert not hasattr(adapter, "_event_cursor")


def test_td_034_direct_pin_removed_but_public_fail_closed_test_kept() -> None:
    source = _read("tests/unit/test_context_builder.py")
    assert "ContextBuilder._authorised" not in source
    assert "test_missing_root_fails_closed_no_node_lines" in source


def test_td_038_validated_actions_still_refuses_global_event() -> None:
    # Sanity check that only the dead final fallback was removed; the earlier typed refusals remain.
    source = inspect.getsource(validated_actions_for)
    assert "E_UNSUPPORTED_KIND" in source
    assert 'if proposal.kind == "GLOBAL_EVENT":' in source


@pytest.mark.parametrize(
    ("td", "rel", "needle"),
    [
        ("TD-041", "tests/integration/test_d39_character.py", "assert repo is not None"),
        ("TD-050", "tests/integration/test_d46_ambient.py", "_repo2"),
        (
            "TD-050-repo",
            "tests/integration/test_d46_ambient.py",
            "assert await repo.world_state() is not None",
        ),
        (
            "TD-070",
            "tests/unit/test_d50_dialogue.py",
            'other = "kael" if root == "barris" else "barris"',
        ),
        ("TD-085", "tests/unit/test_d53_packaging.py", 'for name in ("worker",):'),
        ("TD-098", "tests/unit/test_d56_routine_tick.py", "self.closed"),
        ("TD-104", "tests/unit/test_d57_clock_granularity.py", "self.closed"),
        ("TD-135", "tests/integration/test_d60_world_geometry.py", "async def _scalar("),
        ("TD-014-test", "tests/unit/test_scripted_adapter.py", "world_fixture_payload"),
    ],
    ids=[
        "TD-041",
        "TD-050-repo2",
        "TD-050-repo",
        "TD-070",
        "TD-085",
        "TD-098",
        "TD-104",
        "TD-135",
        "TD-014-test",
    ],
)
def test_removed_dead_test_items_stay_removed(td: str, rel: str, needle: str) -> None:
    assert td
    assert needle not in _read(rel)


def test_td_042_d39_test_header_lists_t1_coverage() -> None:
    header = "\n".join(_read("tests/integration/test_d39_character.py").splitlines()[:8])
    assert "Covers T1" in header
