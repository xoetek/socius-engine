"""Deterministic, context-aware fake model used by the evidence and benchmark harnesses.

The scripted dialogue cycles deterministically per agent (see ``_DIALOGUE_CYCLES``): the reference
run is a *fixture*, and a fixture that repeats one line forever would be degenerate by construction
and get blocked by the repeat gate in ``TurnRunner`` (D20-T4), degrading mock runs that represent no
product behaviour. Cycling keeps the run deterministic and non-degenerate.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from socius_engine.inference import InferenceOutcome

__all__ = ["ScriptedInference"]

# Per-agent deterministic dialogue cycles. Index 0 is the line the fixture has always spoken first
# (tests and tracked excerpts depend on it); the rest are short spoken Polish lines whose
# ``normalise_dialogue`` forms are pairwise dissimilar well below
# ``DIALOGUE_SIMILARITY_THRESHOLD`` (0.85), so consecutive utterances never trip the repeat gate.
_DIALOGUE_CYCLES: dict[str, tuple[str, ...]] = {
    "kael": (
        "Dobry wieczór.",
        "Rynek dziś pusty.",
        "Wrócę przed zmierzchem.",
        "Uważaj na drogę.",
        "Zapłacę, gdy sprzedam zioła.",
    ),
    "barris": (
        "Oddam, jak będę miał.",
        "Wiem, że czekasz.",
        "Zbiory były słabe.",
        "Przyjdę z monetami.",
        "Nie zapomniałem o tobie.",
    ),
}


class ScriptedInference:
    """Deterministic, context-aware fake model for the evidence run.

    It parses the tick from the rendered context header and the agent key from the ``AGENT`` line
    (both ``AGENT a:<key> (<Name>)|...`` and the bare ``AGENT a:<key>|...`` fallback), so it returns
    a decision that is valid *for that agent's slice* — no ordering assumptions, no repaired turns.
    The action mix is deliberate: speech, a task lifecycle and movement.

    Dialogue cycles deterministically through ``_DIALOGUE_CYCLES`` by that agent's speech count, so
    the fixture is not degenerate by construction: the repeat gate in ``turn.py`` (D20-T4) must not
    degrade a mock run for a line the harness itself repeats. There is no randomness and no state
    shared between instances: two instances driven through the same call sequence emit identical
    outputs.
    """

    def __init__(self) -> None:
        self.calls = 0
        self.actions: list[str] = []
        self.dialogue_counts: dict[str, int] = {}

    async def generate(
        self,
        messages: list[Mapping[str, str]],
        *,
        json_schema: Mapping[str, Any] | None = None,
        seed: int = 0,
        **kwargs: Any,
    ) -> InferenceOutcome:
        from socius_engine.inference import InferenceOutcome

        self.calls += 1
        text = str(messages[-1]["content"])
        tick = int(text.split("t=", 1)[1].split(" ", 1)[0]) if "t=" in text else 0
        agent = ""
        for line in text.splitlines():
            if line.startswith("AGENT a:"):
                # D73-T1: the line carries an optional `` (<Name>)`` annotation before the first
                # field separator; the key always ends at the first space or ``|`` after ``a:``.
                raw = line.split("a:", 1)[1]
                agent = raw.split(" ", 1)[0].split("|", 1)[0]
                break
        action = self._action(agent, tick)
        self.actions.append(str(action.get("type")))
        payload = {
            "schema_version": "1.0",
            "decision_id": "00000000-0000-4000-8000-000000000001",
            "session_id": "evidence",
            "tick_id": tick,
            "agent_id": agent,
            "context_id": "00000000-0000-4000-8000-000000000002",
            "action": action,
            "dialogue": action.get("dialogue"),
            "task_ref": (
                {"task_id": action["task_id"], "title": "zadanie", "status": "open"}
                if action.get("task_id")
                else None
            ),
            "rationale": action["rationale"],
        }
        return InferenceOutcome(content=json.dumps(payload, ensure_ascii=False), attempts=1)

    def _dialogue(self, agent: str) -> str:
        """The agent's next scripted line, advanced by its own speech count (deterministic)."""
        cycle = _DIALOGUE_CYCLES[agent]
        index = self.dialogue_counts.get(agent, 0)
        self.dialogue_counts[agent] = index + 1
        return cycle[index % len(cycle)]

    def _action(self, agent: str, tick: int) -> dict[str, Any]:
        # Task lifecycle on the tasks the demo assigns to Marta (open -> in_progress -> done).
        if agent == "marta" and tick == 0:
            return {"type": "BEGIN_TASK", "task_id": "t_seed_herbs", "rationale": "zaczyna pracę"}
        if agent == "marta" and tick == 1:
            return {
                "type": "COMPLETE_TASK",
                "task_id": "t_seed_herbs",
                "outcome": "SUCCESS",
                "rationale": "dostarczyła zioła",
            }
        # Movement (D49): Kael walks to the market (2 ticks) and back after arriving at tick 4
        # (departure tick 2 -> arrival tick 4; departure tick 4 -> arrival tick 6).
        if agent == "kael" and tick == 2:
            return {"type": "MOVE_TO", "target_location_id": "l:rynek", "rationale": "idzie"}
        if agent == "kael" and tick == 4:
            return {"type": "MOVE_TO", "target_location_id": "l:karczma", "rationale": "wraca"}
        # Speech: only to agents that exist in the speaker's own ego slice.
        targets = {"kael": "a:barris", "barris": "a:kael"}
        if agent in targets and tick % 2 == 0:
            return {
                "type": "SPEAK_TO",
                "target_agent_id": targets[agent],
                "dialogue": self._dialogue(agent),
                "rationale": "rozmawia",
            }
        return {"type": "WAIT", "duration_ticks": 1, "rationale": "obserwuje"}
