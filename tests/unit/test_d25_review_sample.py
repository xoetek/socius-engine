"""D25-T7 acceptance tests — the blind review sheet (A13).

The sheet is the only instrument in this repo that can see relevance, so the test pins the properties
that make it *blind and honest* rather than the specific rows it happens to draw: 10 rows per group,
row ids assigned after the shuffle, no group label anywhere in the sheet, the key separate and
complete, the same seed reproducing the bytes and a different seed only reordering the same rows, the
previous/candidate text quoted verbatim, deterministic selection from a thin pool with a recorded
shortfall, and a `BLOCKED` exit when a trace is missing.

Everything is built from synthetic traces in ``tmp_path``, so these tests pass in CI where the raw
D21 traces and ``traces/`` are absent.
"""

from __future__ import annotations

import itertools
import json
import re
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from benchmarks.harness.metrics import Utterance, utterances_from_reports
from benchmarks.harness.review_sample import (
    DEFAULT_ARMS,
    DEFAULT_ROWS_PER_ARM,
    DEFAULT_SEED,
    build_sheet,
    pairs_from_utterances,
    row_count,
    sample_pairs,
    utterances_from_trace,
)
from benchmarks.harness.trace_lookup import DEFAULT_ARM_DIRS

from socius_engine.domain import DispatchCommand, SpeakTo, TickReport

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "benchmarks" / "harness" / "review_sample.py"

QUESTION_A = "does the candidate respond to the previous line?"
QUESTION_B = (
    "does it move the situation forward (new information, a decision, a concrete commitment)?"
)

# Distinct markers per group, so "which group is this line from" is decidable from the text alone.
GROUP_MARKERS = {"B_d21_base": "basecase", "B_d21": "candidate"}


# --- synthetic traces ------------------------------------------------------------


def _speak(tick: int, agent: str, target: str, dialogue: str) -> DispatchCommand:
    return DispatchCommand(
        command_id=f"00000000-0000-4000-8000-{tick:012d}",
        tick_id=tick,
        session_id="s",
        agent_id=agent,
        decision_id=f"00000000-0000-4000-9000-{tick:012d}",
        action=SpeakTo(
            type="SPEAK_TO",
            target_agent_id=f"a:{target}",
            dialogue=dialogue,
            rationale="mówi",
        ),
        commit_tx_id=f"t{tick}",
        graph_version=tick,
        issued_at=datetime(2026, 1, 1, tzinfo=UTC),
        idempotency_key="0" * 64,
    )


def _tick(tick: int, commands: tuple[DispatchCommand, ...]) -> TickReport:
    return TickReport(
        session_id="s",
        tick_id=tick,
        status="COMMIT",
        rng_seed=tick,
        graph_version_before=tick,
        graph_version_after=tick,
        agents=(),
        commands=commands,
        trace_id=f"s:tick:{tick}",
        started_at=datetime(2026, 1, 1, tzinfo=UTC),
        finished_at=datetime(2026, 1, 1, tzinfo=UTC),
    )


def _lines(marker: str, count: int) -> list[str]:
    """``count`` distinct committed lines carrying ``marker`` (so the group is recoverable)."""
    return [
        f"{marker} line {index}: the smith agrees to carry the debt to tick {100 + index}"
        for index in range(count)
    ]


def _write_trace(path: Path, marker: str, count: int) -> Path:
    """One utterance per tick, written as a JSONL trace exactly as the runner records it."""
    reports: list[TickReport] = []
    for index, dialogue in enumerate(_lines(marker, count)):
        tick = 10 + index
        speaker = "kael" if index % 2 else "mira"
        target = "mira" if index % 2 else "kael"
        reports.append(_tick(tick, (_speak(tick, speaker, target, dialogue),)))
    path.parent.mkdir(parents=True, exist_ok=True)
    body = "\n".join(report.model_dump_json() for report in reports)
    path.write_text(body + "\n", encoding="utf-8")
    return path


def _arm_utterances(tmp_path: Path, count: int = 14) -> dict[str, list[Utterance]]:
    """Both default groups, each with ``count`` utterances (``count - 1`` usable pairs)."""
    out: dict[str, list[Utterance]] = {}
    for label in DEFAULT_ARMS:
        trace = _write_trace(tmp_path / label / "trace.jsonl", GROUP_MARKERS[label], count)
        out[label] = utterances_from_trace(trace)
    return out


# --- parsing helpers -------------------------------------------------------------


def _cells(line: str) -> list[str]:
    """Split a markdown table row on unescaped pipes (dialogue may contain ``\\|``)."""
    parts = re.split(r"(?<!\\)\|", line.strip())
    return [part.strip() for part in parts[1:-1]]


def _table(sheet: str) -> dict[str, list[str]]:
    """``{row id: [previous, candidate, (a), (b), note]}`` from the sheet's table."""
    rows: dict[str, list[str]] = {}
    for line in sheet.splitlines():
        if not line.startswith("| R"):
            continue
        cells = _cells(line)
        rows[cells[0]] = cells[1:]
    return rows


def _key_map(key: str) -> dict[str, str]:
    """``{row id: group label}`` from the answer key, and nothing else."""
    return dict(re.findall(r"(?m)^(R\d+) -> (\S+)$", key))


def _quote_texts(cell: str) -> str:
    """``kael @ tick 20: "…"`` → ``…`` (the dialogue, unescaped)."""
    match = re.search(r': "(.*)"$', cell)
    assert match is not None, cell
    return match.group(1).replace("\\|", "|")


# --- the sheet -------------------------------------------------------------------


def test_twenty_rows_with_every_id_present_once(tmp_path: Path) -> None:
    """A13: 20 rows, 10 per default group, and 20 distinct ids in sheet and key alike."""
    sheet, key = build_sheet(_arm_utterances(tmp_path))

    rows = _table(sheet)
    assert len(rows) == 2 * DEFAULT_ROWS_PER_ARM == 20
    expected = {f"R{index:02d}" for index in range(1, 21)}
    assert set(rows) == expected
    assert set(_key_map(key)) == expected
    # Every id appears exactly once in each artefact (no duplicate or wrapped row).
    for row_id in expected:
        assert sheet.count(f"| {row_id} |") == 1
        assert key.count(f"{row_id} ->") == 1


def test_sheet_carries_no_group_label(tmp_path: Path) -> None:
    """A13: the sheet is blind — no label, no provider, no commit text, only ids/ticks/dialogue."""
    sheet, key = build_sheet(_arm_utterances(tmp_path))
    assert "B_d21" not in sheet
    assert not re.search(r"\barm\b", sheet, re.IGNORECASE)
    assert not re.search(r"provider", sheet, re.IGNORECASE)
    # The markers the synthetic dialogue carries are dialogue, not labels: the sheet shows them,
    # the key never needs to.
    assert GROUP_MARKERS["B_d21"] in sheet
    # The key does carry the labels — that is what it is for.
    assert "B_d21_base" in key


def test_key_maps_every_row_to_a_default_group_and_records_the_seed(tmp_path: Path) -> None:
    """A13: the key is the only file that knows the group, and it records the shuffle seed."""
    _sheet, key = build_sheet(_arm_utterances(tmp_path))
    mapping = _key_map(key)
    assert set(mapping.values()) <= set(DEFAULT_ARMS)
    assert set(mapping.values()) == set(DEFAULT_ARMS)  # both groups actually contributed rows
    assert f"`{DEFAULT_SEED}`" in key


def test_same_seed_is_byte_identical_and_another_seed_only_reorders(tmp_path: Path) -> None:
    """A13/R: reproducible bytes for one seed; a different seed is a different order, same lines."""
    utterances = _arm_utterances(tmp_path)
    sheet, key = build_sheet(utterances, seed=25)
    assert (sheet, key) == build_sheet(utterances, seed=25)

    other_sheet, other_key = build_sheet(utterances, seed=26)
    assert other_sheet != sheet
    assert other_key != key

    first = _table(sheet)
    second = _table(other_sheet)
    candidates = lambda rows: [  # noqa: E731 - a local projection, not a fixture
        _quote_texts(cells[1]) for cells in rows.values()
    ]
    # The same 20 candidate lines, in a different order — and the key follows the new ids.
    assert sorted(candidates(first)) == sorted(candidates(second))
    assert candidates(first) != candidates(second)
    assert sorted(_key_map(key).values()) == sorted(_key_map(other_key).values())


def test_rows_quote_previous_and_candidate_verbatim_from_the_keyed_group(tmp_path: Path) -> None:
    """A13: no truncation, and the candidate really is from the group the key names."""
    utterances = _arm_utterances(tmp_path)
    sheet, key = build_sheet(utterances)
    mapping = _key_map(key)
    texts = {label: {utterance.text for utterance in group} for label, group in utterances.items()}
    rows = _table(sheet)
    for row_id, label in mapping.items():
        previous_cell, candidate_cell = rows[row_id][0], rows[row_id][1]
        previous, candidate = _quote_texts(previous_cell), _quote_texts(candidate_cell)
        assert previous in texts[label]
        assert candidate in texts[label]
        # Verbatim: the exact text (speaker/tick wrapper included) is in the sheet body.
        assert previous_cell in sheet
        assert candidate_cell in sheet
        assert f'"{candidate}"' in sheet
        # Tick and speaker are visible per row.
        assert re.fullmatch(r'\w+ @ tick \d+: ".*"', candidate_cell) is not None
    # No dialogue line was truncated to a stub: every quoted text is a full recorded line.
    assert all(len(_quote_texts(cells[1])) > 40 for cells in rows.values())


def test_thin_pool_yields_what_exists_and_records_the_shortfall(tmp_path: Path) -> None:
    """A13: 3 usable pairs against 10 requested rows → 3 rows plus a shortfall note, no padding."""
    utterances = {
        label: utterances_from_trace(
            _write_trace(tmp_path / label / "trace.jsonl", GROUP_MARKERS[label], 4)
        )
        for label in DEFAULT_ARMS
    }
    assert all(len(pairs_from_utterances(group)) == 3 for group in utterances.values())
    assert row_count(utterances) == 6

    sheet, key = build_sheet(utterances, rows_per_arm=10)
    assert len(_table(sheet)) == 6
    assert set(_key_map(key)) == {f"R{index:02d}" for index in range(1, 7)}
    assert "shortfall" in sheet
    assert "no padding" in sheet
    assert "`6`" in sheet
    assert "`10`" in sheet


def test_pair_pool_and_even_spacing_are_deterministic(tmp_path: Path) -> None:
    """The pool is consecutive-in-trace-order and the sample is evenly spaced, never over-drawn."""
    group = _arm_utterances(tmp_path)["B_d21"]
    pairs = pairs_from_utterances(group)
    assert len(pairs) == len(group) - 1
    assert all(candidate.tick > previous.tick for previous, candidate in pairs)
    assert all(latter[0] == former[1] for former, latter in itertools.pairwise(pairs))

    assert sample_pairs(pairs, 10) == sample_pairs(pairs, 10)
    assert len(sample_pairs(pairs, 10)) == 10
    assert len(sample_pairs(pairs, 1)) == 1
    assert len(sample_pairs(pairs, 10_000)) == len(pairs)  # never exceeds the pool
    assert sample_pairs([], 10) == []
    with_underscore = sample_pairs(pairs, 10)
    assert with_underscore[0] == pairs[0] and with_underscore[-1] == pairs[-1]


def test_the_two_questions_appear_verbatim(tmp_path: Path) -> None:
    """T7: the rater answers exactly these two questions, so both are quoted in the sheet."""
    sheet, _key = build_sheet(_arm_utterances(tmp_path))
    assert "(a) " + QUESTION_A in sheet
    assert "(b) " + QUESTION_B in sheet
    assert "**not** a benchmark metric" in sheet
    assert "**not** a gate on its own" in sheet
    assert "qualitative appendix" in sheet


def test_pipes_in_dialogue_are_escaped(tmp_path: Path) -> None:
    """A `|` inside a line must not break the table: it is escaped and stays verbatim."""
    path = tmp_path / "piped" / "trace.jsonl"
    reports = [
        _tick(tick, (_speak(tick, "kael", "mira", text),))
        for tick, text in (
            (10, "kael opens: a | b is the split we accept"),
            (11, "mira answers: then a | b stands, and the debt moves to tick 40"),
        )
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(report.model_dump_json() for report in reports) + "\n", encoding="utf-8"
    )
    group = utterances_from_trace(path)
    sheet, _key = build_sheet({"B_d21": group}, rows_per_arm=1)
    assert "a \\| b is the split" in sheet
    rows = _table(sheet)
    assert len(rows) == 1
    assert _quote_texts(rows["R01"][0]) == "kael opens: a | b is the split we accept"
    assert _quote_texts(rows["R01"][1]) == (
        "mira answers: then a | b stands, and the debt moves to tick 40"
    )


# --- the CLI ---------------------------------------------------------------------


def test_missing_trace_blocks_and_writes_nothing(tmp_path: Path) -> None:
    """T7: a missing trace is `BLOCKED` + exit 2, not an empty or half-written sheet."""
    env: dict[str, Any] = {
        "PATH": "/usr/bin:/bin",
        "D25_TRACE_ROOTS": str(tmp_path),
        "PYTHONPATH": str(ROOT),
        "HOME": str(tmp_path),
    }
    sheet = tmp_path / "out" / "sheet.md"
    key = tmp_path / "out" / "key.md"
    completed = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--out-sheet",
            str(sheet),
            "--out-key",
            str(key),
        ],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 2, completed.stderr
    assert "BLOCKED" in completed.stderr
    assert str(tmp_path) in completed.stderr  # the searched roots are listed
    assert not sheet.exists()
    assert not key.exists()
    assert list(tmp_path.glob("out/*")) == []


def test_cli_writes_the_sheet_and_the_key(tmp_path: Path) -> None:
    """The happy path through the CLI: two files, both gitignored locations by default."""
    for label in DEFAULT_ARMS:
        _write_trace(
            tmp_path / "external" / DEFAULT_ARM_DIRS[label] / "trace.jsonl",
            GROUP_MARKERS[label],
            14,
        )
    sheet = tmp_path / "results" / "sheet.md"
    key = tmp_path / "results" / "key.md"
    completed = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--root",
            str(tmp_path / "external"),
            "--out-sheet",
            str(sheet),
            "--out-key",
            str(key),
        ],
        cwd=tmp_path,
        env={
            "PATH": "/usr/bin:/bin",
            "D25_TRACE_ROOTS": str(tmp_path / "nowhere"),
            "PYTHONPATH": str(ROOT),
            "HOME": str(tmp_path),
        },
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 0, completed.stderr
    assert "20 rows" in completed.stdout
    assert sheet.is_file() and key.is_file()
    assert set(_table(sheet.read_text(encoding="utf-8"))) == {
        f"R{index:02d}" for index in range(1, 21)
    }
    assert "B_d21" in key.read_text(encoding="utf-8")


def test_utterances_from_trace_ignores_blank_lines(tmp_path: Path) -> None:
    """A JSONL trace with a trailing/blank line still loads (the runner writes one)."""
    path = _write_trace(tmp_path / "blank" / "trace.jsonl", "basecase", 3)
    path.write_text(path.read_text(encoding="utf-8") + "\n\n", encoding="utf-8")
    utterances = utterances_from_trace(path)
    assert [utterance.tick for utterance in utterances] == [10, 11, 12]
    assert utterances_from_reports([]) == []


def test_rows_never_exceed_the_requested_rows_per_arm(tmp_path: Path) -> None:
    """`--rows-per-arm` is a cap: 5 per group means 10 rows, not 20."""
    utterances = _arm_utterances(tmp_path)
    sheet, key = build_sheet(utterances, rows_per_arm=5)
    assert len(_table(sheet)) == 10
    assert set(_key_map(key)) == {f"R{index:02d}" for index in range(1, 11)}
    assert json.dumps(_key_map(key))  # the mapping is plain strings, serialisable
