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
workflow_write_allow="$(read_field_clean "$main_root/docs/engineering/TASKS.md" WorkflowWrite)"
base_ref="$(git merge-base "$base" HEAD 2>/dev/null || printf '%s' "$base")"

# Gate-declared cleanup allowance from TASKS.md (`CleanupAllowance: src, tests — deletions only,
# <=40 changed lines`). Only the comma-separated path list before the first `—`, `--` or `;` is
# kept; empty / `none` / `—` disables the allowance.
cleanup_paths_only() {
  local raw="$1" part
  part="${raw%%—*}"
  part="${part%%--*}"
  part="${part%%;*}"
  part="${part#"${part%%[![:space:]]*}"}"
  part="${part%"${part##*[![:space:]]}"}"
  case "$(printf '%s' "$part" | tr 'A-Z' 'a-z')" in
    ''|none) printf '' ;;
    *) printf '%s' "$part" ;;
  esac
}
cleanup_allow="$(cleanup_paths_only "$(read_field_clean "$main_root/docs/engineering/TASKS.md" CleanupAllowance)")"

# Comma-separated repo-relative paths/dirs: exact file or path under that directory.
path_list_allowed() {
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

# Gate-declared extra implementer write allowance from TASKS.md (`ImplementerWrite: a, b`).
implementer_path_allowed() {
  path_list_allowed "$implementer_write_allow" "$1"
}

# Gate-declared workflow-script allowance from TASKS.md (`WorkflowWrite: automation, .pi`).
workflow_path_allowed() {
  path_list_allowed "$workflow_write_allow" "$1"
}

cleanup_path_allowed() {
  path_list_allowed "$cleanup_allow" "$1"
}

# Renames are reported by git as a new path; find the pre-rename path so the cleanup audit
# measures the actual +/- delta instead of treating the whole file as added lines.
rename_source_of() {
  local file="$1" status old new
  while IFS=$'\t' read -r status old new; do
    case "$status" in
      R*)
        if [ "$new" = "$file" ]; then
          printf '%s' "$old"
          return 0
        fi
        ;;
    esac
  done < <(git diff --name-status -M "$base_ref" -- 2>/dev/null || true)
  return 1
}

is_untracked() {
  git ls-files --others --exclude-standard -- "$1" | grep -q .
}

# Print "<added> <deleted>" changed lines for a file (untracked files: all lines added).
cleanup_file_numstat() {
  local file="$1" rename_from="" add del line
  if is_untracked "$file"; then
    add="$(awk 'END { print NR + 0 }' "$file" 2>/dev/null || printf '0')"
    printf '%s 0\n' "${add:-0}"
    return 0
  fi
  if rename_from="$(rename_source_of "$file")"; then
    line="$(git diff --numstat -M "$base_ref" -- "$rename_from" "$file" | awk 'NR == 1 { print; exit }')"
  else
    line="$(git diff --numstat "$base_ref" -- "$file" | awk 'NR == 1 { print; exit }')"
  fi
  add="${line%%$'\t'*}"
  if [ "$line" = "$add" ]; then
    printf '0 0\n'
    return 0
  fi
  del="${line#*$'\t'}"
  del="${del%%$'\t'*}"
  case "$add" in ''|-*) add=0 ;; esac
  case "$del" in ''|-*) del=0 ;; esac
  printf '%s %s\n' "$add" "$del"
}

# Count added lines that are executable: non-empty and not a comment. Imports count.
cleanup_executable_added_lines() {
  local file="$1" rename_from=""
  if is_untracked "$file"; then
    awk '
      {
        line = $0
        sub(/^[[:space:]]+/, "", line)
        if (line == "") next
        if (line ~ /^#/ || line ~ /^\/\// || line ~ /^\*/ || line ~ /^\/\*/ || line ~ /^--/) next
        count++
      }
      END { print count + 0 }
    ' "$file"
    return 0
  fi
  if rename_from="$(rename_source_of "$file")"; then
    git diff --no-color --unified=0 -M "$base_ref" -- "$rename_from" "$file" | awk '
      /^@@/ { in_hunk = 1; next }
      in_hunk && substr($0, 1, 1) == "+" {
        line = substr($0, 2)
        sub(/^[[:space:]]+/, "", line)
        if (line == "") next
        if (line ~ /^#/ || line ~ /^\/\// || line ~ /^\*/ || line ~ /^\/\*/ || line ~ /^--/) next
        count++
      }
      END { print count + 0 }
    '
  else
    git diff --no-color --unified=0 "$base_ref" -- "$file" | awk '
      /^@@/ { in_hunk = 1; next }
      in_hunk && substr($0, 1, 1) == "+" {
        line = substr($0, 2)
        sub(/^[[:space:]]+/, "", line)
        if (line == "") next
        if (line ~ /^#/ || line ~ /^\/\// || line ~ /^\*/ || line ~ /^\/\*/ || line ~ /^--/) next
        count++
      }
      END { print count + 0 }
    '
  fi
}

files="$(
  {
    git diff --name-only "$base_ref" --
    git ls-files --others --exclude-standard
  } | sed '/^$/d' | sort -u
)"

cleanup_limit=40
cleanup_total_changed=0
violations=()
cleanup_violations=()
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
      # Workflow scripts (automation/.pi) are denied unless the active gate declares the path in
      # `WorkflowWrite:`.
      case "$file" in
        docs/engineering/TASKS.md|docs/engineering/BACKLOG.md|docs/engineering/AUDIT_REPORT.md|docs/engineering/TECH_DEBT.md|README.md)
          bad=1 ;;
        docs/thesis/*.docx|docs/*.docx)
          bad=1 ;;
        benchmarks/results/*|benchmarks/evidence/*|world/*)
          if ! implementer_path_allowed "$file"; then bad=1; fi
          ;;
        automation/*|.pi/*)
          if ! workflow_path_allowed "$file"; then bad=1; fi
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
      # Workflow scripts (automation/.pi) are denied unless `WorkflowWrite:` declares the path.
      case "$file" in
        docs/engineering/TASKS.md|docs/engineering/BACKLOG.md|docs/engineering/AUDIT_REPORT.md|docs/engineering/AUDIT_ANSWERS.md|README.md)
          bad=1 ;;
        benchmarks/results/*|traces/*|world/*)
          bad=1 ;;
        docs/thesis/*|docs/*.docx)
          bad=1 ;;
        automation/*|.pi/*)
          if ! workflow_path_allowed "$file"; then bad=1; fi
          ;;
      esac
      ;;
  esac
  if [[ "$bad" == 1 ]]; then
    violations+=("$file")
    continue
  fi
  # Cleanup-inside-the-gate allowance (D61-D1): enforced on implementer deltas only, and only
  # for files the gate did not declare as normal feature writes via ImplementerWrite.
  if [[ "$role" != "implementer" || -z "$cleanup_allow" ]]; then
    continue
  fi
  if implementer_path_allowed "$file"; then
    continue
  fi
  read -r add_lines del_lines <<< "$(cleanup_file_numstat "$file")"
  if cleanup_path_allowed "$file"; then
    exec_added="$(cleanup_executable_added_lines "$file")"
    if [[ "$exec_added" -gt 0 ]]; then
      cleanup_violations+=("$file: cleanup allowance permits deletions/dedupe/renames only, but this file adds $exec_added executable line(s)")
    fi
    cleanup_total_changed=$((cleanup_total_changed + add_lines + del_lines))
  elif [[ "$del_lines" -gt 0 && "$add_lines" -eq 0 ]]; then
    cleanup_violations+=("$file: deletion-only change outside CleanupAllowance (undeclared cleanup)")
  fi
done <<< "$files"

if [[ "$cleanup_total_changed" -gt "$cleanup_limit" ]]; then
  cleanup_violations+=("cleanup allowance exceeded: $cleanup_total_changed changed lines across cleanup files (limit $cleanup_limit)")
fi

if [[ ${#violations[@]} -gt 0 || ${#cleanup_violations[@]} -gt 0 ]]; then
  if [[ ${#violations[@]} -gt 0 ]]; then
    echo "check-role-scope: $role has out-of-scope changes since $base:" >&2
    printf '  %s\n' "${violations[@]}" >&2
  fi
  if [[ ${#cleanup_violations[@]} -gt 0 ]]; then
    echo "check-role-scope: $role cleanup allowance violations since $base:" >&2
    printf '  %s\n' "${cleanup_violations[@]}" >&2
  fi
  exit 1
fi

echo "check-role-scope: OK ($role, base=$base)"
