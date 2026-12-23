"""D63-D5: static gates — ratcheted ruff mccabe ceiling and mypy on the key test helpers."""

from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Any

import pytest
from tests.helpers import (
    REPO_ROOT,
    is_ticket_only_comment,
    iter_python_comments,
    read_repo_text,
)


def _pyproject() -> dict[str, Any]:
    return tomllib.loads(read_repo_text("pyproject.toml"))


def _ruff_lint() -> dict[str, Any]:
    lint: dict[str, Any] = _pyproject()["tool"]["ruff"]["lint"]
    return lint


def _ignored_codes() -> list[str]:
    per_file = _ruff_lint().get("per-file-ignores", {})
    assert isinstance(per_file, dict), "per-file-ignores must be a table keyed by path glob"
    codes: list[str] = []
    for ignored in per_file.values():
        if isinstance(ignored, str):
            codes.extend(part.strip() for part in ignored.split(","))
        else:
            codes.extend(str(code) for code in ignored)
    return codes


def test_ruff_enables_c901_and_keeps_existing_rules() -> None:
    selected = set(_ruff_lint()["select"])
    assert "C901" in selected
    assert {"E", "F", "I", "UP", "B", "SIM", "RUF"} <= selected


def test_mccabe_ceiling_is_ratcheted_at_recorded_baseline() -> None:
    mccabe: dict[str, Any] = _ruff_lint()["mccabe"]
    assert mccabe["max-complexity"] == 75
    lines = read_repo_text("pyproject.toml").splitlines()
    index = next(i for i, line in enumerate(lines) if line.strip().startswith("max-complexity"))
    context = "\n".join(lines[max(0, index - 4) : index + 1])
    assert "baseline" in context.lower()
    assert "2026-12-23" in context


def test_no_per_file_ignore_weakens_c901() -> None:
    weakened = [code for code in _ignored_codes() if code and "C901".startswith(code.lstrip("!"))]
    assert weakened == []


def _makefile_target(name: str) -> str:
    lines = read_repo_text("Makefile").splitlines()
    collected: list[str] = []
    for line in lines:
        if not collected:
            if line.startswith(f"{name}:"):
                collected.append(line)
            continue
        if line.startswith(("\t", " ")) or line.rstrip().endswith("\\"):
            collected.append(line)
        else:
            break
    assert collected, f"Makefile target {name!r} not found"
    return "\n".join(collected)


def test_makefile_typecheck_runs_strict_src_and_test_helpers() -> None:
    target = _makefile_target("typecheck")
    src_cmd = "mypy --strict src/socius_engine"
    assert src_cmd in target
    src_line = next(line for line in target.splitlines() if src_cmd in line)
    assert "--ignore-missing-imports" not in src_line
    assert "--no-strict" not in src_line

    after_src = target[target.index(src_cmd) + len(src_cmd) :]
    assert "mypy --strict --follow-imports=silent" in after_src
    assert "tests/conftest.py" in after_src
    assert "tests/helpers.py" in after_src


def test_read_repo_text_resolves_relative_to_repo_root() -> None:
    assert Path(__file__).resolve().parents[2] == REPO_ROOT
    assert "socius-engine" in read_repo_text("pyproject.toml")


def test_iter_python_comments_finds_known_comments(tmp_path: Path) -> None:
    sample = tmp_path / "sample.py"
    sample.write_text(
        '# D63-D5\nvalue = "# not a comment"\n# why: digest stays stable\n',
        encoding="utf-8",
    )
    comments = list(iter_python_comments(sample))
    assert comments == [(1, "# D63-D5"), (3, "# why: digest stays stable")]


@pytest.mark.parametrize(
    "text",
    ["# D48-T2/E3", "X2-T5", "# D70 R-a", "M7-T2", "# D51 I5", "D62-D2", "# D57", "# D59-D2/D3"],
)
def test_is_ticket_only_comment_true_for_bare_tickets(text: str) -> None:
    assert is_ticket_only_comment(text)


@pytest.mark.parametrize(
    "text",
    [
        "# D55 session rewind",
        "# D70 R-a: keeps digests stable",
        "plain prose without a ticket",
        "",
        "#   ",
        "TODO",
        "# D63-D5 — two light static gates",
    ],
)
def test_is_ticket_only_comment_false_when_reason_present(text: str) -> None:
    assert not is_ticket_only_comment(text)
