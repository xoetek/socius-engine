"""D73 identity & naming hygiene: names beside keys, Polish summaries, worldgen pins."""

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest

from socius_engine.domain import (
    AgentDecision,
    CompleteTask,
    ErrorCode,
    Improvise,
    InteractWith,
    MoveTo,
    PayGold,
    WaitAction,
)
from socius_engine.graph.snapshot import GraphContext, GraphEdge, GraphNode
from socius_engine.graph.writer import Writer
from socius_engine.inference import InferenceCapabilities, MockInference
from socius_engine.orchestrator.context_builder import ContextBuilder
from socius_engine.orchestrator.gatekeeper import to_validated_actions
from socius_engine.orchestrator.turn import SYSTEM_PROMPT, TurnRunner
from socius_engine.orchestrator.validators import SemanticValidator, resolve_handle

ROOT = Path(__file__).resolve().parents[2]
CONTEXT_ID = UUID("00000000-0000-4000-8000-000000000002")


def _ctx(*, names: bool = True, connect: bool = True) -> GraphContext:
    def _props(default_name: str, **extra: Any) -> dict[str, Any]:
        props: dict[str, Any] = {"visibility": "PUBLIC", **extra}
        if names:
            props["name"] = default_name
        return props

    nodes = (
        GraphNode(
            key="kael",
            label="Agent",
            props=_props("Kael", role="szynkarz", gold=14, mood=0.6, energy=0.8),
        ),
        GraphNode(key="barris", label="Agent", props=_props("Barris", gold=5)),
        GraphNode(key="marta", label="Agent", props=_props("Marta", gold=5)),
        GraphNode(key="karczma", label="Location", props=_props("Karczma")),
        GraphNode(key="rynek", label="Location", props=_props("Rynek")),
        GraphNode(key="i_noz", label="Item", props=_props("nóż")),
        GraphNode(
            key="t_seed_herbs",
            label="Task",
            props={"title": "Zbierz zioła", "status": "in_progress", "visibility": "PUBLIC"},
        ),
        GraphNode(
            key="e_1",
            label="Event",
            props={
                "kind": "dialogue",
                "tick": 2,
                "summary": "Kael wita Barrisa.",
                "actor_key": "kael",
                "target_key": "barris",
                "visibility": "PUBLIC",
            },
        ),
    )
    edges = [
        GraphEdge(type="LOCATED_IN", source="kael", target="karczma", props={}),
        GraphEdge(type="LOCATED_IN", source="barris", target="karczma", props={}),
        GraphEdge(type="LOCATED_IN", source="marta", target="rynek", props={}),
        GraphEdge(type="OWNS", source="kael", target="i_noz", props={}),
        GraphEdge(
            type="KNOWS", source="kael", target="barris", props={"trust": 0.3, "affinity": 0.4}
        ),
    ]
    if names:
        # D93: kael learned both names by introduction (no first-contact reveal).
        edges.extend(
            [
                GraphEdge(
                    type="CALLS",
                    source="kael",
                    target="barris",
                    props={"name": "Barris", "learned_tick": 0},
                ),
                GraphEdge(
                    type="CALLS",
                    source="kael",
                    target="marta",
                    props={"name": "Marta", "learned_tick": 0},
                ),
            ]
        )
    if connect:
        edges.append(
            GraphEdge(type="CONNECTS", source="karczma", target="rynek", props={"travel_ticks": 2})
        )
    return GraphContext(
        root_key="kael",
        tick=2,
        depth=2,
        graph_version=1,
        nodes=nodes,
        edges=tuple(edges),
    )


def _decision(action: Any, *, agent: str = "kael", task_ref: Any = None) -> AgentDecision:
    return AgentDecision(
        decision_id=UUID("00000000-0000-4000-8000-000000000001"),
        session_id="d73",
        tick_id=2,
        agent_id=agent,
        context_id=CONTEXT_ID,
        action=action,
        task_ref=task_ref,
        rationale="test",
    )


# -- D73-T1: names beside keys in all six context render sites ----------------


def test_context_renders_names_beside_keys_in_all_six_sites() -> None:
    built = ContextBuilder(budget_tokens=3200).build(_ctx(), agent_key="kael")
    lines = built.text.splitlines()

    # 1. core AGENT roster line
    core = next(line for line in lines if line.startswith("AGENT a:kael (Kael)"))
    assert core == "AGENT a:kael (Kael)|szynkarz|mood=0.60|energy=0.80|gold=14"
    # 2. wspolobecni on the LOKALIZACJA line
    assert "LOKALIZACJA l:karczma|wspolobecni=a:barris (Barris)" in lines
    # 3. node line in RELACJE
    assert any(line.startswith("AGENT a:barris (Barris)|d=1") for line in lines)
    # 4. affordance agent offer
    assert any(
        line == "AGENT a:barris (Barris)|SPEAK_TO,PAY_GOLD" for line in built.sections["DOSTĘPNE"]
    )
    # 5. event line
    assert 'ZDARZ t=2 a:kael (Kael) -> a:barris (Barris): "Kael wita Barrisa."' in lines
    # 6. KRAW edge line
    assert "KRAW a:kael (Kael)|KNOWS|a:barris (Barris)|trust=0.3|aff=0.4" in lines

    # The id is still present and resolvable beside the name.
    for line in lines:
        if "(Kael)" in line or "(Barris)" in line:
            assert "a:kael" in line or "a:barris" in line
    assert resolve_handle("a:barris", _ctx()) is not None
    assert resolve_handle("a:barris", _ctx()).key == "barris"


def test_missing_names_fall_back_to_keys_and_never_crash() -> None:
    built = ContextBuilder(budget_tokens=3200).build(_ctx(names=False), agent_key="kael")
    lines = built.text.splitlines()
    assert any(line.startswith("AGENT a:kael|szynkarz") for line in lines)
    assert "LOKALIZACJA l:karczma|wspolobecni=a:barris (nieznajomy)" in lines
    assert any(line.startswith("AGENT a:barris (nieznajomy)|d=1") for line in lines)
    assert any(
        line == "AGENT a:barris (nieznajomy)|SPEAK_TO,PAY_GOLD"
        for line in built.sections["DOSTĘPNE"]
    )
    assert 'ZDARZ t=2 a:kael -> a:barris (nieznajomy): "Kael wita Barrisa."' in lines
    assert "KRAW a:kael|KNOWS|a:barris (nieznajomy)|trust=0.3|aff=0.4" in lines
    assert "(" not in next(line for line in lines if line.startswith("AGENT a:kael|"))


def test_model_echoing_id_still_resolves_even_with_name_in_context() -> None:
    validator = SemanticValidator()
    decision = _decision(
        PayGold(type="PAY_GOLD", target_agent_id="a:barris", amount=1, rationale="płacę")
    )
    result = validator.validate(decision, _ctx(), agent_id="kael")
    assert result.ok is True

    actions = to_validated_actions(decision, ctx=_ctx())
    assert actions[0].params["to_key"] == "barris"
    assert actions[0].params["summary"] == "płaci 1 grzywien"


async def test_prompt_and_hint_keep_the_id_as_identifier_and_name_for_prose() -> None:
    assert "a:agent_0001 (Maja)" in SYSTEM_PROMPT
    assert "target_agent_id" in SYSTEM_PROMPT

    class _JsonObjectOnly(MockInference):
        async def probe(self) -> InferenceCapabilities:
            return InferenceCapabilities(
                provider="openai_compatible",
                supports_json_object=True,
                supports_json_schema=False,
            )

    runner = TurnRunner(
        retriever=object(),  # type: ignore[arg-type]
        inference=_JsonObjectOnly(),
        gatekeeper=object(),  # type: ignore[arg-type]
        executor=object(),  # type: ignore[arg-type]
        session_id="d73",
    )
    hint = await runner._structured_hint()
    assert "target_agent_id" in hint and "nigdy nazwę wyświetlaną" in hint
    assert "a:..." in hint


def test_unknown_agent_repair_hint_keeps_id_as_identifier() -> None:
    validator = SemanticValidator()
    decision = _decision(
        PayGold(type="PAY_GOLD", target_agent_id="Barris", amount=1, rationale="płacę")
    )
    result = validator.validate(decision, _ctx(), agent_id="kael")
    assert result.ok is False
    assert result.report is not None
    assert result.report.code is ErrorCode.E_REF_UNKNOWN_AGENT
    assert "use the agent id (a:<key>), not the display name" in result.report.repair_hint


# -- D73-T2: engine narrative summaries are Polish, name-based, id-free --------


def test_gatekeeper_summaries_are_polish_and_name_based() -> None:
    ctx = _ctx()

    move = to_validated_actions(
        _decision(MoveTo(type="MOVE_TO", target_location_id="l:rynek", rationale="idę")),
        ctx=ctx,
    )
    assert move[0].params["summary"] == "wyrusza z Karczma do Rynek: Karczma -> Rynek"

    wait = to_validated_actions(
        _decision(WaitAction(type="WAIT", duration_ticks=1, rationale="czekam")), ctx=ctx
    )
    assert wait[0].params["summary"] == "czeka"

    improv = to_validated_actions(
        _decision(Improvise(type="IMPROVISE", what="śpiewa", rationale="r")), ctx=ctx
    )
    assert improv[0].params["summary"] == "śpiewa"

    drop = to_validated_actions(
        _decision(
            InteractWith(
                type="INTERACT_WITH", target_object_id="i:i_noz", verb="DROP", rationale="x"
            )
        ),
        ctx=ctx,
    )
    assert drop[0].params["summary"] == "upuszcza nóż"

    use = to_validated_actions(
        _decision(
            InteractWith(
                type="INTERACT_WITH", target_object_id="i:i_noz", verb="USE", rationale="x"
            )
        ),
        ctx=ctx,
    )
    assert use[0].params["summary"] == "używa nóż"

    pay = to_validated_actions(
        _decision(PayGold(type="PAY_GOLD", target_agent_id="a:barris", amount=5, rationale="x")),
        ctx=ctx,
    )
    assert pay[0].params["summary"] == "płaci 5 grzywien"

    give = to_validated_actions(
        _decision(
            InteractWith(
                type="INTERACT_WITH", target_object_id="i:i_noz", verb="GIVE", rationale="x"
            )
        ),
        ctx=ctx,
    )
    assert give[0].params["summary"] == "przekazuje nóż"
    assert "rozliczenie długu" in give[1].params["summary"]
    assert "nóż" in give[1].params["summary"]
    assert "Barris" not in give[1].params["summary"]

    for outcome, label in (
        ("SUCCESS", "ukończone pomyślnie"),
        ("PARTIAL", "ukończone częściowo"),
        ("FAILED", "niepowodzenie"),
    ):
        complete = to_validated_actions(
            _decision(
                CompleteTask(
                    type="COMPLETE_TASK",
                    task_id="t:t_seed_herbs",
                    outcome=outcome,
                    rationale="x",
                ),
                task_ref={
                    "task_id": "t_seed_herbs",
                    "title": "Zbierz zioła",
                    "status": "in_progress",
                },
            ),
            ctx=ctx,
        )
        assert complete[0].params["summary"] == f"Zadanie: {label}"

    forbidden = re.compile(
        r"(?:^|[^A-Za-z0-9_])(?:loc|item|agent)_|\btask\b|SUCCESS|FAILED|PARTIAL"
    )
    for action in (*move, *wait, *improv, *drop, *use, *pay, *give):
        summary = str(action.params.get("summary", ""))
        assert forbidden.search(summary) is None, summary


def test_writer_fallback_summaries_use_name_hints_with_key_fallback() -> None:
    from socius_engine.domain import ValidatedAction, ValidatedTurn

    turn = ValidatedTurn(
        turn_id="d73:writer:1:kael",
        session_id="d73",
        tick=1,
        agent_key="kael",
        graph_version=0,
    )
    named_move = Writer._move_params(
        turn,
        ValidatedAction(
            kind="move",
            params={
                "to_key": "rynek",
                "travel_ticks": 2,
                "path": ["karczma", "rynek"],
                "agent_name": "Kael",
                "to_name": "Rynek",
            },
        ),
    )
    assert named_move["summary"] == "wyrusza do Rynek"

    bare_move = Writer._move_params(
        turn,
        ValidatedAction(
            kind="move",
            params={"to_key": "rynek", "travel_ticks": 2, "path": ["karczma", "rynek"]},
        ),
    )
    assert bare_move["summary"] == "wyrusza do rynek"

    arrive = Writer._arrive_params(
        turn,
        ValidatedAction(
            kind="arrive",
            params={"to_key": "rynek", "arrival_tick": 2, "agent_name": "Kael", "to_name": "Rynek"},
        ),
    )
    assert arrive["summary"] == "przybywa do Rynek"

    pay = Writer._transfer_gold_params(
        turn,
        ValidatedAction(
            kind="transfer_gold",
            params={"to_key": "barris", "amount": 5, "agent_name": "Kael", "to_name": "Barris"},
        ),
    )
    assert pay["summary"] == "płaci 5 grzywien"


def test_arrival_pass_summary_uses_graph_names(tmp_path: Path) -> None:
    # Covered against real Neo4j in tests/integration/test_d49_movement.py; here pin the
    # fallback contract through the read query's additive fields.
    from socius_engine.graph.queries import read_query

    query = read_query("arrivals")
    assert "a.name AS agent_name" in query
    assert "dest.name AS to_name" in query
    assert "path_names" in query


def _summary_template_strings(path: Path) -> list[tuple[int, str]]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    found: list[tuple[int, str]] = []

    def collect(value: ast.AST) -> None:
        for node in ast.walk(value):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                found.append((getattr(node, "lineno", 0), node.value))

    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "summary" for target in node.targets
        ):
            collect(node.value)
        elif isinstance(node, ast.Dict):
            for key, value in zip(node.keys, node.values, strict=False):
                if isinstance(key, ast.Constant) and key.value == "summary":
                    collect(value)
    return found


def test_no_narrative_summary_template_carries_raw_ids_or_english_outcomes() -> None:
    # The template text lives in the single Polish prompt module after the D63 externalisation;
    # scan those definitions plus any summary literals still built in the engine modules.
    files = (
        ROOT / "src/socius_engine/orchestrator/gatekeeper.py",
        ROOT / "src/socius_engine/graph/writer.py",
        ROOT / "src/socius_engine/orchestrator/tick_engine.py",
    )
    from socius_engine.domain.prompts_pl import EVENT_SUMMARY_TEMPLATES

    forbidden = re.compile(
        r"(?:^|[^A-Za-z0-9_])(?:loc|item|agent)_|\btask\b|\b(?:SUCCESS|FAILED|PARTIAL)\b"
    )
    checked = 0
    for name, template in EVENT_SUMMARY_TEMPLATES.items():
        checked += 1
        assert forbidden.search(template) is None, f"prompts_pl.{name}: {template!r}"
    for path in files:
        templates = _summary_template_strings(path)
        checked += len(templates)
        for lineno, template in templates:
            assert forbidden.search(template) is None, f"{path.name}:{lineno}: {template!r}"
    assert checked >= 8


@pytest.mark.parametrize(
    "action",
    [
        WaitAction(type="WAIT", duration_ticks=1, rationale="czeka"),
    ],
)
def test_wait_fallback_uses_context_name(action: Any) -> None:
    actions = to_validated_actions(_decision(action), ctx=_ctx())
    assert actions[0].params["summary"] == "czeka"
