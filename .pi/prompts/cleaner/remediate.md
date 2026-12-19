---
description: Cleaner remediation — fix only the cleanup audit findings
argument-hint: "[gate]"
---
Read `docs/engineering/TASKS.md`, `docs/engineering/AUDIT_REPORT.md` (now a cleanup gate),
`docs/engineering/TECH_DEBT.md`, and `docs/engineering/CLEANUP_ANSWERS.md`.

Remediate only the findings in the cleanup audit for ${1:-the active cleanup gate}. Do not add new cleanup scope,
do not edit generated artefacts, and do not weaken a gate check. Merge current `main` into the chore
branch, run the relevant tests + `make audit`, update `CLEANUP_ANSWERS.md` with header `Gate: cleanup-${1:-<gate>}`, `Verdict: READY` (or `BLOCKED`), and commit the chore branch.

Do not edit `TASKS.md`, `BACKLOG.md`, or `AUDIT_REPORT.md`; do not merge or push.
