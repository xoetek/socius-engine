"""Deterministic mock inference backend for the public API (``socius run --mock`` parity).

The implementation lives here so both the CLI and the embedding API share one backend without a
circular import (the CLI imports from ``socius_engine.api.mock``).
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from typing import Any

from ..domain.prompts_pl import (
    MOCK_DIALOGUE_GREETING,
    MOCK_RATIONALE_GREET,
    MOCK_RATIONALE_WAIT,
)
from ..inference import InferenceOutcome, MockInference

__all__ = ["AgentMockInference"]


class AgentMockInference(MockInference):
    """Order-independent deterministic backend for ``socius run --mock``.

    The agent key is parsed from the rendered ``AGENT a:<key> (<Name>)|`` context line (with the
    bare ``AGENT a:<key>|`` fallback; the same convention as
    ``simulation.scripted_inference.ScriptedInference``), so each agent always gets
    the same decision regardless of call order: serial and batched CLI mock runs therefore commit
    identical actions. The action mix keeps the original CLI fixture semantics: even fixture index
    WAITs, odd fixture index SPEAK_TOs the first fixture agent (never itself).
    """

    def __init__(self, agents: Sequence[str]) -> None:
        super().__init__()
        self._agents = list(agents)
        first = self._agents[0] if self._agents else None
        self._decisions: dict[str, str] = {}
        for index, agent in enumerate(self._agents):
            self._decisions[agent] = self._decision(agent, index, first)

    async def generate(
        self,
        messages: Sequence[Mapping[str, str]],
        *,
        max_tokens: int | None = None,
        temperature: float = 0.0,
        seed: int | None = None,
        json_schema: Mapping[str, Any] | None = None,
        grammar: str | None = None,
    ) -> InferenceOutcome:
        del max_tokens, temperature, seed, json_schema, grammar
        agent = self._agent_key(messages)
        content = self._decisions.get(agent)
        if content is None:
            content = json.dumps(self._wait_payload(agent), ensure_ascii=False)
        return InferenceOutcome(content=content, attempts=1)

    @staticmethod
    def _agent_key(messages: Sequence[Mapping[str, str]]) -> str:
        for message in reversed(messages):
            content = str(message.get("content", ""))
            for line in content.splitlines():
                if line.startswith("AGENT a:"):
                    # D73-T1: optional `` (<Name>)`` annotation before the first field separator;
                    # the key ends at the first space or ``|`` after ``a:``.
                    raw = line.split("a:", 1)[1]
                    return raw.split(" ", 1)[0].split("|", 1)[0]
        return ""

    @staticmethod
    def _wait_payload(agent: str) -> dict[str, Any]:
        return {
            "schema_version": "1.0",
            "decision_id": "00000000-0000-4000-8000-000000000000",
            "session_id": "run",
            "tick_id": 0,
            "agent_id": agent,
            "context_id": "00000000-0000-4000-8000-000000000000",
            "action": {
                "type": "WAIT",
                "duration_ticks": 1,
                "rationale": MOCK_RATIONALE_WAIT,
            },
            "rationale": MOCK_RATIONALE_WAIT,
        }

    @classmethod
    def _decision(cls, agent: str, index: int, first: str | None) -> str:
        if index % 2 == 1 and first is not None and first != agent:
            payload: dict[str, Any] = {
                "schema_version": "1.0",
                "decision_id": "00000000-0000-4000-8000-000000000000",
                "session_id": "run",
                "tick_id": 0,
                "agent_id": agent,
                "context_id": "00000000-0000-4000-8000-000000000000",
                "action": {
                    "type": "SPEAK_TO",
                    "target_agent_id": f"a:{first}",
                    "dialogue": MOCK_DIALOGUE_GREETING,
                    "rationale": MOCK_RATIONALE_GREET,
                },
                "dialogue": MOCK_DIALOGUE_GREETING,
                "rationale": MOCK_RATIONALE_GREET,
            }
        else:
            payload = cls._wait_payload(agent)
        return json.dumps(payload, ensure_ascii=False)
