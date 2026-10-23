#!/usr/bin/env bash
# Check that the audit report authorizes merging the given branch. Does not merge.
# Usage: scripts/merge-gate.sh [branch]
set -euo pipefail

root="$(git rev-parse --show-toplevel)"
cd "$root"
report="docs/engineering/AUDIT_REPORT.md"
branch="${1:-}"

if [[ -z "$branch" ]]; then
  branch="$(awk -F': *' '/^Branch:/{print $2; exit}' docs/engineering/TASKS.md 2>/dev/null || true)"
fi
[[ -n "$branch" ]] || { echo "merge-gate: no branch given and TASKS.md has no Branch: header" >&2; exit 2; }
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

actual="$(git rev-parse --verify "refs/heads/$branch" 2>/dev/null || true)"
[[ -n "$actual" ]] || { echo "merge-gate: branch not found: $branch" >&2; exit 1; }
[[ -n "$commit" ]] || { echo "merge-gate: AUDIT_REPORT Commit is not a SHA" >&2; exit 2; }
case "$actual" in
  "$commit"*) ;;
  *) echo "merge-gate: audited commit $commit != branch HEAD $actual" >&2
     echo "  the audit is stale; re-audit the branch" >&2
     exit 1 ;;
esac

if git merge-base --is-ancestor "$branch" main; then
  echo "merge-gate: $branch is already merged into main" >&2
  exit 1
fi
if ! git merge-base --is-ancestor main "$branch"; then
  echo "merge-gate: $branch does not contain current main; merge/rebase main first" >&2
  exit 1
fi

if [[ -n "$(git status --porcelain -- src tests bench tools scripts .pi .vscode Makefile .github 2>/dev/null)" ]]; then
  echo "merge-gate: main has uncommitted source/config changes; commit or stash first" >&2
  exit 1
fi

worktree="$(git worktree list --porcelain | awk -v b="refs/heads/$branch" '
  /^worktree /{wt=substr($0,10)}
  /^branch /{if ($2==b) {print wt; exit}}
')"
if [[ -n "$worktree" && -n "$(git -C "$worktree" status --porcelain 2>/dev/null)" ]]; then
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
