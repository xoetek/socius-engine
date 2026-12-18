"""D25-T4 — opt-in capture of the **assembled prompt**, so a probe can exist later (D26).

`--capture-prompts` in ``benchmarks/harness/ab_external.py`` wraps the inference client in this recorder and
persists one JSONL record per provider call to a sidecar next to the trace (``prompts.jsonl``),
mirroring ``--capture-rejections``.

Three properties are deliberate:

* **Nothing enters the trace.** The recorder lives in ``benchmarks/harness/``, the trace is written by
  ``telemetry``, and no ``TickReport`` field carries prompt text — so ``deterministic_digest()``,
  the tick digest and replay verification cannot see the capture at all (D25-A7).
* **Nothing enters ``summary.json``.** The summary records only the boolean flag.
* **The sidecar is gitignored by policy.** It sits under the arm directory, where ``.gitignore``
  keeps every non-``.json``/``.csv`` file out of the tree (``tests/unit/test_d25_measurement.py``
  checks that with ``git check-ignore``).

The tick/agent attribution does not need a hook in ``src``: the System 1 call is seeded with
``derive_seed(session_seed, tick, agent_id)`` and the narrator call is seeded with its tick, so the
recorder can invert the seed it is handed. A call whose seed is not in the map is still recorded,
with ``tick``/``agent_id`` left ``None`` — never guessed.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from socius_engine.simulation.rng import derive_seed

__all__ = ["CapturingInference", "PromptCapture"]


def _messages_hash(messages: list[dict[str, str]]) -> str:
    """Stable hash of the assembled messages, so two calls can be compared without the text."""
    payload = json.dumps(messages, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


class PromptCapture:
    """Writes one JSONL record per provider call to ``path`` (opened once, flushed per record)."""

    def __init__(
        self,
        path: Path,
        *,
        session_id: str,
        session_seed: int,
        ticks: int,
        agents: list[str] | tuple[str, ...],
    ) -> None:
        self.path = path
        self.session_id = session_id
        self.records = 0
        # seed -> (tick, agent) for the System 1 calls; identical to the derivation the turn path
        # uses, so attribution is exact and needs no change under ``src/``.
        self._seed_index: dict[int, tuple[int, str]] = {
            derive_seed(session_seed, tick, agent): (tick, agent)
            for tick in range(ticks)
            for agent in agents
        }
        path.parent.mkdir(parents=True, exist_ok=True)
        self._handle = path.open("w", encoding="utf-8")

    def wrap(self, model: Any, *, role: str) -> CapturingInference:
        """A pass-through proxy that records each ``generate`` call for ``model``."""
        return CapturingInference(model, self, role)

    def record(
        self,
        role: str,
        messages: list[dict[str, str]],
        *,
        seed: int | None,
        max_tokens: int | None,
        temperature: float | None,
        structured: str,
    ) -> None:
        tick: int | None = None
        agent_id: str | None = None
        if seed is not None:
            if role == "s1":
                tick, agent_id = self._seed_index.get(seed, (None, None))  # type: ignore[assignment]
            else:
                tick = seed if 0 <= seed < 10_000 else None
        entry = {
            "session_id": self.session_id,
            "role": role,
            "call_index": self.records,
            "tick": tick,
            "agent_id": agent_id,
            "seed": seed,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "structured_output": structured,
            "messages_sha256": _messages_hash(messages),
            "messages": messages,
        }
        self._handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
        self._handle.flush()
        self.records += 1

    def close(self) -> None:
        if not self._handle.closed:
            self._handle.close()


class CapturingInference:
    """Transparent proxy: every attribute except ``generate`` is delegated to the real client."""

    def __init__(self, inner: Any, capture: PromptCapture, role: str) -> None:
        self._inner = inner
        self._capture = capture
        self._role = role

    def __getattr__(self, name: str) -> Any:
        return getattr(self._inner, name)

    async def generate(
        self,
        messages: list[dict[str, str]],
        *,
        max_tokens: int | None = None,
        temperature: float = 0.0,
        seed: int | None = None,
        json_schema: Any | None = None,
        grammar: str | None = None,
    ) -> Any:
        structured = "json_schema" if json_schema is not None else "grammar" if grammar else "none"
        # Record before the call: a call that raises is still a prompt that was sent.
        self._capture.record(
            self._role,
            [dict(message) for message in messages],
            seed=seed,
            max_tokens=max_tokens,
            temperature=temperature,
            structured=structured,
        )
        return await self._inner.generate(
            messages,
            max_tokens=max_tokens,
            temperature=temperature,
            seed=seed,
            json_schema=json_schema,
            grammar=grammar,
        )
