---
description: Architect pass — read-only whole-src survey before planning
---
Run a read-only whole-source survey of `src/socius_engine/**` before planning or changing a gate. If the
user mentioned a focus (for example a package or contract), include it in the surveyor task; otherwise
cover every source file.

Dispatch the project agent `src-surveyor` with the `subagent` tool:

```text
subagent:
  agent: "src-surveyor"
  agentScope: "both"
  task: >-
    Survey every Python file under src/socius_engine/** at the current checkout.
    Report what each file does, whether it is wired/partial/dead-candidate/stub,
    what is missing or risky, and suggested next work. Read tests/migrations/world
    for reference but do not modify any file.
```

Do not let the surveyor edit files or commit. While it runs you may continue talking to the user;
when it returns:

1. Save/refresh the report in `docs/engineering/SRC_SURVEY.md` (architect-owned; keep a concise
   dated snapshot, not a duplicate of `TECH_DEBT.md`).
2. Triage findings:
   - real feature work → `docs/engineering/TASKS.md` (if it belongs in the active gate) or
     `docs/engineering/BACKLOG.md`;
   - cleanup candidates → note them for `docs/engineering/TECH_DEBT.md` (the cleaner owns that file
     and only approved cleanup is executed);
   - do not silently promote parked or out-of-scope ideas.
3. Tell the user the report path and summarize the top findings/decisions. Do not edit source code.
