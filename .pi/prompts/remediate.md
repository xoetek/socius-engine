---
description: Implementer remediation — fix only the auditor's findings
argument-hint: "[gate]"
---
Read `docs/engineering/TASKS.md` and `docs/engineering/AUDIT_REPORT.md`.

Follow the implementer role prompt's **Subagent routing** and dispatch rules: use domain subagents
with `agentScope="both"` (e.g. `impl-simulation` for world fixtures, `impl-bench` for benchmark
runs/evidence, `impl-orchestrator` for orchestrator, `impl-graph` for graph/domain) for scoped
remediation, and report the subagents used in `AUDIT_ANSWERS.md`.

Remediate only the findings in the audit report for ${1:-the active gate}. Do not add features and
do not re-implement completed work. Run the relevant tests, lint, mypy and `make audit`; update
`docs/engineering/AUDIT_ANSWERS.md` with the remediation evidence and header
`Gate: ${1:-<gate>}`, `Round: ${1:-<gate>}-R<n>`, `Status: READY_FOR_AUDIT` (or `BLOCKED`); commit the feature branch.

Do not edit `TASKS.md`, `BACKLOG.md`, or `AUDIT_REPORT.md`; do not merge or push.
