#!/usr/bin/env bash
# Run one workflow role headlessly (for the architect-driven conductor).
#
# Usage:
#   automation/workflow/run-role.sh <architect|implementer|auditor|cleaner> [worktree] [options]
#
# Options:
#   --command <name>    prompt template to run:
#                         architect:   plan-next (default) | survey-src | run-gate | continue-gate | merge-gate | approvals | gate-status
#                         implementer: implement (default) | remediate
#                         auditor:     audit (default) | audit-cleanup
#                         cleaner:     cleanup (default) | remediate
#   --gate <id>         override the active gate id from TASKS.md
#   --prompt <text>     override the prompt entirely (for tests / one-off tasks)
#   --timeout <seconds> wall-clock timeout (default 1800, 0 disables)
#   --log-dir <dir>     JSONL log directory (default .runtime/logs)
#   --dry-run           print the resolved command/prompt without running pi
#   --allow-unsandboxed  allow a headless role without a kernel sandbox (also PI_ALLOW_UNSANDBOXED=1)
#
# The script delegates session setup (WSL2 re-exec, runtime, role prompt, worktree
# validation) to automation/workflow/role.sh, and adds headless mode, logging, timeout and a
# post-run status summary from the role's evidence file.
set -euo pipefail

script_path="$(printf '%s' "$0" | tr '\\' '/')"
script_dir="$(cd "$(dirname "$script_path")" && pwd -P)"
# shellcheck source=automation/workflow/_common.sh
. "$script_dir/_common.sh"

# Evidence headers use Markdown formatting; normalize field reads in this script.
read_field() { read_field_clean "$@"; }

usage() {
  sed -n '2,25p' "$script_path" | sed 's/^# \{0,1\}//' | tr -d '\r'
}

role=""
workdir=""
command=""
gate=""
timeout=1800
log_dir=""
dry_run=0
prompt_override=""
allow_unsandboxed="${PI_ALLOW_UNSANDBOXED:-0}"

while [[ $# -gt 0 ]]; do
  case "$1" in
    -h|--help) usage; exit 0 ;;
    --command) command="${2:?--command needs a value}"; shift 2 ;;
    --command=*) command="${1#*=}"; shift ;;
    --gate) gate="${2:?--gate needs a value}"; shift 2 ;;
    --gate=*) gate="${1#*=}"; shift ;;
    --prompt) prompt_override="${2:?--prompt needs a value}"; shift 2 ;;
    --timeout) timeout="${2:?--timeout needs a value}"; shift 2 ;;
    --timeout=*) timeout="${1#*=}"; shift ;;
    --log-dir) log_dir="${2:?--log-dir needs a value}"; shift 2 ;;
    --log-dir=*) log_dir="${1#*=}"; shift ;;
    --dry-run) dry_run=1; shift ;;
    --allow-unsandboxed) allow_unsandboxed=1; shift ;;
    --*)
      echo "run-role: unknown option: $1" >&2
      exit 2
      ;;
    *)
      if [[ -z "$role" ]]; then
        role="$1"
      elif [[ -z "$workdir" ]]; then
        workdir="$1"
      else
        echo "run-role: unexpected argument: $1" >&2
        exit 2
      fi
      shift
      ;;
  esac
done

if [[ -z "$role" ]]; then
  usage >&2
  exit 2
fi
case "$role" in
  architect|implementer|auditor|cleaner) ;;
  *) echo "run-role: unknown role: $role" >&2; exit 2 ;;
esac

if [[ -z "$command" ]]; then
  case "$role" in
    architect) command="plan-next" ;;
    implementer) command="implement" ;;
    auditor) command="audit" ;;
    cleaner) command="cleanup" ;;
  esac
fi
case "$role:$command" in
  architect:plan-next|architect:survey-src|architect:run-gate|architect:continue-gate|architect:merge-gate|architect:approvals|architect:gate-status|\
  implementer:implement|implementer:remediate|\
  auditor:audit|auditor:audit-cleanup|\
  cleaner:cleanup|cleaner:remediate) ;;
  *)
    echo "run-role: command '$command' is not allowed for role '$role'" >&2
    exit 2
    ;;
esac

if ! [[ "$timeout" =~ ^[0-9]+$ ]]; then
  echo "run-role: --timeout must be a non-negative integer" >&2
  exit 2
fi

root="$(git_main_root)" || { echo "run-role: not inside a git checkout" >&2; exit 2; }

# Headless roles must not silently run with the kernel sandbox off. macOS has Seatbelt built in;
# Linux needs bubblewrap + user namespaces; native Windows must have a usable WSL2 distro (role.sh
# re-execs there). Dry-runs and explicit opt-outs are exempt.
require_kernel_sandbox() {
  local os distro_list distro probe bwrap
  os="$(host_os)"
  case "$os" in
    Darwin)
      [[ -x /usr/bin/sandbox-exec ]] || {
        echo "run-role: macOS Seatbelt (/usr/bin/sandbox-exec) is unavailable; refusing unsandboxed autonomous role (pass --allow-unsandboxed to override)" >&2
        return 1
      }
      ;;
    Linux*)
      command -v bwrap >/dev/null 2>&1 || {
        echo "run-role: bubblewrap (bwrap) is missing; refusing unsandboxed autonomous role (install bwrap or pass --allow-unsandboxed)" >&2
        return 1
      }
      if [[ -r /proc/sys/kernel/unprivileged_userns_clone ]] && [[ "$(cat /proc/sys/kernel/unprivileged_userns_clone 2>/dev/null)" == "0" ]]; then
        echo "run-role: unprivileged user namespaces are disabled; refusing unsandboxed autonomous role (pass --allow-unsandboxed to override)" >&2
        return 1
      fi
      ;;
    MINGW*|MSYS*|CYGWIN*)
      if ! command -v wsl.exe >/dev/null 2>&1 && ! command -v wsl >/dev/null 2>&1; then
        echo "run-role: WSL2 is required for a kernel-sandboxed role on Windows; refusing unsandboxed run (pass --allow-unsandboxed to override)" >&2
        return 1
      fi
      distro_list="$(wsl_candidate_distros 2>/dev/null || true)"
      distro="$(printf '%s\n' "$distro_list" | sed -n '1p')"
      if [[ -z "$distro" ]]; then
        echo "run-role: no usable WSL2 distro found; refusing unsandboxed run (install WSL2 or pass --allow-unsandboxed)" >&2
        return 1
      fi
      probe="$(wsl_probe_distro "$distro" 2>/dev/null || true)"
      bwrap="$(printf '%s\n' "$probe" | sed -n 's/^bwrap=//p' | sed -n '1p')"
      if [[ -z "$bwrap" ]]; then
        echo "run-role: WSL2 distro '$distro' has no bubblewrap; refusing unsandboxed run (install bwrap or pass --allow-unsandboxed)" >&2
        return 1
      fi
      ;;
    *)
      echo "run-role: unknown OS '$os'; refusing unsandboxed autonomous role (pass --allow-unsandboxed to override)" >&2
      return 1
      ;;
  esac
}

if [[ "$dry_run" != "1" && "$allow_unsandboxed" != "1" ]]; then
  require_kernel_sandbox || exit 2
fi

# Resolve the worktree explicitly: role.sh only forwards extra pi args after it.
if [[ -z "$workdir" ]]; then
  case "$role" in
    architect)
      workdir="$root"
      ;;
    auditor)
      workdir="$("$root/automation/workflow/gate-root.sh" --require-clean --require-main)" || exit 2
      ;;
    *)
      workdir="$("$root/automation/workflow/gate-root.sh")" || exit 2
      ;;
  esac
elif [[ -d "$workdir" ]]; then
  workdir="$(cd "$workdir" && pwd -P)"
else
  echo "run-role: worktree does not exist: $workdir" >&2
  exit 2
fi

if [[ -z "$gate" ]]; then
  gate="$(read_field "$root/docs/engineering/TASKS.md" Gate)"
fi
gate="${gate% (merged)}"
gate="${gate// /-}"
if [[ -z "$gate" ]]; then
  gate="no-gate"
fi

if [[ "$role" == "cleaner" && "$command" == "remediate" ]]; then
  template="$root/.pi/prompts/cleaner/remediate.md"
else
  template="$root/.pi/prompts/$command.md"
fi
if [[ ! -f "$template" ]]; then
  echo "run-role: missing prompt template: $template" >&2
  exit 2
fi

if [[ -n "$prompt_override" ]]; then
  prompt="$prompt_override"
else
  # Strip the YAML frontmatter and substitute the template's ${1:-...} gate argument.
  prompt="$(
    tr -d '\r' < "$template" \
      | awk 'BEGIN{n=0} NR==1 && $0=="---" {n=1; next} n==1 && $0=="---" {n=2; next} n==1 {next} {print}' \
      | sed "s/\${1:-[^}]*}/$gate/g"
  )"
fi

if [[ -z "$log_dir" ]]; then
  log_dir="$root/.runtime/logs"
fi
mkdir -p "$log_dir/$gate"
stamp="$(date +%Y%m%d-%H%M%S)"
log="$log_dir/$gate/$role-$command-$stamp.jsonl"

cmd=("$root/automation/workflow/role.sh" "$role" "$workdir" --mode json -p "$prompt")

if [[ "$dry_run" == "1" ]]; then
  printf 'run-role: dry-run role=%s command=%s gate=%s worktree=%s\n' "$role" "$command" "$gate" "$workdir"
  printf 'run-role: log=%s\n' "$log"
  printf 'run-role: command:'
  printf ' %q' "${cmd[@]}"
  printf '\n'
  printf '%s\n' "$prompt"
  exit 0
fi

set +e
"${cmd[@]}" >"$log" 2>&1 &
child=$!
watcher=""
if (( timeout > 0 )); then
  (
    sleep "$timeout"
    kill -TERM "$child" 2>/dev/null || true
    sleep 10
    kill -KILL "$child" 2>/dev/null || true
  ) >/dev/null 2>&1 &
  watcher=$!
fi
wait "$child"
rc=$?
if [[ -n "$watcher" ]]; then
  kill "$watcher" 2>/dev/null || true
  wait "$watcher" 2>/dev/null || true
fi
set -e

status="unknown"
detail=""
evidence_root="$workdir"
if [[ "$role" == "architect" ]]; then
  status="no-evidence"
else
  case "$role" in
    implementer)
      file="$evidence_root/docs/engineering/AUDIT_ANSWERS.md"
      if [[ -f "$file" ]]; then
        status="$(read_field "$file" Status)"
      fi
      ;;
    auditor)
      file="$evidence_root/docs/engineering/AUDIT_REPORT.md"
      if [[ -f "$file" ]]; then
        verdict="$(read_field "$file" Verdict)"
        ready="$(read_field "$file" 'Ready for merge')"
        status="${verdict:-unknown}"
        detail="ready_for_merge=${ready:-unknown}"
      fi
      ;;
    cleaner)
      file="$evidence_root/docs/engineering/CLEANUP_ANSWERS.md"
      if [[ -f "$file" ]]; then
        status="$(read_field "$file" Verdict)"
      fi
      ;;
  esac
fi

printf 'run-role: role=%s command=%s gate=%s exit=%s status=%s%s\n' \
  "$role" "$command" "$gate" "$rc" "${status:-unknown}" "${detail:+ $detail}"
printf 'run-role: log=%s\n' "$log"
exit "$rc"
