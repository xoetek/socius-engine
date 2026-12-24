"""D86-b CI parity ratchet (docs/tests-only; no DB, network or LLM).

These tests pin the CI enforcement contract without PyYAML (the workflow is parsed as
text, like ``test_d86a_docs_truth.py``):

* the ``on:`` block stays ``workflow_dispatch`` only (D86-b-D2 / D47 N4);
* ``tests/contract``, ``tests/e2e`` and the coverage-ratchet path run in CI (D86-b-D3/D4);
* the existing CI jobs are preserved next to the new ``coverage-ratchet`` job;
* ``docs/engineering/WORKFLOW.md`` still records both the dispatch-only trigger and the
  "architect dispatches one ``ci.yml`` run on ``main`` after each gate merge" rule, and
  lists the suites CI now enforces (D86-b-D5);
* the ``README.md`` M6 milestone row states the CI trigger is ``workflow_dispatch``-only and
  lists ``coverage-ratchet`` among the CI jobs (D86-b-D8).
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CI_PATH = ROOT / ".github" / "workflows" / "ci.yml"
WORKFLOW_PATH = ROOT / "docs" / "engineering" / "WORKFLOW.md"
MAKEFILE_PATH = ROOT / "Makefile"
README_PATH = ROOT / "README.md"

EXISTING_JOBS = (
    "lint",
    "typecheck",
    "unit",
    "integration",
    "concurrency",
    "workflow-scripts",
    "shellcheck",
    "audit",
)


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _top_level_block(text: str, key: str) -> list[str]:
    lines = text.splitlines()
    starts = [index for index, line in enumerate(lines) if line.rstrip() == f"{key}:"]
    assert len(starts) == 1, f"expected exactly one top-level {key!r} block"
    body: list[str] = []
    for line in lines[starts[0] + 1 :]:
        if line and not line.startswith((" ", "\t", "#")):
            break
        body.append(line)
    return body


def _on_keys(ci_text: str) -> list[str]:
    keys: list[str] = []
    for line in _top_level_block(ci_text, "on"):
        match = re.match(r"^  ([A-Za-z_][A-Za-z0-9_-]*):", line)
        if match:
            keys.append(match.group(1))
    return keys


def _job_names(ci_text: str) -> list[str]:
    names: list[str] = []
    for line in _top_level_block(ci_text, "jobs"):
        match = re.match(r"^  ([A-Za-z_][A-Za-z0-9_-]*):\s*$", line)
        if match:
            names.append(match.group(1))
    return names


def _run_commands(ci_text: str) -> list[str]:
    lines = ci_text.splitlines()
    commands: list[str] = []
    index = 0
    while index < len(lines):
        match = re.match(r"^\s*(?:-\s+)?run:\s*(.*)$", lines[index])
        if match is None:
            index += 1
            continue
        value = match.group(1).strip()
        if value in {"|", ">", "|-", ">-"}:
            indent = len(lines[index]) - len(lines[index].lstrip())
            block: list[str] = []
            index += 1
            while index < len(lines):
                candidate = lines[index]
                if candidate.strip() == "":
                    block.append("")
                    index += 1
                    continue
                if len(candidate) - len(candidate.lstrip()) <= indent:
                    break
                block.append(candidate.strip())
                index += 1
            commands.append("\n".join(block))
            continue
        commands.append(value)
        index += 1
    return commands


def _makefile_target(name: str) -> str:
    lines = _read(MAKEFILE_PATH).splitlines()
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


def _readme_m6_row() -> str:
    rows = [line for line in _read(README_PATH).splitlines() if re.match(r"^\|\s*M6\s*\|", line)]
    assert len(rows) == 1, f"expected exactly one README M6 table row, got {len(rows)}"
    return rows[0]


def _ci_on_demand_section() -> str:
    text = _read(WORKFLOW_PATH)
    marker = "### CI runs on demand"
    start = text.index(marker)
    rest = text[start + len(marker) :]
    match = re.search(r"^### ", rest, re.MULTILINE)
    end = start + len(marker) + (match.start() if match else len(rest))
    return text[start:end]


def test_on_block_is_workflow_dispatch_only() -> None:
    ci_text = _read(CI_PATH)
    keys = _on_keys(ci_text)
    assert keys == ["workflow_dispatch"], f"unexpected on: keys {keys}"
    assert re.search(r"^\s*(?:push|pull_request):", ci_text, re.MULTILINE) is None


@pytest.mark.parametrize("suite", ("tests/contract", "tests/e2e"))
def test_ci_invokes_previously_unenforced_suite(suite: str) -> None:
    commands = _run_commands(_read(CI_PATH))
    if any(suite in command for command in commands):
        return
    ratchet_commands = [
        command
        for command in commands
        if "make coverage-ratchet" in command or "tests/coverage_ratchet.py" in command
    ]
    assert ratchet_commands, f"ci.yml neither invokes {suite} nor runs the coverage ratchet"
    assert "make coverage-ratchet" in ratchet_commands[0]
    assert suite in _makefile_target("coverage-ratchet"), (
        f"{suite} is not covered by the Makefile coverage-ratchet target"
    )


def test_ci_runs_coverage_ratchet_path() -> None:
    commands = _run_commands(_read(CI_PATH))
    assert any(
        "make coverage-ratchet" in command or "tests/coverage_ratchet.py" in command
        for command in commands
    ), "ci.yml does not run the coverage-ratchet path"


def test_existing_jobs_are_preserved_and_coverage_ratchet_job_added() -> None:
    names = _job_names(_read(CI_PATH))
    for job in EXISTING_JOBS:
        assert job in names, f"existing CI job {job!r} missing"
    assert "coverage-ratchet" in names, "coverage-ratchet job missing"
    assert len(names) == len(set(names)), f"duplicate job names: {names}"


def test_workflow_doc_records_dispatch_only_trigger_and_architect_dispatch_rule() -> None:
    section = _ci_on_demand_section()
    assert "triggers on **`workflow_dispatch` only**" in section
    assert "no `push`, no `pull_request`" in section
    assert (
        "**After each gate merge the architect dispatches one `ci.yml` run on `main`**" in section
    )
    assert "records its run id and job count in that gate's merge record" in section


@pytest.mark.parametrize(
    "phrase",
    (
        "make coverage-ratchet",
        "tests/unit",
        "tests/contract",
        "tests/e2e",
        "tests/coverage_ratchet.py",
    ),
)
def test_workflow_doc_ci_section_lists_enforced_suites(phrase: str) -> None:
    assert phrase in _ci_on_demand_section()


def test_readme_m6_row_states_dispatch_only_ci_and_coverage_ratchet_job() -> None:
    row = _readme_m6_row()
    assert "`workflow_dispatch`-only" in row, (
        "README M6 row does not state CI is workflow_dispatch-only"
    )
    assert "coverage-ratchet" in row, "README M6 row does not list the coverage-ratchet CI job"
