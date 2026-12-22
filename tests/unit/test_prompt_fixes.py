"""Audit P0-1/P0-2/P0-4 + P2-7: prompt contract, event recency, time grounding, trace facts."""

from __future__ import annotations

from socius_engine.graph.snapshot import GraphContext, GraphNode
from socius_engine.inference import InferenceCapabilities
from socius_engine.orchestrator import ContextBuilder
from socius_engine.orchestrator.turn import SYSTEM_PROMPT


def _ctx(events: int = 30, tick: int = 99) -> GraphContext:
    nodes = [GraphNode(key="kael", label="Agent", props={"name": "Kael", "visibility": "PUBLIC"})]
    for i in range(events):
        nodes.append(
            GraphNode(
                key=f"e_{i:03d}",
                label="Event",
                props={
                    "kind": "dialogue",
                    "tick": i * 3,
                    "summary": f"zdarzenie {i}",
                    "visibility": "PUBLIC",
                },
            )
        )
    return GraphContext(
        root_key="kael", tick=tick, depth=2, graph_version=1, nodes=tuple(nodes), edges=()
    )


def test_events_newest_first_and_recency_property():
    """P0-2: kept events must never be older than dropped events."""
    built = ContextBuilder(budget_tokens=150).build(
        _ctx(),
        agent_key="kael",
        events=[
            {"key": f"e_{i:03d}", "kind": "dialogue", "tick": i * 3, "summary": f"s{i}"}
            for i in range(30)
        ],
    )
    kept = [
        int(line.split("t=")[1].split()[0])
        for line in built.text.splitlines()
        if line.startswith("ZDARZ ")
    ]
    assert built.events_kept == len(kept)
    assert built.events_dropped > 0
    assert built.truncated is True
    # the newest event (87) must be present; the oldest must be the ones dropped
    assert max(kept) == 87
    assert min(kept) > 0


def test_events_kept_counter_reported():
    """Slice Event nodes and caller events are merged, not replaced (audit round 29)."""
    built = ContextBuilder(budget_tokens=3200).build(
        _ctx(events=2),
        agent_key="kael",
        events=[
            {"key": "e_000", "kind": "dialogue", "tick": 0, "summary": "duplikat"},  # same key
            {"key": "e_new", "kind": "dialogue", "tick": 99, "summary": "najnowsza linia"},
        ],
    )
    assert built.events_kept == 3  # e_000 deduplicated, e_001 kept, e_new added
    assert built.events_dropped == 0
    assert "najnowsza linia" in built.text
    assert built.text.count('"najnowsza linia"') == 1


def test_due_in_ticks_rendered():
    """P0-4: tasks carry due_in_ticks so the model never invents a calendar."""
    ctx = GraphContext(
        root_key="kael",
        tick=42,
        depth=1,
        graph_version=0,
        nodes=(GraphNode(key="kael", label="Agent", props={"name": "Kael"}),),
        edges=(),
    )
    built = ContextBuilder(budget_tokens=1200).build(
        ctx,
        agent_key="kael",
        tasks=[{"key": "t_debt", "title": "dług", "status": "open", "due_tick": 60}],
    )
    assert "due_in_ticks=18" in built.text


def test_system_prompt_forbids_invented_calendar():
    assert "due_in_ticks" in SYSTEM_PROMPT
    assert "nie wymyślaj dni" in SYSTEM_PROMPT


async def test_json_object_prompt_carries_the_contract():
    """P0-1: with a provider that cannot enforce a schema, the contract must be in the prompt."""
    from socius_engine.inference import MockInference
    from socius_engine.orchestrator.turn import TurnRunner

    class JsonObjectOnly(MockInference):
        async def probe(self):
            return InferenceCapabilities(
                provider="openai_compatible", supports_json_object=True, supports_json_schema=False
            )

    runner = TurnRunner(
        retriever=object(),  # type: ignore[arg-type] - only the hint is exercised here
        inference=JsonObjectOnly(),
        gatekeeper=object(),  # type: ignore[arg-type]
        executor=object(),  # type: ignore[arg-type]
        session_id="t",
    )
    hint = await runner._structured_hint()
    for token in (
        "action",
        "MOVE_TO",
        "SPEAK_TO",
        "BEGIN_TASK",
        "COMPLETE_TASK",
        "WAIT",
        "rationale",
    ):
        assert token in hint, token
    assert "json" in hint.lower()  # DeepSeek requires the word


async def test_json_schema_provider_gets_no_prompt_hint():
    """When the provider enforces the schema, the prompt must not carry a duplicate contract."""
    from socius_engine.inference import MockInference
    from socius_engine.orchestrator.turn import TurnRunner

    class SchemaProvider(MockInference):
        async def probe(self):
            return InferenceCapabilities(provider="openai_compatible", supports_json_schema=True)

    runner = TurnRunner(
        retriever=object(),  # type: ignore[arg-type]
        inference=SchemaProvider(),
        gatekeeper=object(),  # type: ignore[arg-type]
        executor=object(),  # type: ignore[arg-type]
        session_id="t",
    )
    assert await runner._structured_hint() == ""


def test_repeated_dialogue_is_rejected_then_allowed_after_cooldown():
    """P1-5 + D50/D21-a: an exact repeat inside the 18-tick window is flagged; after it, allowed."""
    from socius_engine.orchestrator.turn import TurnRunner

    def make_runner() -> TurnRunner:
        return TurnRunner(
            retriever=object(),  # type: ignore[arg-type]
            inference=object(),  # type: ignore[arg-type]
            gatekeeper=object(),  # type: ignore[arg-type]
            executor=object(),  # type: ignore[arg-type]
            session_id="t",
        )

    said = {"action": {"type": "SPEAK_TO", "dialogue": "Oddaj dług."}}
    runner = make_runner()
    assert runner._repeated_dialogue(said, "kael", 10) is None  # first time: fine
    assert runner._repeated_dialogue(said, "kael", 12) is not None  # exact repeat: rejected
    # A blocked line leaves the reference (tick 10) untouched; the condition is
    # ``tick - last_tick <= 18``, so gap 18 is still inside the window.
    assert runner._repeated_dialogue(said, "kael", 28) is not None  # gap 18: blocked
    assert runner._repeated_dialogue(said, "kael", 29) is None  # gap 19: allowed

    # Boundary measured from a reference accepted at tick 12: 30 (gap 18) blocked, 31 allowed.
    boundary = make_runner()
    assert boundary._repeated_dialogue(said, "kael", 12) is None
    assert boundary._repeated_dialogue(said, "kael", 30) is not None  # gap 18: blocked
    assert boundary._repeated_dialogue(said, "kael", 31) is None  # gap 19: allowed
    other = {"action": {"type": "SPEAK_TO", "dialogue": "Co słychać?"}}
    assert boundary._repeated_dialogue(other, "kael", 31) is None


def test_prompt_declares_the_transfer_channel():
    """D23-T3: the one clause that became false now names the real payment channel.

    P1-6 Option B declared economics out of scope while the scenario asked the agent to settle a
    debt; D23 makes the transfer expressible, so the clause must state it. The rest of the prompt
    (action list, tick-only time) is unchanged.
    """
    assert "MOVE_TO" in SYSTEM_PROMPT and "WAIT" in SYSTEM_PROMPT
    assert "INTERACT_WITH z verb GIVE" in SYSTEM_PROMPT
    assert "przekazania pieniędzy" not in SYSTEM_PROMPT
    assert "transakcje są poza zakresem" not in SYSTEM_PROMPT


def test_coerces_provider_specific_action_shape():
    """Measured model shape must map onto the contract mechanically (no invented values)."""
    from socius_engine.orchestrator.turn import TurnRunner

    # exactly the shape measured from deepseek-flash: `type` is a wrapper, the verb is in `action`
    raw = {
        "agent": "a:kael",
        "type": "action",
        "action": "SPEAK",
        "target": "a:barris",
        "intent": "Przypomnieć o długu",
    }
    out = TurnRunner._coerce_action_shape(raw)
    assert out["action"]["type"] == "SPEAK_TO"
    assert out["action"]["target_agent_id"] == "a:barris"
    assert out["action"]["dialogue"]
    # a discriminator in `type` wins when it names a real action
    typed = {"type": "MOVE", "location": "l:rynek"}
    assert TurnRunner._coerce_action_shape(typed)["action"]["type"] == "MOVE_TO"
    # a canonical payload is left untouched
    canonical = {"action": {"type": "WAIT", "duration_ticks": 1, "rationale": "x"}}
    assert TurnRunner._coerce_action_shape(canonical) == canonical
    # an unknown type is not guessed
    assert TurnRunner._coerce_action_shape({"type": "DANCE"})["type"] == "DANCE"
