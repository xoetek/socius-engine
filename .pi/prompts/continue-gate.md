---
description: Architect pass — inspect a stopped/paused gate loop and continue safely
argument-hint: "[gate]"
---
Inspect the conductor state for ${1:-the active gate} and decide whether it is safe to continue:

```bash
node automation/workflow/gate-supervisor.mjs status
node automation/workflow/gate-supervisor.mjs events --limit 10
node automation/workflow/approvals.mjs pending
```

- If there are pending approvals, handle them per `/approvals` (answer architect-level requests,
  escalate human-only decisions). Then resume:
  ```bash
  node automation/workflow/gate-supervisor.mjs resume
  ```
- If status is `merge-ready`, do **not** resume; use `/merge-gate` and ask the human for explicit
  approval.
- If status is `blocked`/`failed`/`max-rounds`/`max-steps`, inspect the role logs under
  `.runtime/logs/<gate>/` and `.runtime/gate-loop/<gate>/loop.log`, then decide remediation vs waiver
  vs stop; escalate to the human only when needed.

Never edit source, never merge/push without explicit human approval.
