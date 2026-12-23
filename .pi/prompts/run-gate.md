---
description: Architect pass — start the automated gate loop in the background
argument-hint: "[gate]"
---
Start the automated conductor for ${1:-the active gate} in the **background** so you can keep
talking to the user while implementer/auditor/cleaner work. Use the `gate_control` extension tool:

```text
gate_control(action="start", gate="<id or omit for active gate>")
```

Do **not** start `gate-supervisor.mjs` through the bash tool: architect bash runs inside
local-sandbox (`bubblewrap`), where the PID namespace kills detached background children when the
bash call exits and child roles inherit the masked `auth.json`. `gate_control` runs the supervisor
from the pi process outside that sandbox. It returns immediately with status/PID/log info.
Do **not** run `automation/workflow/gate-loop.sh` directly for normal work (that blocks the
conversation); use it only for manual debugging from a host shell.

While the loop runs:

- keep the conversation normal; do not busy-wait;
- `gate-watch` will inject a message when something needs attention (approval, audit verdict,
  blocked, merge-ready, failure, limits, scope violation, cleanup ready);
- if the user asks for progress, call:
  ```text
  gate_control(action="status")
  gate_control(action="events", limit=10)
  ```
- pause/stop if asked:
  ```text
  gate_control(action="pause")
  gate_control(action="stop")
  ```

When the loop stops or wakes you:

- **merge-ready**: read the auditor's `AUDIT_REPORT.md` and the diff evidence, summarize them, then ask
  the human explicitly: “Merge `<branch>` into main and push? [y/N]”. Only after explicit approval follow
  `/merge-gate`: record the human approval with `approvals.mjs merge-approve --by human` bound to the exact
  branch HEAD, run `automation/workflow/merge-gate.sh --require-human-approval <branch>`, merge with `--no-ff`,
  and push. After merging the feature gate, create the chore worktree and start the cleanup loop in the
  background.
- **awaiting-approval**: show `node automation/workflow/approvals.mjs pending`, answer architect-level requests
  yourself with `node automation/workflow/approvals.mjs answer --id <id> --decision <...> --by architect`, and escalate anything
  human-only (final merge/push, force-push, conflict resolution, out-of-gate scope). Then resume:
  ```text
  gate_control(action="resume")
  ```
- **blocked / failed / max-rounds / max-steps**: inspect the evidence and logs under
  `.runtime/logs/<gate>/` and `loop.log`, decide remediation vs waiver vs stop, and escalate to the human
  only when their decision is needed.

Never merge or push without human approval, never resolve code conflicts yourself, and never edit source.
