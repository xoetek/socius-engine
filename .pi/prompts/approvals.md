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
  node automation/workflow/approvals.mjs answer --id <id> --decision "<decision>" --note "<why>"
  ```
- **human-level** (final merge/push, force-push, conflict resolution, out-of-gate scope) — explain the
  request to the human and wait for their explicit decision; do not answer on their behalf.

After answering architect-level requests, resume the detached conductor if it paused for approval:

```bash
node automation/workflow/gate-supervisor.mjs resume
```

Use `node automation/workflow/gate-supervisor.mjs status` to confirm the loop is running. Do not edit
source code.
