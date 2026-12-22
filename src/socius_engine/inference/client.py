"""Provider-agnostic HTTP inference client (System 1 / System 2), OpenAI-compatible.

The core is an API *client*, never an engine (D11). Structured output is negotiated against the
provider's probed capabilities and degrades ``json_schema`` -> ``grammar`` -> ``none``; content is
carried as ``response_format`` (OpenAI/vLLM) or a GBNF ``grammar`` (llama.cpp). Streaming (SSE)
measures time-to-first-token. Retries share one overall deadline (T1).
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import Awaitable, Callable, Mapping
from typing import Any

import httpx
from pydantic import ValidationError

from ..simulation import monotonic_ms
from .capabilities import CapabilityError, InferenceCapabilities, InferenceOutcome
from .errors import InferenceClientError, RetryableError

__all__ = ["InferenceClient", "is_loopback", "CANARY_JSON_SCHEMA", "CANARY_GRAMMAR"]

_CHAT_PATH = "/v1/chat/completions"
_LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1"}

# Canaries: the schema requires a field the model must echo; the grammar pins the exact literal.
CANARY_JSON_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {"canary": {"type": "string", "const": "ok"}},
    "required": ["canary"],
    "additionalProperties": False,
}
CANARY_GRAMMAR = 'root ::= "{\\"canary\\":\\"ok\\"}"'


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
        self._overall_deadline_ms = max(timeout_ms, ttft_deadline_ms * 2)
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
        """Generate using the best supported mode (T6: json_schema -> grammar -> none)."""
        if json_schema is not None and grammar is not None:
            raise ValueError("pass at most one of json_schema / grammar")

        caps = await self._capabilities()
        mode, json_schema, grammar = self._negotiate(caps, json_schema, grammar)
        return await self._raw_generate(
            messages,
            max_tokens=max_tokens,
            temperature=temperature,
            seed=seed,
            json_schema=json_schema,
            grammar=grammar,
            mode=mode,
        )

    def _negotiate(
        self,
        caps: InferenceCapabilities,
        json_schema: Mapping[str, Any] | None,
        grammar: str | None,
    ) -> tuple[str, Mapping[str, Any] | None, str | None]:
        """Degrade without changing intent (T6).

        A JSON schema cannot be faithfully converted to a GBNF grammar (and vice versa), so if the
        requested mode is unsupported we fall back to ``none`` and let the validator + repair loop
        enforce structure. Never substitute a canary/dummy constraint for the caller's intent.
        """
        if json_schema is not None:
            if caps.supports_json_schema:
                return "json_schema", json_schema, None
            if caps.supports_json_object:
                # JSON-object mode constrains only the shape; the validator enforces AgentDecision
                # and the repair loop covers the gap (X1-T3). Never substitute a canary constraint.
                return "json_object", None, None
            return "none", None, None
        if grammar is not None:
            return ("grammar", None, grammar) if caps.supports_grammar else ("none", None, None)
        return "none", None, None

    async def probe(self) -> InferenceCapabilities:
        """Evidence-based probe: reachability + content-verifying structured-output canaries."""
        provider = await self._detect_provider()
        supports_js = await self._canary_json_schema()
        supports_jo = await self._canary_json_object()
        # GBNF is a llama.cpp extension. OpenAI-compatible APIs silently ignore an unknown
        # ``grammar`` field, so a canary would be a false positive there: only llama.cpp is probed.
        supports_g = provider == "llama_cpp" and await self._canary_grammar()
        return InferenceCapabilities(
            provider=provider,
            model=self.model,
            supports_json_schema=supports_js,
            supports_json_object=supports_jo,
            supports_grammar=supports_g,
        )

    async def warmup(
        self,
        prompt: str,
        *,
        json_schema: Mapping[str, Any] | None = None,
        grammar: str | None = None,
        validator: Callable[[str], Any] | None = None,
    ) -> InferenceCapabilities:
        """Dry-run and *verify* (T3): JSON validity here, schema conformance via ``validator``."""
        if json_schema is not None and grammar is not None:
            raise ValueError("pass at most one of json_schema / grammar")

        caps = await self._capabilities()
        mode, js, gr = self._negotiate(caps, json_schema, grammar)
        outcome = await self._raw_generate(
            [{"role": "user", "content": prompt}],
            max_tokens=32,
            temperature=0.0,
            seed=self.seed,
            json_schema=js,
            grammar=gr,
            mode=mode,
        )
        if mode != "none":
            try:
                json.loads(outcome.content)
            except json.JSONDecodeError as exc:
                raise CapabilityError(f"warm-up returned non-JSON content: {exc}") from exc
            if validator is not None:
                try:
                    problem = validator(outcome.content)
                except (ValidationError, ValueError) as exc:  # raising-style validator
                    raise CapabilityError(f"warm-up output failed schema: {exc}") from exc
                if problem is not None:  # returning-style validator (validate_decision_json)
                    raise CapabilityError(f"warm-up output failed schema: {problem}")
        return caps.model_copy(update={"warmup_ttft_ms": outcome.ttft_ms})

    async def resolve_model_id(self) -> dict[str, str] | None:
        """Resolved provider-side identity for the configured model alias (GET /v1/models).

        The vendor can repoint an alias (``deepseek-flash``) between runs, so a sample without
        the resolved id is not comparable (D16-T2). Observability only: this must never raise and
        must never influence generation, probing or retries.
        """
        try:
            response = await self._client.get(f"{self.base_url}/v1/models", headers=self._headers())
            if response.status_code != 200:
                return None
            payload: Any = response.json()
        except Exception:
            return None

        entries = payload.get("data") if isinstance(payload, dict) else payload
        if not isinstance(entries, list):
            return None
        candidates: list[Mapping[str, Any]] = [
            entry
            for entry in entries
            if isinstance(entry, dict) and isinstance(entry.get("id"), str)
        ]
        if not candidates:
            return None

        chosen = self._match_model_entry(candidates)
        resolved = {"id": str(chosen["id"])}
        for field in ("name", "owned_by"):
            value = chosen.get(field)
            if isinstance(value, str):
                resolved[field] = value
        return resolved

    def _match_model_entry(self, candidates: list[Mapping[str, Any]]) -> Mapping[str, Any]:
        """Exact alias, then a renamed/derived alias, then the first servable entry."""
        for entry in candidates:
            if entry["id"] == self.model:
                return entry
        for entry in candidates:
            if str(entry["id"]).startswith(self.model):
                return entry
        alias = self.model.lower()
        for entry in candidates:
            name = entry.get("name")
            if isinstance(name, str) and alias in name.lower():
                return entry
        return candidates[0]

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
        mode: str = "none",
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": [dict(m) for m in messages],
            "temperature": temperature,
            "stream": True,
        }
        if seed is not None:
            # Providers accept seeds in [0, 2^63) (llama.cpp: 32-bit); our derived seeds are
            # 64-bit, so mask to the portable range. Deterministic, just narrower.
            payload["seed"] = int(seed) & ((1 << 63) - 1)
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens
        if mode == "json_object":
            payload["response_format"] = {"type": "json_object"}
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
            response = await self._client.get(f"{self.base_url}/health", headers=self._headers())
            if response.status_code == 200:
                return "llama_cpp"
        except httpx.HTTPError:
            pass
        try:
            response = await self._client.get(f"{self.base_url}/v1/models", headers=self._headers())
            if response.status_code == 200:
                return "openai_compatible"
        except httpx.HTTPError:
            pass
        raise CapabilityError(f"no inference endpoint reachable at {self.base_url}")

    async def _canary_json_schema(self) -> bool:
        """True only if the provider emits JSON that conforms to the canary schema (T4)."""
        try:
            outcome = await self._raw_generate(
                [
                    {
                        "role": "user",
                        "content": 'Return JSON with exactly one key "canary" set to "ok".',
                    }
                ],
                max_tokens=32,
                temperature=0.0,
                seed=self.seed,
                json_schema=CANARY_JSON_SCHEMA,
                grammar=None,
                mode="json_schema",
            )
            data = json.loads(outcome.content)
            return isinstance(data, dict) and data.get("canary") == "ok"
        except Exception:
            return False

    async def _canary_json_object(self) -> bool:
        """True if the provider accepts ``response_format={"type":"json_object"}`` (X1-T3)."""
        try:
            outcome = await self._raw_generate(
                [
                    {
                        "role": "user",
                        "content": 'Return JSON with exactly one key "canary" set to "ok".',
                    }
                ],
                max_tokens=32,
                temperature=0.0,
                seed=self.seed,
                json_schema=None,
                grammar=None,
                mode="json_object",
            )
            data = json.loads(outcome.content)
            return isinstance(data, dict) and bool(data)
        except Exception:
            return False

    async def _canary_grammar(self) -> bool:
        """True only if the provider honours a grammar and emits the exact literal (T4)."""
        try:
            outcome = await self._raw_generate(
                [
                    {
                        "role": "user",
                        "content": 'Return the JSON literal {"canary":"ok"} and nothing else.',
                    }
                ],
                max_tokens=32,
                temperature=0.0,
                seed=self.seed,
                json_schema=None,
                grammar=CANARY_GRAMMAR,
                mode="grammar",
            )
            return outcome.content.strip() == '{"canary":"ok"}'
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
        mode: str,
    ) -> InferenceOutcome:
        payload = self._payload(
            messages,
            max_tokens=max_tokens,
            temperature=temperature,
            seed=seed,
            json_schema=json_schema,
            grammar=grammar,
            mode=mode,
        )
        # One overall deadline across all attempts: retries share, they do not multiply it (T1).
        overall_started = self._clock()
        last_cause: BaseException | None = None
        attempt = 1
        while True:
            remaining = self._overall_deadline_ms - (self._clock() - overall_started)
            try:
                if remaining <= 0:
                    raise RetryableError("overall deadline exceeded")
                (
                    content,
                    ttft_ms,
                    finish_reason,
                    completion_tokens,
                    prompt_tokens,
                    total_tokens,
                ) = await self._stream_once(payload, remaining)
                return InferenceOutcome(
                    content=content,
                    attempts=attempt,
                    ttft_ms=ttft_ms,
                    mode=mode,
                    finish_reason=finish_reason,
                    completion_tokens=completion_tokens,
                    prompt_tokens=prompt_tokens,
                    total_tokens=total_tokens,
                )
            except RetryableError as exc:
                last_cause = exc
                if attempt > self._max_retries:
                    break
                wait_ms = self._backoff(attempt)
                if self._clock() - overall_started + wait_ms >= self._overall_deadline_ms:
                    break
                await self._sleep(wait_ms / 1000.0)
                attempt += 1

        raise InferenceClientError(
            f"inference failed after {attempt} attempts", attempts=attempt, cause=last_cause
        )

    def _backoff(self, attempt: int) -> int:
        base = 100 if attempt == 1 else 300
        return base + (self.seed % 7)

    async def _stream_once(
        self, payload: dict[str, Any], remaining_ms: int
    ) -> tuple[str, int | None, str | None, int | None, int | None, int | None]:
        """Three-phase budget (T1).

        1. connect + send + response headers -- bounded by the TTFT budget, so a server that
           delays headers is a TTFT miss too (not just a slow body);
        2. first content chunk -- bounded by what is left of the TTFT budget;
        3. the rest of the stream -- bounded by the attempt's remaining budget, so a fast first
           token with a slow tail still completes.
        """
        ttft_budget = min(self._ttft_deadline_ms, remaining_ms)
        started = self._clock()
        ttft_ms: int | None = None
        finish_reason: str | None = None
        completion_tokens: int | None = None
        prompt_tokens: int | None = None
        total_tokens: int | None = None
        parts: list[str] = []

        request = self._client.build_request(
            "POST", f"{self.base_url}{_CHAT_PATH}", json=payload, headers=self._headers()
        )
        response: httpx.Response | None = None
        try:
            # Phase 1: connect + headers.
            try:
                response = await asyncio.wait_for(
                    self._client.send(request, stream=True), timeout=ttft_budget / 1000.0
                )
            except TimeoutError as exc:
                raise RetryableError("response-header deadline exceeded") from exc

            if response.status_code == 429 or response.status_code >= 500:
                await response.aread()
                raise RetryableError(f"retryable HTTP {response.status_code}")
            if response.status_code >= 400:
                await response.aread()
                raise InferenceClientError(f"HTTP {response.status_code}", attempts=1, cause=None)

            iterator = response.aiter_lines().__aiter__()
            while True:
                elapsed = self._clock() - started
                budget_left = remaining_ms - elapsed
                if budget_left <= 0:
                    raise RetryableError("attempt budget exhausted")

                # Phase 2 (first token) vs phase 3 (tail) differ only in the budget used.
                if ttft_ms is None:
                    wait_ms = min(ttft_budget - elapsed, budget_left)
                    if wait_ms <= 0:
                        raise RetryableError("ttft deadline exceeded")
                else:
                    wait_ms = budget_left

                try:
                    line = await asyncio.wait_for(iterator.__anext__(), timeout=wait_ms / 1000.0)
                except StopAsyncIteration:
                    break
                except TimeoutError as exc:
                    message = "ttft deadline exceeded" if ttft_ms is None else "stream stalled"
                    raise RetryableError(message) from exc

                if not line.startswith("data:"):
                    continue
                token = line[5:].strip()
                if token == "[DONE]":
                    break
                try:
                    chunk = json.loads(token)
                except json.JSONDecodeError:
                    continue
                # Usage may arrive on a chunk without choices (streaming providers vary); read it
                # independently so a tail-only usage frame is not dropped (D20-T2).
                usage = chunk.get("usage")
                if isinstance(usage, dict):
                    reported = usage.get("completion_tokens")
                    if isinstance(reported, int):
                        completion_tokens = reported
                    reported_prompt = usage.get("prompt_tokens")
                    if isinstance(reported_prompt, int):
                        prompt_tokens = reported_prompt
                    reported_total = usage.get("total_tokens")
                    if isinstance(reported_total, int):
                        total_tokens = reported_total
                choices = chunk.get("choices") or []
                if not choices:
                    continue
                choice = choices[0]
                reason = choice.get("finish_reason")
                if isinstance(reason, str) and reason:
                    # D20-T2: the provider's stop reason is what distinguishes a token-budget cut
                    # (``length``) from a model formatting failure (``stop``); it must reach the
                    # trace, not be discarded while only the content is read.
                    finish_reason = reason
                delta = (choice.get("delta") or {}).get("content", "")
                if delta:
                    if ttft_ms is None:
                        ttft_ms = self._clock() - started
                    parts.append(delta)
        except (
            httpx.TimeoutException,
            httpx.ConnectError,
            httpx.ReadError,
            httpx.RemoteProtocolError,
        ) as exc:
            raise RetryableError(type(exc).__name__) from exc
        finally:
            if response is not None:
                await response.aclose()

        if not parts:
            raise RetryableError("empty response")
        return (
            "".join(parts),
            ttft_ms,
            finish_reason,
            completion_tokens,
            prompt_tokens,
            total_tokens,
        )
