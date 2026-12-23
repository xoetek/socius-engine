---
description: Architect approvals — review and answer pending role requests
argument-hint: "[gate]"
---
Review the pending architect approval queue for ${1:-the active gate}:

```bash
node automation/workflow/approvals.mjs list --status pending
```

For each request, decide whether it is:

- **architect-level** — answer it yourself with:
  ```bash
  node automation/workflow/approvals.mjs answer --id <id> --decision "<decision>" --by architect --note "<why>"
  ```
- **human-level** (final merge/push, force-push, conflict resolution, out-of-gate scope) — explain the
  request to the human and wait for their explicit decision; do not answer on their behalf.

After answering architect-level requests, resume the detached conductor if it paused for approval:

```text
gate_control(action="resume")
```

Use `gate_control(action="status")` to confirm the loop is running (never start/resume the conductor via
bash: architect bash runs inside local-sandbox). Do not edit source code.
