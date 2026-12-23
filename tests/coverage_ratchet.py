"""D64-D3: per-module branch-coverage ratchet.

Compares a pytest-cov JSON report against the recorded baseline in
``tests/coverage_baseline.json`` and fails when any recorded module drops below its
baseline. Stdlib-only so the check can run without importing project code.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# Float comparison tolerance so a value equal to the baseline within JSON round-trip
# noise still passes; any genuine drop (far larger than this) fails.
EPSILON = 1e-9


class RatchetError(Exception):
    """Malformed baseline or coverage report."""


@dataclass(frozen=True)
class Result:
    module: str
    baseline: float
    actual: float | None

    @property
    def passed(self) -> bool:
        if self.actual is None:
            return False
        return self.actual + EPSILON >= self.baseline


def _load_json_object(path: Path, label: str) -> dict[str, Any]:
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise RatchetError(f"cannot read {label} {path}: {exc}") from exc
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RatchetError(f"invalid JSON in {label} {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise RatchetError(f"{label} {path} must contain a JSON object")
    return data


def load_baseline(path: Path) -> dict[str, float]:
    """Load and validate the recorded per-module baseline percentages."""
    data = _load_json_object(path, "baseline")
    modules = data.get("modules")
    if not isinstance(modules, dict) or not modules:
        raise RatchetError(f"baseline {path} must contain a non-empty 'modules' object")
    baseline: dict[str, float] = {}
    for module, value in modules.items():
        if not isinstance(module, str) or not module:
            raise RatchetError(f"baseline {path} has an invalid module path: {module!r}")
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise RatchetError(f"baseline {path} has a non-numeric value for {module}: {value!r}")
        number = float(value)
        if not math.isfinite(number) or not 0.0 <= number <= 100.0:
            raise RatchetError(f"baseline {path} value for {module} is outside [0, 100]: {value!r}")
        baseline[module] = number
    return baseline


def load_coverage_files(path: Path) -> dict[str, Any]:
    """Load the pytest-cov JSON report's ``files`` mapping."""
    data = _load_json_object(path, "coverage JSON")
    files = data.get("files")
    if not isinstance(files, dict):
        raise RatchetError(f"coverage JSON {path} must contain a 'files' object")
    return files


def _normalise_path(path: str) -> str:
    normalised = path.replace("\\", "/")
    while normalised.startswith("./"):
        normalised = normalised[2:]
    return normalised


def _percent_for(files: Mapping[str, Any], module: str) -> float | None:
    exact = _normalise_path(module)
    normalised_files = {
        _normalise_path(key): value for key, value in files.items() if isinstance(key, str)
    }
    entry: Any = None
    found = False
    if module in files:
        entry = files[module]
        found = True
    elif exact in normalised_files:
        entry = normalised_files[exact]
        found = True
    else:
        suffix = "/" + exact
        for key, value in normalised_files.items():
            if key.endswith(suffix):
                entry = value
                found = True
                break
    if not found:
        return None
    if not isinstance(entry, dict):
        raise RatchetError(f"coverage entry for {module} is not an object")
    summary = entry.get("summary")
    if not isinstance(summary, dict):
        raise RatchetError(f"coverage entry for {module} has no 'summary' object")
    value = summary.get("percent_covered")
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise RatchetError(f"coverage entry for {module} has no numeric summary.percent_covered")
    number = float(value)
    if not math.isfinite(number) or not 0.0 <= number <= 100.0:
        raise RatchetError(f"coverage percent_covered for {module} is outside [0, 100]: {value!r}")
    return number


def evaluate(baseline: Mapping[str, float], files: Mapping[str, Any]) -> list[Result]:
    """Compare every recorded baseline module against the measured coverage."""
    return [
        Result(module=module, baseline=baseline[module], actual=_percent_for(files, module))
        for module in sorted(baseline)
    ]


def format_table(rows: Iterable[Result]) -> str:
    """Render a deterministic per-module PASS/FAIL table."""
    results = list(rows)
    width = max([len("module"), *(len(row.module) for row in results)])
    lines = [
        f"{'module':<{width}}  {'baseline':>20}  {'actual':>20}  status",
        f"{'-' * width}  {'-' * 20}  {'-' * 20}  {'-' * 6}",
    ]
    for row in results:
        actual = "MISSING" if row.actual is None else str(row.actual)
        status = "PASS" if row.passed else "FAIL"
        lines.append(f"{row.module:<{width}}  {row.baseline!s:>20}  {actual:>20}  {status}")
    return "\n".join(lines)


def parse_args(argv: Iterable[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fail when a recorded module's coverage drops below its baseline."
    )
    parser.add_argument(
        "--coverage-json",
        required=True,
        type=Path,
        help="pytest-cov JSON report (pytest --cov-report=json:...)",
    )
    parser.add_argument(
        "--baseline",
        required=True,
        type=Path,
        help="recorded per-module baseline JSON",
    )
    return parser.parse_args(list(argv) if argv is not None else None)


def main(argv: Iterable[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        baseline = load_baseline(args.baseline)
        files = load_coverage_files(args.coverage_json)
        results = evaluate(baseline, files)
    except RatchetError as exc:
        print(f"coverage ratchet error: {exc}", file=sys.stderr)
        return 2

    print(f"coverage ratchet (D64-D3) — baseline: {args.baseline}")
    print(format_table(results))

    failures = [row for row in results if not row.passed]
    if failures:
        missing = [row.module for row in failures if row.actual is None]
        below = [row.module for row in failures if row.actual is not None]
        if below:
            print(
                f"FAIL: {len(below)} module(s) dropped below recorded baseline: {', '.join(below)}"
            )
        if missing:
            print(
                f"FAIL: {len(missing)} module(s) missing from coverage report: {', '.join(missing)}"
            )
        return 1
    print(f"PASS: all {len(results)} modules at or above recorded baseline")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
