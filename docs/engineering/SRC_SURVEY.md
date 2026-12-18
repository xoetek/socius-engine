# Source survey

Architect-owned snapshot of read-only whole-`src` surveys produced by the `src-surveyor` project
agent (`.pi/agents/src-surveyor.md`). This is planning input, not a gate contract or cleanup
authorization.

## Status

- **Not run yet in this checkout.** Run `/survey-src` in the architect session (or dispatch
  `src-surveyor` with `agentScope="both"`) and replace this section with the dated survey result.

## How to refresh

```text
/survey-src [optional focus]
```

The surveyor is read-only: it inventories every `src/socius_engine/**/*.py` file as
`wired` / `partial` / `dead-candidate` / `stub`, with `file:line` evidence and suggestions.
The architect triages actionable items into `TASKS.md` / `BACKLOG.md`; cleanup candidates are routed
through `TECH_DEBT.md` and the cleaner.
