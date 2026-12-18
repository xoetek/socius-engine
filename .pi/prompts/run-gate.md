---
description: Architect pass — run the automated gate loop for the active gate
argument-hint: "[gate]"
---
Run the automated conductor for ${1:-the active gate}:

```bash
automation/workflow/gate-loop.sh
```

If an explicit gate id was supplied, pass it with `--gate <id>`; otherwise the active gate comes from
`docs/engineering/TASKS.md`. Use `automation/workflow/gate-loop.sh status` first if you need to inspect state.

When the loop stops:

- **merge-ready**: read the auditor's `AUDIT_REPORT.md` and the diff evidence, summarize them, then ask
  the human explicitly: “Merge `<branch>` into main and push? [y/N]”. Only after explicit approval run
  `automation/workflow/merge-gate.sh <branch>`, merge with `--no-ff`, and push. After merging the feature gate,
  create the chore worktree and continue the cleanup loop if appropriate.
- **awaiting-approval**: show `node automation/workflow/approvals.mjs pending`, answer architect-level requests
  yourself with `node automation/workflow/approvals.mjs answer --id <id> --decision <...>`, and escalate anything
  human-only (final merge/push, force-push, conflict resolution, out-of-gate scope). Then resume the
  loop.
- **blocked / failed / max-rounds**: inspect the evidence and logs under `.runtime/logs/<gate>/`,
  decide remediation vs waiver vs stop, and escalate to the human only when their decision is needed.

Never merge or push without human approval, never resolve code conflicts yourself, and never edit source.
