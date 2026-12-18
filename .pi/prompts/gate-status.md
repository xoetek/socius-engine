---
description: Architect gate status — inspect or control the background loop
argument-hint: "[gate]"
---
Inspect the background conductor state for ${1:-the active gate}:

```bash
node automation/workflow/gate-supervisor.mjs status
node automation/workflow/gate-supervisor.mjs events --limit 10
```

Prefer `gate-supervisor.mjs` over the blocking `gate-loop.sh` for normal work. The supervisor state lives
under `.runtime/gate-loop/<gate>/` (`status.json`, `events.jsonl`, `loop.log`).

Available controls:

```bash
node automation/workflow/gate-supervisor.mjs pause    # stop after the current step
node automation/workflow/gate-supervisor.mjs resume   # clear pause/stop and continue
node automation/workflow/gate-supervisor.mjs stop     # terminate the loop now
```

If the status is `awaiting-approval`, answer the queue (see `/approvals`) and resume. If it is
`merge-ready`, summarize the evidence and ask the human for explicit merge approval. Never edit source
code or merge/push without human approval.
