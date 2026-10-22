"""Deterministic, context-aware fake model used by the evidence and benchmark harnesses."""

from __future__ import annotations

import json

__all__ = ["ScriptedInference"]


class ScriptedInference:
    """Deterministic, context-aware fake model for the evidence run.

    It parses the tick from the rendered context header and the agent from the ``AGENT a:<key>``
    line, so it returns a decision that is valid *for that agent's slice* — no ordering assumptions,
    no repaired turns. The action mix is deliberate: speech, a task lifecycle and movement.
    """

    def __init__(self) -> None:
        self.calls = 0
        self.actions: list[str] = []

    async def generate(self, messages, *, json_schema=None, seed=0, **kwargs):
        from socius_engine.inference import InferenceOutcome

        self.calls += 1
        text = str(messages[-1]["content"])
        tick = int(text.split("t=", 1)[1].split(" ", 1)[0]) if "t=" in text else 0
        agent = ""
        for line in text.splitlines():
            if line.startswith("AGENT a:"):
                agent = line.split("a:", 1)[1].split("|", 1)[0]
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

    @staticmethod
    def _action(agent: str, tick: int) -> dict:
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
        # Movement: Kael walks to the market and back (both locations are in his slice at depth 2).
        if agent == "kael" and tick == 2:
            return {"type": "MOVE_TO", "target_location_id": "l:karczma", "rationale": "wraca"}
        # Speech: only to agents that exist in the speaker's own ego slice.
        targets = {"kael": "a:barris", "barris": "a:kael"}
        if agent in targets and tick % 2 == 0:
            return {
                "type": "SPEAK_TO",
                "target_agent_id": targets[agent],
                "dialogue": "Dobry wieczór." if agent == "kael" else "Oddam, jak będę miał.",
                "rationale": "rozmawia",
            }
        return {"type": "WAIT", "duration_ticks": 1, "rationale": "obserwuje"}
