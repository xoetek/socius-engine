---
description: Implementer pass — implement the active gate
argument-hint: "[gate]"
---
Read `docs/engineering/TASKS.md` and `docs/engineering/AUDIT_REPORT.md`.

Implement ${1:-the active gate} only, in this worktree. Follow the implementer role
prompt. Use domain subagents with `agentScope="both"` where useful. Run the relevant
tests, lint, mypy and `make audit`. Write evidence to
`docs/engineering/AUDIT_ANSWERS.md` with the machine-read header:
`Gate: ${1:-<gate>}`, `Round: ${1:-<gate>}-R<n>`, `Status: READY_FOR_AUDIT` (or `BLOCKED`),
then commit the feature branch.

Do not edit `TASKS.md`, `BACKLOG.md`, or `AUDIT_REPORT.md`.
