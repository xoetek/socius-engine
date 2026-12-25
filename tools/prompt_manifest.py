#!/usr/bin/env python3
"""V1 prompt-diff classifier: deterministic prompt manifest + eligibility helper (D70-T1).

The manifest fingerprints the prompt-affecting surface of System 1 and System 2 into stable
SHA-256 hashes: system prompts, capability-conditional structured hints, decision/proposal JSON
schemas, repair texts, the world fixture, context/decision budgets, run mode/ticks and the
prompt messages produced by a deterministic scripted mock run (no provider, no network, no
Neo4j, no writes unless ``--out`` is given).

``behaviour_sha256`` additionally covers the activation/S2/think-clock knob payload built by
``_behaviour_payload``: activation
``DEFAULT_THRESHOLD``/``NEED_WEIGHT``/``SIGNAL_WEIGHTS``/``TRUST_SOCIAL_WEIGHT`` and
the ``cognitive_budget``/``max_silence_ticks`` constructor defaults, the gatekeeper
``think_every`` speak/idle clock literals, the settings ``cognitive_budget`` default, and the
synthesizer ``every_n_ticks``/``facts_threshold`` constructor defaults. The mock-context hashes
in ``mock_context_sha256`` cover the mock fixture whose graph context includes both the greeting
Event node and the question Event node as KRAW nodes, so their rendered context is fingerprinted
too.

The eligibility helper turns two manifests into the V6 recorded-evidence verdict: a provider
pair is mandatory iff a manifest hash moved, the feature has no prior recorded activation, it is
a measurement gate, or digest/dispatch semantics changed; otherwise a mock re-stamp is eligible
with the manifest pair as justification.

Usage::

    python tools/prompt_manifest.py manifest [--out PATH] [--ticks N] [--s2]
        [--context-budget N] [--fixture PATH]
    python tools/prompt_manifest.py eligibility --base BASE.json --new NEW.json
        [--activation-count N] [--measurement-gate] [--digest-changed]
        [--dispatch-changed] [--out PATH]

The fixture defaults to ``world/demo_v1.json`` under the *current working directory*.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import inspect
import json
import sys
from collections.abc import Coroutine, Mapping, Sequence
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from uuid import UUID

try:  # runnable from a checkout with the package installed (editable) or via PYTHONPATH
    import socius_engine  # noqa: F401
except ModuleNotFoundError:  # pragma: no cover - direct script invocation from a bare checkout
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import socius_engine.config.settings as settings_module
import socius_engine.orchestrator.activation as activation_module
import socius_engine.orchestrator.gatekeeper as gatekeeper_module
import socius_engine.orchestrator.synthesizer as synthesizer_module
import socius_engine.orchestrator.turn as turn_module
from socius_engine.graph.snapshot import GraphContext, GraphEdge, GraphNode
from socius_engine.inference import InferenceCapabilities, InferenceOutcome
from socius_engine.inference.mock import MockInference
from socius_engine.orchestrator.context_builder import ContextBuilder
from socius_engine.simulation.scripted_inference import ScriptedInference

__all__ = [
    "build_manifest",
    "evaluate_eligibility",
    "main",
    "manifest_hashes",
]

MANIFEST_VERSION = 2
DEFAULT_TICKS = 1
DEFAULT_CONTEXT_BUDGET = 1200
MOCK_AGENT = "kael"
MOCK_SESSION = "manifest"
MOCK_EVENT_KEY = "e_manifest_dialogue"
MOCK_EVENT_SUMMARY = "Kael wita Barrisa."
MOCK_EVENT_TARGET = "barris"
MOCK_QUESTION_KEY = "e_manifest_question"
MOCK_QUESTION_SUMMARY = "Kael, czy oddasz dług?"
MOCK_QUESTION_ASKER = "barris"
MOCK_QUESTION_TARGET = MOCK_AGENT

# Config surface recorded alongside the hashes: a change here also changes the prompt/decision
# surface a recorded pair covers, so eligibility treats it as a changed field.
CONFIG_FIELDS: tuple[str, ...] = (
    "max_context_tokens",
    "max_decision_tokens",
    "mode",
    "s2",
    "ticks",
)

_REPAIR_SAMPLE = '{"action":{"type":"SPEAK_TO"}}'
_REPEAT_SAMPLE_SAME = json.dumps(
    {
        "action": {
            "type": "SPEAK_TO",
            "target_agent_id": "a:barris",
            "dialogue": "Dobry wieczór.",
            "rationale": "rozmawia",
        },
        "rationale": "rozmawia",
    },
    ensure_ascii=False,
)
_REPEAT_SAMPLE_NEXT = json.dumps(
    {
        "action": {
            "type": "SPEAK_TO",
            "target_agent_id": "a:barris",
            "dialogue": "Rynek dziś pusty.",
            "rationale": "rozmawia",
        },
        "rationale": "rozmawia",
    },
    ensure_ascii=False,
)
_S2_SAMPLE_PROPOSAL: dict[str, Any] = {
    "schema_version": "1.0",
    "proposal_id": "00000000-0000-4000-8000-000000000003",
    "session_id": MOCK_SESSION,
    "produced_at_tick": 0,
    "model_id": "narrator",
    "kind": "REFLECTION",
    "scope": "AGENT",
    "agent_id": MOCK_AGENT,
    "confidence": 0.5,
    "summary": "manifest reflection",
    "evidence_keys": [],
    "status": "PROPOSED",
}


def _canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _sha256_fixture(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _signature_default(func: Any, name: str, *, owner: str) -> Any:
    """Read a named parameter default from ``func``'s signature (behaviour knob)."""
    parameter = inspect.signature(func).parameters.get(name)
    if parameter is None or parameter.default is inspect.Parameter.empty:
        raise RuntimeError(f"behaviour knob {owner}.{name} missing or has no default")
    return parameter.default


def _int_literal(node: ast.expr) -> int | None:
    if (
        isinstance(node, ast.Constant)
        and isinstance(node.value, int)
        and not isinstance(node.value, bool)
    ):
        return int(node.value)
    return None


def _ifexp_tests_speak(test: ast.expr) -> bool:
    return any(
        isinstance(inner, ast.Constant) and inner.value == "speak" for inner in ast.walk(test)
    )


def _gatekeeper_think_every() -> dict[str, int]:
    """Extract the inline ``think_every`` speak/idle literals from the gatekeeper source."""
    source_path = getattr(gatekeeper_module, "__file__", None)
    if not source_path:
        raise RuntimeError("cannot locate gatekeeper module source for think_every extraction")
    source = Path(str(source_path)).read_text(encoding="utf-8")
    try:
        tree = ast.parse(source, filename=str(source_path))
    except SyntaxError as exc:  # pragma: no cover - broken source cannot be hashed
        raise RuntimeError(f"cannot parse gatekeeper source for think_every: {exc}") from exc
    matches: list[tuple[int, int]] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.FunctionDef) or node.name != "_to_validated_turn":
            continue
        for statement in node.body:
            if not (
                isinstance(statement, ast.Assign)
                and len(statement.targets) == 1
                and isinstance(statement.targets[0], ast.Name)
                and statement.targets[0].id == "think_every"
            ):
                continue
            value = statement.value
            if not isinstance(value, ast.IfExp) or not _ifexp_tests_speak(value.test):
                continue
            speak = _int_literal(value.body)
            idle = _int_literal(value.orelse)
            if speak is None or idle is None:
                raise RuntimeError(
                    "gatekeeper _to_validated_turn think_every literals must be integers"
                )
            matches.append((speak, idle))
    if len(matches) != 1:
        raise RuntimeError(
            "expected exactly one think_every assignment in gatekeeper._to_validated_turn, "
            f"found {len(matches)}"
        )
    speak, idle = matches[0]
    return {"idle": idle, "speak": speak}


def _behaviour_payload() -> dict[str, Any]:
    """Canonical behaviour-knob payload read from each knob's defining module."""
    activation_init = activation_module.ActivationScheduler.__init__
    synthesizer_init = synthesizer_module.MemorySynthesizer.__init__
    return {
        "activation": {
            "DEFAULT_THRESHOLD": activation_module.DEFAULT_THRESHOLD,
            "NEED_WEIGHT": activation_module.NEED_WEIGHT,
            "SIGNAL_WEIGHTS": dict(activation_module.SIGNAL_WEIGHTS),
            "TRUST_SOCIAL_WEIGHT": activation_module.TRUST_SOCIAL_WEIGHT,
            "cognitive_budget": _signature_default(
                activation_init, "cognitive_budget", owner="ActivationScheduler"
            ),
            "max_silence_ticks": _signature_default(
                activation_init, "max_silence_ticks", owner="ActivationScheduler"
            ),
        },
        "gatekeeper": {
            "think_every": _gatekeeper_think_every(),
        },
        "settings": {
            "cognitive_budget": settings_module.Settings.model_fields["cognitive_budget"].default,
        },
        "synthesizer": {
            "every_n_ticks": _signature_default(
                synthesizer_init, "every_n_ticks", owner="MemorySynthesizer"
            ),
            "facts_threshold": _signature_default(
                synthesizer_init, "facts_threshold", owner="MemorySynthesizer"
            ),
        },
    }


def _behaviour_hash() -> str:
    return _sha256_text(_canonical_json(_behaviour_payload()))


def _run_sync(coro: Coroutine[Any, Any, Any]) -> Any:
    """Drive a coroutine to completion without an event loop.

    The deterministic mock run only awaits local stubs (scripted inference, in-memory context,
    stub repository/gatekeeper); no coroutine suspends. Avoiding an event loop keeps the tool
    free of sockets (asyncio's self-pipe uses ``socket.socketpair``) and safe inside a running
    test loop.
    """
    try:
        coro.send(None)
    except StopIteration as completed:
        return completed.value
    coro.close()
    raise RuntimeError("manifest mock run suspended; it must not depend on an event loop")


class _StubRepository:
    """In-memory retriever repository: deterministic empty reads plus the built context."""

    async def open_tasks(self, *_args: Any, **_kwargs: Any) -> list[dict[str, Any]]:
        return []

    async def recent_events(
        self, agent_key: str, tick: int = 0, **_kwargs: Any
    ) -> list[dict[str, Any]]:
        del agent_key
        return [_mock_event_row(tick), _mock_question_row(tick)]

    async def ego_subgraph(self, agent_key: str, tick: int, **_kwargs: Any) -> GraphContext:
        return _mock_context(tick, root_key=agent_key)


class _StubRetriever:
    def __init__(self, repository: _StubRepository) -> None:
        self.repository = repository

    async def retrieve(self, agent_key: str, tick: int, **_kwargs: Any) -> GraphContext:
        return await self.repository.ego_subgraph(agent_key, tick)


class _StubGatekeeper:
    async def commit_turn(self, ctx: GraphContext, decision: Any, **_kwargs: Any) -> Any:
        return SimpleNamespace(
            outcome=SimpleNamespace(
                replayed=False,
                turn_id=f"manifest:{decision.tick_id}:{decision.agent_id}",
                graph_version_after=ctx.graph_version + 1,
            )
        )


class _StubExecutor:
    def to_command(self, decision: Any, *, commit_tx_id: str, graph_version: int) -> Any:
        return SimpleNamespace(
            decision_id=decision.decision_id,
            turn_id=commit_tx_id,
            graph_version=graph_version,
        )


def _mock_agent_location(tick: int) -> str:
    return "rynek" if tick >= 4 else "karczma"


def _mock_event_row(tick: int) -> dict[str, Any]:
    """The greeting Event row shared by the mock context node and ``recent_events`` stub."""
    return {
        "key": MOCK_EVENT_KEY,
        "kind": "dialogue",
        "summary": MOCK_EVENT_SUMMARY,
        "tick": int(tick),
        "actor_key": MOCK_AGENT,
        "target_key": MOCK_EVENT_TARGET,
        "location_key": _mock_agent_location(tick),
    }


def _mock_question_row(tick: int) -> dict[str, Any]:
    """D74-D3: an unanswered question addressed to the root, driving the PYTANIA block.

    Both mock events share the same tick, so no later reply row exists and the question stays
    open (``answered=false``) for the root agent's rendered context.
    """
    return {
        "key": MOCK_QUESTION_KEY,
        "kind": "dialogue",
        "summary": MOCK_QUESTION_SUMMARY,
        "tick": int(tick),
        "actor_key": MOCK_QUESTION_ASKER,
        "target_key": MOCK_QUESTION_TARGET,
        "location_key": _mock_agent_location(tick),
    }


def _mock_context(tick: int = 0, *, root_key: str = MOCK_AGENT) -> GraphContext:
    """A small deterministic in-memory ego slice sufficient for the scripted S1/S2 mock runs."""
    kael_location = _mock_agent_location(tick)
    event = _mock_event_row(tick)
    question = _mock_question_row(tick)
    nodes = (
        GraphNode(
            key="kael",
            label="Agent",
            props={"name": "Kael", "visibility": "PUBLIC", "gold": 3, "mood": 0.0, "energy": 1.0},
        ),
        GraphNode(
            key="barris",
            label="Agent",
            props={"name": "Barris", "visibility": "PUBLIC", "gold": 3},
        ),
        GraphNode(
            key="marta",
            label="Agent",
            props={"name": "Marta", "visibility": "PUBLIC", "gold": 3},
        ),
        GraphNode(
            key="karczma",
            label="Location",
            props={"name": "Karczma", "visibility": "PUBLIC"},
        ),
        GraphNode(
            key="rynek",
            label="Location",
            props={"name": "Rynek", "visibility": "PUBLIC"},
        ),
        GraphNode(
            key="f_manifest_work",
            label="Fact",
            props={
                "subject_key": "kael",
                "predicate": "PRACUJE_W",
                "object_key": "karczma",
                "confidence": 1.0,
                "truth": "objective",
                "visibility": "PUBLIC",
                "source": "world_init",
                "observed_tick": 0,
            },
        ),
        GraphNode(
            key="t_seed_herbs",
            label="Task",
            props={"title": "Zbierz zioła", "status": "open"},
        ),
        GraphNode(
            key=MOCK_EVENT_KEY,
            label="Event",
            props={
                "kind": event["kind"],
                "summary": event["summary"],
                "tick": event["tick"],
                "actor_key": event["actor_key"],
                "target_key": event["target_key"],
                "location_key": event["location_key"],
                "visibility": "PUBLIC",
            },
        ),
        GraphNode(
            key=MOCK_QUESTION_KEY,
            label="Event",
            props={
                "kind": question["kind"],
                "summary": question["summary"],
                "tick": question["tick"],
                "actor_key": question["actor_key"],
                "target_key": question["target_key"],
                "location_key": question["location_key"],
                "visibility": "PUBLIC",
            },
        ),
    )
    edges = (
        GraphEdge(type="LOCATED_IN", source="kael", target=kael_location, props={}),
        GraphEdge(type="LOCATED_IN", source="barris", target="karczma", props={}),
        GraphEdge(type="LOCATED_IN", source="marta", target="rynek", props={}),
        GraphEdge(type="CONNECTS", source="karczma", target="rynek", props={"travel_ticks": 2}),
        GraphEdge(
            type="KNOWS",
            source="kael",
            target="barris",
            props={"trust": 0.3, "affinity": 0.4},
        ),
    )
    return GraphContext(
        root_key=root_key,
        tick=tick,
        depth=2,
        graph_version=1,
        nodes=nodes,
        edges=edges,
    )


class _CapabilityStub:
    """Minimal inference stub with a fixed capability probe (no network)."""

    def __init__(self, *, supports_json_schema: bool) -> None:
        self._capabilities = InferenceCapabilities(
            provider="manifest", supports_json_schema=supports_json_schema
        )

    async def probe(self) -> InferenceCapabilities:
        return self._capabilities


class _RecordingInference:
    """Records every message list sent to ``generate`` and delegates to a local backend.

    When ``invalid_next`` is armed, the first ``generate`` call returns an invalid payload so the
    turn enters its repair path; the next call delegates to the scripted backend for a valid
    decision. No provider, socket or database is touched.
    """

    def __init__(self, backend: Any, *, supports_json_schema: bool) -> None:
        self._backend = backend
        self._capabilities = InferenceCapabilities(
            provider="manifest", supports_json_schema=supports_json_schema
        )
        self.invalid_next = False
        self.calls: list[list[dict[str, str]]] = []

    async def probe(self) -> InferenceCapabilities:
        return self._capabilities

    async def generate(
        self,
        messages: Sequence[Mapping[str, str]],
        *,
        json_schema: Mapping[str, Any] | None = None,
        max_tokens: int | None = None,
        seed: int = 0,
        **_kwargs: Any,
    ) -> InferenceOutcome:
        recorded = [
            {"role": str(message.get("role", "")), "content": str(message.get("content", ""))}
            for message in messages
        ]
        self.calls.append(recorded)
        if self.invalid_next:
            self.invalid_next = False
            return InferenceOutcome(
                content=_REPAIR_SAMPLE,
                attempts=1,
                finish_reason="stop",
            )
        return await self._backend.generate(
            recorded,
            json_schema=json_schema,
            max_tokens=max_tokens,
            seed=seed,
        )


def _structured_hint_hashes() -> dict[str, str]:
    """Exercise ``TurnRunner._structured_hint`` for both schema capabilities."""
    hashes: dict[str, str] = {}
    for label, supports in (("json_schema", True), ("json_object", False)):
        runner = turn_module.TurnRunner(
            retriever=_StubRetriever(_StubRepository()),
            inference=_CapabilityStub(supports_json_schema=supports),
            gatekeeper=_StubGatekeeper(),
            executor=_StubExecutor(),
            session_id=MOCK_SESSION,
        )
        hint = _run_sync(runner._structured_hint())
        hashes[label] = _sha256_text(str(hint))
    return dict(sorted(hashes.items()))


def _s2_contract_hint_hash() -> str:
    """Exercise ``MemorySynthesizer._contract_hint`` for a non-json-schema provider."""
    synthesizer = synthesizer_module.MemorySynthesizer(
        repository=_StubRepository(),
        gatekeeper=_StubGatekeeper(),
        inference=_CapabilityStub(supports_json_schema=False),
        session_id=MOCK_SESSION,
    )
    hint = _run_sync(synthesizer._contract_hint())
    return _sha256_text(str(hint))


def _repair_instruction_hash() -> str:
    """Hash the repair message produced by turn.py for a representative failed report."""
    validator = turn_module.GrammarValidator()
    result = validator.validate(
        _REPAIR_SAMPLE,
        context_id=UUID(int=0),
        agent_id=MOCK_AGENT,
        attempt=1,
    )
    if result.report is None:  # pragma: no cover - the sample payload is invalid by construction
        raise AssertionError("representative repair sample unexpectedly validated")
    instruction = turn_module._repair_instruction(0, result.report, "SPEAK_TO")
    return _sha256_text(instruction)


def _record_turn_calls(
    calls: list[list[dict[str, str]]],
    *,
    prefix: str,
    hashes: dict[str, str],
    repair_notes: list[str],
) -> None:
    """Hash one turn's captured message lists and collect its repair notes."""
    for index, messages in enumerate(calls):
        if index == 0:
            label = prefix
        elif index == 1:
            label = f"{prefix}_repair"
        else:
            label = f"{prefix}_repair_{index - 1}"
        hashes[label] = _sha256_text(_canonical_json(messages))
    if len(calls) >= 2:
        base_user = calls[0][-1]["content"]
        for messages in calls[1:]:
            user_content = messages[-1]["content"]
            note = (
                user_content[len(base_user) :].strip()
                if user_content.startswith(base_user)
                else user_content
            )
            repair_notes.append(note)


def _mock_run(*, ticks: int, s2: bool, context_budget: int) -> tuple[dict[str, str], list[str]]:
    """Run deterministic scripted turns; return (message hashes, repair notes sent)."""
    hashes: dict[str, str] = {}
    repair_notes: list[str] = []

    repository = _StubRepository()
    inference = _RecordingInference(
        ScriptedInference(),
        supports_json_schema=False,
    )
    runner = turn_module.TurnRunner(
        retriever=_StubRetriever(repository),
        inference=inference,
        gatekeeper=_StubGatekeeper(),
        executor=_StubExecutor(),
        context_builder=ContextBuilder(budget_tokens=context_budget),
        session_id=MOCK_SESSION,
    )
    for tick in range(ticks):
        inference.invalid_next = True
        start = len(inference.calls)
        _run_sync(runner.run(MOCK_AGENT, tick))
        _record_turn_calls(
            inference.calls[start:],
            prefix=f"turn_{tick}",
            hashes=hashes,
            repair_notes=repair_notes,
        )

    # A deterministic repeat-dialogue scenario: the inline repeat-repair message in turn.py is
    # exercised too, so its text is part of the manifest (not a copied string).
    repeat_backend = MockInference(
        responses=[_REPEAT_SAMPLE_SAME, _REPEAT_SAMPLE_SAME, _REPEAT_SAMPLE_NEXT],
        capabilities=InferenceCapabilities(provider="manifest", supports_json_schema=True),
    )
    repeat_inference = _RecordingInference(repeat_backend, supports_json_schema=True)
    repeat_runner = turn_module.TurnRunner(
        retriever=_StubRetriever(repository),
        inference=repeat_inference,
        gatekeeper=_StubGatekeeper(),
        executor=_StubExecutor(),
        context_builder=ContextBuilder(budget_tokens=context_budget),
        session_id=MOCK_SESSION,
    )
    for repeat_tick in (0, 1):
        start = len(repeat_inference.calls)
        _run_sync(repeat_runner.run(MOCK_AGENT, repeat_tick))
        _record_turn_calls(
            repeat_inference.calls[start:],
            prefix=f"repeat_turn_{repeat_tick}",
            hashes=hashes,
            repair_notes=repair_notes,
        )

    if s2:
        s2_backend = MockInference(
            responses=[json.dumps(_S2_SAMPLE_PROPOSAL, ensure_ascii=False)],
            capabilities=InferenceCapabilities(provider="manifest", supports_json_schema=False),
        )
        s2_inference = _RecordingInference(s2_backend, supports_json_schema=False)
        synthesizer = synthesizer_module.MemorySynthesizer(
            repository=repository,
            gatekeeper=_StubGatekeeper(),
            inference=s2_inference,
            session_id=MOCK_SESSION,
        )
        _run_sync(synthesizer.run(0, agent_key=MOCK_AGENT))
        for index, messages in enumerate(s2_inference.calls):
            label = "s2_turn_0" if index == 0 else f"s2_turn_0_repair_{index}"
            hashes[label] = _sha256_text(_canonical_json(messages))

    return dict(sorted(hashes.items())), repair_notes


def _schema_hash(model: Any) -> str:
    return _sha256_text(_canonical_json(model.model_json_schema(mode="validation")))


def build_manifest(
    *,
    fixture_path: str | Path | None = None,
    ticks: int = DEFAULT_TICKS,
    s2: bool = False,
    context_budget: int = DEFAULT_CONTEXT_BUDGET,
) -> dict[str, Any]:
    """Build the deterministic V1 prompt-affecting manifest (plain dict, stable key order)."""
    if ticks < 1:
        raise ValueError("ticks must be >= 1")
    if context_budget < 1:
        raise ValueError("context_budget must be >= 1")
    path = Path(fixture_path) if fixture_path is not None else Path.cwd() / "world" / "demo_v1.json"
    if not path.is_file():
        raise FileNotFoundError(f"fixture not found: {path}")

    mock_hashes, repair_notes = _mock_run(ticks=ticks, s2=s2, context_budget=context_budget)

    repair_hashes = {
        "instruction": _repair_instruction_hash(),
        "repeat_hint": _sha256_text(str(getattr(turn_module, "_REPEAT_REPAIR_HINT", ""))),
        "mock_run": _sha256_text(_canonical_json(repair_notes)),
    }

    manifest: dict[str, Any] = {
        "action_schema_sha256": _schema_hash(turn_module.AgentDecision),
        "behaviour_sha256": _behaviour_hash(),
        "fixture_sha256": _sha256_fixture(path),
        "manifest_version": MANIFEST_VERSION,
        "max_context_tokens": int(context_budget),
        "max_decision_tokens": int(turn_module.MAX_DECISION_TOKENS),
        "mock_context_sha256": mock_hashes,
        "mode": "s1+s2" if s2 else "s1",
        "repair_texts_sha256": dict(sorted(repair_hashes.items())),
        "s2": bool(s2),
        "s2_contract_hint_sha256": _s2_contract_hint_hash(),
        "s2_proposal_schema_sha256": _schema_hash(synthesizer_module.System2Proposal),
        "s2_system_prompt_sha256": _sha256_text(str(synthesizer_module.S2_SYSTEM_PROMPT)),
        "structured_hint_sha256": _structured_hint_hashes(),
        "system_prompt_sha256": _sha256_text(str(turn_module.SYSTEM_PROMPT)),
        "ticks": int(ticks),
    }
    return dict(sorted(manifest.items()))


def manifest_hashes(manifest: Mapping[str, Any]) -> dict[str, str]:
    """Flat ``{dotted_name: hash}`` view of every hash field in a manifest."""
    flat: dict[str, str] = {}

    def walk(prefix: str, value: Any) -> None:
        if isinstance(value, Mapping):
            for key in sorted(value):
                walk(f"{prefix}.{key}" if prefix else str(key), value[key])
            return
        root = prefix.split(".", 1)[0]
        if isinstance(value, str) and root.endswith("_sha256"):
            flat[prefix] = value

    walk("", manifest)
    return dict(sorted(flat.items()))


def evaluate_eligibility(
    base: Mapping[str, Any],
    new: Mapping[str, Any],
    *,
    activation_count: int = 0,
    measurement_gate: bool = False,
    digest_changed: bool = False,
    dispatch_changed: bool = False,
) -> dict[str, Any]:
    """V6 eligibility: mandatory provider pair vs mock re-stamp with the manifest pair."""
    base_hashes = manifest_hashes(base)
    new_hashes = manifest_hashes(new)
    changed_hashes = sorted(
        key
        for key in set(base_hashes) | set(new_hashes)
        if base_hashes.get(key) != new_hashes.get(key)
    )
    changed_fields = sorted(field for field in CONFIG_FIELDS if base.get(field) != new.get(field))

    reasons: list[str] = []
    if changed_hashes:
        reasons.append("manifest_hash_changed")
    if changed_fields:
        reasons.append("prompt_surface_config_changed")
    if activation_count <= 0:
        reasons.append("no_prior_activation")
    if measurement_gate:
        reasons.append("measurement_gate")
    if digest_changed:
        reasons.append("digest_semantics_changed")
    if dispatch_changed:
        reasons.append("dispatch_semantics_changed")
    reasons.sort()

    pair_required = bool(reasons)
    verdict = {
        "activation_count": int(activation_count),
        "changed_fields": changed_fields,
        "changed_hashes": changed_hashes,
        "digest_changed": bool(digest_changed),
        "dispatch_changed": bool(dispatch_changed),
        "manifest_pair": {
            "base_manifest_sha256": _sha256_text(_canonical_json(dict(base))),
            "hashes_equal": not changed_hashes and not changed_fields,
            "new_manifest_sha256": _sha256_text(_canonical_json(dict(new))),
        },
        "measurement_gate": bool(measurement_gate),
        "pair_required": pair_required,
        "reasons": reasons,
        "verdict": "pair_required" if pair_required else "mock_restamp",
    }
    return dict(sorted(verdict.items()))


def _render_json(payload: Mapping[str, Any]) -> str:
    return json.dumps(payload, sort_keys=True, ensure_ascii=False, indent=2) + "\n"


def _emit(text: str, out: str | Path | None) -> None:
    if out is None:
        sys.stdout.write(text)
        return
    target = Path(out)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Deterministic prompt manifest and V6 eligibility helper (D70-T1)."
    )
    parser.add_argument(
        "--fixture", default=None, help="world fixture JSON (default: cwd/world/demo_v1.json)"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    manifest = subparsers.add_parser("manifest", help="build the deterministic prompt manifest")
    manifest.add_argument(
        "--fixture", dest="fixture_after", default=None, help="world fixture JSON override"
    )
    manifest.add_argument("--out", default=None, help="write the manifest JSON to this path")
    manifest.add_argument("--ticks", type=int, default=DEFAULT_TICKS, help="mock run ticks")
    manifest.add_argument("--s2", action="store_true", help="include the System 2 surface")
    manifest.add_argument(
        "--context-budget",
        type=int,
        default=DEFAULT_CONTEXT_BUDGET,
        help="S1 context token budget",
    )

    eligibility = subparsers.add_parser(
        "eligibility", help="classify a manifest pair into pair_required vs mock_restamp"
    )
    eligibility.add_argument("--base", required=True, help="base manifest JSON")
    eligibility.add_argument("--new", required=True, help="new manifest JSON")
    eligibility.add_argument(
        "--activation-count", type=int, default=0, help="prior recorded activations (0 = none)"
    )
    eligibility.add_argument("--measurement-gate", action="store_true")
    eligibility.add_argument("--digest-changed", action="store_true")
    eligibility.add_argument("--dispatch-changed", action="store_true")
    eligibility.add_argument("--out", default=None, help="write the verdict JSON to this path")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    if args.command == "manifest":
        fixture = getattr(args, "fixture_after", None) or args.fixture
        manifest = build_manifest(
            fixture_path=fixture,
            ticks=args.ticks,
            s2=args.s2,
            context_budget=args.context_budget,
        )
        _emit(_render_json(manifest), args.out)
        return 0

    base = json.loads(Path(args.base).read_text(encoding="utf-8"))
    new = json.loads(Path(args.new).read_text(encoding="utf-8"))
    verdict = evaluate_eligibility(
        base,
        new,
        activation_count=args.activation_count,
        measurement_gate=args.measurement_gate,
        digest_changed=args.digest_changed,
        dispatch_changed=args.dispatch_changed,
    )
    _emit(_render_json(verdict), args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
