"""Provider-agnostic HTTP inference client (System 1 / System 2), OpenAI-compatible.

The core is an API *client*, never an engine (D11). Structured output is negotiated against the
provider's probed capabilities and carried as ``response_format`` json_schema (OpenAI/vLLM) or a
GBNF ``grammar`` (llama.cpp). Streaming (SSE) measures time-to-first-token; retries follow a
bounded, jittered policy (T1).
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import Awaitable, Callable, Mapping
from typing import Any

import httpx

from ..simulation import monotonic_ms
from .capabilities import CapabilityError, InferenceCapabilities, InferenceOutcome
from .errors import InferenceClientError, RetryableError

__all__ = ["InferenceClient", "is_loopback"]

_CHAT_PATH = "/v1/chat/completions"
_LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1"}


def is_loopback(base_url: str) -> bool:
    try:
        return httpx.URL(base_url).host in _LOOPBACK_HOSTS
    except Exception:
        return False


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
        ttft_deadline_ms: int = 1500,
        allow_remote: bool = False,
        capabilities: InferenceCapabilities | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
        clock: Callable[[], int] = monotonic_ms,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        if not allow_remote and not is_loopback(base_url):
            raise ValueError(
                f"allow_remote=False (settings.allow_remote) but base_url is not loopback: {base_url}"
            )

        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = api_key
        self.seed = seed
        self._max_retries = max_retries
        self._ttft_deadline_ms = ttft_deadline_ms
        self._caps = capabilities
        self._clock = clock
        self._sleep = sleep
        self._client = httpx.AsyncClient(
            timeout=timeout_ms / 1000,
            transport=transport,
            limits=httpx.Limits(max_connections=16, max_keepalive_connections=8),
        )

    async def close(self) -> None:
        await self._client.aclose()

    async def __aenter__(self) -> InferenceClient:
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.close()

    # -- public API ------------------------------------------------------------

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
        """Generate, negotiating exactly one structured-output mode (T6)."""
        if json_schema is not None and grammar is not None:
            raise ValueError("pass at most one of json_schema / grammar")

        caps = await self._capabilities()
        if json_schema is not None and not caps.supports_json_schema:
            raise CapabilityError(f"provider {caps.provider} does not support json_schema")
        if grammar is not None and not caps.supports_grammar:
            raise CapabilityError(f"provider {caps.provider} does not support grammar")

        return await self._raw_generate(
            messages,
            max_tokens=max_tokens,
            temperature=temperature,
            seed=seed,
            json_schema=json_schema,
            grammar=grammar,
        )

    async def probe(self) -> InferenceCapabilities:
        """Evidence-based capability probe: endpoint reachability + structured-output canaries."""
        provider = await self._detect_provider()
        supports_js = await self._canary_json_schema()
        supports_g = await self._canary_grammar()
        return InferenceCapabilities(
            provider=provider,
            model=self.model,
            supports_json_schema=supports_js,
            supports_grammar=supports_g,
        )

    async def warmup(
        self,
        prompt: str,
        *,
        json_schema: Mapping[str, Any] | None = None,
        grammar: str | None = None,
    ) -> InferenceCapabilities:
        """Dry-run and *verify*: parse the response against the requested structured mode (T3)."""
        if json_schema is not None and grammar is not None:
            raise ValueError("pass at most one of json_schema / grammar")

        caps = await self.probe()
        if json_schema is not None and not caps.supports_json_schema:
            raise CapabilityError(f"provider {caps.provider} does not support json_schema")
        if grammar is not None and not caps.supports_grammar:
            raise CapabilityError(f"provider {caps.provider} does not support grammar")

        outcome = await self._raw_generate(
            [{"role": "user", "content": prompt}],
            max_tokens=1,
            temperature=0.0,
            seed=self.seed,
            json_schema=json_schema,
            grammar=grammar,
        )
        if json_schema is not None or grammar is not None:
            try:
                json.loads(outcome.content)
            except json.JSONDecodeError as exc:
                raise CapabilityError(f"warm-up returned non-JSON content: {exc}") from exc
        return caps.model_copy(update={"warmup_ttft_ms": outcome.ttft_ms})

    # -- internals -------------------------------------------------------------

    async def _capabilities(self) -> InferenceCapabilities:
        if self._caps is None:
            self._caps = await self.probe()
        return self._caps

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}

    def _payload(
        self,
        messages: list[Mapping[str, str]],
        *,
        max_tokens: int | None,
        temperature: float,
        seed: int | None,
        json_schema: Mapping[str, Any] | None,
        grammar: str | None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": [dict(m) for m in messages],
            "temperature": temperature,
            "stream": True,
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
            payload["grammar"] = grammar
        return payload

    async def _detect_provider(self) -> str:
        try:
            response = await self._client.get(f"{self.base_url}/health")
            if response.status_code == 200:
                return "llama_cpp"
        except httpx.HTTPError:
            pass
        try:
            response = await self._client.get(f"{self.base_url}/v1/models")
            if response.status_code == 200:
                return "openai_compatible"
        except httpx.HTTPError:
            pass
        raise CapabilityError(f"no inference endpoint reachable at {self.base_url}")

    async def _canary_json_schema(self) -> bool:
        try:
            outcome = await self._raw_generate(
                [{"role": "user", "content": "{}"}],
                max_tokens=1,
                temperature=0.0,
                seed=self.seed,
                json_schema={"type": "object"},
                grammar=None,
            )
            json.loads(outcome.content)
            return True
        except Exception:
            return False

    async def _canary_grammar(self) -> bool:
        try:
            await self._raw_generate(
                [{"role": "user", "content": "{}"}],
                max_tokens=1,
                temperature=0.0,
                seed=self.seed,
                json_schema=None,
                grammar='root ::= "{}"',
            )
            return True
        except Exception:
            return False

    async def _raw_generate(
        self,
        messages: list[Mapping[str, str]],
        *,
        max_tokens: int | None,
        temperature: float,
        seed: int | None,
        json_schema: Mapping[str, Any] | None,
        grammar: str | None,
    ) -> InferenceOutcome:
        payload = self._payload(
            messages,
            max_tokens=max_tokens,
            temperature=temperature,
            seed=seed,
            json_schema=json_schema,
            grammar=grammar,
        )
        last_cause: BaseException | None = None
        attempt = 1
        while True:
            try:
                content, ttft_ms = await self._stream_once(payload)
                return InferenceOutcome(content=content, attempts=attempt, ttft_ms=ttft_ms)
            except RetryableError as exc:
                last_cause = exc
                if attempt > self._max_retries:
                    break
                await self._sleep(self._backoff(attempt))
                attempt += 1

        raise InferenceClientError(
            f"inference failed after {attempt} attempts", attempts=attempt, cause=last_cause
        )

    def _backoff(self, attempt: int) -> float:
        base = 0.1 if attempt == 1 else 0.3
        jitter = (self.seed % 7) / 100.0
        return base + jitter

    async def _stream_once(self, payload: dict[str, Any]) -> tuple[str, int | None]:
        started = self._clock()
        ttft_ms: int | None = None
        parts: list[str] = []

        try:
            async with self._client.stream(
                "POST", f"{self.base_url}{_CHAT_PATH}", json=payload, headers=self._headers()
            ) as response:
                if response.status_code == 429 or response.status_code >= 500:
                    await response.aread()
                    raise RetryableError(f"retryable HTTP {response.status_code}")
                if response.status_code >= 400:
                    await response.aread()
                    raise InferenceClientError(
                        f"HTTP {response.status_code}", attempts=1, cause=None
                    )

                async for line in response.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    token = line[5:].strip()
                    if token == "[DONE]":
                        break
                    try:
                        chunk = json.loads(token)
                        delta = chunk["choices"][0]["delta"].get("content", "")
                    except (json.JSONDecodeError, KeyError, IndexError):
                        continue
                    if delta:
                        if ttft_ms is None:
                            ttft_ms = self._clock() - started
                            if ttft_ms > self._ttft_deadline_ms:
                                raise RetryableError("ttft deadline exceeded")
                        parts.append(delta)
        except (httpx.TimeoutException, httpx.ConnectError, httpx.ReadError) as exc:
            raise RetryableError(type(exc).__name__) from exc

        if not parts:
            raise RetryableError("empty response")
        return "".join(parts), ttft_ms
