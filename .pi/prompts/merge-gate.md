---
description: Architect pass — verify human merge approval and merge the audited branch
argument-hint: "[branch]"
---
Check readiness for ${1:-the active branch} **without** merging yet:

```bash
node automation/workflow/gate-supervisor.mjs status
automation/workflow/merge-gate.sh ${1:-<branch>}
```

Summarize the auditor evidence and ask the human explicitly: “Merge `<branch>` into main and push?
[y/N]”. Stop unless the human clearly says yes.

Only after explicit human approval:

1. Record the human approval bound to the gate, branch and exact current HEAD:

   ```bash
   branch="${1:-$(sed -n 's/^Branch:[[:space:]]*//p' docs/engineering/TASKS.md | head -1)}"
   head="$(git rev-parse --verify "refs/heads/$branch^{commit}")"
   node automation/workflow/approvals.mjs merge-approve --branch "$branch" --commit "$head"      --by human --note "explicit human approval in chat"
   ```

   Never pass `--by human` without the human's explicit approval, and never fabricate the note.

2. Enforce the recorded approval and clean readiness:

   ```bash
   automation/workflow/merge-gate.sh --require-human-approval "$branch"
   ```

3. Only if it prints `OK`: switch to `main`, merge with `--no-ff`, push, record the merge commit and
   integrity checks in `docs/engineering/TASKS.md`, then create the cleanup worktree and start the
   cleanup loop. On conflict stop and hand back to the implementer; never resolve code conflicts.

The approval is stale if the branch moves: re-verify and ask the human again for a new HEAD.
