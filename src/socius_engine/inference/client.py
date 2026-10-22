"""Provider-agnostic HTTP inference client (System 1 / System 2), OpenAI-compatible.

The core is an API *client*, never an engine (D11): it speaks one wire contract and adapts the
structured-output mechanism to the provider — ``response_format`` json_schema (OpenAI/vLLM) or a
GBNF ``grammar`` (llama.cpp). A capability probe detects what the endpoint supports; a warm-up
dry-run verifies it and records TTFT.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import httpx

from ..simulation import monotonic_ms
from .capabilities import CapabilityError, InferenceCapabilities

__all__ = ["InferenceClient"]

_CHAT_PATH = "/v1/chat/completions"


class InferenceClient:
    def __init__(
        self,
        base_url: str,
        model: str,
        *,
        api_key: str | None = None,
        timeout_ms: int = 5000,
        max_retries: int = 2,
        seed: int = 42,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = api_key
        self.seed = seed
        self._client = httpx.AsyncClient(
            timeout=timeout_ms / 1000,
            transport=transport,
            limits=httpx.Limits(max_connections=16, max_keepalive_connections=8),
        )
        self._max_retries = max_retries

    async def close(self) -> None:
        await self._client.aclose()

    async def __aenter__(self) -> InferenceClient:
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.close()

    async def generate(
        self,
        messages: list[Mapping[str, str]],
        *,
        max_tokens: int | None = None,
        temperature: float = 0.0,
        seed: int | None = None,
        json_schema: Mapping[str, Any] | None = None,
        grammar: str | None = None,
    ) -> str:
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": list(messages),
            "temperature": temperature,
        }
        if seed is not None:
            payload["seed"] = seed
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens
        if json_schema is not None:
            payload["response_format"] = {
                "type": "json_schema",
                "json_schema": {"name": "decision", "schema": dict(json_schema), "strict": True},
            }
        if grammar is not None:
            payload["grammar"] = grammar  # llama.cpp GBNF

        headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
        response = await self._client.post(
            f"{self.base_url}{_CHAT_PATH}", json=payload, headers=headers
        )
        response.raise_for_status()
        data = response.json()
        return str(data["choices"][0]["message"]["content"])

    async def probe(self) -> InferenceCapabilities:
        """Detect reachability and structured-output support (best-effort, no side effects)."""
        caps = InferenceCapabilities(model=self.model)

        # OpenAI-compatible: GET /v1/models
        try:
            response = await self._client.get(f"{self.base_url}/v1/models")
            if response.status_code == 200:
                caps = caps.model_copy(
                    update={"provider": "openai_compatible", "supports_json_schema": True}
                )
        except httpx.HTTPError:
            pass

        # llama.cpp: GET /health and /props
        try:
            response = await self._client.get(f"{self.base_url}/health")
            if response.status_code == 200:
                caps = caps.model_copy(update={"provider": "llama_cpp", "supports_grammar": True})
        except httpx.HTTPError:
            pass

        if caps.provider == "unknown":
            raise CapabilityError(f"no inference endpoint reachable at {self.base_url}")
        return caps

    async def warmup(
        self,
        prompt: str,
        *,
        json_schema: Mapping[str, Any] | None = None,
        grammar: str | None = None,
    ) -> InferenceCapabilities:
        """One dry-run generation; verifies structured output and records TTFT (B §1.4)."""
        caps = await self.probe()
        if json_schema is not None and not caps.supports_json_schema:
            raise CapabilityError(
                f"provider {caps.provider} does not advertise json_schema support"
            )
        if grammar is not None and not caps.supports_grammar:
            raise CapabilityError(f"provider {caps.provider} does not advertise grammar support")

        started = monotonic_ms()
        await self.generate(
            [{"role": "user", "content": prompt}],
            max_tokens=1,
            seed=self.seed,
            json_schema=json_schema,
            grammar=grammar,
        )
        return caps.model_copy(update={"warmup_ttft_ms": monotonic_ms() - started})
