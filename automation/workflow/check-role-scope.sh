#!/usr/bin/env bash
# Guard a role's changed files against its write-scope contract.
#
# Usage:
#   automation/workflow/check-role-scope.sh <architect|implementer|auditor|cleaner> [base-ref]
#
# Default base-ref is `main`. The check covers committed changes since base plus
# staged/unstaged/untracked files in the current worktree.
#
# This is a guard, not the only defence: the auditor still reviews the diff and
# merge-gate checks the audited commit. Intended to be called by gate-loop and CI.
set -euo pipefail

script_path="$(printf '%s' "$0" | tr '\\' '/')"
script_dir="$(cd "$(dirname "$script_path")" && pwd -P)"
# shellcheck source=automation/workflow/_common.sh
. "$script_dir/_common.sh"

role="${1:-}"
base="${2:-main}"
if [[ -z "$role" ]]; then
  echo "usage: automation/workflow/check-role-scope.sh <architect|implementer|auditor|cleaner> [base-ref]" >&2
  exit 2
fi
case "$role" in
  architect|implementer|auditor|cleaner) ;;
  *) echo "check-role-scope: unknown role: $role" >&2; exit 2 ;;
esac

top="$(git rev-parse --show-toplevel 2>/dev/null)" || {
  echo "check-role-scope: not inside a git worktree" >&2
  exit 2
}
cd "$top"

if ! git rev-parse --verify "${base}^{commit}" >/dev/null 2>&1; then
  echo "check-role-scope: base ref not found: $base" >&2
  exit 2
fi

# Compare against the merge-base so main-side workflow changes do not look like
# role changes; when the caller passes the pre-run HEAD this is the role's delta.
main_root="$(git_main_root 2>/dev/null || printf '%s' "$top")"
active_gate="$(read_field "$main_root/docs/engineering/TASKS.md" Gate)"
active_gate="${active_gate% (merged)}"
active_gate="${active_gate%% *}"
implementer_write_allow="$(read_field_clean "$main_root/docs/engineering/TASKS.md" ImplementerWrite)"
base_ref="$(git merge-base "$base" HEAD 2>/dev/null || printf '%s' "$base")"

# Gate-declared extra implementer write allowance from TASKS.md (`ImplementerWrite: a, b`).
implementer_path_allowed() {
  local file="$1" item
  [ -n "$implementer_write_allow" ] || return 1
  local IFS=','
  for item in $implementer_write_allow; do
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
files="$(
  {
    git diff --name-only "$base_ref" --
    git ls-files --others --exclude-standard
  } | sed '/^$/d' | sort -u
)"

violations=()
while IFS= read -r file; do
  [ -n "$file" ] || continue
  # A main-side commit merged into the branch is not a role change: exclude paths whose current
  # working-tree content equals main's current blob (same post-audit delta rule merge-gate uses).
  # A role edit to the same path still differs from main and is checked normally.
  if git cat-file -e "main:$file" 2>/dev/null && git diff --quiet main -- "$file" 2>/dev/null; then
    continue
  fi
  bad=0
  case "$role" in
    architect)
      # Architect writes docs/**, README status row and workflow references (.pi/.vscode) only.
      case "$file" in
        docs/*|README.md|.pi/*|.vscode/tasks.json) ;;
        *) bad=1 ;;
      esac
      ;;
    implementer)
      # Never edit the contract/evidence files, README or DOCX. Benchmark artefacts and world
      # fixtures are denied unless the active gate's TASKS.md header declares them in
      # `ImplementerWrite:` (e.g. D23 world/demo_v1.json, benchmarks/results; D27 benchmarks/results).
      case "$file" in
        docs/engineering/TASKS.md|docs/engineering/BACKLOG.md|docs/engineering/AUDIT_REPORT.md|docs/engineering/TECH_DEBT.md|README.md)
          bad=1 ;;
        docs/thesis/*.docx|docs/*.docx)
          bad=1 ;;
        benchmarks/results/*|benchmarks/evidence/*|world/*)
          if ! implementer_path_allowed "$file"; then bad=1; fi
          ;;
      esac
      ;;
    auditor)
      # Auditor writes only its verdict report; the README status row is architect-owned.
      case "$file" in
        docs/engineering/AUDIT_REPORT.md) ;;
        *) bad=1 ;;
      esac
      ;;
    cleaner)
      # Cleaner never edits the contract or the implementer/auditor evidence files,
      # README, benchmark artefacts, traces, world fixtures, thesis sources or the DOCX.
      case "$file" in
        docs/engineering/TASKS.md|docs/engineering/BACKLOG.md|docs/engineering/AUDIT_REPORT.md|docs/engineering/AUDIT_ANSWERS.md|README.md)
          bad=1 ;;
        benchmarks/results/*|traces/*|world/*)
          bad=1 ;;
        docs/thesis/*|docs/*.docx)
          bad=1 ;;
      esac
      ;;
  esac
  if [[ "$bad" == 1 ]]; then
    violations+=("$file")
  fi
done <<< "$files"

if [[ ${#violations[@]} -gt 0 ]]; then
  echo "check-role-scope: $role has out-of-scope changes since $base:" >&2
  printf '  %s\n' "${violations[@]}" >&2
  exit 1
fi

echo "check-role-scope: OK ($role, base=$base)"
