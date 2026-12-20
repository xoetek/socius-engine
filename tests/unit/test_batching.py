"""M6-T2: batching maps by request id, survives partial failure, is order-independent."""

from __future__ import annotations

import asyncio
import json

from socius_engine.inference import InferenceOutcome
from socius_engine.inference.errors import InferenceClientError
from socius_engine.orchestrator.batching import BatchCoordinator, BatchRequest


def _req(agent: str, tick: int = 0) -> BatchRequest:
    return BatchRequest(
        request_id=f"{agent}:{tick}",
        agent_id=agent,
        messages=({"role": "user", "content": agent},),
        seed=tick,
    )


class EchoInference:
    """Returns the agent name, with an optional per-agent delay or failure."""

    def __init__(self, *, fail=(), delay=None):
        self.fail = set(fail)
        self.delay = delay or {}

    async def generate(self, messages, **kwargs):
        content = messages[-1]["content"]
        await asyncio.sleep(self.delay.get(content, 0))
        if content in self.fail:
            raise InferenceClientError("boom", attempts=1)
        return InferenceOutcome(content=f"ok:{content}", attempts=1)


async def test_results_map_by_request_id():
    coord = BatchCoordinator(EchoInference(), batch_size=4)
    requests = [_req(a) for a in ("kael", "barris", "marta")]
    outcome = await coord.run(0, requests)
    assert outcome.partial_failures == 0
    assert outcome.get("kael:0").content == "ok:kael"
    assert outcome.get("barris:0").content == "ok:barris"
    assert outcome.batch_id == "b0-3"


async def test_out_of_order_completion_still_maps_correctly():
    coord = BatchCoordinator(EchoInference(delay={"kael": 0.05, "barris": 0.0}), batch_size=8)
    requests = [_req(a) for a in ("kael", "barris", "marta")]
    outcome = await coord.run(0, requests)
    assert outcome.get("kael:0").content == "ok:kael"
    assert outcome.get("barris:0").content == "ok:barris"


async def test_partial_failure_only_affects_failed_item():
    coord = BatchCoordinator(EchoInference(fail={"barris"}), batch_size=8)
    requests = [_req(a) for a in ("kael", "barris", "marta")]
    outcome = await coord.run(0, requests)
    assert outcome.partial_failures == 1
    assert outcome.get("barris:0").ok is False
    assert outcome.get("barris:0").error == "InferenceClientError"
    assert outcome.get("kael:0").ok and outcome.get("marta:0").ok


async def test_chunks_respect_batch_size():
    seen: list[int] = []

    class Counting(EchoInference):
        async def generate(self, messages, **kwargs):
            seen.append(len(messages))
            return await super().generate(messages, **kwargs)

    coord = BatchCoordinator(Counting(), batch_size=3)
    await coord.run(0, [_req(f"a{i}") for i in range(7)])
    assert len(seen) == 7


async def test_composition_is_sorted_by_agent():
    order: list[str] = []

    class Recording(EchoInference):
        async def generate(self, messages, **kwargs):
            order.append(messages[-1]["content"])
            return await super().generate(messages, **kwargs)

    coord = BatchCoordinator(Recording(), batch_size=2)
    await coord.run(0, [_req("marta"), _req("barris"), _req("kael")])
    assert order[:2] == ["barris", "kael"]  # first chunk sorted


async def test_batched_equals_serial_for_fixed_seed():
    requests = [_req(a) for a in ("kael", "barris", "marta")]

    async def serial():
        return {
            r.request_id: await EchoInference().generate(list(r.messages))
            for r in sorted(requests, key=lambda r: r.agent_id)
        }

    batched = await BatchCoordinator(EchoInference(), batch_size=2).run(0, requests)
    serial_out = await serial()
    assert {k: v.content for k, v in batched.items.items()} == {
        k: v.content for k, v in serial_out.items()
    }


class _SchemaRecording:
    """Records the kwargs each generate call receives, to compare batched vs serial payloads."""

    def __init__(self) -> None:
        self.calls: list[dict] = []

    async def generate(self, messages, **kwargs):
        self.calls.append({"messages": list(messages), **kwargs})
        return InferenceOutcome(content="ok", attempts=1)


async def test_batched_request_carries_json_schema():
    """M6-T2: a batched request must send the same structured-output contract as serial."""
    schema = {"type": "object", "properties": {"type": {"const": "WAIT"}}}
    rec = _SchemaRecording()
    coord = BatchCoordinator(rec, batch_size=4)
    request = BatchRequest(
        request_id="kael:0",
        agent_id="kael",
        messages=({"role": "user", "content": "hi"},),
        json_schema=schema,
        seed=7,
    )
    await coord.run(0, [request])
    assert rec.calls[0]["json_schema"] == schema
    assert rec.calls[0]["seed"] == 7


async def test_batched_payload_equals_serial_payload():
    """The per-item payload (messages, schema, seed) is identical in both paths."""
    schema = {"type": "object"}
    requests = [
        BatchRequest(
            request_id=f"{a}:0",
            agent_id=a,
            messages=({"role": "system", "content": "s"}, {"role": "user", "content": a}),
            json_schema=schema,
            seed=hash(a) % 1000,
        )
        for a in ("kael", "barris")
    ]

    batched_rec = _SchemaRecording()
    await BatchCoordinator(batched_rec, batch_size=8).run(0, requests)

    serial_rec = _SchemaRecording()
    for req in sorted(requests, key=lambda r: r.agent_id):
        await serial_rec.generate(list(req.messages), json_schema=req.json_schema, seed=req.seed)

    assert batched_rec.calls == serial_rec.calls


def _prompt(agent: str, tick: int = 0) -> list[dict[str, str]]:
    return [{"role": "user", "content": f"t={tick} kontekst\nAGENT a:{agent}|ego\n"}]


async def test_cli_mock_inference_is_order_independent_and_batch_parity() -> None:
    """D37-T1: the CLI mock backend keys decisions by the parsed agent, not call order."""
    from socius_engine.cli.commands.run import AgentMockInference

    agents = ["kael", "barris", "marta", "iwan"]

    forward = AgentMockInference(agents)
    forward_out = {
        agent: json.loads((await forward.generate(_prompt(agent))).content) for agent in agents
    }
    reverse = AgentMockInference(agents)
    reverse_out = {
        agent: json.loads((await reverse.generate(_prompt(agent))).content)
        for agent in reversed(agents)
    }

    assert forward_out == reverse_out
    # even fixture index WAITs; odd fixture index speaks to the first agent, never itself.
    assert forward_out["kael"]["action"]["type"] == "WAIT"
    assert forward_out["barris"]["action"]["type"] == "SPEAK_TO"
    assert forward_out["barris"]["action"]["target_agent_id"] == "a:kael"
    assert forward_out["marta"]["action"]["type"] == "WAIT"
    assert forward_out["iwan"]["action"]["type"] == "SPEAK_TO"
    for agent, payload in forward_out.items():
        action = payload["action"]
        assert action.get("target_agent_id") != f"a:{agent}"

    # Repeated calls (even for another tick) return the same decision for that agent.
    again = json.loads((await forward.generate(_prompt("barris", tick=7))).content)
    assert again == forward_out["barris"]

    # BatchCoordinator maps the same per-agent payloads as the serial call order.
    batch_mock = AgentMockInference(agents)
    requests = [
        BatchRequest(
            request_id=f"{agent}:0",
            agent_id=agent,
            messages=tuple(_prompt(agent)),
        )
        for agent in reversed(agents)
    ]
    outcome = await BatchCoordinator(batch_mock, batch_size=2).run(0, requests)
    assert outcome.partial_failures == 0
    batched_actions = {
        request_id: json.loads(item.content or "{}")["action"]
        for request_id, item in outcome.items.items()
    }
    assert batched_actions == {f"{agent}:0": forward_out[agent]["action"] for agent in agents}
