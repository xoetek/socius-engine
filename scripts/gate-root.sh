#!/usr/bin/env bash
# Resolve the active gate worktree from TASKS.md in the main checkout.
#
# Usage:
#   scripts/gate-root.sh [--status] [--require-clean] [--require-main]
#
# Default: print the absolute worktree path. The identity checks (Gate/Worktree/Branch,
# registered worktree, actual branch) always run.
#
#   --status          human-readable gate/worktree status (does not print a path)
#   --require-clean   fail if the worktree has uncommitted changes
#   --require-main    fail if the worktree does not contain current main
#
# The contract is read from main, never from the current worktree. This is what prevents
# an auditor from accidentally auditing a stale branch-local TASKS.md.
set -euo pipefail

status=0
require_clean=0
require_main=0

for arg in "$@"; do
  case "$arg" in
    --status) status=1 ;;
    --require-clean) require_clean=1 ;;
    --require-main) require_main=1 ;;
    -h|--help)
      sed -n '2,18p' "$0" | sed 's/^# \{0,1\}//'
      exit 0
      ;;
    *)
      echo "gate-root: unknown option: $arg" >&2
      exit 2
      ;;
  esac
done

current_root="$(git rev-parse --show-toplevel)"
common="$(git rev-parse --git-common-dir)"
case "$common" in
  /*) ;;
  *) common="$current_root/$common" ;;
esac
main_root="$(cd "$(dirname "$common")" && pwd -P)"
tasks="$main_root/docs/engineering/TASKS.md"

if [[ ! -f "$tasks" ]]; then
  echo "gate-root: missing $tasks" >&2
  exit 2
fi

field() {
  awk -F': *' -v key="$1" '$1 == key { print $2; exit }' "$tasks"
}

gate="$(field Gate)"
worktree="$(field Worktree)"
branch="$(field Branch)"
lifecycle="$(field Lifecycle)"

if [[ -z "$gate" || -z "$worktree" || -z "$branch" ]]; then
  echo "gate-root: TASKS.md needs Gate:, Worktree: and Branch: headers" >&2
  exit 2
fi

case "$worktree" in
  /*) ;;
  *) worktree="$main_root/$worktree" ;;
esac

if [[ ! -d "$worktree" ]]; then
  echo "gate-root: active worktree does not exist: $worktree" >&2
  echo "gate-root: create it with scripts/worktree.sh <name>, then record Worktree:/Branch: in TASKS.md" >&2
  exit 2
fi

worktree="$(cd "$worktree" && pwd -P)"
main_root="$(cd "$main_root" && pwd -P)"

if [[ "$worktree" == "$main_root" ]]; then
  echo "gate-root: active Worktree is main; gate evidence belongs in a registered worktree" >&2
  exit 2
fi

if ! git -C "$worktree" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "gate-root: not a git worktree: $worktree" >&2
  exit 2
fi

actual_branch="$(git -C "$worktree" symbolic-ref --short HEAD 2>/dev/null || true)"
if [[ "$actual_branch" != "$branch" ]]; then
  echo "gate-root: TASKS.md says Branch: $branch, but $worktree is on '${actual_branch:-detached HEAD}'" >&2
  exit 2
fi

main_ok=0
if git -C "$worktree" merge-base --is-ancestor main HEAD >/dev/null 2>&1; then
  main_ok=1
fi

dirty="$(git -C "$worktree" status --porcelain 2>/dev/null || true)"
clean=0
if [[ -z "$dirty" ]]; then
  clean=1
fi

if (( require_main )) && (( ! main_ok )); then
  echo "gate-root: $worktree does not contain current main" >&2
  echo "gate-root: run: git -C $worktree merge main" >&2
  exit 2
fi

if (( require_clean )) && (( ! clean )); then
  echo "gate-root: $worktree has uncommitted changes; commit or stash before starting this role" >&2
  exit 2
fi

if (( status )); then
  printf 'Gate: %s\n' "$gate"
  printf 'Lifecycle: %s\n' "${lifecycle:-unknown}"
  printf 'Branch: %s\n' "$branch"
  printf 'Worktree: %s\n' "$worktree"
  printf 'HEAD: %s\n' "$(git -C "$worktree" rev-parse --short HEAD)"
  if [[ "$lifecycle" == "merged" ]]; then
    printf 'Contains main: n/a (gate merged)\n'
  else
    printf 'Contains main: %s\n' "$([[ $main_ok == 1 ]] && echo yes || echo no)"
  fi
  printf 'Clean: %s\n' "$([[ $clean == 1 ]] && echo yes || echo no)"
  printf 'Contract: %s\n' "$tasks"
  printf 'Evidence: %s (write AUDIT_ANSWERS/AUDIT_REPORT/CLEANUP_ANSWERS/TECH_DEBT here)\n' "$worktree"
  exit 0
fi

printf '%s\n' "$worktree"
