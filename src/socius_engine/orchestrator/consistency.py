"""ConsistencyChecker — the invariant sweep over the SSoT (M8-T1, thesis 4.1/4.8).

Runs the ``C01–C19`` Cypher checks through the repository and adds trace-level findings (degraded
turns, missing digests). The CLI is a thin renderer over this class; tests use it directly.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..domain.prompts_pl import MA_DLUG
from ..graph.repository import GraphRepository

__all__ = ["RULES", "CheckReport", "ConsistencyChecker"]

# Rule id -> what a violation means.
RULES: dict[str, str] = {
    "C01": "referential integrity (INV-01)",
    "C02": "no orphan facts (INV-02)",
    "C03": "no self-relationships (INV-03)",
    "C04": "monotonic tick (INV-04)",
    "C05": "one open LOCATION per alive agent, or in-transit journey state (INV-05)",
    "C06": "predicate whitelist (INV-06)",
    "C07": "no duplicate open edges (INV-03)",
    "C08": "task assignee matches ASSIGNED_TO (INV-10)",
    "C09": f"{MA_DLUG} projection bijection (INV-11)",
    "C10": "no overlapping functional facts (INV-12)",
    "C11": "knowledge is temporally sound (INV-09)",
    "C12": "no visibility leakage / null visibility (INV-13)",
    "C13": "belief integrity (INV-14)",
    "C14": "contradictions are reviewed (INV-15)",
    "C15": "name claims are structurally sound (INV-16)",
    "C16": "agent lifecycle props are valid (INV-17)",
    "C17": "dead agents carry a valid died_tick and no open location or journey props (INV-18)",
    "C18": "no open task is assigned to a dead agent (INV-19)",
    "C19": "partner relation is symmetric, exclusive among living agents, endpoints are agents, "
    "since_tick <= tick (INV-20)",
}


@dataclass(frozen=True)
class CheckReport:
    violations: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    trace_findings: tuple[str, ...] = ()

    @property
    def failing_rules(self) -> list[str]:
        return sorted(rule for rule, rows in self.violations.items() if rows)

    @property
    def ok(self) -> bool:
        return not self.failing_rules and not self.trace_findings

    def to_json(self) -> dict[str, Any]:
        return {
            "rules_run": len(self.violations),
            "violations": {rule: len(rows) for rule, rows in self.violations.items()},
            "failing_rules": self.failing_rules,
            "details": {rule: rows for rule, rows in self.violations.items() if rows},
            "trace_findings": list(self.trace_findings),
            "ok": self.ok,
        }

    def to_markdown(self) -> str:
        lines = [
            "# Consistency report",
            "",
            f"Rules run: {len(self.violations)}",
            "",
            "| rule | description | violations |",
            "|---|---|---|",
        ]
        for rule, rows in sorted(self.violations.items()):
            lines.append(f"| {rule} | {RULES.get(rule, '')} | {len(rows)} |")
        if self.trace_findings:
            lines += ["", "## Trace findings"] + [f"- {item}" for item in self.trace_findings]
        return "\n".join(lines) + "\n"

    def write(self, out_dir: Path) -> None:
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "consistency.json").write_text(
            json.dumps(self.to_json(), indent=1, ensure_ascii=False), encoding="utf-8"
        )
        (out_dir / "report.md").write_text(self.to_markdown(), encoding="utf-8")


class ConsistencyChecker:
    def __init__(self, repository: GraphRepository) -> None:
        self.repository = repository

    @staticmethod
    def select_rules(rules: str | None) -> list[str]:
        from ..graph.queries import CHECK_QUERIES

        if not rules:
            return [name for name in CHECK_QUERIES if name.split("_", 1)[0] in RULES]
        wanted = {r.strip().upper() for r in rules.split(",") if r.strip()}
        selected = [name for name in CHECK_QUERIES if name.split("_", 1)[0].upper() in wanted]
        unknown = wanted - {name.split("_", 1)[0].upper() for name in CHECK_QUERIES}
        if unknown:
            raise SystemExit(f"unknown rule(s): {', '.join(sorted(unknown))}")
        return selected

    async def run(self, names: list[str], *, trace: Path | None = None) -> CheckReport:
        violations: dict[str, list[dict[str, Any]]] = {}
        for name in names:
            violations[name.split("_", 1)[0]] = await self.repository.run_check(name)
        findings: list[str] = []
        if trace is not None:
            findings = self.trace_findings(trace)
        return CheckReport(violations=violations, trace_findings=tuple(findings))

    @staticmethod
    def trace_findings(path: Path) -> list[str]:
        """Trace-level invariants: no degraded tick, every record carries a digest."""
        findings: list[str] = []
        for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if not line.strip():
                continue
            record = json.loads(line)
            if record.get("degraded"):
                findings.append(f"tick {record['tick_id']} is degraded")
            if not record.get("recorded_digest"):
                findings.append(f"tick {record['tick_id']} has no digest (line {line_no})")
        return findings
