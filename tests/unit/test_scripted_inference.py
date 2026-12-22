"""D20-T4 fixture: the scripted model's dialogue must be deterministic *and* non-degenerate.

``ScriptedInference`` used to repeat one line per agent forever. That made the deterministic
benchmark/evidence fixture degenerate by construction, so the repeat gate in
``orchestrator/turn.py`` degraded mock runs for a line the harness itself kept repeating. The gate
must stay as it is; the fixture cycles instead. These tests pin both halves: the cycle is varied
enough that the gate cannot block it, and it is fully reproducible across instances.
"""

from __future__ import annotations

import json
from difflib import SequenceMatcher
from itertools import pairwise

import pytest

from socius_engine.orchestrator.turn import DIALOGUE_SIMILARITY_THRESHOLD, normalise_dialogue
from socius_engine.simulation.scripted_inference import ScriptedInference

# The first spoken line per agent is the historical fixture text; tracked excerpts depend on it.
FIRST_LINE = {"kael": "Dobry wieczór.", "barris": "Oddam, jak będę miał."}


def _message(agent: str, tick: int) -> list[dict[str, str]]:
    """The minimal slice of a rendered context that the scripted model parses."""
    return [{"role": "user", "content": f"t={tick} kontekst\nAGENT a:{agent}|ego\n"}]


async def _dialogue_sequence(agent: str, calls: int = 8) -> list[str]:
    """``calls`` consecutive SPEAK_TO lines for ``agent`` at the even ticks it speaks on."""
    model = ScriptedInference()
    lines: list[str] = []
    tick = 0
    while len(lines) < calls:
        outcome = await model.generate(_message(agent, tick))
        payload = json.loads(outcome.content)
        assert payload["agent_id"] == agent
        action = payload["action"]
        if action["type"] == "SPEAK_TO":
            lines.append(action["dialogue"])
        tick += 2
    return lines


@pytest.mark.parametrize("agent", ["kael", "barris"])
async def test_scripted_inference_varies_its_dialogue_deterministically(agent: str) -> None:
    """The fixture speaks a cycle, not one line: the repeat gate must not degrade a mock run."""
    lines = await _dialogue_sequence(agent)
    assert len(lines) == 8
    assert lines[0] == FIRST_LINE[agent]
    assert len({normalise_dialogue(line) for line in lines}) >= 4

    # At these ticks each line is the agent's previous accepted utterance and the gate window
    # (18 ticks, D50/D21-a) always applies, so every consecutive pair is exactly what the gate
    # compares.
    for previous, current in pairwise(lines):
        assert normalise_dialogue(previous) != normalise_dialogue(current)
        ratio = SequenceMatcher(
            None, normalise_dialogue(previous), normalise_dialogue(current)
        ).ratio()
        assert ratio < DIALOGUE_SIMILARITY_THRESHOLD

    # The fixture speaks human lines, not engine vocabulary.
    for line in lines:
        assert "tick" not in line.lower()
        assert "rationale" not in line.lower()
        assert "action" not in line.lower()


async def test_scripted_inference_sequence_is_reproducible() -> None:
    """Two fresh instances (no shared state) emit byte-identical outputs for the same calls."""

    async def drive(model: ScriptedInference) -> list[str]:
        outputs: list[str] = []
        for tick in range(12):
            for agent in ("kael", "barris", "marta"):
                outcome = await model.generate(_message(agent, tick))
                outputs.append(outcome.content)
        return outputs

    assert await drive(ScriptedInference()) == await drive(ScriptedInference())
