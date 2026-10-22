"""Inference client: retry/timeout, TTFT streaming, warm-up verify, probe, allow_remote, modes.

Covers next-gate M4 tasks T1–T6. No real sleep: the clock and sleep are injected.
"""

from __future__ import annotations

import asyncio
import hashlib
import json

import httpx
import pytest

from socius_engine.inference import (
    CapabilityError,
    InferenceCapabilities,
    InferenceClient,
    InferenceClientError,
    InferenceOutcome,
    MockInference,
    grammar_hash,
    is_loopback,
    load_grammar,
)

_JS = InferenceCapabilities(provider="openai_compatible", supports_json_schema=True)
_GRAMMAR = InferenceCapabilities(provider="llama_cpp", supports_grammar=True)
_NONE = InferenceCapabilities(provider="openai_compatible")


def sse(*chunks: str) -> str:
    lines = [
        'data: {"choices":[{"delta":{"content":' + json.dumps(c) + '},"index":0}]}' for c in chunks
    ]
    lines.append("data: [DONE]")
    return "\n\n".join(lines) + "\n\n"


def client(
    handler,
    *,
    capabilities: InferenceCapabilities | None = None,
    max_retries: int = 2,
    ttft_deadline_ms: int = 1500,
    clock=None,
    sleep=None,
    allow_remote: bool = False,
    base_url: str = "http://localhost:8080",
):
    return InferenceClient(
        base_url,
        "sys1",
        capabilities=capabilities,
        max_retries=max_retries,
        ttft_deadline_ms=ttft_deadline_ms,
        allow_remote=allow_remote,
        transport=httpx.MockTransport(handler),
        clock=clock or (lambda: 0),
        sleep=sleep or (lambda s: asyncio.sleep(0)),
    )


# --- T1: retry + timeout -----------------------------------------------------


async def test_retry_success_after_503():
    slept: list[float] = []
    calls = {"n": 0}

    async def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] == 1:
            return httpx.Response(503)
        return httpx.Response(200, text=sse("ok"))

    c = client(handler, capabilities=_JS, sleep=lambda s: (slept.append(s), asyncio.sleep(0))[1])
    outcome = await c.generate([{"role": "user", "content": "hi"}])
    assert outcome.content == "ok"
    assert outcome.attempts == 2
    assert len(slept) == 1 and abs(slept[0] - 0.1) < 0.01


async def test_retry_gives_up_after_max_retries():
    slept: list[float] = []

    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503)

    c = client(
        handler,
        capabilities=_JS,
        max_retries=2,
        sleep=lambda s: (slept.append(s), asyncio.sleep(0))[1],
    )
    with pytest.raises(InferenceClientError) as exc:
        await c.generate([{"role": "user", "content": "hi"}])
    assert exc.value.attempts == 3
    assert len(slept) == 2


async def test_no_retry_on_400():
    calls = {"n": 0}

    async def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        return httpx.Response(400)

    c = client(handler, capabilities=_JS)
    with pytest.raises(InferenceClientError):
        await c.generate([{"role": "user", "content": "hi"}])
    assert calls["n"] == 1  # no retry on validation/grammar-compile 4xx


async def test_timeout_retries_then_succeeds():
    calls = {"n": 0}

    async def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] == 1:
            raise httpx.ReadTimeout("t")
        return httpx.Response(200, text=sse("ok"))

    c = client(handler, capabilities=_JS)
    outcome = await c.generate([{"role": "user", "content": "hi"}])
    assert outcome.content == "ok" and outcome.attempts == 2


async def test_ttft_deadline_exceeded_retries():
    calls = {"n": 0}
    times = iter([0, 2000, 0, 10])

    async def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        return httpx.Response(200, text=sse("ok"))

    c = client(handler, capabilities=_JS, ttft_deadline_ms=1500, clock=lambda: next(times))
    outcome = await c.generate([{"role": "user", "content": "hi"}])
    assert outcome.attempts == 2 and calls["n"] == 2


# --- T2: TTFT is first-chunk, not total --------------------------------------


async def test_ttft_is_first_content_chunk():
    times = iter([100, 142, 500])  # started=100, first delta at 142 -> ttft=42

    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text=sse("a", "b"))

    c = client(handler, capabilities=_JS, clock=lambda: next(times))
    outcome = await c.generate([{"role": "user", "content": "hi"}])
    assert outcome.ttft_ms == 42
    assert outcome.content == "ab"


# --- T3: warm-up verifies content --------------------------------------------


async def test_warmup_rejects_malformed_json():
    async def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v1/models":
            return httpx.Response(200, json={"data": [{"id": "sys1"}]})
        return httpx.Response(200, text=sse("not-json"))

    c = client(handler)
    with pytest.raises(CapabilityError):
        await c.warmup("hi", json_schema={"type": "object"})


async def test_warmup_accepts_valid_json():
    async def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v1/models":
            return httpx.Response(200, json={"data": [{"id": "sys1"}]})
        return httpx.Response(200, text=sse("{}"))

    c = client(handler)
    caps = await c.warmup("hi", json_schema={"type": "object"})
    assert caps.warmup_ttft_ms is not None


# --- T4: evidence-based probe ------------------------------------------------


def _probe_handler(health: int, models: int, js_canary: int, grammar_canary: int):
    async def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/health":
            return httpx.Response(health)
        if request.url.path == "/v1/models":
            return httpx.Response(models, json={"data": [{"id": "sys1"}]} if models == 200 else {})
        if request.url.path == "/v1/chat/completions":
            payload = json.loads(request.content)
            if "grammar" in payload:
                return httpx.Response(
                    grammar_canary, text=sse("{}") if grammar_canary == 200 else ""
                )
            if "response_format" in payload:
                return httpx.Response(js_canary, text=sse("{}") if js_canary == 200 else "")
            return httpx.Response(400)
        return httpx.Response(404)

    return handler


async def test_probe_both_endpoints_documents_flags():
    c = client(_probe_handler(200, 200, 200, 200))
    caps = await c.probe()
    assert caps.provider == "llama_cpp"
    assert caps.supports_json_schema is True
    assert caps.supports_grammar is True


async def test_probe_models_only_json_schema():
    c = client(_probe_handler(404, 200, 200, 400))
    caps = await c.probe()
    assert caps.provider == "openai_compatible"
    assert caps.supports_json_schema is True
    assert caps.supports_grammar is False


async def test_probe_neither_raises():
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404)

    with pytest.raises(CapabilityError):
        await client(handler).probe()


# --- T5: allow_remote --------------------------------------------------------


def test_allow_remote_loopback_allowed():
    assert is_loopback("http://localhost:8080")
    assert is_loopback("http://127.0.0.1:8080")
    InferenceClient("http://localhost:8080", "m")  # default allow_remote=False


def test_allow_remote_refuses_non_loopback():
    assert not is_loopback("https://api.openai.com/v1")
    with pytest.raises(ValueError) as exc:
        InferenceClient("https://api.openai.com/v1", "m")
    assert "allow_remote" in str(exc.value)


def test_allow_remote_opt_in():
    InferenceClient("https://api.openai.com/v1", "m", allow_remote=True)


# --- T6: structured-output mode negotiation ----------------------------------


async def test_both_modes_rejected():
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text=sse("{}"))

    c = client(handler, capabilities=_JS)
    with pytest.raises(ValueError):
        await c.generate(
            [{"role": "user", "content": "hi"}],
            json_schema={"type": "object"},
            grammar='root ::= "{}"',
        )


async def test_generate_consults_capabilities_json_schema():
    captured: dict = {}

    async def handler(request: httpx.Request) -> httpx.Response:
        captured["payload"] = json.loads(request.content)
        return httpx.Response(200, text=sse("{}"))

    c = client(handler, capabilities=_JS)
    outcome = await c.generate([{"role": "user", "content": "hi"}], json_schema={"type": "object"})
    assert isinstance(outcome, InferenceOutcome)
    assert captured["payload"]["response_format"]["type"] == "json_schema"


async def test_generate_rejects_unsupported_mode():
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text=sse("{}"))

    c = client(handler, capabilities=_GRAMMAR)  # grammar yes, json_schema no
    with pytest.raises(CapabilityError):
        await c.generate([{"role": "user", "content": "hi"}], json_schema={"type": "object"})


async def test_generate_mode_none_fallback():
    captured: dict = {}

    async def handler(request: httpx.Request) -> httpx.Response:
        captured["payload"] = json.loads(request.content)
        return httpx.Response(200, text=sse("plain"))

    c = client(handler, capabilities=_NONE)  # neither structured mode
    outcome = await c.generate([{"role": "user", "content": "hi"}])
    assert outcome.content == "plain"
    assert "response_format" not in captured["payload"]
    assert "grammar" not in captured["payload"]


# --- grammar + mock ----------------------------------------------------------


def test_grammar_load_and_hash(tmp_path):
    path = tmp_path / "decision.gbnf"
    path.write_text('root ::= "{}"', encoding="utf-8")
    assert load_grammar(path) == 'root ::= "{}"'
    assert grammar_hash(path) == hashlib.sha256(path.read_bytes()).hexdigest()


async def test_mock_inference_scripted():
    mock = MockInference(['{"type":"MOVE"}'])
    outcome = await mock.generate([])
    assert isinstance(outcome, InferenceOutcome)
    assert outcome.content == '{"type":"MOVE"}'
    assert (await mock.generate([])).content == "{}"
    caps = await mock.probe()
    assert caps.provider == "mock"
