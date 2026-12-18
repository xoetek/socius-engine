---
description: Architect pass — review state and prepare the next gate
argument-hint: "[gate]"
---
Read `docs/engineering/WORKFLOW.md`, `docs/engineering/TASKS.md`,
`docs/engineering/BACKLOG.md`, and the latest `AUDIT_REPORT.md` / `AUDIT_ANSWERS.md`.

Review the current state and prepare the gate ${1:-currently in TASKS.md}: scope,
acceptance tests, evidence format, and explicit out-of-scope items. If the source state is unclear or
`docs/engineering/SRC_SURVEY.md` is stale, run `/survey-src` first (read-only `src-surveyor` agent) and
triage its findings instead of guessing. If a gate closed since the last
pass, do the contract-housekeeping step (archive the closed gates, keep the index, fix references) as
described in WORKFLOW.md. Do not edit source
code. Tell me when the handoff is ready.
