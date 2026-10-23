# Tech debt register

Owner: **Cleaner** (`.pi/agents/cleaner.md`). Readers: Architect, Auditor. This is not a feature
backlog and it is not authorization to refactor. `docs/engineering/BACKLOG.md` is for product ideas; this file is
for cleanup candidates that need a human decision.

Status values: `candidate`, `approved`, `in-progress`, `done`, `rejected` (with reason).

| ID | Path / area | Finding | Evidence | Risk | Status |
|---|---|---|---|---|---|
| — | — | No entries yet. Add the first one only after a merged feature or a deterministic tool reports it. | — | — | — |

Rules:

- A finding must name the file/line and the tool or diff that suggested it.
- “Unused” from `vulture`/`ruff` is a candidate, not a deletion order.
- Never list generated artefacts (`benchmarks/results/**`, `traces/**`, `docs/*.docx`, `world/**`) as
  cleanup targets; they are regenerated, not refactored.
- Behaviour changes belong in `docs/engineering/TASKS.md`, not here.
