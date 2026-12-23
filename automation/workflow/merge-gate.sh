#!/usr/bin/env bash
# Check that the audit report authorizes merging the given branch. Does not merge.
# Reads the report from the active feature worktree, not from the CWD.
# Usage: automation/workflow/merge-gate.sh [--require-human-approval] [--approval <id>] [branch]
#
# Without --require-human-approval this is a readiness check for a manual human merge.
# With --require-human-approval (or --approval) it also requires a recorded, non-stale human
# merge approval for the active gate, branch and exact current HEAD.
set -euo pipefail

script_path="$(printf '%s' "$0" | tr '\\' '/')"
script_dir="$(cd "$(dirname "$script_path")" && pwd -P)"
# shellcheck source=automation/workflow/_common.sh
. "$script_dir/_common.sh"

root="$(git_main_root)" || { echo "merge-gate: not inside a git checkout" >&2; exit 2; }
cd "$root"
report_rel="docs/engineering/AUDIT_REPORT.md"
branch=""
require_human_approval=0
approval_id=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --require-human-approval) require_human_approval=1; shift ;;
    --approval) approval_id="${2:?--approval needs a value}"; require_human_approval=1; shift 2 ;;
    --approval=*) approval_id="${1#*=}"; require_human_approval=1; shift ;;
    -h|--help) sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    --*) echo "merge-gate: unknown option: $1" >&2; exit 2 ;;
    *)
      [[ -z "$branch" ]] || { echo "merge-gate: unexpected argument: $1" >&2; exit 2; }
      branch="$1"; shift ;;
  esac
done

if [[ -z "$branch" ]]; then
  branch="$(read_field docs/engineering/TASKS.md Branch)"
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
  read_field "$report" "$1" | tr -d '`*' | sed 's/^[[:space:]]*//; s/[[:space:]]*$//'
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
# not a merge authorization even when its commit happens to be an ancestor. On chore/* cleanup
# branches the effective gate is cleanup-<Gate:>; no TASKS.md Gate header rename is needed.
tasks_gate="$(read_field docs/engineering/TASKS.md Gate)"
tasks_gate="${tasks_gate% (merged)}"
tasks_branch="$(read_field docs/engineering/TASKS.md Branch)"
effective_gate="$tasks_gate"
if [[ "$tasks_branch" == chore/* && -n "$tasks_gate" ]]; then
  effective_gate="cleanup-$tasks_gate"
fi
approval_gate="${effective_gate:-$gate}"
if [[ -n "$effective_gate" ]]; then
  case "$gate" in
    "$effective_gate"*) ;;
    *) echo "merge-gate: report gate '$gate' is not the active gate '$effective_gate'" >&2; exit 1 ;;
  esac
fi

# Gate-declared workflow-script allowance from TASKS.md (`WorkflowWrite: automation, .pi`).
# A branch delta touching automation/** or .pi/** fails unless each path is covered.
workflow_write_allow="$(read_field_clean docs/engineering/TASKS.md WorkflowWrite)"
case "$workflow_write_allow" in
  ''|'-'|'—') workflow_write_allow="" ;;
esac
workflow_path_allowed() {
  local list="$1" file="$2" item
  [ -n "$list" ] || return 1
  local IFS=','
  for item in $list; do
    item="${item#"${item%%[![:space:]]*}"}"
    item="${item%"${item##*[![:space:]]}"}"
    item="${item%/}"
    [ -n "$item" ] || continue
    case "$file" in
      "$item"|"$item"/*) return 0 ;;
    esac
  done
  return 1
}

# Do not authorize a merge while a role decision is still waiting on the architect.
if command -v node >/dev/null 2>&1 && [[ -f "$root/automation/workflow/approvals.mjs" ]]; then
  pending_count="$(node "$root/automation/workflow/approvals.mjs" pending --gate "$approval_gate" --json 2>/dev/null | grep -c '"id"' || true)"
  if [[ "${pending_count:-0}" -gt 0 ]]; then
    echo "merge-gate: $pending_count pending architect approval(s) for $approval_gate; answer them before merging" >&2
    exit 1
  fi
fi

actual="$(git rev-parse --verify "refs/heads/$branch" 2>/dev/null || true)"
[[ -n "$actual" ]] || { echo "merge-gate: branch not found: $branch" >&2; exit 1; }
[[ -n "$commit" ]] || { echo "merge-gate: AUDIT_REPORT Commit is not a SHA" >&2; exit 2; }

if [[ "$require_human_approval" == "1" ]]; then
  if ! command -v node >/dev/null 2>&1 || [[ ! -f "$root/automation/workflow/approvals.mjs" ]]; then
    echo "merge-gate: node and approvals.mjs are required to verify human merge approval" >&2
    exit 2
  fi
  approval_args=(merge-check --gate "$approval_gate" --branch "$branch" --commit "$actual")
  [[ -n "$approval_id" ]] && approval_args+=(--id "$approval_id")
  if ! approval_out="$(node "$root/automation/workflow/approvals.mjs" "${approval_args[@]}" 2>&1)"; then
    echo "merge-gate: explicit human merge approval required for $approval_gate $branch@$actual" >&2
    echo "  ${approval_out}" >&2
    echo "  After the human approves, record it:" >&2
    echo "    node automation/workflow/approvals.mjs merge-approve --gate $approval_gate --branch '$branch' --commit $actual --by human --note '...'" >&2
    echo "  Or let the human merge manually." >&2
    exit 1
  fi
fi

# The auditor commits the report and the architect may commit README/contract metadata after
# auditing, so HEAD normally moves.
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

# Refuse branch-only changes to the workflow harness unless the active gate header declares
# them in WorkflowWrite:. Uses merge-base..branch whether or not the branch contains main.
branch_base="$(git merge-base main "$branch")"
workflow_bad=()
while IFS= read -r workflow_path; do
  [ -n "$workflow_path" ] || continue
  if ! workflow_path_allowed "$workflow_write_allow" "$workflow_path"; then
    workflow_bad+=("$workflow_path")
  fi
done < <(git diff --name-only "$branch_base".."$branch" -- automation .pi)
if [[ ${#workflow_bad[@]} -gt 0 ]]; then
  echo "merge-gate: $branch changes workflow files not covered by TASKS.md WorkflowWrite: header:" >&2
  printf '  %s\n' "${workflow_bad[@]}" >&2
  exit 1
fi

# Normally the branch must contain main. Allow a main-side workflow-tooling delta
# (the gate/preflight fixes) so the gate can be repaired before a pending merge.
if ! git merge-base --is-ancestor main "$branch"; then
  base="$(git merge-base main "$branch")"
  workflow_re='^(automation/.*|docs/engineering/(WORKFLOW|TASKS|BACKLOG|README|AUTONOMY_PLAN|SRC_SURVEY)\.md|docs/engineering/archive/.*\.md|\.vscode/tasks\.json|\.pi/(agents|roles|prompts|extensions)/.*|\.github/workflows/.*|Makefile|\.gitignore|tools/(audit_repo|watch_trace)\.py)$'
  main_bad="$(git diff --name-only "$base"..main | grep -vE "$workflow_re" || true)"
  if [[ -n "$main_bad" ]]; then
    echo "merge-gate: $branch does not contain current main; merge/rebase main first" >&2
    exit 1
  fi
fi

if [[ -n "$(git status --porcelain -- src tests benchmarks/harness tools automation .pi .vscode Makefile .github 2>/dev/null)" ]]; then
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
if [[ "$require_human_approval" == "1" ]]; then
  echo "  approval: $approval_out"
else
  echo "  approval: not checked (manual-merge readiness check; pass --require-human-approval for explicit approval)"
fi
echo ""
echo "Run only after human approval:"
echo "  git switch main"
echo "  git merge --no-ff '$branch'"
echo "  git push"
