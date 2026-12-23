#!/usr/bin/env bash
# Architect-owned conductor for the active gate.
#
# Runs implementer -> auditor -> remediation (feature gate), or cleaner -> auditor
# (cleanup gate), automatically. It NEVER merges or pushes: it stops at
# "merge-ready awaiting human approval".
#
# Usage:
#   automation/workflow/gate-loop.sh [options]
#   automation/workflow/gate-loop.sh status
#
# Options:
#   --gate <id>          override the active gate from TASKS.md
#   --worktree <path>    override the worktree resolved by gate-root.sh
#   --max-rounds <n>     max remediation rounds (default 3)
#   --max-steps <n>      max role runs per invocation (default 12)
#   --timeout <seconds>  per-role timeout passed to run-role.sh (default 1800)
#   --dry-run            print the next action without running it
#   --once               run at most one role, then re-evaluate and stop
#   --no-notify          suppress desktop/OS notifications
#   --help
#
# Exit codes: 0 = normal stop (merge-ready, awaiting approval, or --once step),
#             1 = blocked/failed/max-rounds, 2 = usage/setup error.
set -euo pipefail

script_path="$(printf '%s' "$0" | tr '\\' '/')"
script_dir="$(cd "$(dirname "$script_path")" && pwd -P)"
# shellcheck source=automation/workflow/_common.sh
. "$script_dir/_common.sh"

# Evidence headers use Markdown formatting; normalize all field reads in this script.
read_field() { read_field_clean "$@"; }

# Last "Key: value" line in a file (evidence files append newer rounds at the end).
read_last_field() {
  awk -v key="$2" 'index($0, key ":") == 1 { line=$0; sub(/^[^:]*:[[:space:]]*/, "", line); out=line } END { if (out != "") print out }' "$1" 2>/dev/null \
    | tr -d '\r`*' \
    | sed 's/^[[:space:]]*//; s/[[:space:]]*$//'
}

impl_evidence_for_gate() {
  local f="$workdir/docs/engineering/AUDIT_ANSWERS.md"
  [[ -f "$f" ]] || return 1
  grep -qE "^Gate:[[:space:]]*${gate}([^A-Za-z0-9_-]|$)" "$f" 2>/dev/null && return 0
  grep -qE "^Round:[[:space:]]*.*${gate}-R[0-9]+" "$f" 2>/dev/null && return 0
  return 1
}

cleanup_evidence_for_gate() {
  local f="$workdir/docs/engineering/CLEANUP_ANSWERS.md"
  [[ -f "$f" ]] || return 1
  grep -qE "^Gate:[[:space:]]*[*]{0,2}(cleanup-)?${gate}([^A-Za-z0-9_-]|$)" "$f" 2>/dev/null
}

report_gate_matches() {
  local report="$workdir/docs/engineering/AUDIT_REPORT.md"
  [[ -f "$report" ]] || return 1
  local report_gate
  report_gate="$(read_field "$report" Gate)"
  if [[ "$cleanup_mode" == "1" ]]; then
    case "$report_gate" in "cleanup-$gate"*) return 0 ;; *) return 1 ;; esac
  fi
  case "$report_gate" in "$gate"*) return 0 ;; *) return 1 ;; esac
}

usage() {
  sed -n '2,28p' "$script_path" | sed 's/^# \{0,1\}//' | tr -d '\r'
}

subcommand="run"
if [[ "${1:-}" == "status" ]]; then
  subcommand="status"
  shift
fi

gate=""
workdir=""
max_rounds=3
max_steps=12
timeout=1800
dry_run=0
once=0
notify_enabled=1

while [[ $# -gt 0 ]]; do
  case "$1" in
    -h|--help) usage; exit 0 ;;
    --gate) gate="${2:?--gate needs a value}"; shift 2 ;;
    --gate=*) gate="${1#*=}"; shift ;;
    --worktree) workdir="${2:?--worktree needs a value}"; shift 2 ;;
    --worktree=*) workdir="${1#*=}"; shift ;;
    --max-rounds) max_rounds="${2:?--max-rounds needs a value}"; shift 2 ;;
    --max-rounds=*) max_rounds="${1#*=}"; shift ;;
    --max-steps) max_steps="${2:?--max-steps needs a value}"; shift 2 ;;
    --max-steps=*) max_steps="${1#*=}"; shift ;;
    --timeout) timeout="${2:?--timeout needs a value}"; shift 2 ;;
    --timeout=*) timeout="${1#*=}"; shift ;;
    --dry-run) dry_run=1; shift ;;
    --once) once=1; shift ;;
    --no-notify) notify_enabled=0; shift ;;
    --*) echo "gate-loop: unknown option: $1" >&2; exit 2 ;;
    *) echo "gate-loop: unexpected argument: $1" >&2; exit 2 ;;
  esac
done

for value in "$max_rounds" "$max_steps" "$timeout"; do
  [[ "$value" =~ ^[0-9]+$ ]] || { echo "gate-loop: numeric option expected, got '$value'" >&2; exit 2; }
done

root="$(git_main_root)" || { echo "gate-loop: not inside a git checkout" >&2; exit 2; }

if [[ -z "$gate" ]]; then
  gate="$(read_field "$root/docs/engineering/TASKS.md" Gate)"
fi
gate="${gate% (merged)}"
if [[ -z "$gate" ]]; then
  echo "gate-loop: no active gate in TASKS.md" >&2
  exit 2
fi
gate_key=""
if command -v node >/dev/null 2>&1 && [[ -f "$root/automation/workflow/gate-key.mjs" ]]; then
  gate_key="$(node "$root/automation/workflow/gate-key.mjs" "$gate" 2>/dev/null || true)"
fi
if [[ -z "$gate_key" ]]; then
  gate_key="$(printf '%s' "$gate" | sed -E 's/[^A-Za-z0-9_.-]+/_/g')"
  [[ -n "$gate_key" ]] || gate_key="no-gate"
fi

if [[ -z "$workdir" ]]; then
  workdir="$("$root/automation/workflow/gate-root.sh")" || exit 2
elif [[ -d "$workdir" ]]; then
  workdir="$(cd "$workdir" && pwd -P)"
else
  echo "gate-loop: worktree does not exist: $workdir" >&2
  exit 2
fi

branch="$(git -C "$workdir" symbolic-ref --short HEAD 2>/dev/null || true)"
cleanup_mode=0
case "$branch" in
  chore/*|chore-*) cleanup_mode=1 ;;
esac
mode_label="feature"
[[ "$cleanup_mode" == "1" ]] && mode_label="cleanup"
# Per-branch loop state: feature and cleanup runs never share status/events files.
state_dir="$root/.runtime/gate-loop/$gate_key-$mode_label"

approvals_cmd=()
if command -v node >/dev/null 2>&1 && [[ -f "$root/automation/workflow/approvals.mjs" ]]; then
  approvals_cmd=(node "$root/automation/workflow/approvals.mjs")
fi

notify() {
  local title="$1" body="$2"
  if [[ "$notify_enabled" == "1" ]] && command -v node >/dev/null 2>&1 && [[ -f "$root/automation/workflow/notify.mjs" ]]; then
    PI_NOTIFY_STATE="$root/.runtime/notify-state.json" node "$root/automation/workflow/notify.mjs"       --title "$title" --body "$body" >/dev/null 2>&1 || true
  fi
}

state_cmd=()
if command -v node >/dev/null 2>&1 && [[ -f "$root/automation/workflow/gate-state.mjs" ]]; then
  state_cmd=(node "$root/automation/workflow/gate-state.mjs")
fi

write_state() {
  [[ ${#state_cmd[@]} -gt 0 ]] || return 0
  "${state_cmd[@]}" set --state-dir "$state_dir" \
    --remediation-rounds "$remediation_rounds" --steps "$steps" "$@" >/dev/null 2>&1 || true
}

emit_event() {
  [[ ${#state_cmd[@]} -gt 0 ]] || return 0
  "${state_cmd[@]}" event --state-dir "$state_dir" "$@" >/dev/null 2>&1 || true
}

# Persisted counters survive a restart for the same gate id; a new gate starts at zero.
load_persisted_counters() {
  local status_file="$state_dir/status.json" loaded="0 0"
  if [[ -f "$status_file" ]] && command -v node >/dev/null 2>&1; then
    loaded="$(node -e '
const fs = require("fs");
const [file, gate] = process.argv.slice(1);
try {
  const state = JSON.parse(fs.readFileSync(file, "utf8"));
  if (String(state.gate || "") !== gate) {
    process.stdout.write("0 0\n");
  } else {
    const num = (v) => {
      const n = Number(v);
      return Number.isFinite(n) && n >= 0 ? Math.floor(n) : 0;
    };
    process.stdout.write(num(state.remediation_rounds) + " " + num(state.steps) + "\n");
  }
} catch {
  process.stdout.write("0 0\n");
}
' "$status_file" "$gate" 2>/dev/null || printf '0 0\n')"
  fi
  read -r remediation_rounds steps <<< "$loaded" || { remediation_rounds=0; steps=0; }
  case "$remediation_rounds" in ''|*[!0-9]*) remediation_rounds=0 ;; esac
  case "$steps" in ''|*[!0-9]*) steps=0 ;; esac
}

check_control() {
  if [[ -f "$state_dir/stop" ]]; then
    rm -f "$state_dir/stop"
    write_state --status stopped --phase stopped --action stopped --role "" --command "" --message "stopped by user" --exit-code 0
    emit_event --type stopped --gate "$gate" --message "stopped by user"
    notify "socius-engine: gate loop stopped" "Gate $gate (${branch:-detached}) loop stopped by user. Next: /gate-status or /continue-gate."
    exit 0
  fi
  if [[ -f "$state_dir/pause" ]]; then
    rm -f "$state_dir/pause"
    write_state --status paused --phase paused --action paused --role "" --command "" --message "paused by user"
    emit_event --type paused --gate "$gate" --message "paused by user"
    notify "socius-engine: gate loop paused" "Gate $gate (${branch:-detached}) paused; resume with gate-supervisor.mjs resume."
    exit 0
  fi
}

print_status() {
  local impl="n/a" audit="n/a" cleanup="n/a" report_commit="none" report_state="none" pending="0"
  if [[ "$cleanup_mode" == "1" ]]; then
    if cleanup_evidence_for_gate; then
      cleanup="$(read_last_field "$workdir/docs/engineering/CLEANUP_ANSWERS.md" Verdict)"
    fi
  else
    if impl_evidence_for_gate; then
      impl="$(read_last_field "$workdir/docs/engineering/AUDIT_ANSWERS.md" Status)"
    fi
  fi
  local report="$workdir/docs/engineering/AUDIT_REPORT.md"
  if [[ -f "$report" ]]; then
    audit="$(read_field "$report" Verdict)"
    report_commit="$(read_field "$report" Commit | grep -oE '[0-9a-f]{7,40}' | head -1 || true)"
    report_state="stale"
    report_is_current && report_state="current"
  fi
  if [[ ${#approvals_cmd[@]} -gt 0 ]]; then
    pending="$("${approvals_cmd[@]}" pending --gate "$gate" --json 2>/dev/null | grep -c '"id"' || true)"
  fi
  cat <<EOF
Gate:       $gate
Mode:       $mode_label
Worktree:   $workdir
Branch:     ${branch:-detached}
Implementer:${impl:+ $impl}
Cleaner:    ${cleanup:-n/a}
Auditor:    ${audit:-n/a} (report $report_state, commit ${report_commit:-none})
Approvals:  ${pending:-0} pending
Next:       $(next_action 2>/dev/null || echo "unknown")
EOF
}

report_is_current() {
  local report="$workdir/docs/engineering/AUDIT_REPORT.md"
  [[ -f "$report" ]] || return 1
  local report_gate commit head changed bad
  report_gate="$(read_field "$report" Gate)"
  if [[ "$cleanup_mode" == "1" ]]; then
    case "$report_gate" in
      "cleanup-$gate"*) ;;
      *) return 1 ;;
    esac
  else
    case "$report_gate" in
      "$gate"*) ;;
      *) return 1 ;;
    esac
  fi
  commit="$(read_field "$report" Commit | grep -oE '[0-9a-f]{7,40}' | head -1 || true)"
  [[ -n "$commit" ]] || return 1
  head="$(git -C "$workdir" rev-parse HEAD 2>/dev/null || true)"
  [[ -n "$head" ]] || return 1
  [[ "$head" == "$commit"* ]] && return 0
  git -C "$workdir" merge-base --is-ancestor "$commit" "$head" 2>/dev/null || return 1
  changed="$(git -C "$workdir" diff --name-only "$commit".."$head" 2>/dev/null || true)"
  [[ -n "$changed" ]] || return 0
  bad="$(printf '%s\n' "$changed" | grep -vE '^(README\.md|docs/engineering/(AUDIT_REPORT|TASKS|BACKLOG|CLEANUP_ANSWERS)\.md)$' || true)"
  [[ -z "$bad" ]]
}

pending_approvals() {
  if [[ ${#approvals_cmd[@]} -eq 0 ]]; then
    return 0
  fi
  "${approvals_cmd[@]}" pending --gate "$gate" --json 2>/dev/null || true
}

# Sync main into the loop's recorded worktree before every role step. Runs as the conductor
# (outside the role sandbox), never for the architect tree. Dirty worktrees and conflicts stop
# the loop as blocked with the git output; conflicts are never resolved here.
sync_main_before_role() {
  if git -C "$workdir" merge-base --is-ancestor main HEAD 2>/dev/null; then
    return 0
  fi
  local label="${branch:-HEAD}" out rc
  if [[ -n "$(git -C "$workdir" status --porcelain 2>/dev/null)" ]]; then
    out="$(git -C "$workdir" status --porcelain 2>&1 || true)"
    write_state --status blocked --phase main-sync --action main-sync --role "" --command "" \
      --message "dirty worktree blocks conductor main sync: $out"
    emit_event --type blocked --gate "$gate" --message "dirty worktree blocks conductor main sync: $out"
    notify "socius-engine: gate blocked" "Gate $gate ($label): dirty worktree prevents conductor main sync."
    echo "gate-loop: STOPPED — dirty worktree prevents conductor main sync:" >&2
    printf '%s\n' "$out" >&2
    exit 1
  fi
  set +e
  out="$(git -C "$workdir" merge main --no-edit -m "Merge branch 'main' into $label (conductor sync)" 2>&1)"
  rc=$?
  set -e
  if (( rc != 0 )); then
    git -C "$workdir" merge --abort >/dev/null 2>&1 || true
    write_state --status blocked --phase main-sync --action main-sync --role "" --command "" \
      --message "conductor main sync conflict: $out" --exit-code "$rc"
    emit_event --type blocked --gate "$gate" --role "" --command "" --status "$rc" \
      --message "conductor main sync conflict: $out"
    notify "socius-engine: gate blocked" "Gate $gate ($label): conductor main sync conflict; architect decision required."
    echo "gate-loop: STOPPED — cannot merge main into $label (conductor sync):" >&2
    printf '%s\n' "$out" >&2
    exit 1
  fi
  write_state --status running --phase main-sync --action main-sync --role "" --command "" \
    --message "merged main into $label (conductor sync)"
  emit_event --type main_sync --gate "$gate" --message "merged main into $label (conductor sync)"
  echo "gate-loop: synced main into $label (conductor sync)"
  return 0
}

# Decide the next action from evidence files and git state. Prints one token:
#   run-implementer | run-remediate | run-auditor | run-cleaner | run-cleanup-remediate |
#   run-cleanup-auditor | merge-ready | awaiting-approval | blocked | max-rounds
next_action() {
  local impl_status="" cleanup_status="" verdict="" ready="" current=0
  if report_is_current; then current=1; fi

  local pending_json
  pending_json="$(pending_approvals)"
  if printf '%s' "$pending_json" | grep -q '"id"'; then
    echo "awaiting-approval"
    return 0
  fi

  if [[ "$cleanup_mode" == "1" ]]; then
    local f="$workdir/docs/engineering/CLEANUP_ANSWERS.md"
    if cleanup_evidence_for_gate; then
      cleanup_status="$(read_last_field "$f" Verdict)"
    fi
    if [[ "$current" == "1" ]]; then
      verdict="$(read_field "$workdir/docs/engineering/AUDIT_REPORT.md" Verdict)"
      ready="$(read_field "$workdir/docs/engineering/AUDIT_REPORT.md" 'Ready for merge')"
      if [[ "$verdict" == "PASS" && "$(printf '%s' "$ready" | tr '[:upper:]' '[:lower:]')" == "yes" ]]; then
        echo "merge-ready"
      elif [[ "$verdict" == "FAIL" || "$verdict" == "PARTIAL" ]]; then
        if (( remediation_rounds >= max_rounds )); then echo "max-rounds"; else echo "run-cleanup-remediate"; fi
      else
        echo "blocked"
      fi
    elif [[ "$cleanup_status" == "READY" ]]; then
      echo "run-cleanup-auditor"
    elif [[ "$cleanup_status" == "BLOCKED" ]]; then
      echo "blocked"
    else
      echo "run-cleaner"
    fi
    return 0
  fi

  local f="$workdir/docs/engineering/AUDIT_ANSWERS.md"
  if impl_evidence_for_gate; then
    impl_status="$(read_last_field "$f" Status)"
  fi
  if [[ "$current" == "1" ]]; then
    verdict="$(read_field "$workdir/docs/engineering/AUDIT_REPORT.md" Verdict)"
    ready="$(read_field "$workdir/docs/engineering/AUDIT_REPORT.md" 'Ready for merge')"
    if [[ "$verdict" == "PASS" && "$(printf '%s' "$ready" | tr '[:upper:]' '[:lower:]')" == "yes" ]]; then
      echo "merge-ready"
    elif [[ "$verdict" == "FAIL" || "$verdict" == "PARTIAL" ]]; then
      if (( remediation_rounds >= max_rounds )); then echo "max-rounds"; else echo "run-remediate"; fi
    else
      echo "blocked"
    fi
    return 0
  fi

  if [[ "$impl_status" == "READY_FOR_AUDIT" ]]; then
    echo "run-auditor"
  elif [[ "$impl_status" == "BLOCKED" ]]; then
    echo "blocked"
  else
    # A stale report (even with the right gate id) must not drive remediation before
    # there is current implementer evidence for this gate; run implementer first.
    echo "run-implementer"
  fi
}

remediation_rounds=0
steps=0
load_persisted_counters

if [[ "$subcommand" == "status" ]]; then
  print_status
  exit 0
fi

# Single-run lock per gate phase.
lock_dir="$root/.runtime/gate-loop/$gate_key-$mode_label.lock"
mkdir -p "$root/.runtime/gate-loop" "$state_dir"
if ! mkdir "$lock_dir" 2>/dev/null; then
  old_pid="$(cat "$lock_dir/pid" 2>/dev/null || true)"
  if [[ -n "$old_pid" ]] && kill -0 "$old_pid" 2>/dev/null; then
    echo "gate-loop: another loop is already running for $gate (pid $old_pid)" >&2
    exit 2
  fi
  rm -rf "$lock_dir"
  mkdir "$lock_dir" 2>/dev/null || { echo "gate-loop: cannot take lock $lock_dir" >&2; exit 2; }
fi
printf '%s\n' "$$" > "$lock_dir/pid"
cleanup_lock() { rm -rf "$lock_dir"; }
finish_signal() {
  local sig="$1"
  write_state --status stopped --phase stopped --action stopped --role "" --command "" --message "terminated by signal $sig" --exit-code 143
  emit_event --type stopped --gate "$gate" --message "terminated by signal $sig"
  cleanup_lock
  exit 143
}
trap cleanup_lock EXIT
trap 'finish_signal TERM' TERM
trap 'finish_signal INT' INT

write_state --reset --gate "$gate" --status starting --phase init --action init --role "" --command "" \
  --message "loop initializing ($mode_label)" --pid $$ --started-at "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
  --worktree "$workdir" --branch "${branch:-}" --log ".runtime/gate-loop/$gate_key-$mode_label/loop.log"
emit_event --type loop_start --gate "$gate" --message "loop started ($mode_label)"

while true; do
  check_control
  action="$(next_action)"
  case "$action" in
    merge-ready)
      msg="Gate $gate is merge-ready: auditor PASS + Ready for merge: yes."
      echo "gate-loop: $msg"
      echo "gate-loop: run automation/workflow/merge-gate.sh and obtain human approval before merging/pushing."
      write_state --status merge-ready --phase merge-ready --action merge-ready --role "" --command "" --message "$msg"
      emit_event --type merge_ready --gate "$gate" --message "$msg"
      notify "socius-engine: merge ready" "Gate $gate (${branch:-detached}) auditor PASS + Ready for merge: yes. Next: /merge-gate and ask the human."
      exit 0
      ;;
    awaiting-approval)
      echo "gate-loop: PAUSED — pending architect approval(s):"
      pending_text=""
      if [[ ${#approvals_cmd[@]} -gt 0 ]]; then
        pending_text="$("${approvals_cmd[@]}" pending --gate "$gate" 2>/dev/null || true)"
        printf '%s\n' "$pending_text"
        echo "gate-loop: answer with: automation/workflow/approvals.mjs answer --gate $gate --id <id> --decision <decision> --by architect"
      fi
      write_state --status awaiting-approval --phase awaiting-approval --action awaiting-approval --role "" --command "" \
        --message "pending architect approval"
      emit_event --type approval_needed --gate "$gate" --message "${pending_text:-pending architect approval}"
      notify "socius-engine: approval needed" "Gate $gate (${branch:-detached}) awaiting architect approval. Next: /approvals, answer, then resume."
      exit 0
      ;;
    blocked)
      echo "gate-loop: BLOCKED — role evidence requires the architect (gate $gate)."
      if [[ ${#approvals_cmd[@]} -gt 0 ]]; then
        "${approvals_cmd[@]}" list --gate "$gate" --status all || true
      fi
      write_state --status blocked --phase blocked --action blocked --role "" --command "" --message "role evidence requires the architect"
      emit_event --type blocked --gate "$gate" --message "role evidence requires the architect"
      notify "socius-engine: gate blocked" "Gate $gate (${branch:-detached}) is BLOCKED; inspect evidence and approvals, then decide waiver/remediate/stop."
      exit 1
      ;;
    max-rounds)
      echo "gate-loop: STOPPED — max remediation rounds ($max_rounds) reached for $gate." >&2
      write_state --status max-rounds --phase max-rounds --action max-rounds --role "" --command "" --message "max remediation rounds ($max_rounds) reached"
      emit_event --type max_rounds --gate "$gate" --message "max remediation rounds ($max_rounds) reached"
      notify "socius-engine: max rounds" "Gate $gate (${branch:-detached}) reached $max_rounds remediation rounds; architect decision required."
      exit 1
      ;;
  esac

  if (( steps >= max_steps )); then
    echo "gate-loop: STOPPED — max steps ($max_steps) reached for $gate." >&2
    write_state --status max-steps --phase max-steps --action max-steps --role "" --command "" --message "max steps ($max_steps) reached"
    emit_event --type max_steps --gate "$gate" --message "max steps ($max_steps) reached"
    notify "socius-engine: max steps" "Gate $gate (${branch:-detached}) reached the step limit ($max_steps)."
    exit 1
  fi

  role=""
  command=""
  case "$action" in
    run-implementer) role="implementer"; command="implement" ;;
    run-remediate) role="implementer"; command="remediate"; remediation_rounds=$((remediation_rounds + 1)) ;;
    run-auditor) role="auditor"; command="audit" ;;
    run-cleaner) role="cleaner"; command="cleanup" ;;
    run-cleanup-remediate) role="cleaner"; command="remediate"; remediation_rounds=$((remediation_rounds + 1)) ;;
    run-cleanup-auditor) role="auditor"; command="audit-cleanup" ;;
    *) echo "gate-loop: internal error: unknown action '$action'" >&2; exit 2 ;;
  esac

  if [[ "$dry_run" == "1" ]]; then
    if ! git -C "$workdir" merge-base --is-ancestor main HEAD 2>/dev/null; then
      echo "gate-loop: dry-run would sync main into ${branch:-HEAD} (conductor sync) before role=$role command=$command"
    fi
    echo "gate-loop: dry-run would run role=$role command=$command worktree=$workdir (gate=$gate)"
    exit 0
  fi

  sync_main_before_role
  before_head="$(git -C "$workdir" rev-parse HEAD 2>/dev/null || true)"
  echo "gate-loop: [step $((steps + 1))] running $role/$command for $gate"
  write_state --status running --phase role --action "$action" --role "$role" --command "$command" \
    --message "running $role/$command"
  emit_event --type role_start --gate "$gate" --role "$role" --command "$command" --action "$action"
  set +e
  PI_CONDUCTOR=1 "$root/automation/workflow/run-role.sh" "$role" "$workdir" --command "$command" --gate "$gate" --timeout "$timeout"
  rc=$?
  set -e
  if (( rc != 0 )); then
    # run-role.sh exits nonzero when pi/role failed or timed out.
    write_state --status failed --phase failed --action "$action" --role "$role" --command "$command" \
      --message "$role/$command failed (exit $rc)" --exit-code "$rc"
    emit_event --type failed --gate "$gate" --role "$role" --command "$command" --status "$rc" \
      --message "$role/$command failed (exit $rc)"
    notify "socius-engine: role failed" "Gate $gate ($branch): $role/$command failed (exit $rc); see .runtime/logs/$gate/."
    echo "gate-loop: STOPPED — $role/$command failed (exit $rc); see logs under .runtime/logs/$gate/" >&2
    exit 1
  fi
  steps=$((steps + 1))

  # Enforce the role's write-scope contract on this run's delta only.
  scope_base="${before_head:-main}"
  if ! ( cd "$workdir" && "$root/automation/workflow/check-role-scope.sh" "$role" "$scope_base" ); then
    write_state --status blocked --phase scope-violation --action "$action" --role "$role" --command "$command" \
      --message "$role write-scope check failed"
    emit_event --type scope_violation --gate "$gate" --role "$role" --command "$command" \
      --message "$role write-scope check failed"
    notify "socius-engine: scope violation" "Gate $gate ($branch): $role/$command changed out-of-scope files; architect review required."
    echo "gate-loop: STOPPED — $role write-scope check failed; architect review required." >&2
    exit 1
  fi

  emit_event --type role_finish --gate "$gate" --role "$role" --command "$command" --status ok

  case "$role:$command" in
    auditor:audit|auditor:audit-cleanup)
      verdict="$(read_field "$workdir/docs/engineering/AUDIT_REPORT.md" Verdict)"
      ready="$(read_field "$workdir/docs/engineering/AUDIT_REPORT.md" 'Ready for merge')"
      write_state --status running --phase role-finished --action "$action" --role "$role" --command "$command" \
        --message "audit ${verdict:-unknown} (ready for merge: ${ready:-no})"
      emit_event --type audit_verdict --gate "$gate" --role "$role" --command "$command" \
        --status "${verdict:-unknown}" --message "ready_for_merge=${ready:-no}"
      # PASS continues to merge-ready or blocked, which notifies once on the next iteration;
      # remediation has no separate notification, so notify only when it will actually run.
      case "${verdict:-unknown}" in
        FAIL|PARTIAL)
          if (( remediation_rounds < max_rounds )); then
            notify "socius-engine: audit ${verdict}" \
              "Gate $gate (${branch:-detached}): $role/$command verdict ${verdict} (ready for merge: ${ready:-no}); remediation next."
          fi
          ;;
      esac
      ;;
    cleaner:cleanup)
      verdict="$(read_field "$workdir/docs/engineering/CLEANUP_ANSWERS.md" Verdict)"
      write_state --status running --phase role-finished --action "$action" --role "$role" --command "$command" \
        --message "cleanup ${verdict:-unknown}"
      emit_event --type cleanup_result --gate "$gate" --role "$role" --command "$command" \
        --status "${verdict:-unknown}" --message "cleanup ${verdict:-unknown}"
      if [[ "$verdict" == "READY" ]]; then
        notify "socius-engine: cleanup ready" "Gate $gate (${branch:-detached}): cleaner reported CLEANUP READY; audit cleanup next."
      fi
      ;;
  esac

  if [[ "$once" == "1" ]]; then
    echo "gate-loop: --once finished one step (action was $action); re-run to continue."
    exit 0
  fi
done
