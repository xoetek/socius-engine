#!/usr/bin/env bash
# Check that the audit report authorizes merging the given branch. Does not merge.
# Reads the report from the active feature worktree, not from the CWD.
# Usage: scripts/merge-gate.sh [branch]
set -euo pipefail

root="$(git rev-parse --show-toplevel)"
cd "$root"
report_rel="docs/engineering/AUDIT_REPORT.md"
branch="${1:-}"

if [[ -z "$branch" ]]; then
  branch="$(awk -F': *' '/^Branch:/{print $2; exit}' docs/engineering/TASKS.md 2>/dev/null || true)"
fi
[[ -n "$branch" ]] || { echo "merge-gate: no branch given and TASKS.md has no Branch: header" >&2; exit 2; }

worktree="$(git worktree list --porcelain | awk -v b="refs/heads/$branch" '
  /^worktree /{wt=substr($0,10)}
  /^branch /{if ($2==b) {print wt; exit}}
')"
[[ -n "$worktree" ]] || { echo "merge-gate: no worktree for branch $branch" >&2; exit 2; }
report="$worktree/$report_rel"
[[ -f "$report" ]] || { echo "merge-gate: missing $report" >&2; exit 2; }

field() {
  awk -F': *' -v key="$1" '$0 ~ "^" key ":" {print $2; exit}' "$report" |
    tr -d '`*' | sed 's/^[[:space:]]*//; s/[[:space:]]*$//'
}
gate="$(field Gate)"
commit_text="$(field Commit)"
commit="$(printf '%s' "$commit_text" | grep -oE '[0-9a-f]{7,40}' | head -1 || true)"
verdict="$(field Verdict)"
ready="$(field 'Ready for merge')"

[[ -n "$gate" && -n "$commit" && -n "$verdict" && -n "$ready" ]] || {
  echo "merge-gate: AUDIT_REPORT.md is missing the header:" >&2
  echo "  Gate: <gate>  Commit: <sha>  Verdict: PASS|FAIL|PARTIAL  Ready for merge: yes|no" >&2
  exit 2
}
[[ "$verdict" == "PASS" ]] || { echo "merge-gate: verdict is '$verdict', not PASS" >&2; exit 1; }
ready_lc="$(printf '%s' "$ready" | tr '[:upper:]' '[:lower:]')"
[[ "$ready_lc" == "yes" ]] || { echo "merge-gate: Ready for merge is '$ready', not yes" >&2; exit 1; }

# The report must describe the gate that is actually open: a stale PASS from a previous gate is
# not a merge authorization even when its commit happens to be an ancestor.
tasks_gate="$(awk -F': *' '/^Gate:/{print $2; exit}' docs/engineering/TASKS.md 2>/dev/null || true)"
tasks_gate="${tasks_gate% (merged)}"
if [[ -n "$tasks_gate" ]]; then
  case "$gate" in
    "$tasks_gate"*) ;;
    *) echo "merge-gate: report gate '$gate' is not the active gate '$tasks_gate'" >&2; exit 1 ;;
  esac
fi

actual="$(git rev-parse --verify "refs/heads/$branch" 2>/dev/null || true)"
[[ -n "$actual" ]] || { echo "merge-gate: branch not found: $branch" >&2; exit 1; }
[[ -n "$commit" ]] || { echo "merge-gate: AUDIT_REPORT Commit is not a SHA" >&2; exit 2; }

# The auditor must commit the report/README after auditing, so HEAD normally moves.
# Accept that only when the post-audit delta is repository metadata, never source/tests/bench.
if [[ "$actual" != "$commit"* ]]; then
  if ! git merge-base --is-ancestor "$commit" "$actual" 2>/dev/null; then
    echo "merge-gate: audited commit $commit is not an ancestor of $actual" >&2
    exit 1
  fi
  bad="$(git diff --name-only "$commit".."$actual" | grep -vE '^(README\.md|docs/engineering/(AUDIT_REPORT|TASKS|BACKLOG)\.md)$' || true)"
  if [[ -n "$bad" ]]; then
    echo "merge-gate: audited commit $commit != branch HEAD $actual and post-audit changes are not audit metadata:" >&2
    printf '  %s\n' $bad >&2
    exit 1
  fi
fi

if git merge-base --is-ancestor "$branch" main; then
  echo "merge-gate: $branch is already merged into main" >&2
  exit 1
fi

# Normally the branch must contain main. Allow a main-side workflow-tooling delta
# (the gate/preflight fixes) so the gate can be repaired before a pending merge.
if ! git merge-base --is-ancestor main "$branch"; then
  base="$(git merge-base main "$branch")"
  workflow_re='^(scripts/(merge-gate|preflight|role|gate-root)\.sh|docs/engineering/(WORKFLOW|TASKS|BACKLOG|README)\.md|docs/engineering/archive/.*\.md|\.vscode/tasks\.json|\.pi/(roles|prompts)/.*\.md)$'
  main_bad="$(git diff --name-only "$base"..main | grep -vE "$workflow_re" || true)"
  if [[ -n "$main_bad" ]]; then
    echo "merge-gate: $branch does not contain current main; merge/rebase main first" >&2
    exit 1
  fi
fi

if [[ -n "$(git status --porcelain -- src tests bench tools scripts .pi .vscode Makefile .github 2>/dev/null)" ]]; then
  echo "merge-gate: main has uncommitted source/config changes; commit or stash first" >&2
  exit 1
fi
if [[ -n "$(git -C "$worktree" status --porcelain 2>/dev/null)" ]]; then
  echo "merge-gate: feature worktree is dirty: $worktree" >&2
  exit 1
fi

echo "merge-gate: OK for $branch at $actual"
echo "  gate: $gate"
echo "  audit: $report"
echo ""
echo "Run only after human approval:"
echo "  git switch main"
echo "  git merge --no-ff '$branch'"
echo "  git push"
