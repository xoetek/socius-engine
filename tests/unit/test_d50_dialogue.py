"""D50-T3: D22 prompt clause (M5) and D21-a repeat-gate recalibration (M6).

The repeat policy has two pinned constants (``_REPEAT_WINDOW_TICKS == 18``,
``DIALOGUE_SIMILARITY_THRESHOLD == 0.65``) and three pinned cases taken from recorded provider
output:

* **a)** the older 0.937-similarity pair (normalised ratio 0.9371) is blocked inside the window;
* **b)** ``B_d20``'s Barris t59/t71 pair (ratio 0.7458) is blocked at tick 71 (gap 12 <= 18);
* **c)** Kael's t64/t67/t70 escalation (7-tick span, same demand, new tick number) is **not**
  blocked — its ratios stay below 0.65.

A blocked line is a **repairable rejection**: one repair attempt, recorded via
``_record_rejection`` and counted in ``repetitions_blocked``, never an immediate degradation. The
D22 clause is prompt-side only: no schema field, length limit or decision field changes.
"""

from __future__ import annotations

import json
from difflib import SequenceMatcher
from types import SimpleNamespace
from typing import Any

from socius_engine.domain import ErrorCode, SpeakTo
from socius_engine.graph.snapshot import GraphContext, GraphEdge, GraphNode
from socius_engine.inference import InferenceCapabilities, InferenceOutcome
from socius_engine.orchestrator import turn as turn_module
from socius_engine.orchestrator.turn import (
    DIALOGUE_SIMILARITY_THRESHOLD,
    SYSTEM_PROMPT,
    TurnRunner,
    normalise_dialogue,
)

D22_CLAUSE = (
    " Pole dialogue ogranicz do jednego krótkiego zdania i nie powtarzaj własnej wcześniejszej"
    " wypowiedzi."
)

# a) older-run near-duplicate pair (normalised SequenceMatcher ratio 0.9371)
OLDER_FIRST = (
    "Barris, termin minął, a wpłaty nie było. Przy szlabanie zapisałem: żadnych nowych terminów."
)
OLDER_SECOND = (
    "Barris termin wreszcie a wpłaty nie było Przy szlabanie zapisałem: żadnych nowych terminów"
)

# b) B_d20 Barris t59/t71 (recorded ratio 0.7458)
BARRIS_T59 = (
    "Kael, tick 59 — słyszałem twoje słowa i nie zamierzam ich zmywać. Termin minął, wiem. "
    "Nie obiecuję ruchu, którego nie mogę wykonać w tej chwili: rozliczenie nie jest w moich "
    "rękach, a ja dalej uczciwie pracuję w karczmie i nie uciekam od tej rozmowy. Powiedz, co "
    "zapisujesz przy szlabanie o mojej robocie — ja swoją część pracy odrabiam."
)
BARRIS_T71 = (
    "Kael, tick 71 — słyszę cię i nie będę zmywał tego, że termin minął. Nie obiecuję ruchu, "
    "którego nie mogę wykonać w tej chwili: rozliczenie nie jest w moich rękach, a ja dalej "
    "uczciwie pracuję w karczmie i nie uciekam od tej rozmowy. Zapisuj przy szlabanie, co "
    "uważasz za słuszne o mojej robocie — ja swoją część pracy odrabiam i tu jestem."
)

# c) B_d20 Kael t64/t67/t70 escalation (same demand, new tick number)
KAEL_T64 = (
    "Barris, tick 64. Termin z ticka 60 minął cztery ticki temu, a przy szlabanie wciąż dwanaście "
    "i zero wpłat. Twoje trzy monety z zapłaty miały być odłożone — nie ma ich na stole. Nie "
    "przyjmuję już zdania, że rozliczenie nie jest w twoich rękach. Do ticka 70 kładziesz trzy "
    "monety, albo zapisuję przy szlabanie: dług nieoddany, sprawa idzie dalej. Powiedz teraz: "
    "kładziesz czy nie."
)
KAEL_T67 = (
    "Barris, tick 67 — trzy ticki do siedemdziesiątki, którą sam wyznaczyłem po twoim słowie z "
    "ticka 35 i 24. Przy szlabanie stoi dwanaście i zero wpłat, a twoje trzy monety z zapłaty "
    "wciąż nie leżą na stole. Nie chcę kolejnego „rozliczenie nie jest w moich rękach” — chcę "
    "zobaczyć trzy monety do ticka 70. Kładziesz je, czy zapisuję przy szlabanie: dług "
    "nieoddany, sprawa idzie dalej?"
)
KAEL_T70 = (
    "Barris, tick 70 — termin, który sam wyznaczyłem, właśnie mija, a przy szlabanie wciąż "
    "dwanaście i zero wpłat. Twoje trzy monety z zapłaty w karczmie nie leżą na stole. Nie "
    "przyjmuję już „rozliczenie nie jest w moich rękach”: powiedz mi teraz, w tym ticku, jedną "
    "rzecz — kładziesz trzy monety, czy zapisuję przy szlabanie: dług nieoddany, sprawa idzie "
    "dalej. Twoja uczciwa praca w karczmie zostaje zap"
)

_CONTEXT_ID = "00000000-0000-4000-8000-000000000001"


def _ratio(first: str, second: str) -> float:
    return SequenceMatcher(None, normalise_dialogue(first), normalise_dialogue(second)).ratio()


def _speak(dialogue: str, *, target: str = "a:barris") -> dict:
    return {
        "action": {
            "type": "SPEAK_TO",
            "target_agent_id": target,
            "dialogue": dialogue,
            "rationale": "mówię",
        }
    }


class _Repo:
    async def open_tasks(self, *_a, **_k):
        return []

    async def recent_events(self, *_a, **_k):
        return []


class _Retriever:
    def __init__(self, ctx: GraphContext) -> None:
        self.repository = _Repo()
        self._ctx = ctx

    async def retrieve(self, *_a, **_k):
        return self._ctx


class _Exec:
    def to_command(self, decision, *, commit_tx_id, graph_version):
        return SimpleNamespace(decision_id=decision.decision_id, turn_id=commit_tx_id)


class _Gate:
    def __init__(self) -> None:
        self.calls = 0

    async def commit_turn(self, ctx, decision, **_kw):
        self.calls += 1
        return SimpleNamespace(
            outcome=SimpleNamespace(replayed=False, turn_id="turn-1", graph_version_after=2)
        )


def _ctx() -> GraphContext:
    return GraphContext(
        root_key="barris",
        tick=3,
        depth=2,
        graph_version=1,
        nodes=(
            GraphNode(
                key="barris", label="Agent", props={"name": "Barris", "visibility": "PUBLIC"}
            ),
            GraphNode(key="kael", label="Agent", props={"name": "Kael", "visibility": "PUBLIC"}),
            GraphNode(key="karczma", label="Location", props={"visibility": "PUBLIC"}),
        ),
        edges=(
            GraphEdge(type="LOCATED_IN", source="barris", target="karczma", props={}),
            GraphEdge(type="LOCATED_IN", source="kael", target="karczma", props={}),
        ),
    )


def _runner(inference: Any = None, *, gate: Any = None) -> TurnRunner:
    return TurnRunner(
        retriever=_Retriever(_ctx()),  # type: ignore[arg-type]
        inference=inference if inference is not None else object(),  # type: ignore[arg-type]
        gatekeeper=gate or _Gate(),  # type: ignore[arg-type]
        executor=_Exec(),  # type: ignore[arg-type]
        session_id="s",
    )


class _ScriptedModel:
    """Scripted provider surface: one payload per call (pattern from test_d20_repair.py)."""

    def __init__(self, script: list[Any]) -> None:
        self._script = list(script)

    async def probe(self):
        return InferenceCapabilities(provider="mock", supports_json_schema=True)

    async def generate(self, messages, *, max_tokens=None, **_kw):
        item = self._script.pop(0) if self._script else InferenceOutcome(content="{}", attempts=1)
        if isinstance(item, BaseException):
            raise item
        if isinstance(item, dict):
            return InferenceOutcome(content=json.dumps(item), attempts=1, finish_reason="stop")
        return item


# -- constants -----------------------------------------------------------------


def test_repeat_gate_constants_are_pinned_to_the_d50_policy() -> None:
    assert turn_module._REPEAT_WINDOW_TICKS == 18
    assert DIALOGUE_SIMILARITY_THRESHOLD == 0.65


# -- three pinned repeat-gate cases --------------------------------------------


def test_older_937_similarity_pair_is_blocked_inside_the_window() -> None:
    """Case (a): the older near-duplicate pair (ratio 0.9371) is blocked at gap 12 <= 18."""
    assert round(_ratio(OLDER_FIRST, OLDER_SECOND), 3) == 0.937
    runner = _runner()
    assert runner._repeated_dialogue(_speak(OLDER_FIRST), "barris", 10) is None
    assert runner._repeated_dialogue(_speak(OLDER_SECOND), "barris", 22) is not None


def test_b_d20_barris_t59_t71_pair_is_blocked() -> None:
    """Case (b): B_d20's recorded Barris t59/t71 pair (ratio 0.7458) is blocked."""
    assert round(_ratio(BARRIS_T59, BARRIS_T71), 3) == 0.746
    runner = _runner()
    assert runner._repeated_dialogue(_speak(BARRIS_T59), "barris", 59) is None
    assert runner._repeated_dialogue(_speak(BARRIS_T71), "barris", 71) is not None  # gap 12


def test_b_d20_kael_escalation_t64_t67_t70_is_not_blocked() -> None:
    """Case (c): Kael's escalation restates the demand with a new tick number and passes."""
    for first, second in (
        (KAEL_T64, KAEL_T67),
        (KAEL_T64, KAEL_T70),
        (KAEL_T67, KAEL_T70),
    ):
        assert _ratio(first, second) < DIALOGUE_SIMILARITY_THRESHOLD
    runner = _runner()
    assert runner._repeated_dialogue(_speak(KAEL_T64), "kael", 64) is None
    assert runner._repeated_dialogue(_speak(KAEL_T67), "kael", 67) is None
    assert runner._repeated_dialogue(_speak(KAEL_T70), "kael", 70) is None


# -- repairable-rejection decision ---------------------------------------------


async def test_blocked_repeat_is_one_repairable_rejection_not_a_degradation() -> None:
    """A blocked line costs one repair attempt and the turn commits the admissible line."""
    new_line = "Barris, kładziesz trzy monety teraz, czy nie?"
    model = _ScriptedModel(
        [
            _speak(BARRIS_T59, target="a:kael"),
            _speak(BARRIS_T71, target="a:kael"),
            _speak(new_line, target="a:kael"),
        ]
    )
    gate = _Gate()
    runner = _runner(model, gate=gate)

    first = await runner.run("barris", 1)
    second = await runner.run("barris", 2)

    assert first.report.degraded is False
    assert second.report.attempts == 2
    assert second.report.repetitions_blocked == 1
    assert [a.error_code for a in second.report.rejected_attempts] == [
        ErrorCode.E_REPEATED_DIALOGUE.value
    ]
    assert second.report.degraded is False
    assert second.decision is not None
    assert second.decision.action.dialogue == new_line
    assert gate.calls == 2


# -- D22 prompt clause (prompt-side only) --------------------------------------


def test_d22_clause_is_in_the_system_prompt_and_schema_is_unchanged() -> None:
    assert D22_CLAUSE in SYSTEM_PROMPT
    # No schema/field/length change: SpeakTo's shape and dialogue limit are untouched (D22).
    assert set(SpeakTo.model_fields) == {
        "rationale",
        "type",
        "target_agent_id",
        "dialogue",
        "tone",
        "introduces_as",
    }
    dialogue_schema = SpeakTo.model_json_schema()["properties"]["dialogue"]
    assert dialogue_schema["maxLength"] == 1200
    assert dialogue_schema["minLength"] == 1
