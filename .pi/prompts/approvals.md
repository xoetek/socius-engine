---
description: Architect approvals — review and answer pending role requests
argument-hint: "[gate]"
---
Review the pending architect approval queue for ${1:-the active gate}:

```bash
node scripts/approvals.mjs list --status pending
```

For each request, decide whether it is:

- **architect-level** — answer it yourself with:
  ```bash
  node scripts/approvals.mjs answer --id <id> --decision "<decision>" --note "<why>"
  ```
- **human-level** (final merge/push, force-push, conflict resolution, out-of-gate scope) — explain the
  request to the human and wait for their explicit decision; do not answer on their behalf.

After answering, check whether the conductor should be resumed with `scripts/gate-loop.sh`. Do not edit
source code.
