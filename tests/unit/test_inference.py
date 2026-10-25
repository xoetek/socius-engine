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
from socius_engine.inference.errors import RetryableError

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
    timeout_ms: int = 5000,
):
    return InferenceClient(
        base_url,
        "sys1",
        timeout_ms=timeout_ms,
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


async def test_ttft_miss_then_retry_succeeds():
    """T1: an attempt with no first token inside the TTFT budget is retried, then succeeds."""
    calls = {"n": 0}

    class StallingStream(httpx.AsyncByteStream):
        async def __aiter__(self):
            await asyncio.sleep(5)
            yield b"data: [DONE]\n\n"

    async def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] == 1:
            return httpx.Response(200, stream=StallingStream())
        return httpx.Response(200, text=sse("ok"))

    c = client(handler, capabilities=_JS, ttft_deadline_ms=100, max_retries=1, timeout_ms=3000)
    outcome = await c.generate([{"role": "user", "content": "hi"}])
    assert outcome.content == "ok"
    assert outcome.attempts == 2
    assert calls["n"] == 2


async def test_delayed_headers_aborts_at_ttft_deadline():
    """T1: a server that delays the *response headers* is a TTFT miss too."""

    class SlowHeaders(httpx.AsyncBaseTransport):
        async def handle_async_request(self, request):
            await asyncio.sleep(5)  # headers never arrive inside the budget
            return httpx.Response(200, text=sse("late"))

    c = client(
        SlowHeaders().handle_async_request, capabilities=_JS, ttft_deadline_ms=100, max_retries=0
    )
    started = asyncio.get_running_loop().time()
    from socius_engine.inference import InferenceClientError as _Err

    with pytest.raises(_Err):
        await c.generate([{"role": "user", "content": "hi"}])
    assert asyncio.get_running_loop().time() - started < 1.0  # not 5 s


async def test_delayed_headers_retried_then_succeeded():
    """T1: a header-delay attempt is retried and can then succeed."""
    calls = {"n": 0}

    async def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] == 1:
            await asyncio.sleep(5)
        return httpx.Response(200, text=sse("ok"))

    c = client(handler, capabilities=_JS, ttft_deadline_ms=100, max_retries=1, timeout_ms=3000)
    outcome = await c.generate([{"role": "user", "content": "hi"}])
    assert outcome.content == "ok" and outcome.attempts == 2


async def test_fast_first_token_slow_tail_succeeds():
    """T1: ttft_deadline is the *first-token* budget, not a total-generation deadline."""

    class SlowTailStream(httpx.AsyncByteStream):
        async def __aiter__(self):
            yield b'data: {"choices":[{"delta":{"content":"a"},"index":0}]}\n\n'
            await asyncio.sleep(0.3)  # tail takes 3x the ttft budget
            yield b'data: {"choices":[{"delta":{"content":"b"},"index":0}]}\n\n'
            yield b"data: [DONE]\n\n"

    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, stream=SlowTailStream())

    c = client(handler, capabilities=_JS, ttft_deadline_ms=100, timeout_ms=5000)
    outcome = await c.generate([{"role": "user", "content": "hi"}])
    assert outcome.content == "ab"
    assert outcome.attempts == 1


async def test_overall_deadline_stops_retrying():
    """T1: retries share one overall deadline, so a slow provider cannot multiply the budget."""
    slept: list[float] = []
    elapsed = {"ms": 0}

    def clock() -> int:
        elapsed["ms"] += 900  # each read advances 900ms
        return elapsed["ms"]

    async def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down")

    c = client(
        handler,
        capabilities=_JS,
        max_retries=5,
        timeout_ms=2000,
        clock=clock,
        sleep=lambda s: (slept.append(s), asyncio.sleep(0))[1],
    )
    from socius_engine.inference import InferenceClientError as _Err

    with pytest.raises(_Err) as exc:
        await c.generate([{"role": "user", "content": "hi"}])
    assert exc.value.attempts < 6  # deadline bounded the retries


async def test_stall_before_first_byte_aborts_at_deadline():
    """T1: a provider that never sends a byte is aborted at the deadline, not later."""

    class StallingStream(httpx.AsyncByteStream):
        async def __aiter__(self):
            await asyncio.sleep(5)  # never yields within the deadline
            yield b"data: [DONE]\n\n"

    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, stream=StallingStream())

    c = client(handler, capabilities=_JS, ttft_deadline_ms=100, max_retries=0)
    started = asyncio.get_running_loop().time()
    from socius_engine.inference import InferenceClientError as _Err

    with pytest.raises(_Err):
        await c.generate([{"role": "user", "content": "hi"}])
    assert asyncio.get_running_loop().time() - started < 1.0  # aborted, did not wait 5 s


# --- T2: TTFT is first-chunk, not total --------------------------------------


async def test_ttft_is_first_content_chunk_not_total():
    """T2: ttft_ms is stamped at the first delta, not at the end of the stream."""
    elapsed = {"ms": 0}

    def clock() -> int:
        elapsed["ms"] += 10
        return elapsed["ms"]

    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text=sse("a", "b", "c"))

    c = client(handler, capabilities=_JS, clock=clock)
    outcome = await c.generate([{"role": "user", "content": "hi"}])
    assert outcome.content == "abc"
    assert outcome.ttft_ms is not None
    # total elapsed across the whole call is strictly larger than the first-chunk stamp
    assert outcome.ttft_ms < elapsed["ms"]


# --- T3: warm-up verifies content --------------------------------------------


async def test_warmup_rejects_malformed_json():
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text=sse("not-json"))

    c = client(handler, capabilities=_JS)
    with pytest.raises(CapabilityError):
        await c.warmup("hi", json_schema={"type": "object"})


async def test_warmup_accepts_valid_json():
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text=sse("{}"))

    c = client(handler, capabilities=_JS)
    caps = await c.warmup("hi", json_schema={"type": "object"})
    assert caps.warmup_ttft_ms is not None


async def test_warmup_schema_validation_rejects_empty_object():
    """T3: the REAL returning-style validator rejects JSON-valid but schema-invalid output."""
    from socius_engine.orchestrator.validators import validate_decision_json

    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text=sse("{}"))

    c = client(handler, capabilities=_JS)
    with pytest.raises(CapabilityError):
        await c.warmup("hi", json_schema={"type": "object"}, validator=validate_decision_json)


async def test_validate_decision_json_rejects_missing_fields():
    from socius_engine.orchestrator.validators import validate_decision_json

    assert validate_decision_json("{}") is not None
    assert validate_decision_json("{bad") is not None


# --- T4: evidence-based probe ------------------------------------------------


def _probe_handler(health, models, behaviour):
    """behaviour: 'both' honours both modes; 'grammar_ignored' returns text for grammar;
    'js_short' truncates the json canary; 'none' ignores both."""

    async def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/health":
            return httpx.Response(health)
        if request.url.path == "/v1/models":
            return httpx.Response(models, json={"data": [{"id": "sys1"}]} if models == 200 else {})
        if request.url.path == "/v1/chat/completions":
            payload = json.loads(request.content)
            if "grammar" in payload:
                if behaviour == "both" and health == 200:
                    return httpx.Response(200, text=sse('{"canary":"ok"}'))
                return httpx.Response(200, text=sse("plain text, grammar ignored"))
            if "response_format" in payload:
                if behaviour == "both":
                    return httpx.Response(200, text=sse('{"canary":"ok"}'))
                if behaviour == "js_short":
                    return httpx.Response(200, text=sse("{"))
                return httpx.Response(200, text=sse("not json"))
            return httpx.Response(400)
        return httpx.Response(404)

    return handler


async def test_probe_both_endpoints_honours_both_modes():
    c = client(_probe_handler(200, 200, "both"))
    caps = await c.probe()
    assert caps.provider == "llama_cpp"
    assert caps.supports_json_schema is True
    assert caps.supports_grammar is True


async def test_probe_grammar_ignored_is_false():
    """A provider that ignores grammar and returns plain text must not be reported as capable."""
    c = client(_probe_handler(200, 200, "grammar_ignored"))
    caps = await c.probe()
    assert caps.supports_grammar is False


async def test_probe_json_schema_content_verified():
    """A truncated/invalid json canary must not be reported as json_schema-capable."""
    c = client(_probe_handler(404, 200, "js_short"))
    caps = await c.probe()
    assert caps.supports_json_schema is False


async def test_probe_models_only_json_schema():
    c = client(_probe_handler(404, 200, "both"))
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


async def test_generate_degrades_json_schema_to_none_without_canary():
    """T6: json_schema on a grammar-only provider degrades to `none`, never to a canary."""
    captured: dict = {}

    async def handler(request: httpx.Request) -> httpx.Response:
        captured["payload"] = json.loads(request.content)
        return httpx.Response(200, text=sse('{"type":"WAIT"}'))

    c = client(handler, capabilities=_GRAMMAR)
    outcome = await c.generate([{"role": "user", "content": "hi"}], json_schema={"type": "object"})
    assert outcome.mode == "none"
    assert "response_format" not in captured["payload"]
    assert "grammar" not in captured["payload"]
    # the caller's intent is not replaced by a canary constraint
    assert "canary" not in json.dumps(captured["payload"])
    assert outcome.content == '{"type":"WAIT"}'


async def test_generate_degrades_grammar_to_none_without_canary():
    """T6: grammar on a json_schema-only provider degrades to `none` (no schema substitution)."""
    captured: dict = {}

    async def handler(request: httpx.Request) -> httpx.Response:
        captured["payload"] = json.loads(request.content)
        return httpx.Response(200, text=sse("plain"))

    c = client(handler, capabilities=_JS)
    outcome = await c.generate([{"role": "user", "content": "hi"}], grammar='root ::= "x"')
    assert outcome.mode == "none"
    assert "grammar" not in captured["payload"] and "response_format" not in captured["payload"]
    assert "canary" not in json.dumps(captured["payload"])


async def test_generate_degrades_to_none_when_unsupported():
    """T6: no structured mode available -> plain text (no exception)."""
    captured: dict = {}

    async def handler(request: httpx.Request) -> httpx.Response:
        captured["payload"] = json.loads(request.content)
        return httpx.Response(200, text=sse("plain"))

    c = client(handler, capabilities=_NONE)
    outcome = await c.generate([{"role": "user", "content": "hi"}], json_schema={"type": "object"})
    assert outcome.mode == "none"
    assert "response_format" not in captured["payload"] and "grammar" not in captured["payload"]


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


async def test_seed_is_masked_to_provider_range():
    """A 64-bit derived seed must be sent in the provider's [0, 2^63) range."""
    captured: dict = {}

    async def handler(request: httpx.Request) -> httpx.Response:
        captured["payload"] = json.loads(request.content)
        return httpx.Response(200, text=sse("{}"))

    c = client(handler, capabilities=_JS)
    await c.generate([{"role": "user", "content": "x"}], seed=2**64 - 1)
    assert 0 <= captured["payload"]["seed"] < 2**63


# --- D16-T2.2: resolved provider model id (A/B arm comparability) -------------


def _model_client(handler, *, model="deepseek-flash", api_key=None):
    """Loopback client (no allow_remote opt-in needed) with a MockTransport seam."""
    return InferenceClient(
        "http://localhost:8080",
        model,
        api_key=api_key,
        capabilities=_NONE,
        transport=httpx.MockTransport(handler),
        clock=lambda: 0,
        sleep=lambda s: asyncio.sleep(0),
    )


async def test_resolve_model_id_matches_the_configured_alias():
    """D16-T2.2: record what the provider serves for the alias, not just the alias."""
    seen: dict = {}

    async def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        seen["auth"] = request.headers.get("authorization")
        return httpx.Response(
            200,
            json={
                "data": [
                    {"id": "deepseek-chat-v3", "name": "DeepSeek V3"},
                    {"id": "deepseek-flash", "name": "DeepSeek Flash", "owned_by": "vendor"},
                ]
            },
        )

    c = _model_client(handler, api_key="sk-test")
    try:
        resolved = await c.resolve_model_id()
    finally:
        await c.close()

    assert resolved == {"id": "deepseek-flash", "name": "DeepSeek Flash", "owned_by": "vendor"}
    assert seen["path"] == "/v1/models"
    assert seen["auth"] == "Bearer sk-test"


async def test_resolve_model_id_matches_a_renamed_alias_by_name():
    """The alias id is gone but the provider still advertises it by name: match on name."""

    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "data": [
                    {"id": "ds-v3-0701", "name": "DeepSeek V3 0701"},
                    {"id": "ds-0715", "name": "DeepSeek-Flash (renamed 0715)"},
                ]
            },
        )

    c = _model_client(handler)
    try:
        resolved = await c.resolve_model_id()
    finally:
        await c.close()

    assert resolved is not None
    assert resolved["id"] == "ds-0715"
    assert resolved["name"] == "DeepSeek-Flash (renamed 0715)"


async def test_resolve_model_id_is_none_when_the_provider_does_not_expose_it():
    """Observability only: 404 / malformed JSON / empty list return None, never raise."""

    async def not_found(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404)

    async def malformed(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="{not json")

    async def empty(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"data": []})

    for handler in (not_found, malformed, empty):
        c = _model_client(handler)
        try:
            assert await c.resolve_model_id() is None
        finally:
            await c.close()


async def test_resolve_model_id_falls_back_to_the_first_entry():
    """No id/name match (alias repointed wholesale): the first servable entry keeps the sample
    attributable; non-string metadata is dropped so the result stays JSON-serialisable."""

    async def handler(request: httpx.Request) -> httpx.Response:
        # bare-list form (no {"data": ...} envelope)
        return httpx.Response(
            200,
            json=[
                {"id": "some-other-model", "name": None, "owned_by": 7},
                {"id": "another-model"},
            ],
        )

    c = _model_client(handler)
    try:
        resolved = await c.resolve_model_id()
    finally:
        await c.close()

    assert resolved == {"id": "some-other-model"}
    assert json.loads(json.dumps(resolved)) == resolved


# --- D20-T2: the stop reason and usage reach the caller ----------------------


def _stream(*frames: dict) -> str:
    """An SSE body from raw chunk objects (finish_reason / usage included, D20-T2)."""
    return "".join("data: " + json.dumps(frame) + "\n\n" for frame in frames) + "data: [DONE]\n\n"


async def test_stream_records_finish_reason_and_completion_tokens():
    """A token-budget cut must be distinguishable from a formatting failure (D20-T2)."""
    body = _stream(
        {"choices": [{"delta": {"content": '{"action":'}, "index": 0}]},
        {"choices": [{"delta": {}, "finish_reason": "length", "index": 0}]},
        {"choices": [], "usage": {"completion_tokens": 17}},
    )

    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text=body)

    c = client(handler, capabilities=_JS)
    try:
        outcome = await c.generate([{"role": "user", "content": "hi"}])
    finally:
        await c.close()

    assert outcome.content == '{"action":'
    assert outcome.finish_reason == "length"
    assert outcome.completion_tokens == 17


async def test_missing_usage_is_not_invented():
    body = _stream(
        {"choices": [{"delta": {"content": "{}"}, "index": 0}]},
        {"choices": [{"delta": {}, "finish_reason": "stop", "index": 0}]},
    )

    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text=body)

    c = client(handler, capabilities=_JS)
    try:
        outcome = await c.generate([{"role": "user", "content": "hi"}])
    finally:
        await c.close()

    assert outcome.finish_reason == "stop"
    assert outcome.completion_tokens is None


async def test_empty_stream_surfaces_the_named_cause():
    """The turn path retries on this exact cause, so the message is a contract (D20-T2)."""

    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="data: [DONE]\n\n")

    c = client(handler, capabilities=_JS, max_retries=0)
    try:
        with pytest.raises(InferenceClientError) as excinfo:
            await c.generate([{"role": "user", "content": "hi"}])
    finally:
        await c.close()

    assert isinstance(excinfo.value.cause, RetryableError)
    assert "empty response" in str(excinfo.value.cause)
