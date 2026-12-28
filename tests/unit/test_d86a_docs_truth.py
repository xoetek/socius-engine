"""D86-a docs truth ratchet (docs-only; no DB, network or LLM).

These tests pin the headline documents to the tree: every pinned ``socius_engine.api``
export is documented in ``docs/engineering/API.md``, the README M6 scale numbers match the
tracked ``benchmarks/scale.json`` 1000-agent row, and the verified stale claims in
``README.md`` / ``docs/engineering/ARCHITECTURE.md`` stay gone.
"""

from __future__ import annotations

import json
import re
from decimal import Decimal
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]

README_STALE_PHRASES = (
    "single `neo4j` admin user",
    "future work (M5)",
    "until the inference client lands",
    "replay/mock profile",
)

ARCHITECTURE_STALE_PHRASES = (
    "post-submission X2 in progress",
    "`view` (TUI)",
)


def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def test_every_pinned_api_name_is_documented_in_api_md() -> None:
    import socius_engine.api as api

    text = _read("docs/engineering/API.md")
    missing = [name for name in api.__all__ if re.search(rf"\b{re.escape(name)}\b", text) is None]
    assert missing == [], f"api.__all__ names missing from docs/engineering/API.md: {missing}"


def test_readme_scale_numbers_match_scale_json_1000_agent_row() -> None:
    rows = json.loads(_read("benchmarks/scale.json"))
    matches = [row for row in rows if row.get("agents") == 1000]
    assert len(matches) == 1
    row = matches[0]

    m6_lines = [
        line for line in _read("README.md").splitlines() if re.match(r"^\|\s*M6\s*\|", line)
    ]
    assert len(m6_lines) == 1
    match = re.search(
        r"1\s*000\s*(?:\u00d7|x)\s*100[^|]*?(\d+(?:\.\d+)?)\s*s\s*@\s*(\d+(?:\.\d+)?)\s*%\s*ACTIVE",
        m6_lines[0],
    )
    assert match is not None, "README M6 row must quote '<wall_s> s @ <percent> % ACTIVE'"

    wall_s = Decimal(match.group(1))
    active_ratio = Decimal(match.group(2)) / Decimal(100)
    assert wall_s == Decimal(str(row["wall_s"]))
    assert active_ratio == Decimal(str(row["active_ratio"]))


@pytest.mark.parametrize("phrase", README_STALE_PHRASES)
def test_readme_stale_phrases_are_gone(phrase: str) -> None:
    assert phrase not in _read("README.md")


@pytest.mark.parametrize("phrase", ARCHITECTURE_STALE_PHRASES)
def test_architecture_stale_phrases_are_gone(phrase: str) -> None:
    assert phrase not in _read("docs/engineering/ARCHITECTURE.md")


def test_architecture_view_lines_name_text_renderer_and_discarded_tui() -> None:
    lines = _read("docs/engineering/ARCHITECTURE.md").splitlines()
    cli_lines = [line for line in lines if line.startswith("- **`socius` CLI**")]
    assert len(cli_lines) == 1
    m7_lines = [line for line in lines if "**M7 Reference env + evidence**" in line]
    assert len(m7_lines) == 1

    for line in (cli_lines[0], m7_lines[0]):
        assert "text trace renderer" in line
        assert "--tui" in line
        assert "accepted and discarded" in line


def test_d96_clock_names_are_pinned_and_documented() -> None:
    import socius_engine.api as api

    expected = {
        "clock_for",
        "ClockConfig",
        "ClockView",
        "validate_days_per_year",
        "validate_night_window",
        "year_for",
        "day_of_year",
        "season_for",
        "hour_of_day",
        "is_night",
        "holiday_for",
        "age_days",
        "life_stage_for",
    }
    assert expected <= set(api.__all__)
    text = _read("docs/engineering/API.md")
    missing = [
        name for name in sorted(expected) if re.search(rf"\b{re.escape(name)}\b", text) is None
    ]
    assert missing == []
