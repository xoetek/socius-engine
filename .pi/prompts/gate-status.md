---
description: Architect gate status — inspect or control the background loop
argument-hint: "[gate]"
---
Inspect the background conductor state for ${1:-the active gate} with the `gate_control` tool:

```text
gate_control(action="status")
gate_control(action="events", limit=10)
```

Use `gate_control` (not bash) for the detached conductor because architect bash runs inside
local-sandbox. The supervisor state lives under `.runtime/gate-loop/<gate>-<feature|cleanup>/` (`status.json`,
`events.jsonl`, `loop.log`); you may read those with the file tools.

Available controls:

```text
gate_control(action="pause")    # stop after the current step
gate_control(action="resume")   # clear pause/stop and continue
gate_control(action="stop")     # terminate the loop now
```

If the status is `awaiting-approval`, answer the queue (see `/approvals`) and resume. If it is
`merge-ready`, summarize the evidence and ask the human for explicit merge approval. Never edit source
code or merge/push without human approval.
