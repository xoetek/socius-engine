---
description: Auditor pass — verify the active gate
argument-hint: "[gate]"
---
Read `docs/engineering/TASKS.md`, `docs/engineering/AUDIT_ANSWERS.md`, and the
current branch diff. Resolve the active worktree with `automation/workflow/gate-root.sh --status`; audit the
worktree, not main’s older evidence.

Audit ${1:-the active gate} independently. Run `make audit`, lint, typecheck and
the relevant tests. Write PASS/FAIL/PARTIAL with evidence and remediation to
`docs/engineering/AUDIT_REPORT.md`. Its `Gate:` header must start with the active gate id from
`TASKS.md`; `merge-gate` rejects a mismatched or inherited report. Then commit only that file.

Do not edit source and do not merge.
