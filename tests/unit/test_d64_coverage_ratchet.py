"""D64-D3: per-module coverage ratchet checker and baseline contract."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "tests" / "coverage_ratchet.py"
BASELINE_FILE = ROOT / "tests" / "coverage_baseline.json"
MAKEFILE = ROOT / "Makefile"

MODULES = (
    "src/socius_engine/graph/budget.py",
    "src/socius_engine/graph/serializer.py",
    "src/socius_engine/graph/writer.py",
    "src/socius_engine/orchestrator/gatekeeper.py",
    "src/socius_engine/orchestrator/validators.py",
)

EXPECTED_BASELINE = {
    "src/socius_engine/graph/budget.py": 100.0,
    "src/socius_engine/graph/serializer.py": 72.68518518518519,
    "src/socius_engine/graph/writer.py": 53.23741007194245,
    "src/socius_engine/orchestrator/gatekeeper.py": 84.7560975609756,
    "src/socius_engine/orchestrator/validators.py": 85.4251012145749,
}

COV_MODULES = (
    "socius_engine.graph.writer",
    "socius_engine.orchestrator.gatekeeper",
    "socius_engine.orchestrator.validators",
    "socius_engine.graph.budget",
    "socius_engine.graph.serializer",
)


def _write_json(path: Path, data: dict[str, Any]) -> Path:
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return path


def _coverage_data(percentages: dict[str, float]) -> dict[str, Any]:
    return {
        "meta": {"branch_coverage": True},
        "files": {
            module: {"summary": {"percent_covered": value}} for module, value in percentages.items()
        },
    }


def _run_checker(
    tmp_path: Path,
    *,
    baseline: dict[str, float],
    coverage_percentages: dict[str, float],
) -> subprocess.CompletedProcess[str]:
    baseline_path = _write_json(
        tmp_path / "baseline.json", {"gate": "D64", "decision": "D64-D3", "modules": baseline}
    )
    coverage_path = _write_json(tmp_path / "coverage.json", _coverage_data(coverage_percentages))
    return subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--coverage-json",
            str(coverage_path),
            "--baseline",
            str(baseline_path),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


def test_all_modules_at_baseline_pass(tmp_path: Path) -> None:
    proc = _run_checker(
        tmp_path,
        baseline=dict(EXPECTED_BASELINE),
        coverage_percentages=dict(EXPECTED_BASELINE),
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    for module in MODULES:
        assert module in proc.stdout
    assert "PASS: all 5 modules at or above recorded baseline" in proc.stdout
    assert "FAIL" not in proc.stdout


def test_one_module_below_baseline_fails_and_names_numbers(tmp_path: Path) -> None:
    baseline = dict(EXPECTED_BASELINE)
    actual = dict(EXPECTED_BASELINE)
    writer = "src/socius_engine/graph/writer.py"
    actual[writer] = 53.0
    proc = _run_checker(tmp_path, baseline=baseline, coverage_percentages=actual)
    assert proc.returncode != 0
    assert writer in proc.stdout
    assert str(baseline[writer]) in proc.stdout
    assert "53.0" in proc.stdout
    assert "FAIL" in proc.stdout


def test_missing_module_fails(tmp_path: Path) -> None:
    actual = dict(EXPECTED_BASELINE)
    missing = "src/socius_engine/orchestrator/gatekeeper.py"
    del actual[missing]
    proc = _run_checker(tmp_path, baseline=dict(EXPECTED_BASELINE), coverage_percentages=actual)
    assert proc.returncode != 0
    assert missing in proc.stdout
    assert "MISSING" in proc.stdout
    assert "FAIL" in proc.stdout


def test_baseline_file_records_exact_five_modules_and_gate() -> None:
    data = json.loads(BASELINE_FILE.read_text(encoding="utf-8"))
    assert data["gate"] == "D64"
    assert data["decision"] == "D64-D3"
    assert "tests/unit tests/contract tests/e2e" in data["suite"]
    modules = data["modules"]
    assert set(modules) == set(MODULES)
    assert len(modules) == 5
    for value in modules.values():
        assert isinstance(value, (int, float)) and not isinstance(value, bool)
        assert 0.0 <= value <= 100.0
    assert modules == EXPECTED_BASELINE


def _makefile_target(name: str) -> str:
    lines = MAKEFILE.read_text(encoding="utf-8").splitlines()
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


def test_makefile_wires_coverage_ratchet_target() -> None:
    makefile = MAKEFILE.read_text(encoding="utf-8")
    phony: set[str] = set()
    for line in makefile.splitlines():
        if line.startswith(".PHONY:"):
            phony.update(line[len(".PHONY:") :].split())
    assert "coverage-ratchet" in phony

    target = _makefile_target("coverage-ratchet")
    assert "tests/unit tests/contract tests/e2e" in target
    for module in COV_MODULES:
        assert f"--cov={module}" in target
    assert "--cov-branch" in target
    assert ".venv/.cache/coverage/coverage.json" in target
    assert "tests/coverage_ratchet.py" in target
    assert "tests/coverage_baseline.json" in target
    assert "--coverage-json" in target
