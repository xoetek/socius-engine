#!/usr/bin/env python3
"""X2-T5.5 — reproducible external-provider A/B arm.

Runs the reference scenario for a fixed number of ticks against an OpenAI-compatible provider,
records full provenance and the per-arm metric block, and writes a JSONL trace plus ``summary.json``
in a **fresh** output directory. The "before" arm is not re-sampled here: it is the recorded
baseline commit ``4386cac`` (see ``benchmarks/results/external/ab-summary.json``).

Usage:
    uv run python benchmarks/harness/ab_external.py --arm B_d21 --ticks 80 --seed 42 \
        --capture-rejections --out benchmarks/results/external/ab-armB-d21
    uv run python benchmarks/harness/ab_external.py --arm B+S2 --ticks 80 --seed 42 --s2 \
        --capture-rejections --out benchmarks/results/external/ab-armB-s2-d20
    uv run python benchmarks/harness/ab_external.py --assemble benchmarks/results/external

The bare-run ``--out`` default is the current gate's arm (``ab-armB-d21``), so an unqualified run
can never overwrite a historical arm directory. The X2 arms (``ab-armB-final`` /
``ab-armB-s2-final``), the D16 arms (``ab-armB-d16`` / ``ab-armB-s2-d16``) and the D20 arms
(``ab-armB-d20`` / ``ab-armB-s2-d20``) stay tracked; ``--assemble`` reads their summaries read-only
and never rewrites them (D16-T4).

D70 V4 (bounded matrix workers): ``--matrix PATH`` reads a non-empty JSON list of arm specs (each
with required ``arm`` and ``out``; optional ``s2``, ``planner``, ``seed``, ``ticks``,
``context_tokens`` and ``database``), merged over the CLI defaults per arm. ``--planner`` /
``--no-planner`` (default ``--planner``) toggles ``TickEngine(enable_planner=...)``; single-arm
runs keep the planner on by default. At most ``--workers`` arms (1..4; ``1`` runs strictly
serially) are in flight; every arm gets its own Neo4j database derived by ``arm_database`` and the
matrix writes a deterministic, arm-sorted ``matrix-summary.json`` into ``--matrix-out DIR``
(default: the parent directory of the first arm's ``out``). Failed and incomplete arms are recorded
there with a reason, never dropped. ``--database`` overrides the base database (single-arm: used
as-is; matrix: the per-arm prefix). ``--assemble`` adds a deterministic ``matrix`` block when
``matrix-summary.json`` is present next to the other artefacts.

D50: matrix summaries gain deterministic ``evaluation`` (per-arm median/min-max over seeds,
pooled counts/recomputed rates, and audit ``rows``) and ``degradation`` (per-arm x seed, per-arm
and pooled rates with transport causes excluded from the reducible target; reported, never
enforced) aggregates computed from the completed arm summaries. ``--assemble-matrix PATH`` builds
the same deterministic matrix summary from already-written per-arm ``summary.json`` files without
running a provider or database.

D75-T1: ``--cognitive-budget N`` passes ``ActivationScheduler(cognitive_budget=N)`` into
``TickEngine`` (``0`` = ``Settings.cognitive_budget``, default 8 — the per-tick active-agent cap);
the summary records the knob and the per-tick active counts/histogram, and ``--matrix`` specs
accept ``cognitive_budget`` (int >= 1) merged over the CLI default.
"""

from __future__ import annotations

import argparse
import asyncio
import inspect
import json
import os
import re
import statistics
import subprocess
import sys
import time
from collections.abc import Awaitable, Callable, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

try:  # ``python benchmarks/harness/ab_external.py`` puts ``benchmarks/harness/`` on sys.path
    from metrics import (  # type: ignore[import-not-found]
        DEMO_INTENDED_FACT,
        DEMO_INTENDED_TASK,
        degradation_from_summaries,
        id_leakage_from_texts,
        metrics_from_reports,
        ratio_block,
        scenario_agent_names,
        scenario_effects,
        scenario_movement,
        scenario_roster,
        trust_graph_shape,
        utterances_from_reports,
    )
    from prompt_capture import PromptCapture  # type: ignore[import-not-found]
except ImportError:  # imported as ``bench.ab_external`` (assemble / tests)
    from benchmarks.harness.metrics import (  # type: ignore[no-redef]
        DEMO_INTENDED_FACT,
        DEMO_INTENDED_TASK,
        degradation_from_summaries,
        id_leakage_from_texts,
        metrics_from_reports,
        ratio_block,
        scenario_agent_names,
        scenario_effects,
        scenario_movement,
        scenario_roster,
        trust_graph_shape,
        utterances_from_reports,
    )
    from benchmarks.harness.prompt_capture import PromptCapture  # type: ignore[no-redef]

from socius_engine.config import Settings, get_settings
from socius_engine.domain import WorldFixture, redact
from socius_engine.domain.prompts_pl import S2_SUMMARY_MAX_CHARS, bound_s2_summary
from socius_engine.graph import (
    GraphRAGRetriever,
    GraphRepository,
    MigrationRunner,
    create_async_driver,
    load_fixture,
)
from socius_engine.graph.maintenance import reset_world
from socius_engine.graph.writer import Writer
from socius_engine.inference import build_inference
from socius_engine.orchestrator import (
    ActionExecutor,
    ActivationScheduler,
    BatchCoordinator,
    ContextBuilder,
    EventQueue,
    MemorySynthesizer,
    TickEngine,
    TransactionGatekeeper,
    TurnRunner,
)
from socius_engine.orchestrator.turn import MAX_DECISION_TOKENS
from socius_engine.simulation import ScriptedAdapter
from socius_engine.telemetry import TraceWriter

AGENTS = ("kael", "barris", "marta")
WORLD = Path(__file__).resolve().parents[2] / "world" / "demo_v1.json"

# Arm A is a historical baseline and is never re-sampled (TASKS X2-T3/T5.5). The full object id and
# the trace it produced are recorded here so the tracked summary carries complete provenance.
ARM_A_COMMIT = "4386caceaee187554d98cbc789bdd8460770ed5a"
ARM_A_TRACE = "benchmarks/results/external/ab-armA/demo-42/trace.jsonl"
ARM_A_COMMAND = (
    "MAX_CONTEXT_TOKENS=1200 uv run socius run --scenario demo --ticks 80 --seed 42 "
    "--out benchmarks/results/external/ab-armA"
)
# D16-T4: fresh arms, fresh directories, fresh traces. The historical X2 arms stay tracked and are
# still replay-verified; ``--assemble`` reads their summaries read-only.
ARM_B_DIR = "ab-armB-d16"
ARM_B_S2_DIR = "ab-armB-s2-d16"
ARM_B_TRACE = f"benchmarks/results/external/{ARM_B_DIR}/trace.jsonl"
ARM_B_S2_TRACE = f"benchmarks/results/external/{ARM_B_S2_DIR}/trace.jsonl"
# D20-T6: the fresh arms measured at the D20 gate. The D16/X2 directories stay tracked and are
# never re-sampled or rewritten; ``--assemble`` refreshes only these two from their own traces.
ARM_B_D20_DIR = "ab-armB-d20"
ARM_B_S2_D20_DIR = "ab-armB-s2-d20"
ARM_B_D20_TRACE = f"benchmarks/results/external/{ARM_B_D20_DIR}/trace.jsonl"
ARM_B_S2_D20_TRACE = f"benchmarks/results/external/{ARM_B_S2_D20_DIR}/trace.jsonl"
# D21-T3/T4: the prompt-contract pair. The baseline is measured at the gate's initial HEAD (old
# hint); the treatment is measured at the commit that removes `rationale` from the action shapes.
ARM_B_D21_BASE_DIR = "ab-armB-d21-base"
ARM_B_D21_DIR = "ab-armB-d21"
ARM_B_D21_BASE_TRACE = f"benchmarks/results/external/{ARM_B_D21_BASE_DIR}/trace.jsonl"
ARM_B_D21_TRACE = f"benchmarks/results/external/{ARM_B_D21_DIR}/trace.jsonl"
X2_ARM_B_DIR = "ab-armB-final"
X2_ARM_B_S2_DIR = "ab-armB-s2-final"
X2_ARM_B_TRACE = f"benchmarks/results/external/{X2_ARM_B_DIR}/trace.jsonl"
X2_ARM_B_S2_TRACE = f"benchmarks/results/external/{X2_ARM_B_S2_DIR}/trace.jsonl"
# Deterministic post-fix trace (MockInference) proving the captured error_detail names the field.
POSTFIX_TRACE = "benchmarks/evidence/postfix-rationale/trace.jsonl"


# D25-T4: opt-in prompt capture writes this sidecar next to the trace. It is gitignored by policy
# (the arm directory only re-includes *.json/*.csv) and never enters a TickReport or summary.json.
PROMPT_SIDECAR = "prompts.jsonl"


def _resolve_fixture(scenario: str, seed: int) -> Path:
    """D56-T3: resolve ``--scenario`` (empty = tracked demo, else name or fixture path)."""
    if not scenario:
        return WORLD
    from socius_engine.cli.commands.common import scenario_path

    return scenario_path(scenario, seed=seed)


def _scenario_label(scenario: str, fixture_path: Path, seed: int) -> str:
    """D56-T3: deterministic scenario label recorded in the arm summary."""
    if scenario in ("", "demo"):
        return f"demo-{seed}"
    if scenario == "scale":
        return f"scale-{seed}"
    return f"{fixture_path.stem}-{seed}"


def _scenario_effects(world_path: Path = WORLD) -> dict[str, Any]:
    """D25-T2: the scenario's initial effects, read from the tracked world fixture.

    D50-T1 attaches the movement descriptor next to the outcome descriptor here (not inside
    ``scenario_effects``, whose legacy golden output must stay byte-identical). D56-T3: the demo
    fixture keeps the exact ``DEMO_INTENDED_TASK``/``DEMO_INTENDED_FACT`` pair; another fixture
    uses that pair when present, else its first task/fact key (or ``""``).
    """
    world = json.loads(world_path.read_text(encoding="utf-8"))
    task_keys = [
        str(item["key"])
        for item in world.get("tasks", [])
        if isinstance(item, Mapping) and "key" in item
    ]
    fact_keys = [
        str(item["key"])
        for item in world.get("facts", [])
        if isinstance(item, Mapping) and "key" in item
    ]
    intended_task = (
        DEMO_INTENDED_TASK
        if DEMO_INTENDED_TASK in task_keys
        else (task_keys[0] if task_keys else "")
    )
    intended_fact = (
        DEMO_INTENDED_FACT
        if DEMO_INTENDED_FACT in fact_keys
        else (fact_keys[0] if fact_keys else "")
    )
    effects: dict[str, Any] = scenario_effects(
        world, intended_task=intended_task, intended_fact=intended_fact
    )
    effects["movement"] = scenario_movement(world)
    # D71-T1: roster (and display names) via the effects descriptor; scenario_effects itself stays
    # byte-identical for the legacy golden pin.
    effects["roster"] = scenario_roster(world)
    effects["roster_names"] = scenario_agent_names(world)
    return effects


def _summary_metrics(
    reports: list[Any],
    *,
    world_path: Path = WORLD,
    trust_graph: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """D47-T5: the summary metric block merges degraded-turn codes into ``errors``.

    ``metrics_from_reports`` records rejection failures in ``errors`` and turn-level degraded
    codes (e.g. ``E_STALE_SNAPSHOT``) in ``degraded_reasons``. The summary's ``errors`` view is
    the union per code, taking the larger of the two counts so a code present in both views is
    not double counted. D56-T3: effects come from ``world_path`` and the graph snapshot shape is
    injected via ``trust_graph``.
    """
    metrics = metrics_from_reports(
        reports, effects=_scenario_effects(world_path), trust_graph=trust_graph
    )
    errors = dict(metrics.get("errors", {}))
    for code, count in metrics.get("degraded_reasons", {}).items():
        errors[code] = max(errors.get(code, 0), count)
    metrics["errors"] = dict(sorted(errors.items()))
    return metrics


def _git(*args: str) -> str:
    try:
        return subprocess.run(
            ["git", *args], capture_output=True, text=True, check=False
        ).stdout.strip()
    except OSError:
        return ""


async def _resolve_model_id(model: Any | None) -> dict[str, str] | None:
    """``GET /models`` identity of the arm's model, or ``None`` (D16-T2.2, never fatal).

    ``MockInference`` has no ``resolve_model_id``, so the attribute is probed instead of assumed;
    observability must not be able to abort a measurement run.
    """
    resolver = getattr(model, "resolve_model_id", None)
    if not callable(resolver):
        return None
    try:
        resolved = await resolver()
    except Exception:  # pragma: no cover - the client itself never raises
        return None
    return resolved if isinstance(resolved, dict) else None


# --- D70 V4/V5: per-arm database, usage meter and pure summary shaping ------------------------


def arm_database(base_database: str, arm: str, *, matrix: bool) -> str:
    """The Neo4j database one arm runs on (D70 V4).

    Single-arm mode uses ``base_database`` unchanged so the serial path is byte-identical to the
    pre-D70 harness; matrix mode derives a deterministic, arm-specific name
    ``f"{base_database}__{slug}"`` where the slug lowercases the arm and maps every non
    ``[a-z0-9]`` character to ``_``.
    """
    if not matrix:
        return base_database
    slug = re.sub(r"[^a-z0-9]", "_", arm.lower())
    return f"{base_database}__{slug}"


def _int_token(value: Any) -> int | None:
    """A provider-reported token count, or ``None``: never estimated, never fabricated."""
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    return None


class _UsageMeter:
    """Instrumented pass-through proxy around one inference client (D70 V5).

    Counts ``generate`` calls and provider attempts (on success from ``InferenceOutcome.attempts``,
    on exception from ``InferenceClientError.attempts`` or 1) and sums provider-reported token
    counts. Tokens are recorded only when an outcome reports an integer for that field: a field the
    provider never reported stays ``None`` (never estimated). Every attribute other than
    ``generate`` is forwarded to the wrapped client, so provenance still describes the real model.
    """

    def __init__(self, inner: Any) -> None:
        self._inner = inner
        self.calls = 0
        self.attempts = 0
        self._tokens: dict[str, int] = {
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
        }
        self._reported: dict[str, bool] = {
            "prompt_tokens": False,
            "completion_tokens": False,
            "total_tokens": False,
        }

    def __getattr__(self, name: str) -> Any:
        return getattr(self._inner, name)

    async def generate(self, *args: Any, **kwargs: Any) -> Any:
        self.calls += 1
        try:
            outcome = await self._inner.generate(*args, **kwargs)
        except Exception as exc:
            self.attempts += int(getattr(exc, "attempts", 1) or 1)
            raise
        self.attempts += int(getattr(outcome, "attempts", 1) or 1)
        for field in ("prompt_tokens", "completion_tokens", "total_tokens"):
            value = _int_token(getattr(outcome, field, None))
            if value is not None:
                self._tokens[field] += value
                self._reported[field] = True
        return outcome

    async def probe(self) -> Any:
        return await self._inner.probe()

    async def warmup(self, *args: Any, **kwargs: Any) -> Any:
        return await self._inner.warmup(*args, **kwargs)

    async def resolve_model_id(self) -> dict[str, str] | None:
        resolver = getattr(self._inner, "resolve_model_id", None)
        if not callable(resolver):
            return None
        resolved = await resolver()
        return resolved if isinstance(resolved, dict) else None

    async def close(self) -> None:
        closer = getattr(self._inner, "close", None)
        if callable(closer):
            await closer()

    def snapshot(self) -> dict[str, Any]:
        """The meter's current counts; unreported token fields are ``None``."""
        return {
            "calls": self.calls,
            "attempts": self.attempts,
            "prompt_tokens": (
                self._tokens["prompt_tokens"] if self._reported["prompt_tokens"] else None
            ),
            "completion_tokens": (
                self._tokens["completion_tokens"] if self._reported["completion_tokens"] else None
            ),
            "total_tokens": (
                self._tokens["total_tokens"] if self._reported["total_tokens"] else None
            ),
            "tokens_reported": any(self._reported.values()),
        }


def _meters_total_tokens(meters: Sequence[Any]) -> int | None:
    """Sum the meters' known ``total_tokens`` values; ``None`` when none reported it."""
    values: list[int] = []
    for meter in meters:
        value = meter.snapshot().get("total_tokens")
        if isinstance(value, int) and not isinstance(value, bool):
            values.append(value)
    return sum(values) if values else None


def _usage_block(meters: Sequence[_UsageMeter], *, wall_s: float) -> dict[str, Any]:
    """Merge the S1/S2 usage meters into the summary's ``usage`` block (D70 V5)."""
    snapshots = [meter.snapshot() for meter in meters]

    def token_total(field: str) -> int | None:
        values = [s[field] for s in snapshots if s[field] is not None]
        return sum(values) if values else None

    return {
        "calls": sum(int(s["calls"]) for s in snapshots),
        "attempts": sum(int(s["attempts"]) for s in snapshots),
        "prompt_tokens": token_total("prompt_tokens"),
        "completion_tokens": token_total("completion_tokens"),
        "total_tokens": token_total("total_tokens"),
        "tokens_reported": any(bool(s["tokens_reported"]) for s in snapshots),
        "wall_s": round(float(wall_s), 2),
    }


def _summary_shaping(
    *,
    reports: Sequence[Any],
    ticks_requested: int,
    metrics: Mapping[str, Any],
    meters: Sequence[_UsageMeter],
    wall_s: float,
    declared_budget_tokens: int | None = None,
) -> dict[str, Any]:
    """D70 V5 additive summary fields: usage, incomplete flag and the degraded-rate block.

    A pure function over the recorded reports, the metrics block and the usage meters (no Neo4j,
    no clock), so the additive shape is unit-testable without a live database. ``incomplete`` is
    derived from the actual report count against the requested tick count, plus D56-T3's hard
    token-budget stop rule: when a declared budget is exceeded the run is incomplete and
    ``budget_ok`` is false.
    """
    ticks_completed = len(reports)
    usage = _usage_block(meters, wall_s=wall_s)
    total_tokens = usage["total_tokens"]
    declared = (
        declared_budget_tokens
        if declared_budget_tokens is not None and declared_budget_tokens > 0
        else None
    )
    ticks_incomplete = ticks_completed < ticks_requested
    budget_exceeded = declared is not None and total_tokens is not None and total_tokens > declared
    reasons: list[str] = []
    if ticks_incomplete:
        reasons.append(f"ticks_completed {ticks_completed} < ticks_requested {ticks_requested}")
    if budget_exceeded:
        reasons.append(
            f"token budget exceeded: total_tokens {total_tokens} > "
            f"declared_budget_tokens {declared}"
        )
    incomplete = ticks_incomplete or budget_exceeded
    budget_ok = (
        True
        if declared is None
        else (total_tokens is not None and total_tokens <= declared and not incomplete)
    )
    degraded = int(metrics.get("degraded", 0) or 0)
    turns = int(metrics.get("turns", 0) or 0)
    reported_conflict_retry = sum(
        int(getattr(turn, "conflict_retry", 0) or 0)
        for report in reports
        for turn in report.agents
        if turn.action_type != "ROUTINE"
    )
    conflict_retry = (
        int(metrics["conflict_retry"]) if "conflict_retry" in metrics else reported_conflict_retry
    )
    return {
        "usage": usage,
        "incomplete": incomplete,
        "incomplete_reason": "; ".join(reasons) if reasons else None,
        "degraded": degraded,
        "turns": turns,
        "degraded_rate": round(degraded / max(1, turns), 4),
        "degraded_reasons": dict(sorted((metrics.get("degraded_reasons") or {}).items())),
        "conflict_retry": conflict_retry,
        "declared_budget_tokens": declared,
        "budget_tokens_used": total_tokens,
        "budget_ok": budget_ok,
    }


def _resolved_cognitive_budget(args: Any, settings: Any = None) -> int:
    """D75-T1: resolve the per-tick active budget (CLI > Settings > Settings default).

    ``args.cognitive_budget`` wins when positive; ``0``/absent falls back to
    ``settings.cognitive_budget`` when it is a valid positive int, else to
    ``Settings.model_fields["cognitive_budget"].default``. A negative requested value is a caller
    error and raises ``ValueError``; bools and non-int values are ignored as invalid.
    """
    requested = getattr(args, "cognitive_budget", 0)
    if isinstance(requested, bool) or not isinstance(requested, int):
        requested = 0
    if requested < 0:
        raise ValueError(
            f"--cognitive-budget must be >= 0 (0 = Settings.cognitive_budget), got {requested}"
        )
    if requested > 0:
        return requested
    candidate = getattr(settings, "cognitive_budget", None)
    if isinstance(candidate, int) and not isinstance(candidate, bool) and candidate >= 1:
        return candidate
    return int(Settings.model_fields["cognitive_budget"].default)


DIALOGUE_SAMPLE_WINDOW = 40
DIALOGUE_SAMPLE_LIMIT_PER_AGENT = 20
DIALOGUE_SAMPLE_CAP = 12


def _dialogue_sample_descriptor() -> dict[str, Any]:
    """D71-T1: honest descriptor of the summary's mixed horizon dialogue sample."""
    return {
        "kind_filter": "mixed",
        "window": DIALOGUE_SAMPLE_WINDOW,
        "limit_per_agent": DIALOGUE_SAMPLE_LIMIT_PER_AGENT,
        "cap": DIALOGUE_SAMPLE_CAP,
        "order": (
            "one recent_events_targets query per roster agent (newest first, limit_per_agent); "
            "deduplicate by (tick, summary); sort ascending by (tick, summary); keep the last cap "
            "rows (highest ticks); mixed event kinds, not a speech-only corpus"
        ),
        "source_query": "recent_events_targets (harness-only, with named listener target)",
        "dedup_key": "(tick, summary)",
        "speech_only_filter": (
            "dialogue_speech_only is the subset of this selected sample with "
            "in_degeneracy_corpus=true"
        ),
    }


def _s2_committed_rows(synthesizer: Any) -> list[dict[str, Any]]:
    """D91-D6: additive per-committed-S2 evidence rows (agent, bound cut, stored text)."""
    committed = getattr(synthesizer, "committed", None) or []
    rows: list[dict[str, Any]] = []
    for p in committed:
        raw_summary = str(p.summary)
        summary_stored = bound_s2_summary(raw_summary)
        rows.append(
            {
                "proposal_id": str(p.proposal_id),
                "kind": p.kind,
                "tick": p.produced_at_tick,
                "summary": raw_summary[:300],
                "agent_id": getattr(p, "agent_id", None),
                "summary_stored": summary_stored,
                "summary_cut": len(raw_summary) > S2_SUMMARY_MAX_CHARS,
                "summary_chars": len(summary_stored),
            }
        )
    return rows


def _summary_result(
    *,
    args: argparse.Namespace,
    settings: Any,
    caps: Any,
    s2_caps: Any,
    model_resolved: dict[str, str] | None,
    s2_resolved: dict[str, str] | None,
    s2_committed: list[dict[str, Any]],
    synthesizer: Any,
    reports: Sequence[Any],
    dialogue: list[dict[str, Any]],
    capture: bool,
    capture_prompts: bool,
    excerpt_chars: int,
    reset_verified: bool,
    wall: float,
    database: str,
    trace_path: Path,
    metrics: Mapping[str, Any],
    meters: Sequence[_UsageMeter],
    commit: str,
    dirty: bool,
    command: str,
    timestamp: str,
    agents: Sequence[str] | None = None,
    scenario: str | None = None,
    batch_size: int | None = None,
    declared_budget_tokens: int | None = None,
    dialogue_selection: Mapping[str, Any] | None = None,
    dialogue_speech_only: Sequence[Mapping[str, Any]] | None = None,
    cognitive_budget: int | None = None,
) -> dict[str, Any]:
    """Build one arm's ``summary.json`` object (pure; no Neo4j, no clock).

    Existing keys keep their names and meaning; D70 adds only the V5 additive fields
    (``usage``, ``incomplete``/``incomplete_reason``, ``degraded``/``turns``/``degraded_rate``/
    ``degraded_reasons``/``conflict_retry``) and V4's per-arm ``database``. D56-T3 adds the
    fixture-derived roster/scenario, batch size, declared budget, model tiers, token cost block
    and the additive ``society`` block from ``metrics_from_reports``. D76 adds only the additive
    S2 diagnostics inside ``s2`` (``committed_by_kind``, ``committed_count``, ``rejected_count``)
    alongside the existing ``calls``/``skipped``/``barrier_skipped``/``committed``/``rejected``/
    ``rejection_reasons`` fields. D75 adds the ``cognitive_budget`` parameter and only the
    additive ``activation_scheduler`` summary block; no existing key or meaning changes. D79
    adds only the additive ``rejected_by_kind`` per-kind rejected counts alongside the D76
    diagnostics; no existing key or meaning changes.
    """
    resolved_agents = list(agents) if agents is not None else list(AGENTS)
    resolved_scenario = scenario if scenario is not None else "demo-42"
    resolved_batch_size = (
        batch_size if batch_size is not None else (getattr(args, "batch_size", 0) or 0)
    )
    resolved_declared = (
        declared_budget_tokens
        if declared_budget_tokens is not None
        else getattr(args, "budget_tokens", 0)
    )
    extras = _summary_shaping(
        reports=reports,
        ticks_requested=args.ticks,
        metrics=metrics,
        meters=meters,
        wall_s=wall,
        declared_budget_tokens=resolved_declared,
    )
    usage = extras["usage"]
    resolved_system2_every = int(getattr(args, "system2_every", 10) or 10)
    s2_texts = [str(item.get("summary") or "") for item in s2_committed]
    s2_id_leakage = id_leakage_from_texts(s2_texts)
    degeneracy_metrics = metrics.get("degeneracy") if isinstance(metrics, Mapping) else None
    if isinstance(degeneracy_metrics, Mapping):
        nested_id = degeneracy_metrics.get("id_leakage")
        if isinstance(nested_id, Mapping) and isinstance(nested_id.get("s2_summaries"), Mapping):
            s2_id_leakage = dict(nested_id["s2_summaries"])
    s2_calls = int(getattr(synthesizer, "calls", 0) or 0) if synthesizer is not None else 0
    s2_barrier_skipped = (
        int(getattr(synthesizer, "barrier_skipped", 0) or 0) if synthesizer is not None else 0
    )
    s2_skipped = (
        int(getattr(synthesizer, "skipped", 0) or 0) + s2_barrier_skipped
        if synthesizer is not None
        else 0
    )
    s2_rejected = list(getattr(synthesizer, "rejected", [])) if synthesizer is not None else []
    kind_counts: dict[str, int] = {}
    for item in s2_committed:
        kind = str(item.get("kind") or "UNKNOWN") if isinstance(item, Mapping) else "UNKNOWN"
        kind_counts[kind] = kind_counts.get(kind, 0) + 1
    committed_by_kind = {kind: kind_counts[kind] for kind in sorted(kind_counts)}
    raw_rejected_by_kind = (
        getattr(synthesizer, "rejected_by_kind", {}) if synthesizer is not None else {}
    )
    rejected_counts = {
        str(kind): int(count or 0) for kind, count in (raw_rejected_by_kind or {}).items()
    }
    rejected_by_kind = {kind: rejected_counts[kind] for kind in sorted(rejected_counts)}
    selection = (
        dict(dialogue_selection)
        if isinstance(dialogue_selection, Mapping)
        else _dialogue_sample_descriptor()
    )
    resolved_cognitive_budget = (
        cognitive_budget
        if cognitive_budget is not None
        else _resolved_cognitive_budget(args, settings)
    )
    per_tick_active = [int(getattr(report, "cognitive_active", 0) or 0) for report in reports]
    histogram_counts: dict[int, int] = {}
    for active_count in per_tick_active:
        histogram_counts[active_count] = histogram_counts.get(active_count, 0) + 1
    activation_scheduler = {
        "setting": "Settings.cognitive_budget",
        "cognitive_budget": resolved_cognitive_budget,
        "ticks": len(per_tick_active),
        "per_tick_active": per_tick_active,
        "active_histogram": {
            str(active_count): histogram_counts[active_count]
            for active_count in sorted(histogram_counts)
        },
        "max_active_observed": max(per_tick_active, default=0),
        "ticks_at_cap": sum(
            1 for active_count in per_tick_active if active_count >= resolved_cognitive_budget
        ),
    }
    return {
        "arm": args.arm,
        "commit": commit,
        "dirty": dirty,
        "command": command,
        "timestamp": timestamp,
        "ticks_requested": args.ticks,
        "ticks_completed": len(reports),
        "seed": args.seed,
        "agents": resolved_agents,
        "scenario": resolved_scenario,
        "batch_size": resolved_batch_size,
        "system2_every": resolved_system2_every,
        "database": database,
        "provider": "deepseek" if "deepseek" in settings.llm_base_url else "openai_compatible",
        "endpoint": settings.llm_base_url,
        "model": caps.model,
        "model_resolved": model_resolved,
        "capabilities": {
            "json_schema": caps.supports_json_schema,
            "json_object": caps.supports_json_object,
            "grammar": caps.supports_grammar,
        },
        "s2": {
            "enabled": bool(args.s2),
            "endpoint": settings.llm_system2_base_url,
            "model": s2_caps.model if s2_caps is not None else None,
            "model_resolved": s2_resolved,
            "every_n_ticks": resolved_system2_every,
            "calls": s2_calls,
            "skipped": s2_skipped,
            "barrier_skipped": s2_barrier_skipped,
            "committed": s2_committed,
            "committed_by_kind": committed_by_kind,
            "committed_count": len(s2_committed),
            "rejected_by_kind": rejected_by_kind,
            "rejected": s2_rejected,
            "rejected_count": len(s2_rejected),
            "rejection_reasons": dict(getattr(synthesizer, "rejection_reasons", {}))
            if synthesizer is not None
            else {},
            "last_rejection": (
                synthesizer.last_rejection.model_dump(mode="json")
                if synthesizer is not None and synthesizer.last_rejection is not None
                else None
            ),
            "id_leakage": s2_id_leakage,
        },
        "capture_rejections": capture,
        # D25-T4: the flag only. No prompt text ever reaches summary.json.
        "capture_prompts": capture_prompts,
        "prompt_sidecar": PROMPT_SIDECAR if capture_prompts else None,
        "rejection_excerpt_chars": excerpt_chars,
        "max_context_tokens": args.context_tokens,
        # D16-T2.2: the full run configuration, so two arms cannot differ silently.
        "max_decision_tokens": MAX_DECISION_TOKENS,
        "retries": settings.llm_max_retries,
        "ttft_deadline_ms": args.ttft_deadline_ms,
        "timeout_ms": settings.llm_timeout_ms,
        "reset_verified": reset_verified,
        "planner": bool(getattr(args, "planner", True)),
        "activation_scheduler": activation_scheduler,
        "wall_s": round(wall, 2),
        "pause_s": args.pause,
        "metrics": metrics,
        "evaluation": metrics.get("evaluation", {}),
        "degradation": degradation_from_summaries(
            [{"arm": args.arm, "seed": args.seed, "metrics": metrics}]
        )["per_arm_seed"][0],
        "dialogue": dialogue,
        "dialogue_sample_selection": selection,
        "dialogue_speech_only": [
            dict(row) for row in (dialogue_speech_only if dialogue_speech_only is not None else [])
        ],
        "trace": str(trace_path),
        "model_tiers": {
            "s1": {"model": caps.model, "resolved": model_resolved},
            "s2": {
                "model": s2_caps.model if s2_caps is not None else None,
                "resolved": s2_resolved,
            },
        },
        "cost": {
            "unit": "tokens",
            "prompt_tokens": usage["prompt_tokens"],
            "completion_tokens": usage["completion_tokens"],
            "total_tokens": usage["total_tokens"],
            "wall_s": round(wall, 2),
            "usd": None,
            "note": (
                "provider did not report monetary cost; token usage and wall seconds are recorded"
            ),
        },
        "society": metrics.get("society", {}),
        **extras,
    }


async def _run(args: argparse.Namespace, database: str | None = None) -> int:
    settings = get_settings()
    cognitive_budget = _resolved_cognitive_budget(args, settings)
    # D70 V4: single-arm mode uses the base database unchanged; matrix mode passes the per-arm
    # database explicitly, so this never mutates the global environment.
    database = database or getattr(args, "database", None) or settings.neo4j_database
    # A remote provider needs a realistic first-token budget; the local reference default (1 500 ms)
    # would abort every call at 2-8 s TTFT. Recorded in the summary.
    run_settings = settings.model_copy(update={"ttft_budget_ms": args.ttft_deadline_ms})
    out = Path(args.out)
    trace_path = out / "trace.jsonl"
    if trace_path.exists() and not args.force:
        raise SystemExit(f"refusing to reuse run directory: {trace_path} already exists")
    out.mkdir(parents=True, exist_ok=True)

    scenario_arg = getattr(args, "scenario", "") or ""
    fixture_path = _resolve_fixture(scenario_arg, args.seed)
    fixture = WorldFixture.model_validate(json.loads(fixture_path.read_text(encoding="utf-8")))
    roster = [agent.key for agent in fixture.agents]
    scenario_label = _scenario_label(scenario_arg, fixture_path, args.seed)
    effective_batch_size = int(getattr(args, "batch_size", 0) or 0) or settings.batch_size
    declared_budget_tokens = int(getattr(args, "budget_tokens", 0) or 0)
    system2_every = int(getattr(args, "system2_every", 10) or 10)
    if system2_every < 1:
        raise ValueError("--system2-every must be >= 1")

    s2_model = build_inference(run_settings, role="s2") if args.s2 else None
    model = build_inference(run_settings, role="s1")
    caps = await model.probe()
    if args.s2 and s2_model is not None:
        s2_caps = await s2_model.probe()
    else:
        s2_caps = None
    # D16-T2.2: the vendor can repoint the ``deepseek-flash`` alias between runs, so a sample
    # without the resolved provider id is not comparable. Never aborts the run.
    model_resolved = await _resolve_model_id(model)
    s2_resolved = await _resolve_model_id(s2_model) if s2_model is not None else None

    capture = (
        settings.capture_rejections
        if args.capture_rejections is None
        else bool(args.capture_rejections)
    )
    excerpt_chars = settings.rejection_excerpt_chars
    # D25-T4: the prompt capture is opt-in and lives entirely in benchmarks/harness/. The models are wrapped
    # *after* probing/resolving so the run's provenance still describes the real client.
    capture_prompts = bool(getattr(args, "capture_prompts", False))
    prompt_capture = (
        PromptCapture(
            out / PROMPT_SIDECAR,
            session_id=f"ab:{args.arm}",
            session_seed=args.seed,
            ticks=args.ticks,
            agents=roster,
        )
        if capture_prompts
        else None
    )
    # D70 V5: meter the real client *after* probe/resolve, so provenance still describes the
    # unwrapped provider client. One meter per role, merged into the summary's usage block.
    s1_meter = _UsageMeter(
        prompt_capture.wrap(model, role="s1") if prompt_capture is not None else model
    )
    s2_meter = (
        _UsageMeter(
            prompt_capture.wrap(s2_model, role="s2") if prompt_capture is not None else s2_model
        )
        if s2_model is not None
        else None
    )
    s1_model = s1_meter
    s2_inference = s2_meter
    meters = [meter for meter in (s1_meter, s2_meter) if meter is not None]

    trace: TraceWriter | None = None
    trust: dict[str, Any] | None = None
    driver = create_async_driver(
        settings.neo4j_uri, auth=(settings.neo4j_user, settings.neo4j_password)
    )
    try:
        await reset_world(driver, database=database)
        await MigrationRunner(driver, database=database).apply()
        await load_fixture(driver, fixture, database=database)

        repo = GraphRepository(driver, database=database)
        writer = Writer(driver, database=database)
        state = await repo.world_state()
        reset_verified = state["tick"] == 0 and state["graph_version"] == 0

        runner = TurnRunner(
            retriever=GraphRAGRetriever(repo),
            inference=s1_model,
            gatekeeper=TransactionGatekeeper(repo, writer),
            executor=ActionExecutor(),
            context_builder=ContextBuilder(budget_tokens=args.context_tokens),
            session_id=f"ab:{args.arm}",
            capture_rejections=capture,
            rejection_excerpt_chars=excerpt_chars,
        )
        synthesizer = None
        if args.s2 and s2_inference is not None:
            synthesizer = MemorySynthesizer(
                repository=repo,
                gatekeeper=TransactionGatekeeper(repo, writer),
                inference=s2_inference,
                session_id=f"ab:{args.arm}",
                every_n_ticks=system2_every,
                context_builder=ContextBuilder(budget_tokens=3200),
                capture_rejections=capture,
                rejection_excerpt_chars=excerpt_chars,
            )

        adapter = ScriptedAdapter()
        await adapter.initialize_world(
            fixture.model_dump(mode="json", by_alias=True), seed=args.seed
        )
        trace = TraceWriter(trace_path)
        batcher = (
            BatchCoordinator(s1_meter, batch_size=effective_batch_size)
            if effective_batch_size > 1
            else None
        )
        engine = TickEngine(
            adapter=adapter,
            event_queue=EventQueue(),
            trace=trace,
            session_seed=args.seed,
            agents=list(roster),
            session_id=f"ab:{args.arm}",
            repository=repo,
            writer=writer,
            turn_runner=runner,
            synthesizer=synthesizer,
            enable_planner=bool(getattr(args, "planner", True)),
            batcher=batcher,
            scheduler=ActivationScheduler(cognitive_budget=cognitive_budget),
        )

        started = time.perf_counter()
        reports = []
        for tick in range(args.ticks):
            if tick:
                await asyncio.sleep(args.pause)
            reports.append(await engine.run_tick(tick))
            if declared_budget_tokens > 0:
                total = _meters_total_tokens(meters)
                if total is not None and total > declared_budget_tokens:
                    break
        wall = time.perf_counter() - started

        # Let an in-flight narrator finish so its counters are recorded (never awaited by a tick).
        if synthesizer is not None:
            for _ in range(40):
                if not getattr(synthesizer, "_running", False):
                    break
                await asyncio.sleep(0.25)

        # D56-T3: trust-graph shape from the graph snapshot at the horizon (never fatal).
        try:
            shape = await repo.graph_shape()
            relationship_deltas = sum(
                1
                for p in (synthesizer.committed if synthesizer is not None else [])
                if getattr(p, "kind", None) == "RELATIONSHIP_DELTA"
            )
            trust = trust_graph_shape(
                nodes=int(shape["nodes"]),
                edges=int(shape["edges"]),
                relationship_deltas=relationship_deltas,
                source="Neo4j KNOWS graph snapshot at horizon",
            )
        except Exception:
            trust = None

        corpus = {
            (utterance.tick, utterance.speaker, utterance.text.strip())
            for utterance in utterances_from_reports(reports)
        }
        dialogue = []
        reader = getattr(repo, "recent_events_with_targets", None)
        if not callable(reader):
            reader = repo.recent_events
        for agent in roster:
            for event in await reader(
                agent,
                args.ticks,
                window=DIALOGUE_SAMPLE_WINDOW,
                limit=DIALOGUE_SAMPLE_LIMIT_PER_AGENT,
            ):
                tick_value = event.get("tick")
                actor_value = event.get("actor_key") or event.get("actor")
                summary_value = event.get("summary")
                in_corpus = (
                    event.get("kind") == "dialogue"
                    and (
                        int(tick_value or 0),
                        str(actor_value or ""),
                        str(summary_value or "").strip(),
                    )
                    in corpus
                )
                dialogue.append(
                    {
                        "tick": tick_value,
                        "actor": actor_value,
                        "target": event.get("target")
                        or event.get("target_key")
                        or event.get("target"),
                        "summary": summary_value,
                        "kind": event.get("kind"),
                        "event_key": event.get("key"),
                        "in_degeneracy_corpus": in_corpus,
                    }
                )
        dialogue = sorted(
            {(d["tick"], str(d["summary"])): d for d in dialogue}.values(),
            key=lambda d: (int(d["tick"] or 0), str(d["summary"])),
        )[-DIALOGUE_SAMPLE_CAP:]
        dialogue_speech_only = [row for row in dialogue if bool(row.get("in_degeneracy_corpus"))]
    finally:
        # Close the trace before an arm-level retry unlinks a partial trace.jsonl, and always close
        # the driver so a mid-run provider failure does not leak either resource across attempts.
        if trace is not None:
            trace.close()
        await driver.close()
        if prompt_capture is not None:
            prompt_capture.close()
        await model.close()
        if s2_model is not None:
            await s2_model.close()

    s2_committed = _s2_committed_rows(synthesizer)

    metrics = _summary_metrics(reports, world_path=fixture_path, trust_graph=trust)
    if isinstance(metrics.get("degeneracy"), dict) and isinstance(
        metrics["degeneracy"].get("id_leakage"), dict
    ):
        metrics["degeneracy"]["id_leakage"]["s2_summaries"] = id_leakage_from_texts(
            [p.summary for p in (synthesizer.committed if synthesizer is not None else [])]
        )
    result = _summary_result(
        args=args,
        settings=settings,
        caps=caps,
        s2_caps=s2_caps,
        model_resolved=model_resolved,
        s2_resolved=s2_resolved,
        s2_committed=s2_committed,
        synthesizer=synthesizer,
        reports=reports,
        dialogue=dialogue,
        capture=capture,
        capture_prompts=capture_prompts,
        excerpt_chars=excerpt_chars,
        reset_verified=reset_verified,
        wall=wall,
        database=database,
        trace_path=trace_path,
        metrics=metrics,
        meters=meters,
        commit=_git("rev-parse", "HEAD"),
        dirty=bool(
            _git(
                "status",
                "--porcelain",
                "--",
                ".",
                ":(exclude)benchmarks",
                ":(exclude)traces",
                ":(exclude).runtime",
            )
        ),
        command="uv run python " + " ".join(["benchmarks/harness/ab_external.py", *sys.argv[1:]]),
        timestamp=datetime.now(UTC).isoformat(),
        agents=roster,
        scenario=scenario_label,
        batch_size=effective_batch_size,
        declared_budget_tokens=declared_budget_tokens or None,
        dialogue_selection=_dialogue_sample_descriptor(),
        dialogue_speech_only=dialogue_speech_only,
        cognitive_budget=cognitive_budget,
    )
    (out / "summary.json").write_text(json.dumps(result, indent=1, ensure_ascii=False), "utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "dialogue"}, indent=1), flush=True)
    return 0


# --- D70 V4: matrix specs, bounded workers and transient backoff ------------------------------

_WORKERS_MIN = 1
_WORKERS_MAX = 4
_RETRYABLE_HTTP_RE = re.compile(r"retryable HTTP (?:429|5)")
_MAX_REASON_CHARS = 300
_MATRIX_SPEC_KEYS = frozenset(
    {
        "arm",
        "out",
        "s2",
        "planner",
        "seed",
        "ticks",
        "context_tokens",
        "system2_every",
        "cognitive_budget",
        "database",
    }
)


def _validate_workers(workers: int) -> int:
    """Bound ``--workers`` to 1..4 (D70 V4); anything else is a clear error."""
    if not _WORKERS_MIN <= workers <= _WORKERS_MAX:
        raise ValueError(
            f"--workers must be between {_WORKERS_MIN} and {_WORKERS_MAX} (got {workers})"
        )
    return workers


def _is_retryable_status(value: Any) -> bool:
    return (
        isinstance(value, int)
        and not isinstance(value, bool)
        and (value == 429 or 500 <= value <= 599)
    )


def _is_transient_error(exc: BaseException) -> bool:
    """True iff the exception chain names a retryable HTTP 429 or 5xx (D70 V4).

    Walks the whole chain (``__cause__``, ``__context__`` and ``InferenceClientError.cause``): a
    message naming ``retryable HTTP 429`` or any ``retryable HTTP 5xx``, or an integer status
    attribute (``status``/``status_code``/``http_status``/``code``, or ``response.status_code``)
    equal to 429 or in 500..599.
    """
    stack: list[BaseException] = [exc]
    seen: set[int] = set()
    while stack:
        current = stack.pop()
        if id(current) in seen:
            continue
        seen.add(id(current))
        if _RETRYABLE_HTTP_RE.search(str(current)):
            return True
        for attr in ("status", "status_code", "http_status", "code"):
            if _is_retryable_status(getattr(current, attr, None)):
                return True
        response = getattr(current, "response", None)
        if _is_retryable_status(getattr(response, "status_code", None)):
            return True
        for candidate in (
            getattr(current, "cause", None),
            getattr(current, "__cause__", None),
            getattr(current, "__context__", None),
        ):
            if isinstance(candidate, BaseException):
                stack.append(candidate)
    return False


async def _retry_transient(
    fn: Callable[[], Any],
    *,
    attempts: int = 3,
    base_delay_s: float = 0.5,
    max_delay_s: float = 8.0,
    sleep: Callable[[float], Any] = asyncio.sleep,
    before_retry: Callable[[], Any] | None = None,
) -> Any:
    """Retry an operation only when its exception chain names a 429/5xx (D70 V4).

    ``attempts`` is the total number of tries (default 3). A non-retryable error re-raises
    immediately without sleeping; delays are deterministic exponential ``base * 2**i`` capped at
    ``max_delay_s``. ``fn`` may be async (or return an awaitable) and ``sleep`` is injectable so
    tests can record the delays without waiting. ``before_retry`` runs only before a retry that
    follows a transient error (never for a non-retryable error) so callers can clean a failed
    attempt's partial outputs before the next attempt.
    """
    if attempts < 1:
        raise ValueError("attempts must be >= 1")
    for index in range(attempts):
        try:
            result = fn()
            if inspect.isawaitable(result):
                result = await result
            return result
        except Exception as exc:
            if index >= attempts - 1 or not _is_transient_error(exc):
                raise
            if before_retry is not None:
                cleaned = before_retry()
                if inspect.isawaitable(cleaned):
                    await cleaned
            delay = min(max_delay_s, base_delay_s * (2**index))
            waited = sleep(delay)
            if inspect.isawaitable(waited):
                await waited
    raise AssertionError(
        "unreachable: _retry_transient loop must return or raise"
    )  # pragma: no cover


def _validate_matrix_specs(loaded: Any) -> list[dict[str, Any]]:
    """Validate a matrix arm-spec list and return normalised specs (D70 V4)."""
    if not isinstance(loaded, list) or not loaded:
        raise ValueError("--matrix must contain a non-empty JSON list of arm specs")
    specs: list[dict[str, Any]] = []
    arms: set[str] = set()
    for position, raw in enumerate(loaded):
        if not isinstance(raw, Mapping):
            raise ValueError(f"--matrix spec #{position} must be a JSON object")
        unknown = set(raw) - _MATRIX_SPEC_KEYS
        if unknown:
            raise ValueError(f"--matrix spec #{position} has unknown keys: {sorted(unknown)}")
        arm = raw.get("arm")
        if not isinstance(arm, str) or not arm.strip():
            raise ValueError(f"--matrix spec #{position} requires a non-empty string 'arm'")
        out = raw.get("out")
        if not isinstance(out, str) or not out.strip():
            raise ValueError(f"--matrix spec #{position} requires a non-empty string 'out'")
        if arm in arms:
            raise ValueError(f"--matrix has a duplicate arm name: {arm!r}")
        arms.add(arm)
        spec: dict[str, Any] = {"arm": arm, "out": out}
        if "s2" in raw:
            if not isinstance(raw["s2"], bool):
                raise ValueError(f"--matrix spec {arm!r}: 's2' must be a bool")
            spec["s2"] = raw["s2"]
        if "planner" in raw:
            if not isinstance(raw["planner"], bool):
                raise ValueError(f"--matrix spec {arm!r}: 'planner' must be a bool")
            spec["planner"] = raw["planner"]
        for key in ("seed", "ticks", "context_tokens", "system2_every"):
            if key in raw:
                value = raw[key]
                if not isinstance(value, int) or isinstance(value, bool):
                    raise ValueError(f"--matrix spec {arm!r}: {key!r} must be an int")
                if key == "system2_every" and value < 1:
                    raise ValueError(f"--matrix spec {arm!r}: 'system2_every' must be >= 1")
                spec[key] = value
        if "cognitive_budget" in raw:
            budget = raw["cognitive_budget"]
            if not isinstance(budget, int) or isinstance(budget, bool) or budget < 1:
                raise ValueError(f"--matrix spec {arm!r}: 'cognitive_budget' must be an int >= 1")
            spec["cognitive_budget"] = budget
        if "database" in raw and raw["database"] is not None:
            database = raw["database"]
            if not isinstance(database, str) or not database.strip():
                raise ValueError(f"--matrix spec {arm!r}: 'database' must be a non-empty string")
            spec["database"] = database
        specs.append(spec)
    return specs


def _load_matrix(path: Path) -> list[dict[str, Any]]:
    """Read and validate the ``--matrix`` JSON arm-spec list (D70 V4)."""
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ValueError(f"cannot read --matrix file {path}: {exc}") from exc
    except ValueError as exc:
        raise ValueError(f"--matrix file {path} is not valid JSON: {exc}") from exc
    return _validate_matrix_specs(loaded)


def _matrix_entries(
    specs: Sequence[Mapping[str, Any]],
    base_args: argparse.Namespace,
    *,
    base_database: str,
    workers: int = 1,
) -> list[tuple[argparse.Namespace, str]]:
    """Merge each spec over the CLI defaults and assign its unique per-arm database.

    A serial matrix (``workers == 1``) may explicitly share one database across arms (for
    Community Neo4j that cannot create per-arm databases); concurrent arms must stay unique.
    """
    entries: list[tuple[argparse.Namespace, str]] = []
    seen: dict[str, str] = {}
    for spec in specs:
        namespace = argparse.Namespace(**vars(base_args))
        namespace.arm = str(spec["arm"])
        namespace.out = str(spec["out"])
        for key in (
            "s2",
            "planner",
            "seed",
            "ticks",
            "context_tokens",
            "system2_every",
            "cognitive_budget",
        ):
            if key in spec:
                setattr(namespace, key, spec[key])
        explicit = spec.get("database")
        database = (
            str(explicit) if explicit else arm_database(base_database, namespace.arm, matrix=True)
        )
        namespace.database = database
        if database in seen and seen[database] != namespace.arm and workers > 1:
            raise ValueError(
                f"matrix arms {seen[database]!r} and {namespace.arm!r} both map to database "
                f"{database!r}; give one an explicit 'database'"
            )
        seen[database] = namespace.arm
        entries.append((namespace, database))
    return entries


def _bounded_reason(exc: BaseException) -> str:
    """``<ErrorClass>: <bounded, redacted message>`` for a failed matrix arm."""
    message = " ".join(redact(str(exc)).split())
    reason = f"{type(exc).__name__}: {message}" if message else type(exc).__name__
    return reason[:_MAX_REASON_CHARS]


async def _execute_arm(
    namespace: argparse.Namespace,
    database: str,
    *,
    matrix_out: Path,
    runner: Callable[[argparse.Namespace, str], Awaitable[Any]],
    retry_attempts: int,
    retry_base_delay_s: float,
    max_delay_s: float,
    sleep: Callable[[float], Any],
) -> dict[str, Any]:
    """Run one matrix arm and return its deterministic record (never raises an arm error)."""
    arm = str(namespace.arm)
    out_str = str(namespace.out)
    out_dir = Path(out_str)
    summary_path = out_dir / "summary.json"
    cognitive_budget = _resolved_cognitive_budget(namespace)
    # A whole-arm transient retry re-runs ``_run``, whose guard refuses a pre-existing trace.jsonl.
    # Snapshot which per-arm artefacts existed before attempt 1: only files created by a failed
    # attempt are removed, so pre-existing outputs (and the serial reuse guard) are never bypassed.
    retry_artifacts = (out_dir / "trace.jsonl", summary_path, out_dir / PROMPT_SIDECAR)
    preexisting_artifacts = {artifact: artifact.exists() for artifact in retry_artifacts}

    def _clean_failed_attempt() -> None:
        for artifact in retry_artifacts:
            if not preexisting_artifacts[artifact]:
                artifact.unlink(missing_ok=True)

    try:
        await _retry_transient(
            lambda: runner(namespace, database),
            attempts=retry_attempts,
            base_delay_s=retry_base_delay_s,
            max_delay_s=max_delay_s,
            sleep=sleep,
            before_retry=_clean_failed_attempt,
        )
        summary_ref: str | None = None
        incomplete = False
        incomplete_reason: str | None = None
        if summary_path.exists():
            block = json.loads(summary_path.read_text(encoding="utf-8"))
            if not isinstance(block, dict):
                raise ValueError("summary.json is not a JSON object")
            relative = os.path.relpath(summary_path.resolve(), matrix_out.resolve())
            summary_ref = Path(relative).as_posix()
            requested = int(block.get("ticks_requested", getattr(namespace, "ticks", 0)) or 0)
            completed = int(block.get("ticks_completed", requested) or 0)
            if block.get("incomplete") is True or completed < requested:
                incomplete = True
                fallback_reason = (
                    f"ticks_completed {completed} < ticks_requested {requested}"
                    if completed < requested
                    else "run marked incomplete without a reason"
                )
                incomplete_reason = block.get("incomplete_reason") or fallback_reason
        return {
            "arm": arm,
            "out": out_str,
            "status": "completed",
            "reason": None,
            "database": database,
            "incomplete": incomplete,
            "incomplete_reason": incomplete_reason,
            "summary": summary_ref,
            "planner": bool(getattr(namespace, "planner", True)),
            "cognitive_budget": cognitive_budget,
        }
    except (Exception, SystemExit) as exc:
        reason = _bounded_reason(exc)
        return {
            "arm": arm,
            "out": out_str,
            "status": "failed",
            "reason": reason,
            "database": database,
            "incomplete": True,
            "incomplete_reason": reason,
            "summary": None,
            "planner": bool(getattr(namespace, "planner", True)),
            "cognitive_budget": cognitive_budget,
        }


# D50-T2: deterministic evaluation/degradation aggregation over completed arm summaries. Ordering
# is fully sorted and no timing/worker value enters the aggregate, so serial and parallel runs over
# the same summaries assemble byte-identically.
_EVALUATION_METRIC_KEYS = (
    "verified_task_closures",
    "claims_completed_tasks",
    "task_claim_precision",
    "non_wait_turns",
    "non_wait_rate",
    "move_commits",
    "arrival_errors",
    "agents_in_transit_at_horizon",
    "speak_commits",
    "improv_commits",
    "improv_degraded",
    "cypher_leak_on_what",
    "intent_commits",
    "effect_changes",
    "stimulus_followups",
    "thread_count",
    "longest_thread_ticks",
    "threads_with_both_speakers",
    # D71-T1 evaluation extras.
    "threads_with_a_commit",
    "thread_span_ratio",
    "claims_checked",
    "claims_with_matching_closure",
    "claims_with_failed_transition",
    "addresses_checked",
    "named_matches",
    "unresolvable_addresses",
    "name_match_ratio",
    "unresolvable_address_ratio",
    "distinct_first_content_token_ratio",
)
_METRICS_METRIC_KEYS = (
    "turns",
    "degraded",
    "degraded_rate",
    "ttft_p50_ms",
    "ttft_p95_ms",
    "truncated",
    "events_kept",
    "events_dropped",
    "context_tokens_mean",
    "repetitions_blocked",
    # D71-T1/T2 flattened metrics (present when the summary carries them).
    "s2_calls",
    "s2_skipped",
    "id_leakage_utterance_ratio",
    "id_leakage_utterance_matches",
    "id_leakage_utterances_with_id",
    "id_leakage_s2_ratio",
    "id_leakage_s2_matches",
)
_POOLED_COUNT_KEYS = (
    "verified_task_closures",
    "claims_completed_tasks",
    "non_wait_turns",
    "move_commits",
    "arrival_errors",
    "agents_in_transit_at_horizon",
    "speak_commits",
    "improv_commits",
    "improv_degraded",
    "cypher_leak_on_what",
    "intent_commits",
    "effect_changes",
    "stimulus_followups",
    "thread_count",
    "threads_with_both_speakers",
    "threads_with_a_commit",
    "claims_checked",
    "claims_with_matching_closure",
    "claims_with_failed_transition",
    "addresses_checked",
    "named_matches",
    "unresolvable_addresses",
    "turns",
    "degraded",
    "truncated",
    "events_kept",
    "events_dropped",
    "repetitions_blocked",
    "s2_calls",
    "s2_skipped",
    "id_leakage_utterance_matches",
    "id_leakage_utterances_with_id",
    "id_leakage_s2_matches",
)


def _logical_arm_group(arm: str) -> str:
    """D50: same ``_s<digits>`` seed-suffix stripping as ``degradation_from_summaries``."""
    return re.sub(r"_s\d+$", "", arm)


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _extract_matrix_metrics(summary: Mapping[str, Any]) -> dict[str, Any]:
    """Flatten the D50 aggregated numeric fields from one arm summary (skip None/non-numeric)."""
    raw_metrics = summary.get("metrics")
    metrics = raw_metrics if isinstance(raw_metrics, Mapping) else {}
    top_evaluation = summary.get("evaluation")
    metric_evaluation = metrics.get("evaluation")
    if isinstance(top_evaluation, Mapping) and top_evaluation:
        evaluation: Mapping[str, Any] = top_evaluation
    elif isinstance(metric_evaluation, Mapping):
        evaluation = metric_evaluation
    else:
        evaluation = {}
    values: dict[str, Any] = {}
    for key in _EVALUATION_METRIC_KEYS:
        if key in evaluation:
            values[key] = evaluation[key]
    for key in _METRICS_METRIC_KEYS:
        if key in metrics:
            values[key] = metrics[key]
    degeneracy = metrics.get("degeneracy")
    if isinstance(degeneracy, Mapping):
        six_gram = degeneracy.get("six_gram_reuse")
        if isinstance(six_gram, Mapping) and "reused_ratio" in six_gram:
            values["six_gram_reuse_reused_ratio"] = six_gram["reused_ratio"]
        if "distinct_opener_ratio" in degeneracy:
            values["distinct_opener_ratio"] = degeneracy["distinct_opener_ratio"]
        if "distinct_first_content_token_ratio" in degeneracy:
            values["distinct_first_content_token_ratio"] = degeneracy[
                "distinct_first_content_token_ratio"
            ]
        engine_vocabulary = degeneracy.get("engine_vocabulary")
        if isinstance(engine_vocabulary, Mapping) and "leakage_ratio" in engine_vocabulary:
            values["engine_vocabulary_leakage_ratio"] = engine_vocabulary["leakage_ratio"]
        id_leakage = degeneracy.get("id_leakage")
        if isinstance(id_leakage, Mapping):
            if "leakage_ratio" in id_leakage:
                values["id_leakage_utterance_ratio"] = id_leakage["leakage_ratio"]
            if "matches" in id_leakage:
                values["id_leakage_utterance_matches"] = id_leakage["matches"]
            if "with_id_leakage" in id_leakage:
                values["id_leakage_utterances_with_id"] = id_leakage["with_id_leakage"]
            s2_block = id_leakage.get("s2_summaries")
            if isinstance(s2_block, Mapping):
                if "leakage_ratio" in s2_block:
                    values["id_leakage_s2_ratio"] = s2_block["leakage_ratio"]
                if "matches" in s2_block:
                    values["id_leakage_s2_matches"] = s2_block["matches"]
    s2_summary = summary.get("s2")
    if isinstance(s2_summary, Mapping):
        if "calls" in s2_summary:
            values["s2_calls"] = s2_summary["calls"]
        if "skipped" in s2_summary:
            values["s2_skipped"] = s2_summary["skipped"]
    return {key: value for key, value in sorted(values.items()) if _is_number(value)}


def _read_summary_object(path: Path) -> dict[str, Any] | None:
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return loaded if isinstance(loaded, dict) else None


def _looks_like_matrix_record(item: Mapping[str, Any]) -> bool:
    return (
        "status" in item
        and ("summary" in item or "out" in item)
        and not any(key in item for key in ("metrics", "evaluation", "degradation"))
    )


def _load_record_summary(
    record: Mapping[str, Any], matrix_out: Path | str | None
) -> dict[str, Any] | None:
    candidates: list[Path] = []
    reference = record.get("summary")
    if isinstance(reference, str) and reference:
        candidates.append(
            Path(matrix_out) / reference if matrix_out is not None else Path(reference)
        )
    out = record.get("out")
    if isinstance(out, str) and out:
        candidates.append(Path(out) / "summary.json")
    for candidate in candidates:
        block = _read_summary_object(candidate)
        if block is not None:
            return block
    return None


def _summary_mapping(
    block: Mapping[str, Any], *, arm_fallback: Any, seed_fallback: Any
) -> dict[str, Any]:
    mapping = dict(block)
    if not mapping.get("arm") and arm_fallback:
        mapping["arm"] = arm_fallback
    if mapping.get("seed") is None and seed_fallback is not None:
        mapping["seed"] = seed_fallback
    return mapping


def _aggregate_answerhood(summaries: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """D71-D3: aggregate answerhood counts across arms; ratios recomputed from summed counts."""
    states: dict[str, dict[str, Any]] = {}
    runs = 0

    def state(window: str) -> dict[str, Any]:
        return states.setdefault(
            window,
            {
                "questions": 0,
                "questions_seen": False,
                "any_count": 0,
                "any_n": 0,
                "any_seen": False,
                "lex_count": 0,
                "lex_n": 0,
                "lex_seen": False,
                "reply_question": 0,
                "reply_question_seen": False,
                "horizon": 0,
                "horizon_seen": False,
                "answerable": 0,
                "answerable_seen": False,
                "same_tick": 0,
                "same_tick_seen": False,
                "tick_distance": {},
                "tick_distance_seen": False,
            },
        )

    for summary in summaries:
        raw_metrics = summary.get("metrics")
        metrics = raw_metrics if isinstance(raw_metrics, Mapping) else {}
        answerhood = metrics.get("answerhood")
        if not isinstance(answerhood, Mapping):
            answerhood = summary.get("answerhood")
        if not isinstance(answerhood, Mapping):
            continue
        runs += 1
        windows: set[str] = set()
        for field in (
            "answered_any",
            "answered_lexical",
            "reply_was_question",
            "reply_was_question_ratio",
            "tick_distance",
            "same_tick_replies",
            "questions_in_horizon_window",
            "answerable_questions",
        ):
            mapping = answerhood.get(field)
            if isinstance(mapping, Mapping):
                windows |= {str(key) for key in mapping}
        raw_windows = answerhood.get("windows")
        if isinstance(raw_windows, Mapping):
            windows |= {str(key) for key in raw_windows}
        if not windows and "questions" in answerhood:
            windows = {"5", "15"}
        questions = answerhood.get("questions")
        for window in windows:
            current = state(window)
            if _is_number(questions):
                current["questions"] += int(questions)
                current["questions_seen"] = True

            for field, count_key, n_key, seen_key in (
                ("answered_any", "any_count", "any_n", "any_seen"),
                ("answered_lexical", "lex_count", "lex_n", "lex_seen"),
            ):
                mapping = answerhood.get(field)
                if not isinstance(mapping, Mapping):
                    continue
                block = mapping.get(window)
                if not isinstance(block, Mapping):
                    continue
                if _is_number(block.get("count")) and _is_number(block.get("n")):
                    current[count_key] += int(block["count"])
                    current[n_key] += int(block["n"])
                    current[seen_key] = True

            for field, key, seen_key in (
                ("reply_was_question", "reply_question", "reply_question_seen"),
                ("questions_in_horizon_window", "horizon", "horizon_seen"),
                ("answerable_questions", "answerable", "answerable_seen"),
                ("same_tick_replies", "same_tick", "same_tick_seen"),
            ):
                mapping = answerhood.get(field)
                value: Any = None
                if isinstance(mapping, Mapping):
                    value = mapping.get(window)
                elif field == "questions_in_horizon_window":
                    value = answerhood.get(f"{field}_{window}")
                if _is_number(value):
                    current[key] += int(value)
                    current[seen_key] = True
            distances = answerhood.get("tick_distance")
            if isinstance(distances, Mapping) and isinstance(distances.get(window), Mapping):
                current["tick_distance_seen"] = True
                bucket = current["tick_distance"]
                for distance, count in distances[window].items():
                    if _is_number(count):
                        bucket[str(distance)] = int(bucket.get(str(distance), 0)) + int(count)

    windows_out: dict[str, Any] = {}
    for window in sorted(states, key=lambda item: (int(item) if item.isdigit() else 999, item)):
        current = states[window]
        windows_out[window] = {
            "questions": current["questions"] if current["questions_seen"] else None,
            "answered_any": (
                ratio_block(current["any_count"], current["any_n"]) if current["any_seen"] else None
            ),
            "answered_lexical": (
                ratio_block(current["lex_count"], current["lex_n"]) if current["lex_seen"] else None
            ),
            "reply_was_question": (
                current["reply_question"] if current["reply_question_seen"] else None
            ),
            "questions_in_horizon_window": (
                current["horizon"] if current["horizon_seen"] else None
            ),
            "answerable_questions": (current["answerable"] if current["answerable_seen"] else None),
            "same_tick_replies": current["same_tick"] if current["same_tick_seen"] else None,
            "tick_distance": (
                dict(sorted(current["tick_distance"].items()))
                if current["tick_distance_seen"]
                else None
            ),
        }
    return {"runs": runs, "windows": windows_out}


def _aggregate_fairness(summaries: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """D71-D3: aggregate fairness blocks (pooled silent_agents count, stats for shares)."""
    runs = 0
    runs_with_roster = 0
    runs_without_roster = 0
    silent_total = 0
    silent_seen = False
    utterances_total = 0
    utterances_seen = False
    ratios: dict[str, list[float]] = {
        "speech_share_max": [],
        "speech_share_min": [],
        "speech_entropy_normalised": [],
    }
    for summary in summaries:
        raw_metrics = summary.get("metrics")
        metrics = raw_metrics if isinstance(raw_metrics, Mapping) else {}
        society = metrics.get("society")
        if not isinstance(society, Mapping):
            society = summary.get("society")
        fairness = society.get("fairness") if isinstance(society, Mapping) else None
        if not isinstance(fairness, Mapping):
            continue
        runs += 1
        if fairness.get("available") is True:
            runs_with_roster += 1
            if _is_number(fairness.get("silent_agents")):
                silent_total += int(fairness["silent_agents"])
                silent_seen = True
            if _is_number(fairness.get("utterances")):
                utterances_total += int(fairness["utterances"])
                utterances_seen = True
            for key in ratios:
                if _is_number(fairness.get(key)):
                    ratios[key].append(float(fairness[key]))
        else:
            runs_without_roster += 1

    def stats(values: Sequence[float]) -> dict[str, float] | None:
        if not values:
            return None
        ordered = sorted(values)
        return {
            "median": round(float(statistics.median(ordered)), 4),
            "min": float(min(ordered)),
            "max": float(max(ordered)),
        }

    return {
        "runs": runs,
        "runs_with_roster": runs_with_roster,
        "runs_without_roster": runs_without_roster,
        "pooled": {
            "silent_agents": silent_total if silent_seen else None,
            "utterances": utterances_total if utterances_seen else None,
            **{key: stats(values) for key, values in ratios.items()},
        },
    }


def matrix_evaluation_aggregate(
    arm_summaries: Sequence[Mapping[str, Any]],
    *,
    matrix_out: Path | str | None = None,
) -> dict[str, Any]:
    """D50-T2 pure deterministic aggregate of completed arm summaries (M3/M4).

    Accepts summary mappings (or matrix records when ``matrix_out`` is given, in which case the
    record's ``summary.json`` is read relative to ``matrix_out`` with a ``Path(out)/summary.json``
    fallback). For every run it extracts the numeric evaluation, metric and flattened degeneracy
    fields, omitting missing/non-numeric values (never inventing zeros). ``per_arm`` pools by
    logical group (``_s<digits>`` stripped) with median/min/max per metric and sorted seeds;
    ``pooled`` sums count metrics, recomputes derivable rates from summed counts, and carries the
    same metric statistics; ``rows`` is the deterministic sorted per-run audit trail; and
    ``metric_names`` lists every aggregated metric name.
    """
    summaries: list[Mapping[str, Any]] = []
    for item in arm_summaries:
        if not isinstance(item, Mapping):
            continue
        if _looks_like_matrix_record(item):
            if item.get("status") != "completed":
                continue
            block = _load_record_summary(item, matrix_out)
            if block is None:
                continue
            mapping = dict(block)
            if not mapping.get("arm"):
                mapping["arm"] = item.get("arm")
            summaries.append(mapping)
        else:
            summaries.append(item)

    raw_rows: list[tuple[tuple[Any, ...], dict[str, Any], dict[str, Any]]] = []
    for summary in summaries:
        arm = str(summary.get("arm") or "")
        group = _logical_arm_group(arm) or arm
        seed = summary.get("seed")
        if seed is None:
            seed = 0
        values = _extract_matrix_metrics(summary)
        row = {"arm": arm, "group": group, "seed": seed, **values}
        seed_key = (
            (0, seed) if isinstance(seed, int) and not isinstance(seed, bool) else (1, str(seed))
        )
        sort_key = (
            group,
            seed_key,
            arm,
            json.dumps(values, sort_keys=True, ensure_ascii=False),
        )
        raw_rows.append((sort_key, row, values))
    raw_rows.sort(key=lambda item: item[0])
    rows = [row for _, row, _ in raw_rows]

    def stats(values: Sequence[Any]) -> dict[str, float]:
        numbers = [float(value) for value in values]
        return {
            "median": round(float(statistics.median(numbers)), 4),
            "min": float(min(numbers)),
            "max": float(max(numbers)),
        }

    metric_names = sorted({name for _, _, values in raw_rows for name in values})
    per_group_values: dict[str, dict[str, list[Any]]] = {}
    per_group_seeds: dict[str, set[Any]] = {}
    per_group_runs: dict[str, int] = {}
    all_values: dict[str, list[Any]] = {}
    for _, row, values in raw_rows:
        group = str(row["group"])
        per_group_runs[group] = per_group_runs.get(group, 0) + 1
        per_group_seeds.setdefault(group, set()).add(row["seed"])
        for name, value in values.items():
            per_group_values.setdefault(group, {}).setdefault(name, []).append(value)
            all_values.setdefault(name, []).append(value)
    per_arm: dict[str, Any] = {}
    for group in sorted(per_group_runs):
        group_values = per_group_values.get(group, {})
        per_arm[group] = {
            "seeds": sorted(
                per_group_seeds.get(group, set()),
                key=lambda seed: (
                    (0, seed)
                    if isinstance(seed, int) and not isinstance(seed, bool)
                    else (1, str(seed))
                ),
            ),
            "runs": per_group_runs[group],
            "metrics": {name: stats(group_values[name]) for name in sorted(group_values)},
        }

    pooled: dict[str, Any] = {"runs": len(rows)}
    for key in _POOLED_COUNT_KEYS:
        count_values = all_values.get(key)
        if count_values:
            pooled[key] = sum(count_values)
    if "non_wait_turns" in pooled and "turns" in pooled:
        pooled["non_wait_rate"] = round(pooled["non_wait_turns"] / max(1, pooled["turns"]), 4)
    if (
        "verified_task_closures" in pooled
        and "claims_completed_tasks" in pooled
        and pooled["claims_completed_tasks"] > 0
    ):
        pooled["task_claim_precision"] = round(
            pooled["verified_task_closures"] / pooled["claims_completed_tasks"], 4
        )
    if "degraded" in pooled and "turns" in pooled:
        pooled["degraded_rate"] = round(pooled["degraded"] / max(1, pooled["turns"]), 4)
    pooled["metrics"] = {name: stats(all_values[name]) for name in sorted(all_values)}
    return {
        "per_arm": per_arm,
        "pooled": pooled,
        "rows": rows,
        "metric_names": metric_names,
        # D71-D3: answerhood/fairness blocks aggregate across arms; missing keys stay honest
        # (None/absent, never an invented zero for a summary that predates the key).
        "answerhood": _aggregate_answerhood(summaries),
        "fairness": _aggregate_fairness(summaries),
    }


async def run_matrix(
    arm_specs: Sequence[Mapping[str, Any]],
    base_args: argparse.Namespace,
    *,
    workers: int = 1,
    run_one: Callable[[argparse.Namespace, str], Awaitable[Any]] | None = None,
    base_database: str | None = None,
    matrix_out: Path | str | None = None,
    retry_attempts: int = 3,
    retry_base_delay_s: float = 0.5,
    max_delay_s: float = 8.0,
    sleep: Callable[[float], Any] = asyncio.sleep,
) -> dict[str, Any]:
    """Run a matrix of arms with at most ``workers`` in flight and write matrix-summary.json.

    ``run_one`` is injectable for tests (signature ``run_one(namespace, database)``); the real
    default is ``_run`` with the transient backoff wired around each arm. ``workers == 1`` runs
    the arms strictly serially; for 2..4 a semaphore bounds concurrency. Records are sorted by arm
    name and contain no timestamps, so completion order cannot affect the written artefact.
    """
    _validate_workers(workers)
    specs = _validate_matrix_specs(list(arm_specs))
    resolved_base = (
        base_database or getattr(base_args, "database", None) or get_settings().neo4j_database
    )
    entries = _matrix_entries(specs, base_args, base_database=str(resolved_base), workers=workers)
    output_dir = Path(matrix_out) if matrix_out is not None else Path(str(entries[0][0].out)).parent
    runner = run_one if run_one is not None else _run

    async def one(namespace: argparse.Namespace, database: str) -> dict[str, Any]:
        return await _execute_arm(
            namespace,
            database,
            matrix_out=output_dir,
            runner=runner,
            retry_attempts=retry_attempts,
            retry_base_delay_s=retry_base_delay_s,
            max_delay_s=max_delay_s,
            sleep=sleep,
        )

    if workers == 1:
        records: list[dict[str, Any]] = []
        for namespace, database in entries:
            records.append(await one(namespace, database))
    else:
        semaphore = asyncio.Semaphore(workers)

        async def bounded(namespace: argparse.Namespace, database: str) -> dict[str, Any]:
            async with semaphore:
                return await one(namespace, database)

        records = list(await asyncio.gather(*(bounded(ns, db) for ns, db in entries)))

    records.sort(key=lambda record: str(record["arm"]))
    arm_seeds = {str(namespace.arm): getattr(namespace, "seed", None) for namespace, _ in entries}
    loaded_summaries: list[dict[str, Any]] = []
    for record in records:
        if record.get("status") != "completed":
            continue
        block = _load_record_summary(record, output_dir)
        if block is None:
            continue
        loaded_summaries.append(
            _summary_mapping(
                block,
                arm_fallback=str(record.get("arm") or ""),
                seed_fallback=arm_seeds.get(str(record.get("arm") or "")),
            )
        )
    summary: dict[str, Any] = {
        "arms": records,
        "workers": workers,
        "completed": sum(1 for record in records if record["status"] == "completed"),
        "failed": sum(1 for record in records if record["status"] == "failed"),
        "evaluation": matrix_evaluation_aggregate(loaded_summaries),
        "degradation": degradation_from_summaries(loaded_summaries),
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "matrix-summary.json").write_text(
        json.dumps(summary, indent=1, ensure_ascii=False), encoding="utf-8"
    )
    return summary


def assemble_matrix(
    specs: Sequence[Mapping[str, Any]],
    base_args: argparse.Namespace,
    *,
    base_database: str | None = None,
    matrix_out: Path | str | None = None,
    retry_attempts: int = 3,
) -> dict[str, Any]:
    """D50-T2 pure matrix assembly from already-written per-arm summaries (no provider, no DB).

    Builds the same sorted arm records as ``_execute_arm`` from each spec's existing
    ``out/summary.json``: a readable JSON object is ``completed`` (with ``incomplete`` derived from
    its flags/ticks) and a missing/unreadable summary is ``failed``/``incomplete`` with the bounded
    reason ``summary.json missing or unreadable``. It then writes ``matrix-summary.json`` with the
    same deterministic ``evaluation``/``degradation`` aggregate helpers as ``run_matrix`` so a
    matrix run and an assembly over identical summaries produce identical bytes.
    """
    del retry_attempts  # accepted for signature parity; assembly never retries a provider run
    validated = _validate_matrix_specs(list(specs))
    resolved_base = (
        base_database or getattr(base_args, "database", None) or get_settings().neo4j_database
    )
    entries = _matrix_entries(validated, base_args, base_database=str(resolved_base))
    output_dir = Path(matrix_out) if matrix_out is not None else Path(str(entries[0][0].out)).parent
    records: list[dict[str, Any]] = []
    loaded_summaries: list[dict[str, Any]] = []
    for namespace, database in entries:
        arm = str(namespace.arm)
        out_str = str(namespace.out)
        summary_path = Path(out_str) / "summary.json"
        planner = bool(getattr(namespace, "planner", True))
        cognitive_budget = _resolved_cognitive_budget(namespace)
        block = _read_summary_object(summary_path)
        if block is None:
            reason = "summary.json missing or unreadable"
            records.append(
                {
                    "arm": arm,
                    "out": out_str,
                    "status": "failed",
                    "reason": reason,
                    "database": database,
                    "incomplete": True,
                    "incomplete_reason": reason,
                    "summary": None,
                    "planner": planner,
                    "cognitive_budget": cognitive_budget,
                }
            )
            continue
        relative = os.path.relpath(summary_path.resolve(), output_dir.resolve())
        summary_ref = Path(relative).as_posix()
        requested = int(block.get("ticks_requested", getattr(namespace, "ticks", 0)) or 0)
        completed = int(block.get("ticks_completed", requested) or 0)
        incomplete = False
        incomplete_reason: str | None = None
        if block.get("incomplete") is True or completed < requested:
            incomplete = True
            fallback_reason = (
                f"ticks_completed {completed} < ticks_requested {requested}"
                if completed < requested
                else "run marked incomplete without a reason"
            )
            incomplete_reason = block.get("incomplete_reason") or fallback_reason
        records.append(
            {
                "arm": arm,
                "out": out_str,
                "status": "completed",
                "reason": None,
                "database": str(block.get("database") or database),
                "incomplete": incomplete,
                "incomplete_reason": incomplete_reason,
                "summary": summary_ref,
                "planner": planner,
                "cognitive_budget": cognitive_budget,
            }
        )
        loaded_summaries.append(
            _summary_mapping(
                block,
                arm_fallback=arm,
                seed_fallback=getattr(namespace, "seed", None),
            )
        )
    records.sort(key=lambda record: str(record["arm"]))
    summary: dict[str, Any] = {
        "arms": records,
        "workers": 1,
        "completed": sum(1 for record in records if record["status"] == "completed"),
        "failed": sum(1 for record in records if record["status"] == "failed"),
        "evaluation": matrix_evaluation_aggregate(loaded_summaries),
        "degradation": degradation_from_summaries(loaded_summaries),
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "matrix-summary.json").write_text(
        json.dumps(summary, indent=1, ensure_ascii=False), encoding="utf-8"
    )
    return summary


def _matrix_block(matrix_summary: Mapping[str, Any]) -> dict[str, Any]:
    """The deterministic, arm-sorted ``matrix`` block added by ``--assemble`` (D70 V4)."""
    raw_arms = matrix_summary.get("arms")
    raw_list = raw_arms if isinstance(raw_arms, list) else []
    arms: list[dict[str, Any]] = []
    for raw in raw_list:
        if not isinstance(raw, Mapping):
            continue
        arms.append(
            {
                "arm": raw.get("arm"),
                "out": raw.get("out"),
                "status": raw.get("status"),
                "reason": raw.get("reason"),
                "database": raw.get("database"),
                "incomplete": bool(raw.get("incomplete", False)),
                "incomplete_reason": raw.get("incomplete_reason"),
                "summary": raw.get("summary"),
                "planner": raw.get("planner"),
            }
        )
    arms.sort(key=lambda arm: str(arm.get("arm") or ""))
    # `workers` stays in matrix-summary.json only: the assembled block is a pure function of the
    # arm records, so a serial and a parallel run of the same arms assemble byte-identically.
    block: dict[str, Any] = {
        "arms": arms,
        "completed": sum(1 for arm in arms if arm["status"] == "completed"),
        "failed": sum(1 for arm in arms if arm["status"] == "failed"),
    }
    # D50: copy the deterministic aggregate blocks when the matrix summary carries them.
    if isinstance(matrix_summary.get("evaluation"), Mapping):
        block["evaluation"] = matrix_summary.get("evaluation")
    if isinstance(matrix_summary.get("degradation"), Mapping):
        block["degradation"] = matrix_summary.get("degradation")
    return block


def _restamp_trace(path: Path) -> int:
    """Recompute ``recorded_digest`` for every record with the current digest function.

    Used only after a checksum fix (X2-T2b nested ``rejected_attempts`` exclusion). It rewrites the
    recorded checksum and nothing else: the parsed record is re-serialised in place, so every other
    field, its order and its value are untouched. Re-sampling the provider is explicitly out of
    scope for arm A and would replace the audited measurement of arm B with sampling noise.
    """
    from socius_engine.domain import TickReport

    if not path.exists():
        raise SystemExit(f"trace not found: {path}")
    lines: list[str] = []
    changed = 0
    for raw in path.read_text(encoding="utf-8").splitlines():
        if not raw.strip():
            continue
        record = json.loads(raw)
        report = TickReport.model_validate(record)
        digest = report.deterministic_digest()
        if record.get("recorded_digest") != digest:
            record["recorded_digest"] = digest
            changed += 1
        lines.append(json.dumps(record, ensure_ascii=False, separators=(",", ":")))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return changed


def _trace_checks() -> dict[str, dict[str, Any]]:
    """Verify every recorded digest in the A / D16 / D20 / D21 / X2 / postfix traces.

    Each trace is replayed with the current code; a trace that is not present is reported as
    ``available: False`` rather than skipped silently (the D21 treatment arm has no trace before
    it is measured).
    """
    from socius_engine.cli.commands.replay import replay_trace

    out: dict[str, dict[str, Any]] = {}
    for arm, rel in (
        ("A", ARM_A_TRACE),
        ("B_d16", ARM_B_TRACE),
        ("B_d16_with_s2", ARM_B_S2_TRACE),
        ("B_d20", ARM_B_D20_TRACE),
        ("B_d20_with_s2", ARM_B_S2_D20_TRACE),
        ("B_d21_base", ARM_B_D21_BASE_TRACE),
        ("B_d21", ARM_B_D21_TRACE),
        ("B_x2", X2_ARM_B_TRACE),
        ("B_x2_with_s2", X2_ARM_B_S2_TRACE),
        ("postfix", POSTFIX_TRACE),
    ):
        path = Path(rel)
        if not path.exists():
            out[arm] = {"trace": rel, "available": False}
            continue
        reports = replay_trace(path, verify=True)
        out[arm] = {"trace": rel, "ticks": len(reports), "digests_verified": True}
    return out


def _reports_from_trace(path: Path) -> list[Any]:
    """Load a recorded JSONL trace as validated ``TickReport`` objects (no provider call)."""
    from socius_engine.domain import TickReport

    reports = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        if raw.strip():
            reports.append(TickReport.model_validate(json.loads(raw)))
    return reports


def _recompute_arm_metrics(summary_path: Path) -> dict[str, Any]:
    """Refresh one arm summary's metric block from its own trace (used by --assemble)."""
    block = json.loads(summary_path.read_text(encoding="utf-8"))
    trace = Path(block["trace"])
    if trace.exists():
        block["metrics"] = _summary_metrics(_reports_from_trace(trace))
        summary_path.write_text(json.dumps(block, indent=1, ensure_ascii=False), encoding="utf-8")
    return block


def _read_json(path: Path) -> dict[str, Any] | None:
    """The JSON object at ``path``, or ``None`` when the artefact is not present."""
    if not path.exists():
        return None
    loaded = json.loads(path.read_text(encoding="utf-8"))
    return loaded if isinstance(loaded, dict) else None


def _arm_block(
    block: dict[str, Any] | None, *, fallback_trace: str, note: str = ""
) -> dict[str, Any]:
    """One per-arm provenance + metric block, including the D16-T2.2 run configuration.

    Everything is read with ``block.get`` so an older ``summary.json`` still assembles: the
    assembler reports what the artefact records and never invents a value it cannot read.
    """
    if not block:
        placeholder: dict[str, Any] = {
            "arm": None,
            "commit": "",
            "dirty": None,
            "command": "",
            "ticks_requested": 0,
            "ticks_completed": 0,
            "reset_verified": None,
            "trace": fallback_trace,
            "model": None,
            "model_resolved": None,
            "timeout_ms": None,
            "retries": None,
            "max_context_tokens": None,
            "max_decision_tokens": None,
            "ttft_deadline_ms": None,
            "capture_rejections": None,
            "s2": None,
            "planner": None,
            "dialogue": [],
            "metrics": {},
            "available": False,
        }
        if note:
            placeholder["note"] = note
        return placeholder
    return {
        "arm": block.get("arm"),
        "commit": block.get("commit", ""),
        "dirty": block.get("dirty"),
        "command": block.get("command", ""),
        "ticks_requested": block.get("ticks_requested", 0),
        "ticks_completed": block.get("ticks_completed", 0),
        "reset_verified": block.get("reset_verified"),
        "trace": block.get("trace", fallback_trace),
        "model": block.get("model"),
        "model_resolved": block.get("model_resolved"),
        "timeout_ms": block.get("timeout_ms"),
        "retries": block.get("retries"),
        "max_context_tokens": block.get("max_context_tokens"),
        "max_decision_tokens": block.get("max_decision_tokens"),
        "ttft_deadline_ms": block.get("ttft_deadline_ms"),
        "capture_rejections": block.get("capture_rejections"),
        "s2": block.get("s2"),
        "planner": block.get("planner"),
        "dialogue": block.get("dialogue", []),
        "metrics": block.get("metrics", {}),
    }


def _historical_arm(
    base: Path, name: str, recorded: dict[str, Any] | None, trace: str
) -> dict[str, Any]:
    """Read a historical arm summary and never rewrite it (D16-T4).

    Falls back to the block already recorded in ``ab-summary.json``, so the tracked summary stays
    assemblable if a historical directory is pruned, then to an explicit ``available: False``
    marker: a missing artefact is reported, never fabricated.
    """
    block = _read_json(base / name / "summary.json")
    if block is None:
        block = recorded
    return _arm_block(
        block,
        fallback_trace=trace,
        note=f"{name}/summary.json is not present; the historical block is not rewritten",
    )


def _d20_telemetry(metrics: dict[str, Any]) -> dict[str, Any]:
    """The per-arm D20 block: repair telemetry and the read-only degeneracy diagnostics (D20-T5).

    Read with ``metrics.get`` so an arm without the D20 keys (X2, or a placeholder for a directory
    that has not been measured yet) assembles as zeros/empty instead of inventing a value. Nothing
    in here is a quality claim: `degeneracy` counts repeats, opener diversity, 6-gram reuse,
    engine-vocabulary leakage and MATTR-50, and `repair_outcomes` counts recovery per rejection
    class (one code counted once per turn).
    """
    return {
        "hoisted_keys": metrics.get("hoisted_keys", 0),
        "hoisted_key_histogram": metrics.get("hoisted_key_histogram", {}),
        "repetitions_blocked": metrics.get("repetitions_blocked", 0),
        "E_EMPTY_RESPONSE": metrics.get("E_EMPTY_RESPONSE", 0),
        "truncated": metrics.get("truncated", 0),
        "repair_outcomes": metrics.get("repair_outcomes", {}),
        "degeneracy": metrics.get("degeneracy", {}),
        # Transport stays separate from the repair classes (A12): a provider outage or an empty
        # completion is not a schema repair and is reported under its own keys.
        "transport_failures": metrics.get("transport_failures", 0),
        "transport_failure_rate": metrics.get("transport_failure_rate", 0.0),
        "transport_causes": metrics.get("transport_causes", {}),
    }


def _normalisation_evidence(block: dict[str, Any]) -> dict[str, Any]:
    """The per-arm D16 evidence block: repair/transport split, dropped keys, residual classes (A8).

    The repair keys keep both meanings apart (D16-R2): `schema_repairs`/`schema_repair_rate` are the
    T3 contract count (attempts>1 **with** a non-transport rejection), while
    `multi_attempt_turns`/`multi_attempt_rate` are every turn that needed more than one attempt —
    the historical X2 quantity (X2 keys `repairs`/`repair_rate`).
    `unclassified_multi_attempt_turns` are the multi-attempt turns with no rejection record at all,
    whose class the trace cannot decide; they are reported, never called schema repairs.

    The residual block carries D16-R2's mechanical split: `missing_<field>` is the umbrella count
    (the JSON pointer names the field), while the excerpt decides whether D16-T1 could have hoisted
    the value (`hoistable_*`), whether only the action carried it (`decision_*_missing`), or whether
    there was no readable excerpt (`unclassified_*`, never guessed).

    D20-T5 appends the repair telemetry and the degeneracy block (`_d20_telemetry`) without
    touching the D16 keys or their meaning.
    """
    metrics: dict[str, Any] = block.get("metrics") or {}
    return {
        **_d20_telemetry(metrics),
        "schema_repairs": metrics.get("schema_repairs", 0),
        "schema_repair_rate": metrics.get("schema_repair_rate", 0.0),
        "schema_repair_rate_all_turns": metrics.get("schema_repair_rate_all_turns", 0.0),
        "multi_attempt_turns": metrics.get("multi_attempt_turns", 0),
        "multi_attempt_rate": metrics.get("multi_attempt_rate", 0.0),
        "multi_attempt_rate_all_turns": metrics.get("multi_attempt_rate_all_turns", 0.0),
        "unclassified_multi_attempt_turns": metrics.get("unclassified_multi_attempt_turns", 0),
        "transport_failures": metrics.get("transport_failures", 0),
        "transport_failure_rate": metrics.get("transport_failure_rate", 0.0),
        "dropped_keys": metrics.get("dropped_keys", 0),
        "dropped_key_histogram": metrics.get("dropped_key_histogram", {}),
        "transport_causes": metrics.get("transport_causes", {}),
        "extra_key_rejections": metrics.get("extra_key_rejections", 0),
        "missing_fields": metrics.get("missing_fields", {}),
        "missing_rationale_rejections": metrics.get("missing_rationale_rejections", 0),
        "hoistable_rationale_rejections": metrics.get("hoistable_rationale_rejections", 0),
        "decision_rationale_missing_rejections": metrics.get(
            "decision_rationale_missing_rejections", 0
        ),
        "unclassified_rationale_rejections": metrics.get("unclassified_rationale_rejections", 0),
        "missing_dialogue_rejections": metrics.get("missing_dialogue_rejections", 0),
        "hoistable_dialogue_rejections": metrics.get("hoistable_dialogue_rejections", 0),
        "decision_dialogue_missing_rejections": metrics.get(
            "decision_dialogue_missing_rejections", 0
        ),
        "unclassified_dialogue_rejections": metrics.get("unclassified_dialogue_rejections", 0),
    }


def _repair_numbers(metrics: dict[str, Any], *, historical: bool) -> dict[str, Any]:
    """One arm's repair numbers for the incremental comparison, in that arm's own schema (D16-R2).

    X2 predates the T3 split: it records only `repairs`/`repair_rate` (turns with `attempts>1` that
    did not end in a transport failure) and no per-turn `rejected_attempts` counts. Its `repairs` is
    read as the multi-attempt count and — because every X2 repair turn carried a rejection record —
    also as its schema-repair count. The X2 traces are no longer tracked, so the strict predicate
    cannot be re-derived for those arms; the recorded number is reported and labelled, not guessed.
    """
    if historical:
        repairs = int(metrics.get("repairs", 0))
        rate = metrics.get("repair_rate", 0.0)
        return {
            "turns": metrics.get("turns", 0),
            "multi_attempt_turns": repairs,
            "multi_attempt_rate": rate,
            "schema_repairs": repairs,
            "schema_repair_rate": rate,
            "metric_schema": (
                "X2: no multi_attempt_turns/schema_repairs keys; repairs = turns with attempts>1 "
                "that did not end in a transport failure, and every X2 repair turn carried a "
                "rejection record, so repairs is also its schema-repair count"
            ),
        }
    return {
        "turns": metrics.get("turns", 0),
        "multi_attempt_turns": metrics.get("multi_attempt_turns", 0),
        "multi_attempt_rate": metrics.get("multi_attempt_rate", 0.0),
        "multi_attempt_rate_all_turns": metrics.get("multi_attempt_rate_all_turns", 0.0),
        "unclassified_multi_attempt_turns": metrics.get("unclassified_multi_attempt_turns", 0),
        "schema_repairs": metrics.get("schema_repairs", 0),
        "schema_repair_rate": metrics.get("schema_repair_rate", 0.0),
        "schema_repair_rate_all_turns": metrics.get("schema_repair_rate_all_turns", 0.0),
        "metric_schema": "D16: strict T3 schema repairs next to the historical multi-attempt count",
    }


def _d20_arm_entry(block: dict[str, Any], source: str) -> dict[str, Any]:
    """One D20 arm for the ``d20_repair`` table: repair numbers plus the D20 telemetry.

    The numbers come from the arm's own recorded metrics (never hardcoded); the source path makes
    the row traceable to the tracked artefact.
    """
    metrics: dict[str, Any] = block.get("metrics") or {}
    return {
        "arm": block.get("arm"),
        "commit": block.get("commit", ""),
        "source": source,
        **_repair_numbers(metrics, historical=False),
        **_d20_telemetry(metrics),
    }


def _d21_arm_entry(block: dict[str, Any], source: str) -> dict[str, Any]:
    """One D21 arm for the ``d21_prompt_contract`` table (D21-T4).

    Every field is read from the arm's own recorded block with a default, so an arm that has not
    been measured yet assembles as zeros/empty instead of inventing a value: `dirty`,
    `reset_verified` and `model_resolved` come from the block (``None`` when absent), the metric
    numbers from ``metrics``. The source path makes each row traceable to the tracked artefact.
    """
    metrics: dict[str, Any] = block.get("metrics") or {}
    return {
        "arm": block.get("arm"),
        "commit": block.get("commit") or None,
        "dirty": block.get("dirty"),
        "command": block.get("command", ""),
        "source": source,
        "trace": block.get("trace", ""),
        "ticks_requested": block.get("ticks_requested", 0),
        "ticks_completed": block.get("ticks_completed", 0),
        "reset_verified": block.get("reset_verified"),
        "model": block.get("model"),
        "model_resolved": block.get("model_resolved"),
        "turns": metrics.get("turns", 0),
        "attempts": metrics.get("attempts", 0),
        "multi_attempt_turns": metrics.get("multi_attempt_turns", 0),
        "schema_repairs": metrics.get("schema_repairs", 0),
        "schema_repair_rate": metrics.get("schema_repair_rate", 0.0),
        "transport_failures": metrics.get("transport_failures", 0),
        "E_EMPTY_RESPONSE": metrics.get("E_EMPTY_RESPONSE", 0),
        "truncated": metrics.get("truncated", 0),
        "errors": metrics.get("errors", {}),
        "missing_fields": metrics.get("missing_fields", {}),
        "decision_rationale_missing_rejections": metrics.get(
            "decision_rationale_missing_rejections", 0
        ),
        "hoisted_keys": metrics.get("hoisted_keys", 0),
        "hoisted_key_histogram": metrics.get("hoisted_key_histogram", {}),
        "dropped_keys": metrics.get("dropped_keys", 0),
        "repetitions_blocked": metrics.get("repetitions_blocked", 0),
        "repair_outcomes": metrics.get("repair_outcomes", {}),
        "degeneracy": metrics.get("degeneracy", {}),
        "actions": metrics.get("actions", {}),
        "completed_tasks": metrics.get("completed_tasks", 0),
        "events_kept": metrics.get("events_kept", 0),
        "events_dropped": metrics.get("events_dropped", 0),
        "context_tokens_mean": metrics.get("context_tokens_mean", 0.0),
        "context_tokens_max": metrics.get("context_tokens_max", 0),
        "ttft_p50_ms": metrics.get("ttft_p50_ms", 0),
        "ttft_p95_ms": metrics.get("ttft_p95_ms", 0),
    }


def _incremental_comparison(
    x2_b: dict[str, Any], x2_s2: dict[str, Any], arm_b: dict[str, Any], arm_s2: dict[str, Any]
) -> dict[str, Any]:
    """The B_x2 -> B_d16 comparison on comparable terms (D16-R2 / audit B1), read from the blocks.

    Nothing here is hardcoded: every number comes from the tracked arm summaries, and no timestamp
    is added, so `--assemble` stays byte-identical across runs.
    """

    def with_provenance(block: dict[str, Any], numbers: dict[str, Any]) -> dict[str, Any]:
        return {
            "arm": block.get("arm"),
            "commit": block.get("commit", ""),
            **numbers,
        }

    return {
        "baseline": {
            **with_provenance(x2_b, _repair_numbers(x2_b.get("metrics") or {}, historical=True)),
            "arm": "B_x2",
            "source": f"benchmarks/results/external/{X2_ARM_B_DIR}/summary.json",
        },
        "arms": {
            "B_x2_with_s2": {
                "source": f"benchmarks/results/external/{X2_ARM_B_S2_DIR}/summary.json",
                **with_provenance(
                    x2_s2, _repair_numbers(x2_s2.get("metrics") or {}, historical=True)
                ),
            },
            "B_d16": with_provenance(
                arm_b, _repair_numbers(arm_b.get("metrics") or {}, historical=False)
            ),
            "B_d16_with_s2": with_provenance(
                arm_s2, _repair_numbers(arm_s2.get("metrics") or {}, historical=False)
            ),
        },
        "note": (
            "B_x2 (ab-armB-final) is the pre-normalisation reference; B_d16 is the fresh arm "
            "measured at this gate. The A->B delta is confounded (arm A predates the X2 prompt, "
            "context builder and 1600-token decision budget), so this is the D16-only comparison. "
            "Single seed, one non-deterministic provider: there is no improvement in this sample "
            "— B_d16's multi_attempt_rate and schema_repair_rate are not below the B_x2 "
            "reference — so no effect of the normalisation is established either way."
        ),
    }


def _assemble(base: Path) -> dict[str, Any]:
    """Build the tracked A/B summary from the recorded arm summaries (never hand-edited).

    Deterministic by construction: no timestamp is added, so two runs over the same inputs are
    byte-identical (TD-003).
    """
    previous = json.loads((base / "ab-summary.json").read_text(encoding="utf-8"))
    # Refresh the fresh arms from their own traces so their metric blocks cannot drift from the
    # recorded evidence. The historical X2 summaries are never rewritten (D16-T4); the D16, D20
    # and D21 fresh arms are refreshed from their own traces, and an arm that has not been
    # measured yet simply assembles as an ``available: False`` placeholder.
    for name in (
        ARM_B_DIR,
        ARM_B_S2_DIR,
        ARM_B_D20_DIR,
        ARM_B_S2_D20_DIR,
        ARM_B_D21_BASE_DIR,
        ARM_B_D21_DIR,
    ):
        summary_path = base / name / "summary.json"
        if summary_path.exists():
            _recompute_arm_metrics(summary_path)
    arm_b = _arm_block(_read_json(base / ARM_B_DIR / "summary.json"), fallback_trace=ARM_B_TRACE)
    arm_s2 = _arm_block(
        _read_json(base / ARM_B_S2_DIR / "summary.json"), fallback_trace=ARM_B_S2_TRACE
    )
    arm_b_d20 = _arm_block(
        _read_json(base / ARM_B_D20_DIR / "summary.json"), fallback_trace=ARM_B_D20_TRACE
    )
    arm_s2_d20 = _arm_block(
        _read_json(base / ARM_B_S2_D20_DIR / "summary.json"), fallback_trace=ARM_B_S2_D20_TRACE
    )
    arm_b_d21_base = _arm_block(
        _read_json(base / ARM_B_D21_BASE_DIR / "summary.json"),
        fallback_trace=ARM_B_D21_BASE_TRACE,
    )
    arm_b_d21 = _arm_block(
        _read_json(base / ARM_B_D21_DIR / "summary.json"), fallback_trace=ARM_B_D21_TRACE
    )
    x2_b = _historical_arm(base, X2_ARM_B_DIR, previous.get("B_x2"), X2_ARM_B_TRACE)
    x2_s2 = _historical_arm(base, X2_ARM_B_S2_DIR, previous.get("B_x2_with_s2"), X2_ARM_B_S2_TRACE)

    prev_config: dict[str, Any] = previous.get("config", {})

    def pick(key: str) -> Any:
        """The fresh arm value when recorded, else the value already tracked in the summary."""
        value = arm_b.get(key)
        return value if value is not None else prev_config.get(key)

    baseline = previous["A_baseline"]
    traces = _trace_checks()
    aborted = _read_json(base / "aborted-attempts.json")
    b_metrics: dict[str, Any] = arm_b["metrics"]
    s2_metrics: dict[str, Any] = arm_s2["metrics"]
    summary = {
        "config": {
            **prev_config,
            "arm_A_commit": ARM_A_COMMIT,
            "arm_A_resampled": False,
            "arm_B_commit": arm_b["commit"],
            "arm_B_dirty": arm_b["dirty"],
            "context_tokens": pick("max_context_tokens"),
            "ttft_deadline_ms": pick("ttft_deadline_ms"),
            "capture_rejections": pick("capture_rejections"),
            # D16-T2.2: the run configuration without which two arms are not comparable.
            "model": pick("model"),
            "model_resolved": pick("model_resolved"),
            "retries": pick("retries"),
            "max_context_tokens": pick("max_context_tokens"),
            "max_decision_tokens": pick("max_decision_tokens"),
            "timeout_ms": pick("timeout_ms"),
            # D20-T6: the fresh D20 arm's provenance, picked from its own block; ``None`` when the
            # arm has not been measured yet (a bare ``--out`` run targets this directory).
            "arm_B_d20_commit": arm_b_d20.get("commit") or None,
            "arm_B_d20_dirty": arm_b_d20.get("dirty"),
            # D21-T3: the prompt-contract pair's provenance, picked from its own blocks; ``None``
            # until the arm is measured (a bare ``--out`` run targets the treatment directory).
            "arm_B_d21_base_commit": arm_b_d21_base.get("commit") or None,
            "arm_B_d21_base_dirty": arm_b_d21_base.get("dirty"),
            "arm_B_d21_commit": arm_b_d21.get("commit") or None,
            "arm_B_d21_dirty": arm_b_d21.get("dirty"),
        },
        "A_baseline": {
            "arm": "A",
            "commit": ARM_A_COMMIT,
            "dirty": False,
            "command": ARM_A_COMMAND,
            "command_note": (
                "Reconstructed from the trace (session run:42, output directory demo-42) and the "
                "Round-30 record (MAX_CONTEXT_TOKENS=1200); the original shell line was not "
                "captured. The trace is the authoritative artefact."
            ),
            "ticks_requested": 80,
            "ticks_completed": baseline["ticks_completed"],
            "reset_verified": True,
            "reset_note": (
                "tick 0 of the trace starts at graph_version_before=0 and graph_version_after=0 "
                "after a fresh `socius db init --reset` (Round 30)."
            ),
            "trace": ARM_A_TRACE,
            "trace_note": (
                "Historical baseline trace produced at 4386cac and copied into this worktree for "
                "replay verification. Only recorded_digest was re-stamped after the digest fix; "
                "the provider was not re-sampled."
            ),
            "resampled": False,
            "note": (
                "Recorded before the X2-T5 code changes and not re-sampled: the provider is "
                "non-deterministic, so a new A run would add sampling noise, not information."
            ),
            # D16-T2.2: arm A's run configuration, reconstructed from the recorded command and the
            # X2 provenance and marked as such. Arm A is never re-sampled (TASKS D16-T4).
            "model": "deepseek-flash",
            "model_resolved": None,
            "model_resolved_note": (
                "GET /v1/models resolution did not exist at 4386cac, so arm A's provider-side "
                "model id is unknowable retroactively; recorded as null, not guessed."
            ),
            "retries": 2,
            "timeout_ms": 60000,
            "max_context_tokens": 1200,
            "max_decision_tokens": 1600,
            "run_config_reconstructed": True,
            "run_config_note": (
                "Reconstructed from the recorded command and the X2 provenance "
                "(MAX_CONTEXT_TOKENS=1200, MAX_DECISION_TOKENS=1600, LLM_MAX_RETRIES=2, "
                "LLM_TIMEOUT_MS=60000); the original shell line did not capture them."
            ),
            "metrics": _summary_metrics(_reports_from_trace(Path(ARM_A_TRACE))),
        },
        "B_d16": arm_b,
        "B_d16_with_s2": arm_s2,
        "B_d20": arm_b_d20,
        "B_d20_with_s2": arm_s2_d20,
        "B_d21_base": arm_b_d21_base,
        "B_d21": arm_b_d21,
        "B_x2": x2_b,
        "B_x2_with_s2": x2_s2,
        "d16_normalisation": {
            "gate": "D16",
            "normaliser": (
                "drop unknown envelope keys; hoist an explicitly present decision-level "
                "rationale/dialogue into the action"
            ),
            # D16-R2 (audit B1): D16 itself changed no prompt; arm A is a pre-X2 baseline, so the
            # A->B delta is the combined X2+D16 effect and the D16-only comparison is B_x2 -> B_d16.
            "prompt_changed_by_d16": False,
            "prompt_changed_relative_to_arm_A": True,
            "structured_mode_changed": False,
            "prompt_note": (
                "D16 did not touch the prompt: `git diff main..HEAD -- "
                "src/socius_engine/orchestrator/context_builder.py` is empty and the prompt "
                "constants/`_structured_hint` are unchanged by this gate. Arm A (`4386cac`) is NOT "
                "prompt-identical to B: it predates the X2 `SYSTEM_PROMPT`/`_structured_hint` "
                "rewrite, the context builder and the 1600-token decision budget (it ran "
                "`MAX_DECISION_TOKENS=700`). The A→B delta is therefore the combined X2+D16 "
                "effect; the D16-only comparison is B_x2 → B_d16."
            ),
            "arm_A_resampled": False,
            "reference_arm": "B_x2",
            "reference_note": (
                "B_x2/B_x2_with_s2 are the historical X2 runs, read-only and still carrying the "
                "X2 metric schema (no repair/transport split): they are the pre-normalisation "
                "reference, not a D16 measurement."
            ),
            "metric_definitions": {
                "schema_repairs": (
                    "T3: turns with attempts>1 AND at least one rejected attempt whose error_code "
                    "is not a transport failure (a turn that ended in a transport failure is not a "
                    "schema repair)"
                ),
                "schema_repair_rate": (
                    "schema_repairs / turns without a transport failure; "
                    "schema_repair_rate_all_turns divides the same numerator by every turn"
                ),
                "multi_attempt_turns": (
                    "every turn with attempts>1, whatever the reason; the historical X2 quantity "
                    "(multi_attempt_rate over turns without a transport failure, "
                    "multi_attempt_rate_all_turns over every turn)"
                ),
                "repairs": (
                    "X2 alias of multi_attempt_turns (with repair_rate/repair_rate_all_turns for "
                    "the rates) — NOT the T3 schema-repair count; that is schema_repairs"
                ),
                "unclassified_multi_attempt_turns": (
                    "multi-attempt turns with no rejected_attempts record at all: the class cannot "
                    "be decided from the trace (arm A's 4386cac trace predates rejection "
                    "diagnostics), so they are reported and never called schema repairs"
                ),
            },
            "per_arm": {
                "B": _normalisation_evidence(arm_b),
                "B+S2": _normalisation_evidence(arm_s2),
            },
            "incremental_comparison": _incremental_comparison(x2_b, x2_s2, arm_b, arm_s2),
            "hoistable_residual_note": (
                "Measured zero: hoistable_rationale_rejections is 0 in both fresh arms (no rejected "
                "attempt carries a decision-level rationale that D16-T1 could have hoisted), and "
                "dropped_keys and extra_key_rejections are 0 in both arms. Envelope drift did not "
                "occur in this sample; the normaliser is proven by the unit/contract tests, not by "
                "this run."
            ),
            "note": (
                "Fresh 80-tick runs at the gate commit with the X2 parameters; schema_repair_rate "
                "excludes transport-failed turns from its denominator while "
                "transport_failure_rate uses every turn. Single seed, one provider: the numbers "
                "are reported, not generalised."
            ),
        },
        # D20-T6: the D20-only comparison. B_d16 is the baseline (recorded, never re-sampled);
        # B_d20/B_d20_with_s2 are the fresh arms at this gate. Every number is read from the arm
        # blocks, so a missing arm yields zeros and the report says so instead of inventing a value.
        "d20_repair": {
            "gate": "D20",
            "baseline": {
                "arm": "B_d16",
                "commit": arm_b.get("commit", ""),
                "source": f"benchmarks/results/external/{ARM_B_DIR}/summary.json",
                **_repair_numbers(b_metrics, historical=False),
                **_d20_telemetry(b_metrics),
            },
            "arms": {
                "B_d16": _d20_arm_entry(
                    arm_b, f"benchmarks/results/external/{ARM_B_DIR}/summary.json"
                ),
                "B_d16_with_s2": _d20_arm_entry(
                    arm_s2, f"benchmarks/results/external/{ARM_B_S2_DIR}/summary.json"
                ),
                "B_d20": _d20_arm_entry(
                    arm_b_d20, f"benchmarks/results/external/{ARM_B_D20_DIR}/summary.json"
                ),
                "B_d20_with_s2": _d20_arm_entry(
                    arm_s2_d20, f"benchmarks/results/external/{ARM_B_S2_D20_DIR}/summary.json"
                ),
            },
            "metric_definitions": {
                "schema_repairs": (
                    "turns with attempts>1 AND at least one rejected attempt whose error_code is "
                    "neither a transport failure nor a provider retry (E_TRUNCATED / "
                    "E_EMPTY_RESPONSE)"
                ),
                "repair_outcomes": (
                    "per non-transport rejection class, counted once per turn: recovered = the "
                    "turn did not degrade, recovered_on_attempt_2 = recovered with attempts==2, "
                    "degraded = the turn degraded"
                ),
                "truncated": (
                    "turns carrying E_TRUNCATED (the provider output was cut at the token "
                    "budget); distinct from truncated_turns, which is context truncation"
                ),
                "repetitions_blocked": (
                    "proposals the repeat-dialogue gate blocked; a blocked proposal is a "
                    "rejection, so it can raise the repair count"
                ),
                "degeneracy": (
                    "read-only diagnostics from the committed SPEAK_TO dialogue (verbatim "
                    "duplicates, opener diversity, 6-gram reuse, engine-vocabulary leakage, "
                    "MATTR-50); not a quality claim"
                ),
            },
            "note": (
                "The gate reports the measured numbers only: no `< 10 %` improvement is claimed "
                "and none follows from this sample, and the degeneracy block is a diagnostic, not "
                "a prose-quality measure. B_d20 and B_d20_with_s2 assemble as `available: false` "
                "until they are measured, so an absent arm is reported, never fabricated. Single "
                "seed, one provider: the numbers are reported, not generalised."
            ),
        },
        # D21-T3/T4: the prompt-contract pair. The baseline is the gate's initial HEAD (old hint);
        # the treatment is the commit that advertised `rationale` once. Every number is read from
        # the arm blocks, so an unmeasured arm assembles as zeros and the report says so.
        "d21_prompt_contract": {
            "gate": "D21",
            "hypothesis": (
                "advertising the decision-level `rationale` once (removing it from the six action "
                "shapes) removes the measured ambiguity: the treatment's "
                "hoisted_key_histogram.rationale is expected to be 0"
            ),
            "arms": {
                "B_d21_base": _d21_arm_entry(
                    arm_b_d21_base,
                    f"benchmarks/results/external/{ARM_B_D21_BASE_DIR}/summary.json",
                ),
                "B_d21": _d21_arm_entry(
                    arm_b_d21, f"benchmarks/results/external/{ARM_B_D21_DIR}/summary.json"
                ),
            },
            "metric_definitions": {
                "hoisted_key_histogram.rationale": (
                    "turns where the decision-level rationale was absent/empty and the value was "
                    "copied up from action.<TYPE>.rationale (D20-T1); A4: zero in the treatment, "
                    "else the hypothesis is refuted on this model"
                ),
                "schema_repairs": (
                    "turns with attempts>1 AND a non-transport rejection "
                    "(E_TRUNCATED/E_EMPTY_RESPONSE excluded); A5: treatment <= base"
                ),
                "truncated": (
                    "turns carrying E_TRUNCATED (provider output cut), not context truncation"
                ),
                "transport_failures": (
                    "provider/transport failures, reported separately from repairs"
                ),
                "degeneracy": (
                    "read-only diagnostics from the committed SPEAK_TO dialogue (verbatim "
                    "duplicates, opener diversity, 6-gram reuse, engine-vocabulary leakage, "
                    "MATTR-50); A6: reported next to the base arm, never claimed as an improvement"
                ),
            },
            "note": (
                "One variable: the six action-shape lines in `_structured_hint`; `SYSTEM_PROMPT` "
                "and the context builder are byte-identical. The gate reports the measured "
                "base->treatment delta and its direction only: zero rationale hoists is a "
                "mechanism claim, not a quality claim, and no `< 10 %` improvement is claimed. An "
                "unmeasured arm assembles as `available: false` (top-level block) and zeros here, "
                "never fabricated. Single seed, one provider: the numbers are reported, not "
                "generalised."
            ),
        },
        "s2_contention": {
            "stale_snapshot": (x2_s2["metrics"] or {}).get("stale_snapshot", 0),
            "degraded_reasons": (x2_s2["metrics"] or {}).get("degraded_reasons", {}),
            "measured_in": X2_ARM_B_S2_DIR,
            "note": (
                "D15 (S2 snapshot contention) is parked, not fixed in X2; these turns are "
                "reported, not hidden."
            ),
        },
        "digest_remediation": {
            "issue": (
                "agents[].rejected_attempts changed deterministic_digest: the diagnostics were "
                "excluded only at the top level of TickReport"
            ),
            "fix": "nested exclude in TickReport.deterministic_digest (domain/decision.py)",
            "traces": traces,
            "provider_resampled": False,
            "method": (
                "The X2 B and B+S2 traces are the recorded 80-tick runs; their recorded_digest was "
                "recomputed with the corrected function (checksum-only restamp, every other field "
                "byte-identical). A fresh B re-run at the final X2 code was attempted and aborted "
                "because the provider no longer produced admissible decisions under the "
                "1600-token decision budget; it is recorded separately and not reported as an "
                "arm. Arm A is a historical baseline and is not re-sampled by contract. The D16 "
                "traces are fresh 80-tick runs replayed with the same function."
            ),
            "resample_attempt": (
                {
                    "record": "benchmarks/results/external/aborted-attempts.json",
                    "ticks_completed": aborted["ticks_completed"],
                    "turns_degraded": aborted["metrics"]["degraded"],
                    "result": "aborted; not reported as an arm",
                }
                if aborted
                else None
            ),
        },
        "residual_missing_field": {
            "code": "E_SCHEMA_MISSING_FIELD",
            # D16-R2: name what was measured. Every fresh `[rationale]` rejection puts the value in
            # `action.<TYPE>.rationale` and omits the decision-level field, so the residual is the
            # decision-level rationale, not the missing `action.SPEAK_TO.dialogue` of the aborted
            # pre-D16 attempt.
            "field": "rationale (decision level)",
            "count_in_B": b_metrics.get("decision_rationale_missing_rejections", 0),
            "count_in_B_plus_s2": s2_metrics.get("decision_rationale_missing_rejections", 0),
            "hoistable_rationale_rejections": (
                b_metrics.get("hoistable_rationale_rejections", 0)
                + s2_metrics.get("hoistable_rationale_rejections", 0)
            ),
            "missing_fields_in_B": b_metrics.get("missing_fields", {}),
            "dialogue_residual": {
                "count_in_B": b_metrics.get("missing_dialogue_rejections", 0),
                "count_in_B_plus_s2": s2_metrics.get("missing_dialogue_rejections", 0),
                "aborted_attempt_history": (
                    "23 attempts missing action.SPEAK_TO.dialogue in the aborted pre-D16 attempt "
                    "(benchmarks/results/external/aborted-attempts.json); 0 in this sample"
                ),
            },
            "history": (
                "The X2 residual was `rationale`: the model put its reason inside "
                "action.rationale and omitted the required decision-level field. D16-T1 hoists an "
                "explicitly present decision-level rationale, so the hoistable class is the one it "
                "removes (hoistable_rationale_rejections = 0 in both fresh arms). The decision-level "
                "gap that remains is counted separately as decision_rationale_missing_rejections; "
                "the aborted pre-D16 attempt also carried 23 missing action.SPEAK_TO.dialogue "
                "attempts, 0 in this sample."
            ),
            "trace": POSTFIX_TRACE,
            "evidence_path": (
                "agents[].rejected_attempts[].error_detail in the fresh B trace; the captured "
                "diagnostic carries the JSON pointer, e.g. 'Field required [rationale]', and the "
                "recorded payload_excerpt decides the class. The post-fix trace is kept as the "
                "mechanism reference for the pointer format."
            ),
            "error_detail_after_fix": "Field required [rationale]",
            "error_detail_reference": "Field required [action.SPEAK_TO.dialogue]",
            "cause": (
                "The decision-level `rationale` is absent from the measured payloads: every "
                "rejected attempt carries a non-empty action.<TYPE>.rationale and no top-level "
                "rationale, so there is nothing to hoist from."
            ),
            "why_not_fixed": (
                "D16 hoists decision -> action, never the reverse: a decision-level field the model "
                "never sent cannot be normalised into existence without inventing content, and the "
                "dialogue class has the same constraint. Both stay measured, not fixed."
            ),
            "hint_covers_it": (
                "no: the schema requires a decision-level rationale, but the model emits it inside "
                "the action and no legal normalisation can invent a missing value."
            ),
            "action": "measured and reported in D16; not fixed (see TASKS D16 out-of-scope)",
        },
    }
    # D70 V4: a matrix summary, when present, adds a deterministic arm-sorted block; when it is
    # absent the assembled output keeps exactly its pre-D70 keys.
    matrix_summary = _read_json(base / "matrix-summary.json")
    if matrix_summary is not None:
        summary["matrix"] = _matrix_block(matrix_summary)
    (base / "ab-summary.json").write_text(
        json.dumps(summary, indent=1, ensure_ascii=False), encoding="utf-8"
    )
    return summary


async def _run_matrix_cli(args: argparse.Namespace) -> int:
    """CLI entry for ``--matrix``: load specs, run the bounded matrix, print the summary."""
    settings = get_settings()
    specs = _load_matrix(Path(args.matrix))
    base_database = args.database or settings.neo4j_database
    matrix_out = Path(args.matrix_out) if args.matrix_out else Path(specs[0]["out"]).parent
    summary = await run_matrix(
        specs,
        args,
        workers=args.workers,
        base_database=base_database,
        matrix_out=matrix_out,
    )
    print(json.dumps(summary, indent=1, ensure_ascii=False), flush=True)
    return 0 if summary["failed"] == 0 else 1


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assemble", default="", help="Build ab-summary.json from <dir>.")
    parser.add_argument(
        "--restamp",
        default="",
        help="Recompute recorded_digest in a trace after a checksum fix (path to trace.jsonl).",
    )
    parser.add_argument("--arm", default="B")
    parser.add_argument("--ticks", type=int, default=80)
    parser.add_argument(
        "--context-tokens", type=int, default=1200, help="S1 context budget (A/B uses 1 200)."
    )
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", default=f"benchmarks/results/external/{ARM_B_D21_DIR}")
    parser.add_argument(
        "--workers",
        type=int,
        default=1,
        help="Max concurrent arms in --matrix mode (1..4; default 1 = strictly serial).",
    )
    parser.add_argument(
        "--database",
        default=None,
        help="Base Neo4j database (default: settings.neo4j_database). Single-arm: used as-is; "
        "matrix: prefix for each arm's derived database name.",
    )
    parser.add_argument(
        "--matrix",
        default="",
        help="Run a JSON list of arm specs (each requires 'arm' and 'out'; optional s2, planner, "
        "seed, ticks, context_tokens, system2_every, cognitive_budget, database), merged over "
        "the CLI defaults per arm.",
    )
    parser.add_argument(
        "--assemble-matrix",
        dest="assemble_matrix",
        default="",
        help="Build the deterministic matrix-summary.json from specs at PATH and their existing "
        "per-arm summary.json files (no provider, no database).",
    )
    parser.add_argument(
        "--matrix-out",
        default="",
        help="Directory for the deterministic matrix-summary.json (default: the parent directory "
        "of the first arm's 'out').",
    )
    parser.add_argument(
        "--scenario",
        default="",
        help="Fixture to run: '' (tracked demo), 'demo', 'scale', or a scenario name/fixture JSON "
        "path resolvable through socius_engine.cli.commands.common.scenario_path.",
    )
    parser.add_argument(
        "--batch-size",
        dest="batch_size",
        type=int,
        default=0,
        help="S1 batch size passed to BatchCoordinator (0 = settings.batch_size; 1 = serial).",
    )
    parser.add_argument(
        "--budget-tokens",
        dest="budget_tokens",
        type=int,
        default=0,
        help="Declared token budget (0 = none); the tick loop stops once exceeded and marks the "
        "summary incomplete/budget_ok=false.",
    )
    parser.add_argument(
        "--cognitive-budget",
        dest="cognitive_budget",
        type=int,
        default=0,
        help="Per-tick active-agent cap passed to ActivationScheduler (0 = "
        "Settings.cognitive_budget, default 8; must be >= 0).",
    )
    parser.add_argument("--pause", type=float, default=1.5, help="Seconds between ticks.")
    parser.add_argument(
        "--ttft-deadline-ms",
        type=int,
        default=30_000,
        help="First-token budget for a remote provider (local default is 1 500).",
    )
    parser.add_argument("--s2", action="store_true", help="Enable the System 2 narrator.")
    parser.add_argument(
        "--system2-every",
        dest="system2_every",
        type=int,
        default=10,
        help="System 2 cadence: call the narrator every N ticks (default 10; must be >= 1).",
    )
    parser.add_argument(
        "--planner",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Enable the deterministic daily planner (default: on; --no-planner disables it).",
    )
    parser.add_argument(
        "--capture-rejections",
        dest="capture_rejections",
        action="store_true",
        default=None,
        help="Store bounded, redacted rejection excerpts (default: CAPTURE_REJECTIONS).",
    )
    parser.add_argument("--no-capture-rejections", dest="capture_rejections", action="store_false")
    parser.add_argument(
        "--capture-prompts",
        dest="capture_prompts",
        action="store_true",
        default=False,
        help="Persist the assembled prompt per call to the gitignored prompts.jsonl sidecar "
        "(D25-T4; never enters the trace or summary.json).",
    )
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    try:
        _validate_workers(args.workers)
    except ValueError as exc:
        parser.error(str(exc))
    if args.system2_every < 1:
        parser.error("--system2-every must be >= 1")
    if args.cognitive_budget < 0:
        parser.error("--cognitive-budget must be >= 0 (0 = Settings.cognitive_budget)")
    if args.restamp:
        changed = _restamp_trace(Path(args.restamp))
        print(f"restamped {changed} records in {args.restamp}")
        return
    if args.assemble:
        _assemble(Path(args.assemble))
        return
    if args.assemble_matrix:
        try:
            specs = _load_matrix(Path(args.assemble_matrix))
            summary = assemble_matrix(
                specs,
                args,
                base_database=args.database,
                matrix_out=Path(args.matrix_out) if args.matrix_out else None,
            )
        except ValueError as exc:
            parser.error(str(exc))
        print(json.dumps(summary, indent=1, ensure_ascii=False), flush=True)
        raise SystemExit(0 if summary["failed"] == 0 else 1)
    if args.matrix:
        try:
            code = asyncio.run(_run_matrix_cli(args))
        except ValueError as exc:
            parser.error(str(exc))
        raise SystemExit(code)
    raise SystemExit(asyncio.run(_run(args)))


if __name__ == "__main__":
    main()
