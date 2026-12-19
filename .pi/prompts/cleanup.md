---
description: Cleaner pass — review cleanup candidates after merge
argument-hint: "[area]"
---
Read `docs/engineering/TECH_DEBT.md`, `docs/engineering/AUDIT_REPORT.md`, and the
merged diff.

Start the cleanup review ${1:-for the latest merged change} in this chore worktree.
Inspect candidates with deterministic tools first. Ask me before deleting or
refactoring anything ambiguous, record decisions in `TECH_DEBT.md`, then make only
the approved changes. Run tests and `make audit`. Write `CLEANUP_ANSWERS.md` with the
machine-read header `Gate: cleanup-${1:-<gate>}`, `Verdict: READY` (or `BLOCKED`), and commit the chore branch.
