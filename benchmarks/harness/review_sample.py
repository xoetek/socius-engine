#!/usr/bin/env python3
"""D25-T7 — the blind human review sheet: the only instrument here that can see relevance.

Every other metric in this repository counts something mechanical (repeated n-grams, opener
diversity, verified closures). None of them can see whether a committed line **answers the line
before it** or **moves the situation forward** — only a reader can. This module emits the smallest
honest instrument for that question: a markdown sheet of 10 rows per requested group, group labels
stripped, row order shuffled with a recorded seed, each row showing the previous committed utterance
next to a candidate line, with two yes/no questions and a free-text note.

There is no LLM judge, no scoring model and no score at all: a human reads the rows and writes
yes/no. The group each row came from lives in a **separate** answer-key file, so the sheet cannot be
un-blinded by looking at it. The sheet is a **qualitative appendix** — explicitly **not** a benchmark
metric and **not** a gate on its own — and the human owner and the architect fill it in by hand
(~10 minutes); the filled replies are committed verbatim, with attribution, in ``AUDIT_ANSWERS.md``.

Usage:
    uv run python benchmarks/harness/review_sample.py
    uv run python benchmarks/harness/review_sample.py --arm B_d21_base --arm B_d21 --seed 25 --rows-per-arm 10

Nothing here calls a provider and nothing is scored. Both outputs are gitignored by policy
(``benchmarks/results/*`` only re-includes ``*.json``/``*.csv``), so they exist locally and are never
committed — only the *filled* sheet, pasted into ``AUDIT_ANSWERS.md``, is.
"""

from __future__ import annotations

import argparse
import itertools
import json
import random
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

try:  # ``python benchmarks/harness/review_sample.py`` puts ``benchmarks/harness/`` on sys.path
    from metrics import Utterance, utterances_from_reports  # type: ignore[import-not-found]
    from trace_lookup import (  # type: ignore[import-not-found]
        DEFAULT_ARM_DIRS,
        default_roots,
        find_trace,
    )
except ImportError:  # imported as ``bench.review_sample`` (tests)
    from benchmarks.harness.metrics import Utterance, utterances_from_reports  # type: ignore[no-redef]
    from benchmarks.harness.trace_lookup import (  # type: ignore[no-redef]
        DEFAULT_ARM_DIRS,
        default_roots,
        find_trace,
    )

DEFAULT_ARMS = ("B_d21_base", "B_d21")
DEFAULT_SHEET = Path("benchmarks/results/measurement-v2-review-sheet.md")
DEFAULT_KEY = Path("benchmarks/results/measurement-v2-review-key.md")
DEFAULT_SEED = 25
DEFAULT_ROWS_PER_ARM = 10

# The two questions, verbatim (TASKS D25-T7). Never shortened in the sheet: a rater is answering
# exactly these two, so the artefact must quote what was asked.
QUESTION_A = "does the candidate respond to the previous line?"
QUESTION_B = (
    "does it move the situation forward (new information, a decision, a concrete commitment)?"
)

PURPOSE = (
    "Ten committed dialogue lines per unlabelled group, shuffled with a recorded seed. For each row, "
    "read the previous committed utterance next to the candidate line and answer the two questions "
    "below. Which group a row came from is in a separate answer-key file — do not open it before "
    "filling this one in."
)

APPENDIX_NOTE = (
    "This sheet is a **qualitative appendix**. It is **not** a benchmark metric and **not** a gate on "
    "its own: it carries no score, no weighting and no automatic pass/fail. The human owner and the "
    "architect fill it in by hand (~10 minutes) — there is no LLM judge and no scoring model behind "
    "it, and an unrated sheet is a recorded gap, not a pass."
)


@dataclass(frozen=True)
class ReviewRow:
    """One sheet row: a candidate line, the committed utterance before it, and its hidden group."""

    row_id: str
    arm: str
    previous: Utterance
    candidate: Utterance


def pairs_from_utterances(utterances: Sequence[Utterance]) -> list[tuple[Utterance, Utterance]]:
    """Consecutive ``(previous, candidate)`` pairs from one group, in committed trace order.

    ``previous`` is the immediately preceding utterance and the pair only counts when the candidate
    is on a later tick: two lines parked on the same tick do not answer each other.
    """
    pairs: list[tuple[Utterance, Utterance]] = []
    for previous, candidate in itertools.pairwise(utterances):
        if candidate.tick > previous.tick:
            pairs.append((previous, candidate))
    return pairs


def sample_pairs(
    pairs: Sequence[tuple[Utterance, Utterance]], rows: int
) -> list[tuple[Utterance, Utterance]]:
    """At most ``rows`` pairs at evenly spaced indices, de-duplicated, order preserved.

    Deterministic and honest about a thin pool: when there are fewer pairs than requested rows the
    whole pool is returned (the caller records the shortfall) — nothing is padded or repeated.
    """
    if rows < 1:
        raise ValueError("rows must be at least 1")
    total = len(pairs)
    if total == 0:
        return []
    if total <= rows:
        return list(pairs)
    if rows == 1:
        return [pairs[0]]
    step = (total - 1) / (rows - 1)
    chosen: list[int] = []
    for index in range(rows):
        position = round(index * step)
        if position not in chosen:  # a rounded duplicate would otherwise repeat a row
            chosen.append(position)
    return [pairs[position] for position in chosen]


def _cell(text: str) -> str:
    """Verbatim dialogue as one markdown table cell: ``|`` escaped, newlines flattened.

    The dialogue text itself is never truncated or normalised — only the pipe is escaped so the
    table stays parseable, and a line break (which a cell cannot hold) becomes a space.
    """
    flattened = " ".join(text.splitlines()) if "\n" in text or "\r" in text else text
    return flattened.replace("|", "\\|")


def _quoted(utterance: Utterance) -> str:
    """``kael @ tick 20: "…"`` — speaker, tick and the line, verbatim inside the quotes."""
    return f'{utterance.speaker} @ tick {utterance.tick}: "{_cell(utterance.text)}"'


def _render_sheet(
    rows: Sequence[ReviewRow], *, seed: int, rows_per_arm: int, usable: list[int]
) -> str:
    """The whole sheet: purpose, the two questions, the appendix note, provenance, the table."""
    counts = ", ".join(str(count) for count in usable)
    lines = [
        "# D25-T7 — blind review sheet",
        "",
        PURPOSE,
        "",
        f"1. (a) {QUESTION_A}",
        f"2. (b) {QUESTION_B}",
        "",
        APPENDIX_NOTE,
        "",
        f"- seed: `{seed}`",
        f"- rows: `{len(rows)}` (`{rows_per_arm}` requested per group)",
        f"- usable pairs per group (request order): {counts}",
    ]
    thin = [count for count in usable if count < rows_per_arm]
    if thin:
        lines.append(
            "- shortfall: "
            f"{len(thin)} group(s) had fewer than the {rows_per_arm} requested usable pairs "
            f"(counts {', '.join(str(count) for count in thin)}); those rows are what the trace "
            "contains — no padding, no repeated pair, no silent top-up"
        )
    lines.extend(
        [
            "",
            "| row | previous committed utterance | candidate line | (a) yes/no | (b) yes/no | note |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
    )
    for row in rows:
        lines.append(
            f"| {row.row_id} | {_quoted(row.previous)} | {_quoted(row.candidate)} |  |  |  |"
        )
    return "\n".join(lines) + "\n"


def _render_key(rows: Sequence[ReviewRow], *, seed: int) -> str:
    """The answer key: row id → group label, in a file the rater opens only afterwards."""
    lines = [
        "# D25-T7 — answer key",
        "",
        "Open only after the sheet is filled in. One line per row: `row -> group`.",
        "",
        f"- seed: `{seed}`",
        f"- rows: `{len(rows)}`",
        "",
    ]
    lines.extend(f"{row.row_id} -> {row.arm}" for row in rows)
    return "\n".join(lines) + "\n"


def build_sheet(
    utterances_by_arm: Mapping[str, Sequence[Utterance]],
    *,
    seed: int = DEFAULT_SEED,
    rows_per_arm: int = DEFAULT_ROWS_PER_ARM,
) -> tuple[str, str]:
    """``(sheet, key)`` from per-group utterances — pure, so a test needs neither CLI nor git.

    Selection is deterministic per group (evenly spaced pairs), the combined rows are shuffled with
    ``random.Random(seed)``, and row ids are assigned **after** the shuffle so ``R01`` leaks nothing
    about where a row came from.
    """
    if rows_per_arm < 1:
        raise ValueError("rows_per_arm must be at least 1")
    sampled: list[tuple[str, Utterance, Utterance]] = []
    usable: list[int] = []
    for label, utterances in utterances_by_arm.items():
        pairs = pairs_from_utterances(utterances)
        usable.append(len(pairs))
        sampled.extend(
            (label, previous, candidate)
            for previous, candidate in sample_pairs(pairs, rows_per_arm)
        )
    random.Random(seed).shuffle(sampled)
    rows = [
        ReviewRow(row_id=f"R{position:02d}", arm=label, previous=previous, candidate=candidate)
        for position, (label, previous, candidate) in enumerate(sampled, start=1)
    ]
    return (
        _render_sheet(rows, seed=seed, rows_per_arm=rows_per_arm, usable=usable),
        _render_key(rows, seed=seed),
    )


def row_count(
    utterances_by_arm: Mapping[str, Sequence[Utterance]],
    *,
    rows_per_arm: int = DEFAULT_ROWS_PER_ARM,
) -> int:
    """How many rows ``build_sheet`` will emit — the number the CLI reports."""
    return sum(
        len(sample_pairs(pairs_from_utterances(utterances), rows_per_arm))
        for utterances in utterances_by_arm.values()
    )


def utterances_from_trace(path: Path) -> list[Utterance]:
    """A recorded JSONL trace as committed utterances, in trace order (no provider call)."""
    from socius_engine.domain import TickReport

    reports = [
        TickReport.model_validate(json.loads(raw))
        for raw in path.read_text(encoding="utf-8").splitlines()
        if raw.strip()
    ]
    return utterances_from_reports(reports)


def resolve_traces(arms: Sequence[str], roots: Sequence[Path]) -> tuple[dict[str, Path], list[str]]:
    """Resolve every requested group's trace; return (found, missing arm directory names)."""
    found: dict[str, Path] = {}
    missing: list[str] = []
    for label in arms:
        path = find_trace(DEFAULT_ARM_DIRS[label], roots)
        if path is None:
            missing.append(DEFAULT_ARM_DIRS[label])
        else:
            found[label] = path
    return found, missing


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Emit the D25-T7 blind review sheet and its separate answer key."
    )
    parser.add_argument(
        "--root",
        action="append",
        default=None,
        help="extra trace root (repeatable); searched before the defaults",
    )
    parser.add_argument(
        "--arm",
        action="append",
        default=None,
        choices=sorted(DEFAULT_ARM_DIRS),
        help=f"arm label to sample (repeatable); default {' and '.join(DEFAULT_ARMS)}",
    )
    parser.add_argument("--out-sheet", default=str(DEFAULT_SHEET), help="sheet to write")
    parser.add_argument("--out-key", default=str(DEFAULT_KEY), help="answer key to write")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED, help="shuffle seed (recorded)")
    parser.add_argument(
        "--rows-per-arm",
        type=int,
        default=DEFAULT_ROWS_PER_ARM,
        help="rows requested per group; never more than the usable-pair pool",
    )
    args = parser.parse_args(argv)

    arms = tuple(args.arm) if args.arm else DEFAULT_ARMS
    sheet_path = Path(args.out_sheet)
    key_path = Path(args.out_key)
    if sheet_path.resolve() == key_path.resolve():
        print("BLOCKED: --out-sheet and --out-key must be different files", file=sys.stderr)
        return 2
    if args.rows_per_arm < 1:
        print("BLOCKED: --rows-per-arm must be at least 1", file=sys.stderr)
        return 2

    roots = [Path(root) for root in (args.root or [])] + default_roots()
    traces, missing = resolve_traces(arms, roots)
    if missing:
        searched = ", ".join(str(path) for path in roots)
        print(
            f"BLOCKED: stored trace(s) missing for {', '.join(missing)}; searched: {searched}",
            file=sys.stderr,
        )
        return 2

    utterances_by_arm = {label: utterances_from_trace(path) for label, path in traces.items()}
    sheet, key = build_sheet(utterances_by_arm, seed=args.seed, rows_per_arm=args.rows_per_arm)
    rows = row_count(utterances_by_arm, rows_per_arm=args.rows_per_arm)
    for path, text in ((sheet_path, sheet), (key_path, key)):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    print(
        f"wrote {sheet_path} and {key_path} ({rows} rows, seed {args.seed})",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
