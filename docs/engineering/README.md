# Engineering state

One canonical file per concern. Read [`../README.md`](../README.md) first for the folder map.

| File | Owner | What it is |
|---|---|---|
| [`TASKS.md`](TASKS.md) | Architect | Active gate, acceptance tests, evidence format, gate-history index |
| [`BACKLOG.md`](BACKLOG.md) | Architect | Parked ideas and the determinism contract; not authorized for implementation |
| [`ARCHITECTURE.md`](ARCHITECTURE.md) | Architect | Master design, requirements, decisions and milestone history |
| [`DECISIONS.md`](DECISIONS.md) | Architect / roles at gate close | Shared decision log: one line per shipped gate + ADR-lite records (does not duplicate `ARCHITECTURE.md` §1.4/§3.8) |
| [`architecture/`](architecture/README.md) | Architect | Detailed architecture appendices A–D |
| [`API.md`](API.md) | Architect | Reference for the public embedding API (`socius_engine.api`): construction, tick driving, adapters, testing kit, interactive profile, sessions/rewind, multi-client, participant, coordinates |
| [`WORKFLOW.md`](WORKFLOW.md) | Architect | Role boundaries, worktrees, blackboard, merge/cleanup rules; role prompts in `.pi/roles/` |
| [`SRC_SURVEY.md`](SRC_SURVEY.md) | Architect | Latest read-only whole-`src` survey from `src-surveyor`; planning input, not an authorization |
| [`AUTONOMY_PLAN.md`](AUTONOMY_PLAN.md) | Architect | Roadmap for architect-only interaction: headless roles, conductor, approvals, platform sandbox/notifications |
| [`../REPO_MAP.md`](../REPO_MAP.md) | — | Source/tooling/automation/generated-state layout and entrypoints |
| [`AUDIT_REPORT.md`](AUDIT_REPORT.md) | Auditor | PASS/FAIL/PARTIAL verdicts and evidence by round |
| [`AUDIT_ANSWERS.md`](AUDIT_ANSWERS.md) | Implementer | Implementer's claims and responses to audit questions |
| [`CLEANUP_ANSWERS.md`](CLEANUP_ANSWERS.md) | Cleaner | Cleanup scope, TD mapping, tests and commit SHA |
| [`TECH_DEBT.md`](TECH_DEBT.md) | Cleaner | Cleanup candidates; not a feature backlog |
| [`PROMPT_FIXES.md`](PROMPT_FIXES.md) | Implementer | Prompt/context defect log and fixes |
| [`archive/`](archive/) | — | Historical questions, the original roadmap, [`TASKS-HISTORY.md`](archive/TASKS-HISTORY.md) (accepted gate text) and [`TECH_DEBT-HISTORY.md`](archive/TECH_DEBT-HISTORY.md) (closed debt rows and cleanup review history); not active |

Rules:

- Do not duplicate `TASKS.md` as `TODO.md`, `AUDIT_REPORT.md` as `AUDIT.md`, or `ARCHITECTURE.md` as
  `DESIGN.md`.
- The auditor never edits source; the implementer never edits `TASKS.md`.
- Generated benchmarks, traces, the DOCX and world fixtures are not documentation state.
