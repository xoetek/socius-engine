#!/usr/bin/env python3
"""D25-T5/T6 — recompute the measurement-v2 table from the stored traces.

No provider call, no re-stamping, no write outside ``--out``. The stored arms (``B_d16``,
``B_d20``, ``B_d20_s2``, ``B_d21_base``, ``B_d21``) are re-read from their gitignored traces and
re-run through the D25 instruments in ``benchmarks/harness/metrics.py``: per-speaker/per-pair degeneracy, the
adjacency and vocabulary splits, the verified outcome counts, answerhood, and the bootstrap band.

Usage:
    uv run python benchmarks/harness/measurement_v2.py --out benchmarks/results/measurement-v2.json
    uv run python benchmarks/harness/measurement_v2.py --root .worktrees --root benchmarks/results/external

The output is byte-identical across runs and across trees: nothing in it is a path, a timestamp or a
wall-clock reading — each arm records its trace's SHA-256 instead of its location.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

try:  # ``python benchmarks/harness/measurement_v2.py`` puts ``benchmarks/harness/`` on sys.path
    from metrics import metrics_from_reports, scenario_effects  # type: ignore[import-not-found]
    from trace_lookup import DEFAULT_ARM_DIRS, default_roots, find_trace, sha256_file
except ImportError:  # imported as ``bench.measurement_v2`` (tests)
    from benchmarks.harness.metrics import (  # type: ignore[no-redef]
        metrics_from_reports,
        scenario_effects,
    )
    from benchmarks.harness.trace_lookup import (  # type: ignore[no-redef]
        DEFAULT_ARM_DIRS,
        default_roots,
        find_trace,
        sha256_file,
    )

WORLD = Path(__file__).resolve().parents[2] / "world" / "demo_v1.json"
DEFAULT_OUT = Path("benchmarks/results/measurement-v2.json")

# The scenario's intended effects (TASKS D25-T2 names them). The descriptor itself is built from
# the tracked world fixture, so a fixture edit cannot silently leave a stale task list behind.
INTENDED_TASK = "t_seed_debt"
INTENDED_FACT = "f_seed_debt"

# T6.2: the limitation the table must state, verbatim.
NOTES = (
    "the numbers describe a single sample at `temperature=0`, not the system's behaviour "
    "distribution; for the sampling dimension see D26"
)

# T6.3: the measured run-to-run noise floor. Two runs of the identical base config during D21 —
# the discarded `dirty=true` arm and its clean re-run at the same commit — differed by exactly this,
# so any per-arm comparison smaller than it is not a difference
# (docs/engineering/archive/TASKS-HISTORY.md §D21-T3, recorded 2026-10-25).
NOISE_FLOOR: dict[str, Any] = {
    "source": "D21: two runs of the identical base config (discarded dirty arm vs clean re-run at "
    "39ea820); recorded in docs/engineering/archive/TASKS-HISTORY.md §D21-T3",
    "attempts": [21, 22],
    "truncated": [0, 1],
    "degraded": [0, 1],
    "hoisted_rationale": [3, 2],
    "interpretation": "any per-arm comparison smaller than this band is not a difference",
}

# The three headline ratios (T6.1) and the arm pairs the metric block is read across.
HEADLINE_RATIOS = ("six_gram_reuse", "distinct_opener_ratio", "prompt_mandated_time")
COMPARISONS = (
    ("B_d16", "B_d20"),
    ("B_d20", "B_d21_base"),
    ("B_d21_base", "B_d21"),
)


def _reports(path: Path) -> list[Any]:
    """Load a recorded JSONL trace as validated ``TickReport`` objects (no provider call)."""
    from socius_engine.domain import TickReport

    reports = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        if raw.strip():
            reports.append(TickReport.model_validate(json.loads(raw)))
    return reports


def _headline(pooled: Mapping[str, Any], name: str) -> tuple[float, list[float]]:
    """(point estimate, Wilson interval) for one headline ratio, from the pooled block."""
    if name == "six_gram_reuse":
        block = pooled["intervals"]["six_gram_reuse.reused_ratio"]
        return float(pooled["six_gram_reuse"]["reused_ratio"]), list(block["wilson_95"])
    if name == "distinct_opener_ratio":
        block = pooled["intervals"]["distinct_opener_ratio"]
        return float(pooled["distinct_opener_ratio"]), list(block["wilson_95"])
    block = pooled["intervals"]["engine_vocabulary.prompt_mandated_time"]
    return float(block["ratio"]), list(block["wilson_95"])


def _comparisons(arms: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    """Per-pair, per-ratio label: `indistinguishable` when an interval spans the other estimate.

    T6.4: a reader must not have to work this out from two intervals side by side. `indistinguishable`
    is the honest label when either arm's Wilson interval contains the other arm's point estimate —
    the data does not separate them, whatever the point estimates say.
    """
    out: dict[str, Any] = {}
    for left, right in COMPARISONS:
        if left not in arms or right not in arms:
            continue
        entry: dict[str, Any] = {}
        for name in HEADLINE_RATIOS:
            a_value, a_interval = _headline(arms[left]["pooled"], name)
            b_value, b_interval = _headline(arms[right]["pooled"], name)
            spans = (a_interval[0] <= b_value <= a_interval[1]) or (
                b_interval[0] <= a_value <= b_interval[1]
            )
            entry[name] = {
                "a": a_value,
                "a_wilson_95": a_interval,
                "b": b_value,
                "b_wilson_95": b_interval,
                "label": "indistinguishable" if spans else "distinguishable",
            }
        out[f"{left} vs {right}"] = entry
    return out


def build_table(
    traces: Mapping[str, Path], *, world: Mapping[str, Any], ticks_expected: int | None = None
) -> dict[str, Any]:
    """The whole derived table, from traces only (``traces`` maps arm label → trace path).

    ``ticks_expected`` records a mismatch as a note instead of failing: a shorter arm is a fact about
    the sample, not a reason to hide the arm.
    """
    effects = scenario_effects(world, intended_task=INTENDED_TASK, intended_fact=INTENDED_FACT)
    arms: dict[str, Any] = {}
    for label in traces:  # insertion order = the contract's arm order
        path = traces[label]
        reports = _reports(path)
        metrics = metrics_from_reports(reports, effects=effects)
        arms[label] = {
            "trace_sha256": sha256_file(path),
            "ticks": len(reports),
            "pooled": metrics["degeneracy"],
            "outcome": metrics["outcome"],
            "answerhood": metrics["answerhood"],
        }
        if ticks_expected is not None and len(reports) != ticks_expected:
            arms[label]["ticks_expected"] = ticks_expected
    return {
        "schema_version": "measurement-v2",
        "gate": "D25",
        "generator": "benchmarks/harness/measurement_v2.py",
        "scenario": {
            "world": "world/demo_v1.json",
            "intended_task": INTENDED_TASK,
            "intended_fact": INTENDED_FACT,
        },
        "notes": NOTES,
        "noise_floor": NOISE_FLOOR,
        "arms": arms,
        "comparisons": _comparisons(arms),
    }


def resolve_traces(roots: Sequence[Path]) -> tuple[dict[str, Path], list[str]]:
    """Resolve every contract arm; return (found, missing arm directory names)."""
    found: dict[str, Path] = {}
    missing: list[str] = []
    for label, arm_dir in DEFAULT_ARM_DIRS.items():
        path = find_trace(arm_dir, roots)
        if path is None:
            missing.append(arm_dir)
        else:
            found[label] = path
    return found, missing


def dumps(table: Mapping[str, Any]) -> str:
    """The canonical serialisation — one indented JSON object and a trailing newline."""
    return json.dumps(table, indent=1, ensure_ascii=False) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="derived table to write")
    parser.add_argument(
        "--root",
        action="append",
        default=None,
        help="extra trace root (repeatable); searched before the defaults",
    )
    parser.add_argument(
        "--ticks",
        type=int,
        default=None,
        help="expected ticks per arm; a mismatch is recorded, not hidden",
    )
    args = parser.parse_args(argv)

    roots = [Path(root) for root in (args.root or [])] + default_roots()
    traces, missing = resolve_traces(roots)
    if missing:
        searched = ", ".join(str(path) for path in roots)
        print(
            f"BLOCKED: stored trace(s) missing for {', '.join(missing)}; searched: {searched}",
            file=sys.stderr,
        )
        return 2

    table = build_table(
        traces,
        world=json.loads(WORLD.read_text(encoding="utf-8")),
        ticks_expected=args.ticks,
    )
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(dumps(table), encoding="utf-8")
    print(f"wrote {out} ({len(table['arms'])} arms)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
