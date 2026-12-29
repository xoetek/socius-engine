"""D74-D2: unanswered directed questions surface in a PYTANIA section (follow-through).

Deterministic, lexical and bounded: only a question-shaped speech row addressed to this agent,
inside the tick window, visible (never PRIVATE) and with no later reply from the agent to the
asker renders. Contexts without open questions are byte-identical to the pre-D74 output.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from socius_engine.domain import ObservationEvent
from socius_engine.graph.snapshot import GraphContext, GraphEdge, GraphNode
from socius_engine.inference import MockInference
from socius_engine.orchestrator.context_builder import (
    QUESTION_MAX_ITEMS,
    QUESTION_MAX_TEXT_CHARS,
    QUESTION_WINDOW_TICKS,
    SECTION_ORDER,
    ContextBuilder,
)
from socius_engine.orchestrator.turn import (
    QUESTION_ANSWER_CLAUSE,
    SYSTEM_PROMPT,
    TurnRunner,
)

KAEL_LINE = 'PYTANIE od a:barris (Barris) (czeka na odpowiedź): "Kiedy oddasz dług?"'


def _ctx(tick: int = 10, *, event_nodes: tuple[GraphNode, ...] = ()) -> GraphContext:
    nodes = (
        GraphNode(
            key="kael",
            label="Agent",
            props={"visibility": "PUBLIC", "name": "Kael", "role": "szynkarz"},
        ),
        GraphNode(key="barris", label="Agent", props={"visibility": "PUBLIC", "name": "Barris"}),
        GraphNode(key="marta", label="Agent", props={"visibility": "PUBLIC", "name": "Marta"}),
        GraphNode(
            key="karczma", label="Location", props={"visibility": "PUBLIC", "name": "Karczma"}
        ),
        *event_nodes,
    )
    edges = (
        GraphEdge(type="LOCATED_IN", source="kael", target="karczma", props={}),
        GraphEdge(type="LOCATED_IN", source="barris", target="karczma", props={}),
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
    )
    return GraphContext(
        root_key="kael", tick=tick, depth=2, graph_version=1, nodes=nodes, edges=edges
    )


def _question(**overrides: Any) -> dict[str, Any]:
    row: dict[str, Any] = {
        "key": "e_q1",
        "kind": "AGENT_SPEECH",
        "tick": 9,
        "actor_key": "barris",
        "target_key": "kael",
        "summary": "Kiedy oddasz dług?",
    }
    row.update(overrides)
    return row


def _build(
    rows: list[dict[str, Any]] | None = None,
    *,
    tick: int = 10,
    event_nodes: tuple[GraphNode, ...] = (),
) -> Any:
    return ContextBuilder(budget_tokens=3200).build(
        _ctx(tick, event_nodes=event_nodes), agent_key="kael", events=rows or []
    )


# -- rendering: directed question surfaces ------------------------------------


def test_directed_question_renders_pytania_section_and_line() -> None:
    built = _build([_question()])
    assert built.sections["PYTANIA"] == (KAEL_LINE,)
    lines = built.text.splitlines()
    assert "PYTANIA" in lines
    assert KAEL_LINE in lines
    # PYTANIA renders right after the mandatory AGENT core and before ZADANIA.
    assert lines.index("PYTANIA") < lines.index("ZADANIA")


def test_dialogue_event_node_renders_as_question() -> None:
    node = GraphNode(
        key="e_node_q",
        label="Event",
        props={
            "kind": "dialogue",
            "tick": 9,
            "actor_key": "barris",
            "target_key": "kael",
            "summary": "Kiedy oddasz dług?",
            "visibility": "PUBLIC",
        },
    )
    built = _build(event_nodes=(node,))
    assert built.sections["PYTANIA"] == (KAEL_LINE,)
    assert "PYTANIA" in built.text.splitlines()


def test_dialogue_kind_and_comma_targets_render() -> None:
    row = _question(
        key="e_q_dialogue",
        kind="dialogue",
        actor_key="a:barris",
        target_key="marta, a:kael",
    )
    built = _build([row])
    assert built.sections["PYTANIA"] == (KAEL_LINE,)


def test_targets_sequence_and_single_target_alias_render() -> None:
    via_targets = _question(key="e_q_targets", target_key=None, targets=("a:kael", "a:marta"))
    built = _build([via_targets])
    assert built.sections["PYTANIA"] == (KAEL_LINE,)

    via_target = _question(key="e_q_target", target_key=None, target="a:kael")
    built_alias = _build([via_target])
    assert built_alias.sections["PYTANIA"] == (KAEL_LINE,)


def test_location_visibility_is_eligible_for_pytania() -> None:
    row = _question(key="e_q_location", visibility="LOCATION")
    built = _build([row])
    assert built.sections["PYTANIA"] == (KAEL_LINE,)


def test_question_without_display_name_falls_back_to_key() -> None:
    ctx = GraphContext(
        root_key="kael",
        tick=10,
        depth=2,
        graph_version=1,
        nodes=(
            GraphNode(key="kael", label="Agent", props={"visibility": "PUBLIC"}),
            GraphNode(key="barris", label="Agent", props={"visibility": "PUBLIC"}),
        ),
        edges=(),
    )
    built = ContextBuilder(budget_tokens=3200).build(ctx, agent_key="kael", events=[_question()])
    assert built.sections["PYTANIA"] == (
        'PYTANIE od a:barris (nieznajomy) (czeka na odpowiedź): "Kiedy oddasz dług?"',
    )


# -- negative cases ------------------------------------------------------------


def test_statement_does_not_render_pytania() -> None:
    row = _question(summary="Oddam dług jutro.")
    built = _build([row])
    assert built.sections["PYTANIA"] == ()
    assert "PYTANIA" not in built.text.splitlines()


def test_question_addressed_to_someone_else_does_not_render() -> None:
    row = _question(target_key="marta")
    built = _build([row])
    assert built.sections["PYTANIA"] == ()
    assert "PYTANIA" not in built.text.splitlines()


def test_own_question_does_not_render() -> None:
    row = _question(actor_key="kael", target_key="barris")
    built = _build([row])
    assert built.sections["PYTANIA"] == ()
    assert "PYTANIA" not in built.text.splitlines()


def test_private_row_never_surfaces_in_pytania() -> None:
    row = _question(visibility="PRIVATE")
    built = _build([row])
    assert built.sections["PYTANIA"] == ()
    assert "PYTANIA" not in built.text.splitlines()
    assert all("Kiedy oddasz dług?" not in line for line in built.sections["PYTANIA"])

    flagged = _question(key="e_q_private_flag", private=True)
    built_flag = _build([flagged])
    assert built_flag.sections["PYTANIA"] == ()
    assert "PYTANIA" not in built_flag.text.splitlines()


def test_private_event_node_never_surfaces_in_pytania() -> None:
    node = GraphNode(
        key="e_private_q",
        label="Event",
        props={
            "kind": "dialogue",
            "tick": 9,
            "actor_key": "barris",
            "target_key": "kael",
            "summary": "Kiedy oddasz dług?",
            "visibility": "PRIVATE",
            "owner_id": "kael",
        },
    )
    built = _build(event_nodes=(node,))
    assert built.sections["PYTANIA"] == ()
    assert "PYTANIA" not in built.text.splitlines()
    # The owner still sees the private event in ZDARZENIA only, never as a question.
    assert any("Kiedy oddasz dług?" in line for line in built.sections["ZDARZENIA"])


def test_private_event_node_metadata_survives_caller_row_override() -> None:
    node = GraphNode(
        key="e_private_q",
        label="Event",
        props={
            "kind": "dialogue",
            "tick": 9,
            "actor_key": "barris",
            "target_key": "kael",
            "summary": "Kiedy oddasz dług?",
            "visibility": "PRIVATE",
            "owner_id": "kael",
        },
    )
    override = {
        "key": "e_private_q",
        "kind": "dialogue",
        "tick": 9,
        "actor_key": "barris",
        "target_key": "kael",
        "summary": "Kiedy oddasz dług? (z recent_events)",
    }
    built = _build([override], event_nodes=(node,))
    # D74-D2 merges caller rows over Event nodes, so the node visibility/owner metadata survives
    # an override that carries only the event fields; PRIVATE must still stay out of PYTANIA.
    assert built.sections["PYTANIA"] == ()
    assert "PYTANIA" not in built.text.splitlines()
    assert any("z recent_events" in line for line in built.sections["ZDARZENIA"])


# -- open predicate: reply closes the question ---------------------------------


def test_reply_to_asker_closes_question() -> None:
    reply = _question(
        key="e_reply",
        tick=10,
        actor_key="kael",
        target_key="barris",
        summary="Zapłacę jutro.",
    )
    built = _build([_question(), reply])
    assert built.sections["PYTANIA"] == ()
    assert "PYTANIA" not in built.text.splitlines()


def test_dialogue_kind_reply_also_closes_question() -> None:
    reply = _question(
        key="e_reply",
        kind="dialogue",
        tick=10,
        actor_key="kael",
        target_key="barris",
        summary="Zapłacę jutro.",
    )
    built = _build([_question(), reply])
    assert built.sections["PYTANIA"] == ()


def test_reply_to_different_agent_does_not_close_question() -> None:
    reply = _question(
        key="e_reply_other",
        tick=10,
        actor_key="kael",
        target_key="marta",
        summary="Zapłacę jutro.",
    )
    built = _build([_question(), reply])
    assert built.sections["PYTANIA"] == (KAEL_LINE,)


def test_reply_without_target_does_not_close_question() -> None:
    reply = _question(
        key="e_reply_untargeted",
        tick=10,
        actor_key="kael",
        target_key="",
        summary="Zapłacę jutro.",
    )
    built = _build([_question(), reply])
    assert built.sections["PYTANIA"] == (KAEL_LINE,)


def test_reply_at_same_tick_does_not_close_question() -> None:
    reply = _question(
        key="e_reply_same_tick",
        tick=9,
        actor_key="kael",
        target_key="barris",
        summary="Zapłacę jutro.",
    )
    built = _build([_question(), reply])
    assert built.sections["PYTANIA"] == (KAEL_LINE,)


# -- bounds, ordering and dedupe -----------------------------------------------


def test_newest_three_open_questions_are_kept_and_old_question_dropped() -> None:
    rows = [
        _question(key="e_q26", tick=26, summary="Pytanie dwadzieścia sześć?"),
        _question(key="e_q29", tick=29, summary="Pytanie dwadzieścia dziewięć?"),
        _question(key="e_q27", tick=27, summary="Pytanie dwadzieścia siedem?"),
        _question(key="e_q28", tick=28, summary="Pytanie dwadzieścia osiem?"),
        # Older than QUESTION_WINDOW_TICKS (30 - 20 = 10): dropped even though unanswered.
        _question(key="e_q5", tick=5, summary="Stare pytanie?"),
    ]
    built = _build(rows, tick=30)
    lines = built.sections["PYTANIA"]
    assert len(lines) == QUESTION_MAX_ITEMS == 3
    assert lines == (
        'PYTANIE od a:barris (Barris) (czeka na odpowiedź): "Pytanie dwadzieścia dziewięć?"',
        'PYTANIE od a:barris (Barris) (czeka na odpowiedź): "Pytanie dwadzieścia osiem?"',
        'PYTANIE od a:barris (Barris) (czeka na odpowiedź): "Pytanie dwadzieścia siedem?"',
    )
    assert all("Stare pytanie?" not in line for line in lines)
    assert all("dwadzieścia sześć" not in line for line in lines)


def test_window_boundary_is_inclusive() -> None:
    row = _question(key="e_q_edge", tick=10, summary="Na granicy okna?")
    built = _build([row], tick=10 + QUESTION_WINDOW_TICKS)
    assert built.sections["PYTANIA"] == (
        'PYTANIE od a:barris (Barris) (czeka na odpowiedź): "Na granicy okna?"',
    )
    outside = _build([row], tick=11 + QUESTION_WINDOW_TICKS)
    assert outside.sections["PYTANIA"] == ()


def test_identical_questions_dedupe_to_the_newest() -> None:
    rows = [
        _question(key="e_q_old", tick=8, summary="Kiedy oddasz dług?"),
        _question(key="e_q_new", tick=9, summary="Kiedy oddasz dług?"),
    ]
    built = _build(rows)
    assert built.sections["PYTANIA"] == (KAEL_LINE,)


def test_long_summary_is_capped_and_pipes_replaced() -> None:
    summary = "Kiedy | oddasz dług? " + "x" * 400
    built = _build([_question(summary=summary)])
    line = built.sections["PYTANIA"][0]
    assert "|" not in line.split('"', 1)[1]
    body = line.split('"', 1)[1].rsplit('"', 1)[0]
    assert len(body) == QUESTION_MAX_TEXT_CHARS


# -- contract pins -------------------------------------------------------------


def test_section_order_places_pytania_right_after_agent() -> None:
    assert SECTION_ORDER[0] == "AGENT"
    assert SECTION_ORDER[1] == "PYTANIA"
    assert SECTION_ORDER == (
        "AGENT",
        "PYTANIA",
        "RELACJE",
        "PRAWDA",
        "PRZEKONANIA",
        "ZADANIA",
        "DOSTĘPNE",
        "ZDARZENIA",
    )


def test_context_without_questions_is_byte_identical_pin() -> None:
    built = _build([])
    expected = (
        "SIM t=10 d=2 mode=S1\n"
        "DZIEN 1 | faza=wieczor | godzina=12 | noc=nie\n"
        "AGENT a:kael (Kael)|szynkarz\n"
        "LOKALIZACJA l:karczma|wspolobecni=a:barris (Barris)\n"
        "ZADANIA\n"
        "ZASADA: BEGIN_TASK tylko dla zadan ze statusem open; in_progress => kontynuuj, "
        "COMPLETE_TASK albo WAIT (nie zaczynaj ponownie).\n"
        "DOSTĘPNE\n"
        "LEGENDA: DOSTĘPNE = akcje oferowane teraz z danych swiata "
        "(PRZEDMIOT/AGENT/ZADANIE); MOVE_TO korzysta z wyjsc w MIEJSCE; INTENT sluzy do "
        "czasownika z tabeli synonimow (akcje typowane sa pierwsze, jedna akcja na ture); "
        "PROPOSE_PARTNERSHIP/ACCEPT_PARTNERSHIP/DECLINE_PARTNERSHIP to czasowniki zalotow, "
        "a PARTNER to relacja partnerstwa (|partner = aktywny partner, |propozycja = oczekujaca "
        "propozycja)\n"
        "AGENT a:barris (Barris)|SPEAK_TO\n"
        "RELACJE\n"
        "AGENT a:barris (Barris)|d=1|vis=PUBLIC|via=PUBLIC\n"
        "AGENT a:marta (Marta)|d=1|vis=PUBLIC|via=PUBLIC\n"
        "MIEJSCE l:karczma|Karczma|None|d=1|vis=PUBLIC|via=PUBLIC\n"
        "KRAWEDZIE\n"
        "KRAW a:barris (Barris)|LOCATED_IN|karczma\n"
        "KRAW a:kael (Kael)|LOCATED_IN|karczma"
    )
    assert built.text == expected
    assert built.sections["PYTANIA"] == ()
    assert built.prompt_hash == "ee8682ad4b07f5e99276d43d83bc7cf01e798d778d16ffbbc268c1aedf5c56a7"


def test_system_prompt_carries_question_answer_clause() -> None:
    assert QUESTION_ANSWER_CLAUSE in SYSTEM_PROMPT
    assert "PYTANIA" in QUESTION_ANSWER_CLAUSE
    assert "SPEAK_TO" in QUESTION_ANSWER_CLAUSE
    assert "odpowiedz na nie" in QUESTION_ANSWER_CLAUSE
    assert "PYTANIE od ..." in QUESTION_ANSWER_CLAUSE
    # Existing D22 dialogue clause stays intact.
    assert "Pole dialogue ogranicz do jednego krótkiego zdania" in SYSTEM_PROMPT


# -- turn prepare integration (D74-D2 observation path) ------------------------


class _PrepRepo:
    async def open_tasks(self, agent_key: str) -> list[dict[str, Any]]:
        return []

    async def recent_events(self, agent_key: str, tick: int) -> list[dict[str, Any]]:
        return []


class _PrepRetriever:
    def __init__(self) -> None:
        self.repository = _PrepRepo()

    async def retrieve(self, agent_id: str, tick: int, **_kw: Any) -> GraphContext:
        nodes = (
            GraphNode(
                key=agent_id,
                label="Agent",
                props={"name": agent_id.capitalize(), "visibility": "PUBLIC"},
            ),
            GraphNode(
                key="barris" if agent_id != "barris" else "kael",
                label="Agent",
                props={"name": "Barris", "visibility": "PUBLIC"},
            ),
        )
        edges = (
            (
                GraphEdge(
                    type="CALLS",
                    source=agent_id,
                    target="barris" if agent_id == "kael" else "kael",
                    props={
                        "name": "Barris" if agent_id == "kael" else "Kael",
                        "learned_tick": 0,
                    },
                ),
            )
            if agent_id == "kael"
            else ()
        )
        return GraphContext(
            root_key=agent_id,
            tick=tick,
            depth=2,
            graph_version=0,
            nodes=nodes,
            edges=edges,
        )


async def test_prepare_surfaces_pytania_for_targeted_agent_only() -> None:
    runner = TurnRunner(
        retriever=_PrepRetriever(),  # type: ignore[arg-type]
        inference=MockInference([]),
        gatekeeper=object(),  # type: ignore[arg-type]
        executor=object(),  # type: ignore[arg-type]
        context_builder=ContextBuilder(budget_tokens=1200),
        session_id="d74",
    )
    obs = ObservationEvent(
        event_id=uuid4(),
        session_id="d74",
        tick_id=10,
        occurred_at=datetime.now(UTC),
        kind="AGENT_SPEECH",
        source="adapter",
        actor_id="barris",
        target_ids=("kael",),
        payload={"summary": "Kiedy oddasz dług?"},
    )
    prepared = await runner.prepare("kael", 10, observations=[obs])
    content = str(prepared.messages[-1]["content"])
    assert "PYTANIA" in content.splitlines()
    assert KAEL_LINE in content.splitlines()

    other = await runner.prepare("marta", 10, observations=[obs])
    other_content = str(other.messages[-1]["content"])
    assert "PYTANIA" not in other_content.splitlines()
