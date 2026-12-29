"""D64 property-based tests for the orchestrator pure helpers (D64-T1, D1).

Behaviour-neutral, deterministic (derandomized, no example database, explicit bounded examples)
properties over ``orchestrator/activation.py`` and ``orchestrator/turn_envelope.py``'s
``normalise_action_envelope``. Every property names the invariant it proves in its docstring.
No network, no I/O, no wall clock.

Agent keys are graph keys (the caller's agent set is distinct keys). Duplicate input keys are
deduplicated sorted-then-unique (D81-D1): ``active``/``deferred``/``state``/``reasons`` and
``stats.total`` carry one entry per distinct key (pinned by INV-ACT-6).
"""

from __future__ import annotations

import copy
import zlib
from datetime import UTC, datetime
from typing import Any

from hypothesis import given, settings
from hypothesis import strategies as st

from socius_engine.domain import (
    AgentDecision,
    CognitiveState,
    ObservationEvent,
)
from socius_engine.orchestrator.activation import (
    ActivationScheduler,
    AgentSignals,
)
from socius_engine.orchestrator.turn_envelope import (
    action_field_names,
    normalise_action_envelope,
)

_AGENT_POOL = ("kael", "barris", "marta", "ilse", "ania", "bor")
_AGENTS = st.lists(st.sampled_from(_AGENT_POOL), unique=True, min_size=0, max_size=len(_AGENT_POOL))
_TICKS = st.integers(min_value=0, max_value=40)
_BUDGETS = st.integers(min_value=1, max_value=4)
_SIGNAL = st.builds(
    AgentSignals,
    last_think_tick=st.integers(min_value=-5, max_value=45),
    next_think_tick=st.integers(min_value=-5, max_value=45),
    task_due_in=st.one_of(st.none(), st.integers(min_value=-2, max_value=6)),
    mood_delta=st.floats(
        min_value=-1.0, max_value=1.0, allow_nan=False, allow_infinity=False, width=32
    ),
    co_located=st.integers(min_value=0, max_value=5),
    event_priority=st.one_of(st.none(), st.integers(min_value=0, max_value=2)),
    social=st.floats(min_value=0.0, max_value=1.0, width=32),
    purpose=st.floats(min_value=0.0, max_value=1.0, width=32),
    in_transit=st.booleans(),
)
_SIGNALS = st.dictionaries(
    st.sampled_from(_AGENT_POOL), _SIGNAL, min_size=1, max_size=len(_AGENT_POOL)
)
_STATES = st.dictionaries(
    st.sampled_from(_AGENT_POOL),
    st.sampled_from(tuple(CognitiveState)),
    max_size=len(_AGENT_POOL),
)
_OCCURRED_AT = datetime(2026, 1, 1, tzinfo=UTC)


@st.composite
def _events(draw: Any) -> list[ObservationEvent]:
    count = draw(st.integers(min_value=0, max_value=3))
    events: list[ObservationEvent] = []
    for index in range(count):
        actor = draw(st.one_of(st.none(), st.sampled_from(_AGENT_POOL)))
        targets = draw(st.lists(st.sampled_from(_AGENT_POOL), unique=True, max_size=2))
        events.append(
            ObservationEvent(
                event_id=f"00000000-0000-4000-8000-{index:012d}",
                session_id="d64",
                tick_id=0,
                occurred_at=_OCCURRED_AT,
                kind="AGENT_SPEECH",
                source="adapter",
                actor_id=actor,
                target_ids=tuple(targets),
            )
        )
    return events


_EVENT_LISTS = _events()


def _make_scheduler(
    budget: int, max_silence: int = 10, threshold: float = 1.0
) -> ActivationScheduler:
    return ActivationScheduler(
        cognitive_budget=budget,
        max_silence_ticks=max_silence,
        threshold=threshold,
    )


def _stagger(agent: str, max_silence_ticks: int) -> int:
    return zlib.crc32(agent.encode("utf-8")) % max(1, max_silence_ticks)


def _event_agents(events: list[ObservationEvent]) -> set[str]:
    return {e.actor_id for e in events if e.actor_id} | {
        target for e in events for target in e.target_ids
    }


def _expected_active_order(
    scheduler: ActivationScheduler,
    agents: list[str],
    states: dict[str, CognitiveState] | None,
    events: list[ObservationEvent],
    tick: int,
    signals: dict[str, AgentSignals],
) -> tuple[str, ...]:
    """Reference selection: transit/cooldown/asleep skip, forced-first, score-desc, agent key.

    Scores come from the module's pure ``_score``; this re-derives eligibility, sort and the
    cognitive-budget cap independently of ``activate``'s loop.
    """
    current = dict(states or {})
    event_set = _event_agents(events)
    scored: list[tuple[str, float, bool]] = []
    for agent in sorted(agents):
        sig = signals.get(agent, AgentSignals())
        state = current.get(agent, scheduler.default_state)
        if sig.in_transit:
            scored.append((agent, 0.0, False))
            continue
        if sig.next_think_tick > tick and agent not in event_set:
            scored.append((agent, 0.0, False))
            continue
        asleep_skip = (
            state is CognitiveState.ASLEEP
            and agent not in event_set
            and tick - sig.last_think_tick < scheduler.max_silence_ticks
        )
        if asleep_skip:
            scored.append((agent, 0.0, False))
            continue
        item = scheduler._score(agent, sig, agent in event_set, tick)
        scored.append((agent, item.score, item.forced))
    scored.sort(key=lambda item: (not item[2], -item[1], item[0]))
    active: list[str] = []
    for agent, score, forced in scored:
        eligible = forced or score >= scheduler.threshold
        if eligible and len(active) < scheduler.cognitive_budget:
            active.append(agent)
    return tuple(active)


# --------------------------------------------------------------------------- activation


@settings(derandomize=True, database=None, deadline=None, max_examples=40)
@given(
    agents=_AGENTS,
    signals=_SIGNALS,
    events=_EVENT_LISTS,
    tick=_TICKS,
    budget=_BUDGETS,
)
def test_activation_is_deterministic_and_order_invariant(
    agents: list[str],
    signals: dict[str, AgentSignals],
    events: list[ObservationEvent],
    tick: int,
    budget: int,
) -> None:
    """INV-ACT-1: ``activate`` is a pure function of (agent set, signals, events, tick) —
    identical inputs return an identical ActivationPlan and any permutation of the distinct
    agent input order yields the same plan (sorted canonical input)."""
    scheduler = _make_scheduler(budget)
    first = scheduler.activate(agents, None, events, tick, signals)
    second = scheduler.activate(agents, None, events, tick, signals)
    assert first == second

    reversed_agents = list(reversed(agents))
    rotated = agents[len(agents) // 2 :] + agents[: len(agents) // 2]
    canonical = sorted(agents)
    for order in (reversed_agents, rotated, canonical):
        assert scheduler.activate(order, None, events, tick, signals) == first
    assert scheduler.activate(canonical, None, events, tick, signals) == first


@settings(derandomize=True, database=None, deadline=None, max_examples=50)
@given(
    agents=_AGENTS,
    signals=_SIGNALS,
    states=_STATES,
    events=_EVENT_LISTS,
    tick=_TICKS,
    budget=_BUDGETS,
)
def test_activation_partition_budget_state_and_stats(
    agents: list[str],
    signals: dict[str, AgentSignals],
    states: dict[str, CognitiveState],
    events: list[ObservationEvent],
    tick: int,
    budget: int,
) -> None:
    """INV-ACT-2: with any telemetry present, ``active``/``deferred`` partition the distinct
    agent set (disjoint, union equal to the sorted agent set, no duplicates), ``len(active) <=
    cognitive_budget``, the next state covers the sorted agents and is ACTIVE exactly for the
    active set and ASLEEP for the deferred set, every agent has a reason, and the stats
    (active/deferred/total/threshold/ratio_ppm) are arithmetically consistent."""
    scheduler = _make_scheduler(budget)
    plan = scheduler.activate(agents, states, events, tick, signals)
    agent_set = set(agents)
    active, deferred = list(plan.active), list(plan.deferred)

    assert len(active) == len(set(active))
    assert len(deferred) == len(set(deferred))
    assert set(active).isdisjoint(set(deferred))
    assert set(active) | set(deferred) == agent_set
    assert sorted(active + deferred) == sorted(agent_set)
    assert len(active) <= budget

    assert list(plan.state) == sorted(agent_set)
    for agent in sorted(agent_set):
        if agent in active:
            assert plan.state[agent] is CognitiveState.ACTIVE
        else:
            assert plan.state[agent] is CognitiveState.ASLEEP
    assert set(plan.reasons) == agent_set

    assert plan.stats["active"] == len(active)
    assert plan.stats["deferred"] == len(deferred)
    assert plan.stats["total"] == len(agents)
    assert plan.stats["ratio_ppm"] == (len(active) * 1_000_000) // max(1, len(agents))
    assert plan.stats["threshold"] == int(scheduler.threshold * 100)


@settings(derandomize=True, database=None, deadline=None, max_examples=50)
@given(
    agents=_AGENTS,
    signals=_SIGNALS,
    states=_STATES,
    events=_EVENT_LISTS,
    tick=_TICKS,
    budget=_BUDGETS,
)
def test_activation_transit_asleep_cooldown_and_antistarvation(
    agents: list[str],
    signals: dict[str, AgentSignals],
    states: dict[str, CognitiveState],
    events: list[ObservationEvent],
    tick: int,
    budget: int,
) -> None:
    """INV-ACT-3: in-transit agents are never active; asleep agents with no event and silence
    below ``max_silence_ticks`` stay deferred; cooldown (``next_think_tick > tick``) with no
    event stays deferred; and a non-transit, non-cooldown agent whose silence reaches
    ``max_silence_ticks + crc32-stagger`` is either active or deferred only as
    ``budget_capped(...)``."""
    scheduler = _make_scheduler(budget)
    plan = scheduler.activate(agents, states, events, tick, signals)
    active = set(plan.active)
    deferred = set(plan.deferred)
    event_set = _event_agents(events)

    for agent in agents:
        sig = signals.get(agent, AgentSignals())
        state = states.get(agent, scheduler.default_state)
        if sig.in_transit:
            assert agent not in active
            assert agent in deferred
            continue
        if agent not in event_set and sig.next_think_tick > tick:
            assert agent in deferred
            assert plan.reasons[agent] == f"cooldown_until_{sig.next_think_tick}"
            continue
        if (
            state is CognitiveState.ASLEEP
            and agent not in event_set
            and tick - sig.last_think_tick < scheduler.max_silence_ticks
        ):
            assert agent in deferred
            continue
        deadline = scheduler.max_silence_ticks + _stagger(agent, scheduler.max_silence_ticks)
        if tick - sig.last_think_tick >= deadline:
            assert agent in active or plan.reasons[agent].startswith("budget_capped(")


@settings(derandomize=True, database=None, deadline=None, max_examples=50)
@given(
    agents=_AGENTS,
    signals=_SIGNALS,
    states=_STATES,
    events=_EVENT_LISTS,
    tick=_TICKS,
    budget=_BUDGETS,
)
def test_activation_forced_first_order_and_budget_cap(
    agents: list[str],
    signals: dict[str, AgentSignals],
    states: dict[str, CognitiveState],
    events: list[ObservationEvent],
    tick: int,
    budget: int,
) -> None:
    """INV-ACT-4: the first ``min(budget, eligible)`` agents follow the deterministic
    forced-first, score-descending, agent-key-ascending order; every forced agent that is
    deferred is deferred only with a ``budget_capped(...)`` reason, and active forced agents
    precede non-forced active agents."""
    scheduler = _make_scheduler(budget)
    plan = scheduler.activate(agents, states, events, tick, signals)
    expected = _expected_active_order(scheduler, agents, states, events, tick, signals)
    assert plan.active == expected

    event_set = _event_agents(events)
    forced_agents: set[str] = set()
    for agent in agents:
        sig = signals.get(agent, AgentSignals())
        if sig.in_transit:
            continue
        has_event = agent in event_set
        if sig.next_think_tick > tick and not has_event:
            continue  # cooldown preempts the anti-starvation deadline
        deadline = scheduler.max_silence_ticks + _stagger(agent, scheduler.max_silence_ticks)
        if tick - sig.last_think_tick >= deadline:
            forced_agents.add(agent)
    for agent in forced_agents:
        if agent in plan.deferred:
            assert plan.reasons[agent].startswith("budget_capped(")
        else:
            assert agent in plan.active

    active_list = list(plan.active)
    seen_non_forced = False
    for agent in active_list:
        if agent in forced_agents:
            assert not seen_non_forced, "forced agent ordered after a non-forced active agent"
        else:
            seen_non_forced = True
    # Determinism check on a second identical call.
    assert scheduler.activate(agents, states, events, tick, signals).active == plan.active


@settings(derandomize=True, database=None, deadline=None, max_examples=30)
@given(agents=_AGENTS, states=_STATES, budget=_BUDGETS)
def test_fail_closed_plan_wakes_nobody(
    agents: list[str],
    states: dict[str, CognitiveState],
    budget: int,
) -> None:
    """INV-ACT-5: ``fail_closed_plan`` wakes nobody (empty active), forces every agent to
    ASLEEP regardless of the incoming states, lists the deferred set in sorted order, and gives
    every agent the explicit ``signal_read_error`` reason with consistent stats."""
    scheduler = _make_scheduler(budget)
    plan = scheduler.fail_closed_plan(agents, states)
    ordered = sorted(agents)
    assert plan.active == ()
    assert list(plan.deferred) == ordered
    assert list(plan.state) == ordered
    assert all(state is CognitiveState.ASLEEP for state in plan.state.values())
    assert plan.reasons == {agent: "signal_read_error" for agent in ordered}
    assert plan.stats["active"] == 0
    assert plan.stats["deferred"] == len(ordered)
    assert plan.stats["total"] == len(ordered)
    assert plan.stats["ratio_ppm"] == 0
    # Permuted input gives the same plan (sorted canonical).
    assert scheduler.fail_closed_plan(list(reversed(agents)), states) == plan


# --------------------------------------------------------------------------- envelope


_KNOWN_ACTION_TYPES = (
    "MOVE_TO",
    "SPEAK_TO",
    "INTERACT_WITH",
    "BEGIN_TASK",
    "COMPLETE_TASK",
    "WAIT",
    "PAY_GOLD",
    "IMPROVISE",
    "INTENT",
    "PROPOSE_PARTNERSHIP",
    "ACCEPT_PARTNERSHIP",
    "DECLINE_PARTNERSHIP",
)
_ACTION_FIELD_BY_TYPE: dict[str, frozenset[str]] = {
    action_type: frozenset(action_field_names(action_type)) for action_type in _KNOWN_ACTION_TYPES
}
_DECISION_FIELDS: frozenset[str] = frozenset(AgentDecision.model_fields)
_TARGET_ALIASES = ("target", "target_id")
_DIALOGUE_ALIASES = ("message", "text", "utterance", "content")
_TARGET_FIELD_BY_TYPE = {
    "SPEAK_TO": "target_agent_id",
    "INTERACT_WITH": "target_object_id",
    "MOVE_TO": "target_location_id",
    "BEGIN_TASK": "task_id",
    "COMPLETE_TASK": "task_id",
    "PAY_GOLD": "target_agent_id",
    "PROPOSE_PARTNERSHIP": "target_agent_id",
    "ACCEPT_PARTNERSHIP": "target_agent_id",
    "DECLINE_PARTNERSHIP": "target_agent_id",
}
_SPEAK_TONES = ("neutral", "warm", "cold", "hostile", "pleading")

# Bounded JSON-like scalars: empty/blank/non-empty text, JSON null, small ints and a bool.
_VALUE = st.sampled_from(["", " ", "  ", "razem", "tekst", "inny", None, 0, 1, True])

_ACTION_KEY_POOL = sorted(
    {
        *{field for fields in _ACTION_FIELD_BY_TYPE.values() for field in fields},
        *_TARGET_ALIASES,
        *_DIALOGUE_ALIASES,
        "extra",
        "junk",
    }
    - {"type"}
)
_ACTION_DICT_SPEC = st.dictionaries(st.sampled_from(_ACTION_KEY_POOL), _VALUE, max_size=6)
_TYPE_CASE = st.sampled_from([*(_KNOWN_ACTION_TYPES * 2), "NOPE", "MISSING", None, 7])


@st.composite
def _action_values(draw: Any) -> Any:
    """A JSON-like action value: a dict (known/unknown/absent type) or a non-dict value."""
    if draw(st.integers(min_value=0, max_value=99)) < 88:
        raw = draw(_ACTION_DICT_SPEC)
        type_case = draw(_TYPE_CASE)
        action = dict(raw)
        if type_case == "MISSING":
            pass
        else:
            action["type"] = type_case
        return action
    return draw(st.sampled_from([None, "WAIT", 7, ["x"]]))


_PAYLOAD_KEYS = sorted(
    (set(_DECISION_FIELDS) - {"action"}) | {"junk", "agent", "target", "type", "task_ref_x"}
)


@st.composite
def _payloads(draw: Any) -> dict[str, Any]:
    payload = dict(draw(st.dictionaries(st.sampled_from(_PAYLOAD_KEYS), _VALUE, max_size=5)))
    if draw(st.integers(min_value=0, max_value=99)) < 90:
        payload["action"] = draw(_action_values())
    return payload


def _non_empty_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _ref_effective_action(
    action: dict[str, Any], action_type: str
) -> tuple[dict[str, Any], dict[str, int]]:
    """Test-local reference of the documented D41-T1 alias rename (independent model).

    Returns the effective action after mechanical alias renames plus the expected ``aliased``
    histogram (``action.<alias>-><canonical>`` per renamed key). A present canonical key is
    never overwritten and conflicting aliases are never resolved.
    """
    effective = dict(action)
    renamed_counts: dict[str, int] = {}
    pairs: list[tuple[str, tuple[str, ...]]] = []
    target_field = _TARGET_FIELD_BY_TYPE.get(action_type)
    if target_field is not None:
        pairs.append((target_field, _TARGET_ALIASES))
    if action_type == "SPEAK_TO":
        pairs.append(("dialogue", _DIALOGUE_ALIASES))
    for canonical, alias_keys in pairs:
        if canonical in effective:
            continue
        present = [key for key in alias_keys if key in effective]
        if not present:
            continue
        first = effective[present[0]]
        if any(effective[key] != first for key in present[1:]):
            continue
        effective[canonical] = first
        for key in present:
            del effective[key]
            name = f"action.{key}->{canonical}"
            renamed_counts[name] = renamed_counts.get(name, 0) + 1
    return effective, renamed_counts


def _is_known_action_dict(value: Any) -> bool:
    return (
        isinstance(value, dict)
        and isinstance(value.get("type"), str)
        and value.get("type") in _ACTION_FIELD_BY_TYPE
    )


@settings(derandomize=True, database=None, deadline=None, max_examples=100)
@given(payload=_payloads())
def test_envelope_normalisation_is_idempotent_and_key_closed(
    payload: dict[str, Any],
) -> None:
    """INV-ENV-1: ``normalise_action_envelope`` never mutates its input, is idempotent
    (``normalise(cleaned) == cleaned`` with an empty second-pass dropped histogram), closes the
    decision to AgentDecision fields and the typed action to its concrete model's fields (an
    unknown action type or non-dict action is left untouched), returns a sorted dropped-key
    histogram whose counts match the dropped keys, and preserves every canonical value."""
    original = copy.deepcopy(payload)
    counters: dict[str, int] = {}
    cleaned, histogram = normalise_action_envelope(payload, counters=counters)
    assert payload == original
    assert set(cleaned) <= _DECISION_FIELDS
    assert list(histogram) == sorted(histogram)

    raw_action = payload.get("action")
    expected_histogram: dict[str, int] = {key: 1 for key in payload if key not in _DECISION_FIELDS}
    if _is_known_action_dict(raw_action):
        action_type = str(raw_action["type"])
        fields = _ACTION_FIELD_BY_TYPE[action_type]
        working, _ = _ref_effective_action(raw_action, action_type)
        for key in working:
            if key not in fields:
                # D95: an action-level dialogue on a non-SPEAK_TO action is hoisted onto the
                # decision-level dialogue when the destination is empty/blank; otherwise dropped.
                if (
                    key == "dialogue"
                    and action_type != "SPEAK_TO"
                    and not _non_empty_text(payload.get("dialogue"))
                    and _non_empty_text(working.get(key))
                ):
                    continue
                name = f"action.{key}"
                expected_histogram[name] = expected_histogram.get(name, 0) + 1
        kept = cleaned.get("action")
        assert isinstance(kept, dict)
        assert set(kept) <= fields
        for key, value in working.items():
            if key not in fields:
                continue
            if key == "tone" and action_type == "SPEAK_TO" and value not in _SPEAK_TONES:
                continue  # tone coercion asserted in the dedicated tone property
            assert kept.get(key) == value
        # no field invented in the action beyond the documented rationale/dialogue fill
        assert set(kept) - set(working) <= {"rationale", "dialogue"}
    else:
        # Unknown action type (or non-dict action) is untouched so validators report it.
        if "action" in payload:
            assert cleaned.get("action") == payload["action"]
        assert set(cleaned) == {key for key in payload if key in _DECISION_FIELDS}
        assert counters.get("tone_unknown", 0) == 0

    assert histogram == dict(sorted(expected_histogram.items()))
    # Idempotence: the cleaned payload normalises to itself with no dropped keys on pass two.
    cleaned_again, histogram_again = normalise_action_envelope(cleaned)
    assert cleaned_again == cleaned
    assert histogram_again == {}


@settings(derandomize=True, database=None, deadline=None, max_examples=100)
@given(payload=_payloads())
def test_envelope_normalisation_value_preserving_and_hoist_semantics(
    payload: dict[str, Any],
) -> None:
    """INV-ENV-2: no non-empty value is invented and no present canonical value is overwritten;
    rationale (and dialogue on SPEAK_TO) is hoisted action->decision only when the destination
    is empty and the source non-empty, else decision->action fills an empty action field, and a
    field missing/empty at both levels is never filled; alias rename is value-preserving and
    conflicting aliases are left unresolved (canonical stays absent); the ``hoisted`` and
    ``aliased`` accumulators match the reference semantics."""
    hoisted: dict[str, int] = {}
    aliased: dict[str, int] = {}
    counters: dict[str, int] = {}
    cleaned, histogram = normalise_action_envelope(
        payload, hoisted=hoisted, aliased=aliased, counters=counters
    )
    raw_action = payload.get("action")
    expected_hoisted: dict[str, int] = {}
    expected_aliased: dict[str, int] = {}

    if _is_known_action_dict(raw_action):
        action_type = str(raw_action["type"])
        fields = _ACTION_FIELD_BY_TYPE[action_type]
        working, expected_aliased = _ref_effective_action(raw_action, action_type)
        kept = cleaned["action"]
        assert isinstance(kept, dict)
        working_fields = {k: v for k, v in working.items() if k in fields}
        stray_action_dialogue = (
            working.get("dialogue") if action_type != "SPEAK_TO" and "dialogue" in working else None
        )
        for key, value in working_fields.items():
            if key == "tone" and action_type == "SPEAK_TO" and value not in _SPEAK_TONES:
                continue
            if (
                key in {"rationale", "dialogue"}
                and not _non_empty_text(value)
                and _non_empty_text(cleaned.get(key))
            ):
                continue  # decision -> action fill is asserted in the field loop below
            assert kept.get(key) == value
        for field in ("rationale", "dialogue"):
            decision_in = payload.get(field)
            decision_nonempty = _non_empty_text(decision_in)
            if field == "dialogue" and action_type != "SPEAK_TO":
                action_value = stray_action_dialogue
                action_nonempty = _non_empty_text(action_value)
                action_to_decision = not decision_nonempty and action_nonempty
                if action_to_decision:
                    expected_hoisted["dialogue"] = expected_hoisted.get("dialogue", 0) + 1
                    assert cleaned.get("dialogue") == action_value
                else:
                    assert cleaned.get("dialogue") == decision_in
                    assert ("dialogue" in cleaned) == ("dialogue" in payload)
                assert "dialogue" not in kept
                continue
            action_present = field in working_fields
            action_value = working_fields.get(field)
            action_nonempty = _non_empty_text(action_value)
            eligible = field == "rationale" or action_type == "SPEAK_TO"

            action_to_decision = eligible and not decision_nonempty and action_nonempty
            if action_to_decision:
                expected_hoisted[field] = expected_hoisted.get(field, 0) + 1
                assert cleaned.get(field) == action_value
            else:
                override = (
                    field == "dialogue"
                    and action_type == "SPEAK_TO"
                    and action_nonempty
                    and decision_nonempty
                    and decision_in != action_value
                )
                if override:
                    assert cleaned.get(field) == action_value
                    assert counters.get("dialogue_overridden", 0) == 1
                else:
                    assert cleaned.get(field) == decision_in
                assert (field in cleaned) == (field in payload)

            if action_nonempty:
                assert kept.get(field) == action_value
            else:
                fill = eligible and _non_empty_text(cleaned.get(field))
                if fill:
                    expected_hoisted[f"action.{field}"] = (
                        expected_hoisted.get(f"action.{field}", 0) + 1
                    )
                    assert kept.get(field) == cleaned[field]
                else:
                    assert (field in kept) == action_present
                    if action_present:
                        assert kept[field] == action_value
        # Conflicting aliases are never guessed: canonical stays as the payload had it.
        canonical_pairs: list[tuple[str, tuple[str, ...]]] = []
        target_field = _TARGET_FIELD_BY_TYPE.get(action_type)
        if target_field is not None:
            canonical_pairs.append((target_field, _TARGET_ALIASES))
        if action_type == "SPEAK_TO":
            canonical_pairs.append(("dialogue", _DIALOGUE_ALIASES))
        for canonical, alias_keys in canonical_pairs:
            present = [key for key in alias_keys if key in raw_action]
            if canonical in raw_action or len(present) < 2:
                continue
            first = raw_action[present[0]]
            if any(raw_action[key] != first for key in present[1:]):
                # The aliases are not guessed into the canonical key; only the D16-T1
                # decision->action fill may still populate an empty canonical dialogue.
                assert canonical not in {k for k in working if k in fields}
                if canonical in kept:
                    assert canonical == "dialogue"
                    assert kept[canonical] == cleaned.get("dialogue")
                for key in present:
                    assert histogram.get(f"action.{key}") == 1
    else:
        assert expected_hoisted == {}
        assert expected_aliased == {}
        for key, value in payload.items():
            if key == "action":
                assert cleaned.get("action") == value
            elif key in _DECISION_FIELDS:
                assert cleaned.get(key) == value
            else:
                assert key not in cleaned

    assert hoisted == expected_hoisted
    assert aliased == expected_aliased
    assert set(counters) <= {"tone_unknown", "dialogue_overridden"}


_TONE_CASES = st.sampled_from(
    [*_SPEAK_TONES, "shout", "", "NEUTRAL", "  neutral ", None, 3, "ABSENT"]
)


@settings(derandomize=True, database=None, deadline=None, max_examples=60)
@given(
    action_type=st.sampled_from(_KNOWN_ACTION_TYPES),
    tone_case=_TONE_CASES,
)
def test_envelope_tone_coercion_and_stray_tone_drop(action_type: str, tone_case: Any) -> None:
    """INV-ENV-3: an unknown ``tone`` on SPEAK_TO is coerced to ``"neutral"`` and counted once
    in ``counters["tone_unknown"]``; a known tone on SPEAK_TO passes through untouched; an
    absent tone is never invented; and a stray ``tone`` on a non-SPEAK_TO action is dropped and
    counted as ``action.tone`` in the dropped histogram (never counted as tone coercion)."""
    action: dict[str, Any] = {"type": action_type, "rationale": "akt"}
    tone_present = tone_case != "ABSENT"
    if tone_present:
        action["tone"] = tone_case
    payload = {"action": action, "rationale": "akt"}
    original = copy.deepcopy(payload)
    counters: dict[str, int] = {}
    cleaned, histogram = normalise_action_envelope(payload, counters=counters)
    assert payload == original
    kept = cleaned["action"]

    if action_type == "SPEAK_TO":
        if not tone_present:
            assert "tone" not in kept
            assert counters.get("tone_unknown", 0) == 0
        elif tone_case in _SPEAK_TONES:
            assert kept["tone"] == tone_case
            assert counters.get("tone_unknown", 0) == 0
        else:
            assert kept["tone"] == "neutral"
            assert counters.get("tone_unknown", 0) == 1
        assert "action.tone" not in histogram
    else:
        assert "tone" not in kept
        assert counters.get("tone_unknown", 0) == 0
        if tone_present:
            assert histogram.get("action.tone") == 1
        else:
            assert "action.tone" not in histogram

    cleaned_again, histogram_again = normalise_action_envelope(cleaned)
    assert cleaned_again == cleaned
    assert histogram_again == {}


def test_envelope_aliases_rename_never_resolve_conflicts() -> None:
    """INV-ENV-4: documented aliases rename onto the canonical action field only when the
    canonical field is absent and all present aliases agree; a conflicting alias set leaves the
    canonical field absent and both aliases as dropped keys (value never guessed); a present
    canonical field is never overwritten."""
    renamed_payload = {
        "action": {"type": "SPEAK_TO", "target": "barris", "message": "cześć"},
        "rationale": "mówię",
    }
    aliased: dict[str, int] = {}
    cleaned, histogram = normalise_action_envelope(renamed_payload, aliased=aliased)
    action = cleaned["action"]
    assert action["target_agent_id"] == "barris"
    assert action["dialogue"] == "cześć"
    assert "target" not in action and "message" not in action
    assert histogram == {}
    assert aliased == {
        "action.message->dialogue": 1,
        "action.target->target_agent_id": 1,
    }

    canonical_wins = {
        "action": {
            "type": "SPEAK_TO",
            "target_agent_id": "kael",
            "target": "barris",
            "dialogue": "moje",
            "message": "inne",
        },
        "rationale": "mówię",
    }
    canonical_aliases: dict[str, int] = {}
    canonical_cleaned, canonical_hist = normalise_action_envelope(
        canonical_wins, aliased=canonical_aliases
    )
    canonical_action = canonical_cleaned["action"]
    assert canonical_action["target_agent_id"] == "kael"
    assert canonical_action["dialogue"] == "moje"
    assert canonical_hist == {"action.message": 1, "action.target": 1}
    assert canonical_aliases == {}

    conflicting = {
        "action": {
            "type": "SPEAK_TO",
            "target": "kael",
            "target_id": "barris",
            "message": "jeden",
            "text": "dwa",
        },
        "rationale": "mówię",
    }
    conflict_aliases: dict[str, int] = {}
    conflict_cleaned, conflict_hist = normalise_action_envelope(
        conflicting, aliased=conflict_aliases
    )
    conflict_action = conflict_cleaned["action"]
    assert "target_agent_id" not in conflict_action
    assert "dialogue" not in conflict_action
    assert conflict_hist == {
        "action.message": 1,
        "action.target": 1,
        "action.target_id": 1,
        "action.text": 1,
    }
    assert conflict_aliases == {}


def test_envelope_drops_non_string_action_key_without_counting() -> None:
    """INV-ENV-5: a non-string action mapping key (not representable in JSON) is skipped
    without entering the cleaned action or the string-keyed dropped histogram, while string
    unknown keys are still dropped and counted."""
    payload: dict[str, Any] = {
        "action": {"type": "WAIT", "rationale": "akt", 7: "dziwne", "junk": "x"},
        "rationale": "akt",
    }
    cleaned, histogram = normalise_action_envelope(payload)
    action = cleaned["action"]
    assert set(action) <= _ACTION_FIELD_BY_TYPE["WAIT"]
    assert 7 not in action
    assert "junk" not in action
    assert histogram == {"action.junk": 1}


# --------------------------------------------------------------- duplicate-input regression


def test_activation_duplicate_agent_keys_are_deduplicated() -> None:
    """INV-ACT-6 (D81-D1): duplicate agent keys in the ``agents`` input are deduplicated
    sorted-then-unique, so ``activate(["a", "a"], ...)`` wakes ``a`` once (``active == ("a",)``)
    rather than once per duplicate entry: active/deferred/state/reasons carry one entry per
    distinct key and ``stats.total`` counts distinct keys only. The no-telemetry default plan and
    the fail-closed plan apply the same dedupe."""
    scheduler = ActivationScheduler(cognitive_budget=4)
    event = ObservationEvent(
        event_id="00000000-0000-4000-8000-000000000001",
        session_id="d64",
        tick_id=0,
        occurred_at=_OCCURRED_AT,
        kind="AGENT_SPEECH",
        source="adapter",
        actor_id="a",
        target_ids=(),
    )
    plan = scheduler.activate(["a", "a"], None, [event], 0, {"a": AgentSignals()})
    assert plan.active == ("a",)
    assert plan.deferred == ()
    assert list(plan.state) == ["a"]
    assert plan.state["a"] is CognitiveState.ACTIVE
    assert list(plan.reasons) == ["a"]
    assert plan.stats["total"] == 1
    assert plan.stats["active"] == 1
    assert plan.stats["deferred"] == 0
    assert plan.stats["ratio_ppm"] == 1_000_000

    default_plan = scheduler.activate(["b", "a", "b", "a"], None, [], 0, None)
    assert default_plan.active == ("a", "b")
    assert default_plan.deferred == ()
    assert list(default_plan.state) == ["a", "b"]
    assert list(default_plan.reasons) == ["a", "b"]
    assert default_plan.stats["total"] == 2
    assert default_plan.stats["ratio_ppm"] == 1_000_000

    fail_closed = scheduler.fail_closed_plan(["b", "a", "b", "a"])
    assert fail_closed.active == ()
    assert fail_closed.deferred == ("a", "b")
    assert list(fail_closed.state) == ["a", "b"]
    assert list(fail_closed.reasons) == ["a", "b"]
    assert fail_closed.stats["total"] == 2
    assert fail_closed.stats["deferred"] == 2
    assert fail_closed.stats["ratio_ppm"] == 0
