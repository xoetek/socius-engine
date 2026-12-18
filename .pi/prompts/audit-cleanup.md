---
description: Auditor cleanup pass — audit the cleaner's chore branch
argument-hint: "[gate]"
---
Read `docs/engineering/TASKS.md` (read `Worktree:` / `Branch:`), `docs/engineering/TECH_DEBT.md`,
`docs/engineering/CLEANUP_ANSWERS.md`, and `docs/engineering/AUDIT_REPORT.md` **from the worktree**.

Resolve it first with `automation/workflow/gate-root.sh --status`; the contract is read from main, the evidence
from the worktree. Do not audit the main copy of `AUDIT_REPORT.md`.

Audit the cleanup gate ${1:-the active gate} on the recorded worktree:

- diff the chore branch against `main` (`git -C <worktree> diff main...HEAD`);
- verify every changed file/symbol maps to an approved TD entry;
- reject behavioural, API, schema, dependency, generated-artefact, thesis or DOCX changes;
- run the relevant tests, lint, mypy and `make audit` from the worktree;
- if the worktree is missing or dirty, return FAIL.

Write a new `AUDIT_REPORT.md` header:

```text
Gate: cleanup-<gate>
Commit: <cleanup-sha>
Verdict: PASS|FAIL|PARTIAL
Ready for merge: yes|no
Waiver: <none / TASKS.md section>
```

Commit only `docs/engineering/AUDIT_REPORT.md` on the chore branch. Do not edit source, `TASKS.md`,
`BACKLOG.md`, `TECH_DEBT.md` or `CLEANUP_ANSWERS.md`; do not merge or push.
