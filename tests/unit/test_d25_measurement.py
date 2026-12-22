"""D25 acceptance tests — measurement honesty: degeneracy v2, outcome, answerhood, variance.

One test per binding item where a unit test can carry it: A1 (pooled bytes), A2 (per speaker/pair),
A3 (adjacency), A4 (vocabulary split), A5 (Wilson), A6 (claim vs verified effect), A8 (answerhood),
A9/A12 (derived table reproducibility, bootstrap, notes, `indistinguishable`), and the descriptor
check that keeps `world/demo_v1.json` and the metric block in sync.

A7's "no behaviour change" is proved by ``git diff main..HEAD -- src`` (empty) and by
``tests/integration/test_d25_prompt_capture.py``; A13 by ``tests/unit/test_d25_review_sample.py``.
The two trace-dependent assertions read the stored traces when the tree has them and fall back to
the tracked derived table otherwise, so CI (which has no raw traces) still fails if the numbers move.
"""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from benchmarks.harness.measurement_v2 import (
    COMPARISONS,
    HEADLINE_RATIOS,
    NOTES,
    build_table,
    dumps,
    resolve_traces,
)
from benchmarks.harness.metrics import (
    DEMO_INTENDED_FACT,
    DEMO_INTENDED_TASK,
    ENGINE_KEYS,
    PROMPT_MANDATED_TIME,
    answerhood_from_reports,
    degeneracy_from_reports,
    metrics_from_reports,
    outcome_from_reports,
    scenario_effects,
    utterances_from_reports,
    wilson_interval,
)
from benchmarks.harness.trace_lookup import DEFAULT_ARM_DIRS, default_roots, find_trace

from socius_engine.domain import (
    AgentTurnReport,
    BeginTask,
    CompleteTask,
    DispatchCommand,
    InteractWith,
    SpeakTo,
    TickReport,
    WaitAction,
)

ROOT = Path(__file__).resolve().parents[2]
WORLD = ROOT / "world" / "demo_v1.json"
DERIVED = ROOT / "benchmarks" / "results" / "measurement-v2.json"


def _command(action: Any, *, agent: str, tick: int, session: str = "s") -> DispatchCommand:
    return DispatchCommand(
        command_id=f"00000000-0000-4000-8000-{tick:012d}",
        tick_id=tick,
        session_id=session,
        agent_id=agent,
        decision_id=f"00000000-0000-4000-9000-{tick:012d}",
        action=action,
        commit_tx_id=f"t{tick}",
        graph_version=tick,
        issued_at=datetime.now(UTC),
        idempotency_key="0" * 64,
    )


def _speak(tick: int, agent: str, target: str, dialogue: str) -> DispatchCommand:
    return _command(
        SpeakTo(
            type="SPEAK_TO",
            target_agent_id=f"a:{target}",
            dialogue=dialogue,
            rationale="mówi",
        ),
        agent=agent,
        tick=tick,
    )


def _tick(
    tick: int,
    commands: tuple[DispatchCommand, ...] = (),
    agents: tuple[AgentTurnReport, ...] = (),
) -> TickReport:
    return TickReport(
        session_id="s",
        tick_id=tick,
        status="COMMIT",
        rng_seed=tick,
        graph_version_before=tick,
        graph_version_after=tick,
        agents=agents,
        commands=commands,
        trace_id=f"s:tick:{tick}",
        started_at=datetime.now(UTC),
        finished_at=datetime.now(UTC),
    )


def _demoworld() -> dict[str, Any]:
    return json.loads(WORLD.read_text(encoding="utf-8"))


def _legacy_world() -> dict[str, Any]:
    """The pre-D23 fixture: no settlement link and no coin.

    The D25 table and the D25 claim/effect test describe the world the D16-D21 arms actually ran
    against, so they must keep using it; D23 changes the fixture, not the meaning of those records.
    """
    world = _demoworld()
    world["edges"] = [edge for edge in world["edges"] if edge.get("type") != "DEPENDS_ON"]
    # Both post-D23 fixtures (the coin and the D48 delivery herb) are absent from that older world.
    world["items"] = [
        item for item in world["items"] if item["key"] not in {"i_mieszec", "i_ziola"}
    ]
    return world


def _stored_traces() -> dict[str, Path]:
    """The contract arms whose traces this tree can reach (empty in a bare CI checkout)."""
    found, _missing = resolve_traces(default_roots())
    return found


# --- A5: the interval itself ----------------------------------------------------


def test_wilson_interval_matches_the_closed_form():
    """A5: counts + n + Wilson 95 % interval, on known (k, n) pairs."""
    assert wilson_interval(0, 10) == [0.0, 0.2775]
    assert wilson_interval(5, 10) == [0.2366, 0.7634]
    assert wilson_interval(10, 10) == [0.7225, 1.0]
    assert wilson_interval(1, 20) == [0.0089, 0.2361]
    # An empty denominator is not a wide interval: there is nothing to bound.
    assert wilson_interval(0, 0) == [0.0, 0.0]
    # The interval always brackets its point estimate.
    for successes, total in ((3, 14), (8, 14), (14, 14)):
        low, high = wilson_interval(successes, total)
        assert low <= successes / total <= high


# --- A1: the pooled D20 block is byte-identical --------------------------------


def _d20_pooled_reference(lines: list[str]) -> dict[str, Any]:
    """The D20 implementation, copied verbatim into the test as the regression oracle.

    If a D25 refactor ever changes a pooled key or its denominator, this comparison fails and the
    old summaries can no longer be recomputed.
    """
    import statistics
    import unicodedata

    def normalise(text: str) -> str:
        without = "".join(
            " " if unicodedata.category(char).startswith("P") else char for char in text.casefold()
        )
        return " ".join(without.split())

    tokens = [normalise(line).split() for line in lines]
    utterances = len(lines)
    opener_counts: dict[str, int] = {}
    for utterance in tokens:
        opener = utterance[0] if utterance else ""
        opener_counts[opener] = opener_counts.get(opener, 0) + 1
    document_frequency: dict[str, int] = {}
    positions = 0
    for utterance in tokens:
        positions += max(0, len(utterance) - 6 + 1)
        seen = {
            " ".join(utterance[start : start + 6])
            for start in range(max(0, len(utterance) - 6 + 1))
        }
        for gram in seen:
            document_frequency[gram] = document_frequency.get(gram, 0) + 1
    reused_positions = 0
    for utterance in tokens:
        for start in range(max(0, len(utterance) - 6 + 1)):
            gram = " ".join(utterance[start : start + 6])
            if document_frequency[gram] > 1:
                reused_positions += 1
    top = min(document_frequency, key=lambda gram: (-document_frequency[gram], gram))
    vocabulary = {
        "action",
        "agent_id",
        "begin_task",
        "complete_task",
        "context_id",
        "decision_id",
        "dialogue",
        "duration_ticks",
        "interact_with",
        "json",
        "move_to",
        "rationale",
        "schema_version",
        "session_id",
        "speak_to",
        "target_agent_id",
        "task_ref",
        "tick",
        "ticks",
        "tone",
        "wait",
    }
    matched: dict[str, int] = {}
    with_vocabulary = 0
    for utterance in tokens:
        hits = [token for token in utterance if token in vocabulary]
        if hits:
            with_vocabulary += 1
        for token in hits:
            matched[token] = matched.get(token, 0) + 1
    ratios: list[float] = []
    for utterance in tokens:
        if not utterance:
            continue
        if len(utterance) < 50:
            ratios.append(len(set(utterance)) / len(utterance))
            continue
        for start in range(len(utterance) - 50 + 1):
            window = utterance[start : start + 50]
            ratios.append(len(set(window)) / 50)
    return {
        "utterances": utterances,
        "distinct_utterances": len(set(lines)),
        "verbatim_duplicates": utterances - len(set(lines)),
        "distinct_opener_ratio": round(len(opener_counts) / utterances, 4) if utterances else 0.0,
        "six_gram_reuse": {
            "positions": positions,
            "reused_positions": reused_positions,
            "reused_ratio": round(reused_positions / positions, 4) if positions else 0.0,
            "max_document_frequency": max(document_frequency.values(), default=0),
            "top": top,
        },
        "engine_vocabulary": {
            "utterances_with_engine_vocabulary": with_vocabulary,
            "leakage_ratio": round(with_vocabulary / utterances, 4) if utterances else 0.0,
            "matched": dict(sorted(matched.items())),
        },
        "mattr_50": round(statistics.fmean(ratios), 4) if ratios else 0.0,
    }


def test_pooled_degeneracy_keys_are_unchanged_from_d20():
    """A1: every D20 pooled key keeps its name and its value on a multi-speaker fixture."""
    lines = [
        "Barris, dość już tego — mów, ile masz.",
        "Kael, mówisz jak zawsze, ale tym razem nie ustąpię.",
        "Barris, dość już tego — mów, ile masz.",
        "Kael, mówisz jak zawsze, ale tym razem nie ustąpię!",
        "Marta widzi wszystko i zapamięta.",
        "Barris mówi głośno o ticku i tickach, więc json wraca.",
    ]
    reports = [
        _tick(
            index,
            (
                _speak(
                    index,
                    ["kael", "barris", "marta"][index % 3],
                    ["barris", "kael", "kael"][index % 3],
                    line,
                ),
            ),
        )
        for index, line in enumerate(lines)
    ]
    pooled = degeneracy_from_reports(reports)
    reference = _d20_pooled_reference(lines)
    # The split lives inside `engine_vocabulary`: project it out to compare the D20 bytes.
    projected = dict(pooled)
    projected["engine_vocabulary"] = {
        key: value
        for key, value in pooled["engine_vocabulary"].items()
        if key not in {"prompt_mandated_time", "engine_keys"}
    }
    for key, value in reference.items():
        assert projected[key] == value, key
    # The D25 additions are siblings, never replacements.
    assert set(pooled) - set(reference) == {
        "by_speaker",
        "by_pair",
        "adjacency",
        "bootstrap",
        "intervals",
        # D71-T1 additive sibling instruments (old pooled values unchanged).
        "id_leakage",
        "distinct_first_content_token_ratio",
    }
    assert {"tick", "ticks"} == PROMPT_MANDATED_TIME
    assert ENGINE_KEYS.isdisjoint(PROMPT_MANDATED_TIME)
    assert "tick" in ENGINE_KEYS.union(PROMPT_MANDATED_TIME)


def test_pooled_d21_block_matches_the_recorded_numbers():
    """A1 (acceptance-critical): the D21 pooled block still recomputes to 0.1703 / df 2 / 0.8506."""
    traces = _stored_traces()
    if traces:
        from socius_engine.domain import TickReport

        reports = [
            TickReport.model_validate(json.loads(raw))
            for raw in traces["B_d21"].read_text(encoding="utf-8").splitlines()
            if raw.strip()
        ]
        pooled = degeneracy_from_reports(reports)
    else:
        # No raw trace in this checkout: the tracked derived table is the recorded artefact.
        pooled = json.loads(DERIVED.read_text(encoding="utf-8"))["arms"]["B_d21"]["pooled"]
    assert pooled["six_gram_reuse"]["reused_ratio"] == 0.1703
    assert pooled["six_gram_reuse"]["max_document_frequency"] == 2
    assert pooled["mattr_50"] == 0.8506
    # D25-T1: the split is what makes df=2 readable — many *different* pairwise overlaps, and the
    # only vocabulary match is the prompt-mandated time word.
    assert pooled["six_gram_reuse"]["max_document_frequency"] == 2
    assert pooled["engine_vocabulary"]["prompt_mandated_time"]["matches"] >= 5
    assert pooled["engine_vocabulary"]["engine_keys"]["matches"] == 0
    # And no self-repetition at either window: the 17 % is echo, not a recycled stock phrase.
    assert pooled["adjacency"]["windows"]["5"]["count"] == 0
    assert pooled["adjacency"]["windows"]["15"]["count"] == 0


# --- A2: per speaker / per pair -------------------------------------------------


def test_by_speaker_and_by_pair_separate_self_repetition_from_echo():
    """A2: one speaker repeats, the other does not; pooled > 0 while one speaker is exactly 0."""
    repeated = "Czas wyrażaj wyłącznie w tickach, więc mówię o ticku sto."
    reports = [
        _tick(0, (_speak(0, "kael", "barris", repeated),)),
        _tick(1, (_speak(1, "barris", "kael", "Nie obchodzi mnie twój tick ani twoje ticki."),)),
        _tick(2, (_speak(2, "kael", "barris", repeated),)),
    ]
    pooled = degeneracy_from_reports(reports)

    assert pooled["six_gram_reuse"]["reused_ratio"] > 0
    assert set(pooled["by_speaker"]) == {"barris", "kael"}
    kael = pooled["by_speaker"]["kael"]
    barris = pooled["by_speaker"]["barris"]
    # Kael repeats himself verbatim: the per-speaker document frequency catches it.
    assert kael["utterances"] == 2
    assert kael["verbatim_duplicates"] == 1
    assert kael["six_gram_reuse"]["reused_ratio"] == 1.0
    # Barris says one line and repeats nothing, so his block is zero — the pooled number hid this.
    assert barris["utterances"] == 1
    assert barris["six_gram_reuse"]["reused_ratio"] == 0.0
    assert barris["verbatim_duplicates"] == 0

    # by_pair (speaker -> addressee) carries the same statistics.
    assert set(pooled["by_pair"]) == {"kael->barris", "barris->kael"}
    assert pooled["by_pair"]["kael->barris"]["six_gram_reuse"]["reused_ratio"] == 1.0
    assert pooled["by_pair"]["barris->kael"]["six_gram_reuse"]["reused_ratio"] == 0.0
    for block in (*pooled["by_speaker"].values(), *pooled["by_pair"].values()):
        # Same statistics as the pooled block (intervals included); adjacency is pooled-only.
        assert {"six_gram_reuse", "engine_vocabulary", "intervals"} <= set(block)
        assert "adjacency" not in block


# --- A3: adjacency-aware repetition --------------------------------------------


def test_adjacency_repetition_is_measured_at_both_windows():
    """A3: a known repeat 4 ticks later is inside 5 and 15; one 12 ticks later only inside 15."""
    line = "Barris, oddaj dług, bo dłużej czekać nie będę."
    reports = [
        _tick(0, (_speak(0, "kael", "barris", line),)),
        # same speaker, 4 ticks later → near-duplicate inside 5 and 15
        _tick(4, (_speak(4, "kael", "barris", line + " Dziś."),)),
        # same speaker, 12 ticks after the previous one → inside 15 only
        _tick(16, (_speak(16, "kael", "barris", line + " Dziś. Proszę."),)),
        # a different speaker saying the same words is echo, not self-repetition
        _tick(17, (_speak(17, "barris", "kael", line),)),
        # unrelated line, 12 ticks later → inside 15 but not a near-duplicate
        _tick(29, (_speak(29, "kael", "barris", "Idę do stajni, dach przecieka."),)),
    ]
    adjacency = degeneracy_from_reports(reports)["adjacency"]

    assert adjacency["near_duplicate_ratio_threshold"] == 0.85
    adjacent_5 = adjacency["windows"]["5"]
    adjacent_15 = adjacency["windows"]["15"]
    # utt 4 is examined at 5; utt 16 and 29 are only inside 15.
    assert adjacent_5["n"] == 1
    assert adjacent_5["count"] == 1
    assert adjacent_5["examples"][0]["tick"] == 4
    assert adjacent_5["examples"][0]["previous_tick"] == 0
    assert adjacent_5["examples"][0]["difflib_ratio"] >= 0.85
    assert adjacent_15["n"] == 3
    assert adjacent_15["count"] == 2
    assert [example["tick"] for example in adjacent_15["examples"]] == [4, 16]
    # Per speaker: Kael repeats, Barris (the echo) never "repeats himself".
    assert adjacency["by_speaker"]["kael"]["5"] == {
        "count": 1,
        "n": 1,
        "ratio": 1.0,
        "wilson_95": [0.2065, 1.0],
    }
    # Barris says one line, so he has no "previous utterance" to repeat and no entry at all;
    # the echo at tick 17 is therefore invisible to the adjacency metric, which is the point.
    assert "barris" not in adjacency["by_speaker"]
    assert adjacency["by_speaker"]["kael"]["5"]["count"] == 1
    assert adjacency["by_speaker"]["kael"]["15"]["n"] == 3
    assert adjacency["by_speaker"]["kael"]["15"]["count"] == 2


# --- A4: the vocabulary split ---------------------------------------------------


def test_vocabulary_split_separates_prompt_time_from_engine_keys():
    """A4: `tick`/`ticks` count as prompt-mandated time; JSON/field words as engine keys."""
    reports = [
        _tick(0, (_speak(0, "kael", "barris", "Mówię o tick i ticks, bo tak każe prompt."),)),
        _tick(1, (_speak(1, "barris", "kael", "W json zapiszę rationale."),)),
        _tick(2, (_speak(2, "marta", "kael", "Widziałam Barrisa przy szynkwasie."),)),
    ]
    vocabulary = degeneracy_from_reports(reports)["engine_vocabulary"]

    # The union keeps the D20 meaning: every vocabulary match, whatever its kind.
    assert vocabulary["matched"] == {"json": 1, "rationale": 1, "tick": 1, "ticks": 1}
    # The prompt-mandated time words: the agent was *told* to speak in ticks.
    assert vocabulary["prompt_mandated_time"]["matched"] == {"tick": 1, "ticks": 1}
    assert vocabulary["prompt_mandated_time"]["matches"] == 2
    assert vocabulary["prompt_mandated_time"]["count"] == 1  # one utterance, not two words
    # The engine keys: the JSON/field words that are real leakage.
    assert vocabulary["engine_keys"]["matched"] == {"json": 1, "rationale": 1}
    assert vocabulary["engine_keys"]["matches"] == 2
    assert vocabulary["engine_keys"]["count"] == 1
    # The union stays the D20 number: 2 of 3 utterances, 4 token matches.
    assert vocabulary["utterances_with_engine_vocabulary"] == 2
    assert vocabulary["leakage_ratio"] == 0.6667


# --- A6: claim vs verified effect ----------------------------------------------


def _d21_like_trace() -> list[TickReport]:
    """A miniature D21: claim it, close it as PARTIAL, and never touch the debt fact."""
    return [
        _tick(
            14,
            (
                _command(
                    BeginTask(type="BEGIN_TASK", task_id="t_seed_debt", rationale="zaczynam"),
                    agent="kael",
                    tick=14,
                ),
            ),
            (AgentTurnReport(agent_id="kael", action_type="BEGIN_TASK"),),
        ),
        _tick(
            61,
            (
                _command(
                    CompleteTask(
                        type="COMPLETE_TASK",
                        task_id="t_seed_debt",
                        outcome="PARTIAL",
                        rationale="zamykam",
                    ),
                    agent="kael",
                    tick=61,
                ),
            ),
            (AgentTurnReport(agent_id="kael", action_type="COMPLETE_TASK"),),
        ),
    ]


def test_outcome_separates_the_claim_from_the_verified_effect():
    """A6: a COMPLETE_TASK turn is a claim; the committed transition decides the outcome."""
    effects = scenario_effects(
        _legacy_world(), intended_task=DEMO_INTENDED_TASK, intended_fact=DEMO_INTENDED_FACT
    )
    outcome = outcome_from_reports(_d21_like_trace(), effects=effects)

    assert outcome["claims_completed_tasks"] == 1
    assert outcome["claims_n"] == 2
    assert outcome["verified_task_closures"] == 0
    assert outcome["verified_task_closures_n"] == 3  # three tasks in the fixture
    # PARTIAL is not SUCCESS, so the gatekeeper's own mapping writes `failed`: terminal, not closed.
    assert outcome["verified_task_failures"] == 1
    assert outcome["verified_effect_changes"] == 0
    assert outcome["verified_effect_changes_n"] == 4  # 1 fact + 1 intended task + 2 items
    assert outcome["effects"]["intended_task_closed"] is False
    assert outcome["effects"]["intended_fact_mutated"] is False
    assert outcome["task_transitions"] == [
        {
            "tick": 14,
            "agent": "kael",
            "task": "t_seed_debt",
            "kind": "claim",
            "from": "open",
            "to": "in_progress",
            "outcome": None,
        },
        {
            "tick": 61,
            "agent": "kael",
            "task": "t_seed_debt",
            "kind": "close",
            "from": "in_progress",
            "to": "failed",
            "outcome": "PARTIAL",
        },
    ]
    assert outcome["final_task_status"]["t_seed_debt"] == "failed"

    # A genuine SUCCESS is a verified closure, and an item TAKE is a verified effect change.
    success = _d21_like_trace()
    success[1] = _tick(
        61,
        (
            _command(
                CompleteTask(
                    type="COMPLETE_TASK",
                    task_id="t_seed_debt",
                    outcome="SUCCESS",
                    rationale="zamykam",
                ),
                agent="kael",
                tick=61,
            ),
            _command(
                InteractWith(
                    type="INTERACT_WITH",
                    target_object_id="i_noz",
                    verb="TAKE",
                    rationale="biorę nóż",
                ),
                agent="kael",
                tick=61,
            ),
        ),
        (AgentTurnReport(agent_id="kael", action_type="COMPLETE_TASK"),),
    )
    closed = outcome_from_reports(success, effects=effects)
    assert closed["verified_task_closures"] == 1
    assert closed["verified_task_failures"] == 0
    assert closed["verified_effect_changes"] == 2
    assert closed["effects"]["item_owner_changes"] == [
        {"tick": 61, "item": "i_noz", "from": "barris", "to": "kael"}
    ]


def test_committed_transition_mapping_agrees_with_the_gatekeeper():
    """A6: the local copy of the mapping cannot drift from ``to_validated_actions``."""
    from socius_engine.domain import AgentDecision, TaskRef
    from socius_engine.orchestrator.gatekeeper import to_validated_actions

    def decision(action: Any) -> AgentDecision:
        return AgentDecision(
            session_id="s",
            tick_id=0,
            agent_id="kael",
            context_id="00000000-0000-4000-8000-000000000002",
            decision_id="00000000-0000-4000-8000-000000000001",
            action=action,
            task_ref=TaskRef(task_id="t_seed_debt", title="debt", status="open"),
            rationale="x",
        )

    partial = decision(
        CompleteTask(type="COMPLETE_TASK", task_id="t_seed_debt", outcome="PARTIAL", rationale="x")
    )
    success = decision(
        CompleteTask(type="COMPLETE_TASK", task_id="t_seed_debt", outcome="SUCCESS", rationale="x")
    )
    begin = decision(BeginTask(type="BEGIN_TASK", task_id="t_seed_debt", rationale="x"))
    take = decision(
        InteractWith(type="INTERACT_WITH", target_object_id="i_noz", verb="TAKE", rationale="x")
    )
    wait = decision(WaitAction(type="WAIT", duration_ticks=1, rationale="x"))

    from benchmarks.harness.metrics import _committed_item_owner, _committed_task_transition

    def mapped(decision_object: AgentDecision) -> list[Any]:
        return list(to_validated_actions(decision_object))

    assert mapped(partial)[0].kind == "update_task"
    assert mapped(partial)[0].params["to_status"] == "failed"
    assert _committed_task_transition(partial.action) == ("close", "failed")
    assert mapped(success)[0].params["to_status"] == "done"
    assert _committed_task_transition(success.action) == ("close", "done")
    assert mapped(begin)[0].kind == "task_claim"
    assert _committed_task_transition(begin.action) == ("claim", "in_progress")
    assert mapped(take)[0].kind == "item_claim"
    assert mapped(take)[0].params["item_key"] == "i_noz"
    assert _committed_item_owner(take.action, "kael") == ("i_noz", "kael")
    assert _committed_task_transition(wait.action) is None
    assert _committed_item_owner(wait.action, "kael") is None
    # No action maps to a fact write, so "the fact did not change" is a property of the engine.
    assert all(
        action.kind != "assert_fact"
        for action in mapped(partial) + mapped(success) + mapped(begin) + mapped(take)
    )


def test_scenario_descriptor_matches_the_tracked_fixture():
    """A6: the descriptor is derived from ``world/demo_v1.json``, and the names exist in it."""
    world = _demoworld()
    effects = scenario_effects(
        world, intended_task=DEMO_INTENDED_TASK, intended_fact=DEMO_INTENDED_FACT
    )
    assert DEMO_INTENDED_TASK in effects["tasks"]
    assert DEMO_INTENDED_FACT in effects["facts"]
    assert effects["tasks"] == {task["key"]: task.get("status", "open") for task in world["tasks"]}
    assert effects["items"] == {item["key"]: item.get("owner") for item in world["items"]}
    assert len(effects["items"]) == 4
    # D23: the debt is linked to the task it closes, and the world states the payment's value.
    settlement = effects["settlement"]
    assert settlement["debts"] == [
        {
            "fact_key": DEMO_INTENDED_FACT,
            "debtor": "barris",
            "creditor": "kael",
            "amount": 20,
            "task_key": DEMO_INTENDED_TASK,
        }
    ]
    assert settlement["item_values"]["i_mieszec"] == 20
    assert settlement["locations"]["barris"] == "karczma"


def test_outcome_without_a_descriptor_never_invents_a_zero():
    """A6: no scenario means "not measured", not "nothing changed"."""
    outcome = outcome_from_reports(_d21_like_trace())
    assert outcome["effects_available"] is False
    assert outcome["claims_completed_tasks"] == 1
    assert outcome["verified_task_closures"] is None
    assert outcome["verified_effect_changes"] is None


def test_legacy_pre_d23_world_effects_and_outcome_are_byte_identical():
    """A8/D30 regression: a pre-D23 world takes the legacy path, byte-for-byte.

    The golden strings were captured from the pre-port main at 719bcb7 with the fixture stripped
    back to the pre-D23 world (no ``DEPENDS_ON`` edge, no ``i_mieszec``): the settlement block must
    not appear on that path and the D25 outcome dict must not gain or reorder a single key.
    """
    effects = scenario_effects(
        _legacy_world(), intended_task=DEMO_INTENDED_TASK, intended_fact=DEMO_INTENDED_FACT
    )
    assert "settlement" not in effects
    expected_effects = (
        '{"facts": {"f_seed_barris_hides_knife": "active", "f_seed_barris_likes_kael": "active", '
        '"f_seed_debt": "active", "f_seed_kael_likes_marta": "active", '
        '"f_seed_marta_hides_letter": "active", "f_seed_work_barris": "active", '
        '"f_seed_work_kael": "active", "f_seed_work_marta": "active"}, "intended_fact": '
        '"f_seed_debt", "intended_task": "t_seed_debt", "items": {"i_list": "marta", "i_noz": '
        '"barris"}, "tasks": {"t_seed_debt": "open", "t_seed_herbs": "open", "t_seed_roof": '
        '"open"}}'
    )
    assert json.dumps(effects, sort_keys=True, ensure_ascii=False) == expected_effects

    outcome = outcome_from_reports(_d21_like_trace(), effects=effects)
    expected_outcome = (
        '{"claims": [{"agent": "kael", "degraded": false, "tick": 61}], "claims_completed_tasks": '
        '1, "claims_n": 2, "effects": {"intended_fact": "f_seed_debt", "intended_fact_mutated": '
        'false, "intended_task": "t_seed_debt", "intended_task_closed": false, '
        '"item_owner_changes": []}, "effects_available": true, "final_item_owners": {"i_list": '
        '"marta", "i_noz": "barris"}, "final_task_status": {"t_seed_debt": "failed", '
        '"t_seed_herbs": "open", "t_seed_roof": "open"}, "task_transitions": [{"agent": "kael", '
        '"from": "open", "kind": "claim", "outcome": null, "task": "t_seed_debt", "tick": 14, '
        '"to": "in_progress"}, {"agent": "kael", "from": "in_progress", "kind": "close", '
        '"outcome": "PARTIAL", "task": "t_seed_debt", "tick": 61, "to": "failed"}], '
        '"verified_effect_changes": 0, "verified_effect_changes_n": 4, "verified_task_closures": '
        '0, "verified_task_closures_n": 3, "verified_task_failures": 1}'
    )
    assert json.dumps(outcome, sort_keys=True, ensure_ascii=False) == expected_outcome


# --- A8: answerhood -------------------------------------------------------------


def test_answerhood_counts_replies_inside_5_and_15_ticks():
    """A8: questions / answered-5 / answered-15 with real ticks in the unanswered examples."""
    reports = [
        _tick(10, (_speak(10, "kael", "barris", "Barris, kiedy oddasz dług?"),)),
        _tick(14, (_speak(14, "barris", "kael", "Do końca dwóch zmian."),)),  # +4
        _tick(20, (_speak(20, "kael", "barris", "Ile masz teraz przy sobie?"),)),
        _tick(33, (_speak(33, "barris", "kael", "Trzy sztuki."),)),  # +13
        _tick(40, (_speak(40, "kael", "barris", "Podaj konkretny tick."),)),
        # a reply that is addressed to somebody else does not answer Kael
        _tick(43, (_speak(43, "barris", "marta", "Zaraz wracam."),)),
    ]
    answerhood = answerhood_from_reports(reports)

    assert answerhood["questions"] == 3
    assert answerhood["answered_5"] == 1
    assert answerhood["answered_15"] == 2
    assert answerhood["answered_5_ratio"] == 0.3333
    assert answerhood["answered_15_ratio"] == 0.6667
    assert len(answerhood["answered_5_wilson_95"]) == 2
    # Two questions carry `?` (which wins over the token they also contain); one does not.
    assert answerhood["question_markers"] == {"?": 2, "podaj": 1}
    examples = answerhood["unanswered_examples"]
    assert [example["tick"] for example in examples] == [20, 40]
    assert examples[0]["asker"] == "kael"
    assert examples[0]["addressee"] == "barris"
    assert examples[0]["dialogue"] == "Ile masz teraz przy sobie?"
    assert [example["tick"] for example in answerhood["unanswered_15_examples"]] == [40]
    assert answerhood["windows"]["5"] == {
        "count": 1,
        "n": 3,
        "ratio": 0.3333,
        "wilson_95": [0.0615, 0.7923],
    }


def test_answerhood_is_empty_without_questions():
    """A8: no dialogue means no questions — zeros, not a missing key."""
    answerhood = answerhood_from_reports([_tick(0)])
    assert answerhood["questions"] == 0
    assert answerhood["answered_5"] == 0
    assert answerhood["answered_5_ratio"] == 0.0
    assert answerhood["unanswered_examples"] == []


# --- A9/A12: the derived table is reproducible and honest -----------------------


def test_derived_table_is_byte_identical_on_a_second_run(tmp_path):
    """A9: the table is a pure function of the traces; a second run is byte-identical."""
    reports = _d21_like_trace()
    trace = tmp_path / "trace.jsonl"
    trace.write_text(
        "".join(report.model_dump_json() + "\n" for report in reports), encoding="utf-8"
    )
    first = build_table({"B_d21": trace}, world=_demoworld())
    second = build_table({"B_d21": trace}, world=_demoworld())
    assert dumps(first) == dumps(second)
    # Nothing path- or clock-dependent is recorded: the trace is identified by its hash.
    assert first["arms"]["B_d21"]["trace_sha256"] != ""
    assert str(trace) not in dumps(first)
    assert set(first["arms"]["B_d21"]) == {
        "trace_sha256",
        "ticks",
        "pooled",
        "outcome",
        "answerhood",
    }


def test_derived_table_records_the_variance_limitations():
    """A12: the table states the single-sample limitation and the measured noise floor."""
    assert NOTES == (
        "the numbers describe a single sample at `temperature=0`, not the system's behaviour "
        "distribution; for the sampling dimension see D26"
    )
    reports = _d21_like_trace()
    import tempfile

    with tempfile.TemporaryDirectory() as directory:
        trace = Path(directory) / "trace.jsonl"
        trace.write_text(
            "".join(report.model_dump_json() + "\n" for report in reports), encoding="utf-8"
        )
        table = build_table({"B_d21": trace}, world=_demoworld())
    assert table["notes"] == NOTES
    assert table["noise_floor"]["attempts"] == [21, 22]
    assert table["noise_floor"]["truncated"] == [0, 1]
    assert table["noise_floor"]["degraded"] == [0, 1]
    assert table["noise_floor"]["hoisted_rationale"] == [3, 2]
    bootstrap = table["arms"]["B_d21"]["pooled"]["bootstrap"]
    assert bootstrap["resamples"] == 1000
    assert bootstrap["seed"] == 20251025
    assert bootstrap["band"] == [0.05, 0.95]
    # Reproducible from the fixed seed, and ordered low <= high.
    for name in ("six_gram_reuse", "distinct_opener_ratio", "prompt_mandated_time"):
        low, high = bootstrap[name]
        assert low <= high
    assert table["comparisons"] == {}


@pytest.mark.skipif(not DERIVED.exists(), reason="derived table not committed yet")
def test_tracked_table_is_reproducible_and_labels_indistinguishable():
    """A9/A12: the committed artefact matches a fresh build from the stored traces, and carries
    at least one `indistinguishable` label where an interval spans the other arm's estimate."""
    table = json.loads(DERIVED.read_text(encoding="utf-8"))
    assert table["schema_version"] == "measurement-v2"
    assert table["gate"] == "D25"
    assert table["notes"] == NOTES
    assert list(table["arms"]) == ["B_d16", "B_d20", "B_d20_s2", "B_d21_base", "B_d21"]
    for arm in table["arms"].values():
        assert {"pooled", "outcome", "answerhood", "trace_sha256", "ticks"} <= set(arm)
        assert arm["pooled"]["by_speaker"], "per-speaker split missing"
        assert arm["pooled"]["adjacency"]["windows"]["5"]["n"] >= 0
        assert arm["pooled"]["bootstrap"]["seed"] == 20251025

    labels = [ratio["label"] for pair in table["comparisons"].values() for ratio in pair.values()]
    assert "indistinguishable" in labels
    assert set(labels) <= {"indistinguishable", "distinguishable"}
    # A12: every compared headline ratio names both intervals, never a bare point estimate.
    for pair, ratios in table["comparisons"].items():
        assert set(ratios) == set(HEADLINE_RATIOS), pair
        for ratio in ratios.values():
            assert {"a", "a_wilson_95", "b", "b_wilson_95", "label"} == set(ratio)
    assert [pair for pair in COMPARISONS] == [
        ("B_d16", "B_d20"),
        ("B_d20", "B_d21_base"),
        ("B_d21_base", "B_d21"),
    ]

    traces = _stored_traces()
    if not traces:
        pytest.skip("raw traces are gitignored; the tracked table is the artefact under test")
    assert set(traces) == set(DEFAULT_ARM_DIRS)
    rebuilt = build_table(traces, world=_legacy_world(), ticks_expected=80)
    assert dumps(rebuilt) == DERIVED.read_text(encoding="utf-8")


def test_trace_lookup_reports_missing_arms_instead_of_guessing(tmp_path):
    """A9: a missing stored trace is BLOCKED with the searched roots, never a silent empty table."""
    completed = subprocess.run(
        [
            sys.executable,
            str(ROOT / "benchmarks" / "harness" / "measurement_v2.py"),
            "--root",
            str(tmp_path),
            "--out",
            str(tmp_path / "out.json"),
        ],
        capture_output=True,
        text=True,
        check=False,
        cwd=tmp_path,
        env={"D25_TRACE_ROOTS": str(tmp_path), "PATH": "/usr/bin:/bin"},
    )
    assert completed.returncode == 2
    assert "BLOCKED" in completed.stderr
    assert not (tmp_path / "out.json").exists()
    assert find_trace("ab-armB-d21", [tmp_path]) is None


def test_utterances_keep_speaker_addressee_and_tick():
    """The shared extractor is what per-speaker/per-pair/answerhood all read."""
    utterances = utterances_from_reports(
        [_tick(7, (_speak(7, "kael", "barris", "Barris, słyszysz mnie?"),))]
    )
    assert len(utterances) == 1
    assert (utterances[0].tick, utterances[0].speaker, utterances[0].addressee) == (
        7,
        "kael",
        "barris",
    )
    assert utterances[0].tokens == ("barris", "słyszysz", "mnie")


def test_metrics_block_carries_the_new_instruments():
    """The metric block exposes claims, outcome and answerhood alongside the D20 keys."""
    metrics = metrics_from_reports(
        _d21_like_trace(),
        effects=scenario_effects(
            _legacy_world(), intended_task=DEMO_INTENDED_TASK, intended_fact=DEMO_INTENDED_FACT
        ),
    )
    assert metrics["completed_tasks"] == 1
    assert metrics["claims_completed_tasks"] == 1
    assert metrics["outcome"]["verified_task_closures"] == 0
    assert metrics["answerhood"]["questions"] == 0
    assert metrics["degeneracy"]["by_speaker"] or metrics["degeneracy"]["utterances"] == 0
