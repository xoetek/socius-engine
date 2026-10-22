"""Deterministic mock inference backend (recorded fixtures, B §7)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .capabilities import InferenceCapabilities, InferenceOutcome

__all__ = ["MockInference"]


class MockInference:
    """Implements the client surface with scripted responses; no network, no model."""

    def __init__(
        self,
        responses: list[str] | None = None,
        *,
        capabilities: InferenceCapabilities | None = None,
    ) -> None:
        self._responses = list(responses or [])
        self._capabilities = capabilities or InferenceCapabilities(
            provider="mock", supports_json_schema=True, supports_grammar=True
        )

    async def generate(
        self,
        messages: list[Mapping[str, str]],
        *,
        max_tokens: int | None = None,
        temperature: float = 0.0,
        seed: int | None = None,
        json_schema: Mapping[str, Any] | None = None,
        grammar: str | None = None,
    ) -> InferenceOutcome:
        content = self._responses.pop(0) if self._responses else "{}"
        return InferenceOutcome(content=content, attempts=1, ttft_ms=1)

    async def probe(self) -> InferenceCapabilities:
        return self._capabilities

    async def warmup(
        self,
        prompt: str,
        *,
        json_schema: Mapping[str, Any] | None = None,
        grammar: str | None = None,
    ) -> InferenceCapabilities:
        return self._capabilities.model_copy(update={"warmup_ttft_ms": 1})
