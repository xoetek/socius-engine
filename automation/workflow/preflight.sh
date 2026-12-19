#!/usr/bin/env bash
# Read-only workflow preflight: runtime, Docker endpoint, state files, worktree sync.
# Usage: automation/workflow/preflight.sh [--autonomy]
#   --autonomy  also enforce autonomy prerequisites (node, extension files, kernel sandbox/WSL2)
set -uo pipefail

script_path="$(printf '%s' "$0" | tr '\\' '/')"
script_dir="$(cd "$(dirname "$script_path")" && pwd -P)"
# shellcheck source=automation/workflow/_common.sh
. "$script_dir/_common.sh"

autonomy=0
for arg in "$@"; do
  case "$arg" in
    --autonomy) autonomy=1 ;;
    -h|--help)
      sed -n '2,4p' "$script_path" | sed 's/^# \{0,1\}//' | tr -d '\r'
      exit 0
      ;;
    *) echo "preflight: unknown option: $arg" >&2; exit 2 ;;
  esac
done

root="$(git_main_root)" || { echo "preflight: not inside a git checkout" >&2; exit 2; }
cd "$root"
fail=0
warn=0
detect_python || true

say()  { printf '%s\n' "$*"; }
ok()   { printf '  OK   %s\n' "$*"; }
note() { printf '  WARN %s\n' "$*"; warn=$((warn + 1)); }
bad()  { printf '  FAIL %s\n' "$*"; fail=$((fail + 1)); }

# CRLF in shell scripts breaks bash when the checkout is shared with WSL.
if grep -Il $'\r' automation/workflow/*.sh automation/runtime/*.sh automation/tests/*.sh 2>/dev/null | grep -q .; then
  bad "CRLF line endings in automation scripts; run: git config --local core.autocrlf false && git checkout -- ."
else
  ok "automation scripts have LF line endings"
fi

say "preflight: $root"
say "HEAD: $(git rev-parse --short HEAD) ($(git branch --show-current))"

# 1. Runtime
runtime_uv=
if [[ -x "$root/.runtime/bin/uv.exe" ]] && "$root/.runtime/bin/uv.exe" --version >/dev/null 2>&1; then
  runtime_uv="$root/.runtime/bin/uv.exe"
elif [[ -x "$root/.runtime/bin/uv" ]] && "$root/.runtime/bin/uv" --version >/dev/null 2>&1; then
  runtime_uv="$root/.runtime/bin/uv"
fi
if [[ -n "$runtime_uv" ]]; then
  ok "bundled runtime: ${runtime_uv#"$root/"}"
elif command -v uv >/dev/null 2>&1; then
  ok "system uv: $(command -v uv)"
else
  bad "no uv runtime: install uv (https://docs.astral.sh/uv/) or provide .runtime/bin/uv"
fi
if [[ -n "$SOCIUS_PYTHON" ]]; then
  ok "python: $SOCIUS_PYTHON"
else
  note "no usable Python (python3/python/py -3); audit and Docker checks will be skipped"
fi

# 2. Docker endpoint
if [[ -n "${DOCKER_HOST:-}" ]]; then
  ok "DOCKER_HOST=$DOCKER_HOST"
else
  note "DOCKER_HOST is unset; role.sh will set $(default_docker_host)"
fi
case "${DOCKER_HOST:-$(default_docker_host)}" in
  npipe://*)
    # Windows native Docker exposes a named pipe; no relay is involved.
    ok "Docker uses a Windows named pipe (no relay required)"
    ;;
  tcp://*)
    if [[ -n "$SOCIUS_PYTHON" ]]; then
      tcp_endpoint="${DOCKER_HOST:-$(default_docker_host)}"
      tcp_endpoint="${tcp_endpoint#tcp://}"
      tcp_host="${tcp_endpoint%:*}"
      tcp_port="${tcp_endpoint##*:}"
      tcp_host="${tcp_host#[}"
      tcp_host="${tcp_host%]}"
      case "$tcp_host" in
        ''|localhost|0.0.0.0) tcp_host=127.0.0.1 ;;
      esac
      if run_python - "$tcp_host" "$tcp_port" <<'PY' >/dev/null 2>&1
import socket
import sys
s = socket.socket(); s.settimeout(0.5)
s.connect((sys.argv[1], int(sys.argv[2]))); s.close()
PY
      then
        ok "Docker TCP endpoint reachable: $tcp_host:$tcp_port"
      elif is_windows; then
        note "Docker endpoint not reachable; enable Docker Desktop's TCP endpoint or unset DOCKER_HOST (role.sh uses npipe)"
      elif is_wsl; then
        note "Docker endpoint not reachable; enable Docker Desktop WSL integration (provides /var/run/docker.sock) or start the daemon in the distro"
      else
        note "Docker TCP endpoint not reachable: $tcp_host:$tcp_port (check the daemon or unset DOCKER_HOST)"
      fi
    fi
    ;;
  unix://*)
    docker_socket="${DOCKER_HOST:-$(default_docker_host)}"
    docker_socket="${docker_socket#unix://}"
    if [ -S "$docker_socket" ]; then
      ok "Docker socket reachable: $docker_socket"
    else
      note "Docker socket not found: $docker_socket (start Docker Desktop or set DOCKER_HOST)"
    fi
    ;;
  *)
    note "Docker endpoint not probed: ${DOCKER_HOST:-$(default_docker_host)}"
    ;;
esac

# 2b. Provider reachability (opt-in: PREFLIGHT_NET=1).
# A benchmark/provider gate is worthless if the session's network approval never arrived: every host
# then resolves to 000 and the role discovers it *after* implementing. This probe is opt-in because it
# makes an outbound request (and may itself raise an approval prompt), and it is a note, never a FAIL.
if [[ "${PREFLIGHT_NET:-0}" == "1" ]]; then
  if [[ -f "$root/.env" ]]; then
    # .env files created from a Windows checkout can have CRLF; sourcing those directly
    # leaves a trailing CR in every value and breaks the URL/header below.
    env_tmp="$(mktemp "${TMPDIR:-/tmp}/socius-env.XXXXXX")"
    tr -d '\r' < "$root/.env" > "$env_tmp"
    set -a; . "$env_tmp"; set +a
    rm -f "$env_tmp"
  fi
  curl_args=(-sS -m 8 -o /dev/null -w '%{http_code}')
  if [[ -n "${LLM_API_KEY:-}" ]]; then
    curl_args+=(-H "Authorization: Bearer $LLM_API_KEY")
  fi
  code="$(curl "${curl_args[@]}" "${LLM_BASE_URL:-https://api.deepseek.com}/v1/models" 2>/dev/null || true)"
  case "$code" in
    200|401) ok "provider reachable: ${LLM_BASE_URL:-https://api.deepseek.com}/v1/models → $code" ;;
    *) note "provider NOT reachable (HTTP '$code'): a provider gate will BLOCK. Check this session's network approval — it can expire unattended; see WORKFLOW.md 'Unattended sessions'." ;;
  esac
fi

# 3. Main tree
if [[ -z "$(git status --porcelain -- src tests benchmarks/harness tools automation .pi .vscode Makefile .github 2>/dev/null)" ]]; then
  ok "main source/config tree clean"
elif [[ "$autonomy" == 1 ]]; then
  bad "main has uncommitted source/config changes; commit before autonomous runs"
else
  note "main has uncommitted source/config changes; commit before creating a worktree"
fi
if git status --porcelain -- docs/engineering/TASKS.md docs/engineering/BACKLOG.md 2>/dev/null | grep -q .; then
  note "TASKS.md or BACKLOG.md is modified; commit it before creating/syncing a worktree"
fi

# 4. Active worktree metadata
worktree="$(read_field docs/engineering/TASKS.md Worktree)"
branch="$(read_field docs/engineering/TASKS.md Branch)"
lifecycle="$(read_field docs/engineering/TASKS.md Lifecycle)"
if [[ -z "$worktree" || -z "$branch" ]]; then
  note "TASKS.md has no Worktree:/Branch: header; architect should create and record it"
else
  worktree="$(to_slash "$worktree")"
  worktree_path="$root/$worktree"
  if is_abs_path "$worktree"; then
    worktree_path="$worktree"
  fi
  ok "active branch: $branch"
  if evidence_root="$("$root/automation/workflow/gate-root.sh" 2>/dev/null)"; then
    ok "evidence root: ${evidence_root#"$root/"}"
  else
    note "cannot resolve evidence root; run automation/workflow/gate-root.sh --status"
  fi
  if [[ -d "$worktree_path" ]]; then
    ok "active worktree: $worktree"
    if [[ "$lifecycle" == "merged" ]]; then
      ok "active gate is merged; the worktree is retained as historical evidence"
      ok "worktree/main sync is not required for a closed gate"
    else
      if [[ -n "$(git -C "$worktree_path" status --porcelain 2>/dev/null)" ]]; then
        note "feature worktree has uncommitted changes"
      fi
      if git -C "$worktree_path" merge-base --is-ancestor main HEAD 2>/dev/null; then
        ok "worktree contains main"
      else
        base="$(git -C "$worktree_path" merge-base main HEAD 2>/dev/null || true)"
        workflow_re='^(automation/.*|docs/engineering/(WORKFLOW|TASKS|BACKLOG|README|AUTONOMY_PLAN|SRC_SURVEY)\.md|docs/engineering/archive/.*\.md|\.vscode/tasks\.json|\.pi/(agents|roles|prompts|extensions)/.*|\.github/workflows/.*|Makefile|\.gitignore|tools/(audit_repo|watch_trace)\.py)$'
        main_bad="$(git diff --name-only "$base"..main 2>/dev/null | grep -vE "$workflow_re" || true)"
        if [[ -z "$main_bad" ]]; then
          ok "main is ahead only by workflow tooling (allowed before merge)"
        else
          bad "worktree does not contain main; run: git -C $worktree_path merge main"
        fi
      fi
      workflow_re='^(automation/.*|docs/engineering/(WORKFLOW|TASKS|BACKLOG|README|AUTONOMY_PLAN|SRC_SURVEY)\.md|docs/engineering/archive/.*\.md|\.vscode/tasks\.json|\.pi/(agents|roles|prompts|extensions)/.*|tools/(audit_repo|watch_trace)\.py)$'
      wf_delta="$(git -C "$worktree_path" diff --name-only main -- .pi .vscode automation tools 2>/dev/null | grep -vE "$workflow_re" || true)"
      if [[ -z "$wf_delta" ]]; then
        ok "worktree workflow files match main (workflow tooling may be ahead)"
      else
        note "worktree .pi/.vscode/automation differ from main; sync before starting the role"
      fi
    fi
  else
    bad "recorded worktree does not exist: $worktree"
  fi
fi

# 5. Secrets / env
if [[ -f "$root/.env" ]]; then
  ok ".env present in main"
else
  note "no .env in main; real-provider runs need explicit env variables"
fi
if [[ -n "${LLM_API_KEY:-}" || -f "$root/.env" ]]; then
  ok "provider credentials may be available (values not printed)"
else
  note "no LLM_API_KEY in env and no .env; real-provider runs will fail"
fi

# 6. Docs audit (deterministic, cheap)
audit_log="${TMPDIR:-/tmp}/socius-preflight-audit.log"
if [[ -z "$SOCIUS_PYTHON" ]]; then
  bad "audit not run: no usable Python interpreter"
elif run_python tools/audit_repo.py >"$audit_log" 2>&1; then
  ok "audit: 0 fail ($(grep -c '^INFO' "$audit_log" 2>/dev/null || echo 0) info)"
else
  bad "audit failed; see $audit_log"
fi

# 7. Autonomy tooling and extension completeness
say ""
say "autonomy prerequisites$( [[ "$autonomy" == 1 ]] && printf ' (strict)' ):"
required_files=(
  .pi/extensions/local-sandbox/index.ts
  .pi/extensions/local-sandbox/lib/local-sandbox-proxy.ts
  .pi/extensions/local-sandbox/lib/headless-approvals.ts
  .pi/extensions/local-sandbox/lib/policy.ts
  .pi/extensions/local-sandbox/lib/backends/select.ts
  .pi/extensions/local-sandbox/lib/backends/types.ts
  .pi/extensions/local-sandbox/lib/backends/seatbelt.ts
  .pi/extensions/local-sandbox/lib/backends/bubblewrap.ts
  .pi/extensions/local-sandbox/lib/backends/none.ts
  .pi/extensions/local-sandbox/lib/linux-netns-relay.mjs
  .pi/extensions/subagents/index.ts
  .pi/extensions/subagents/lib/safety.ts
  .pi/extensions/role-notify.ts
  .pi/extensions/gate-watch.ts
  .pi/agents/src-surveyor.md
  .pi/prompts/survey-src.md
  .pi/prompts/run-gate.md
  .pi/prompts/continue-gate.md
  .pi/prompts/merge-gate.md
  docs/engineering/SRC_SURVEY.md
  automation/workflow/_common.sh
  automation/workflow/approvals.mjs
  automation/workflow/notify.mjs
  automation/workflow/check-role-scope.sh
  automation/workflow/gate-loop.sh
  automation/workflow/gate-state.mjs
  automation/workflow/gate-supervisor.mjs
  automation/workflow/gate-root.sh
  automation/workflow/merge-gate.sh
  automation/workflow/preflight.sh
  automation/workflow/prepare-worktree-sandbox.py
  automation/workflow/role.sh
  automation/workflow/run-role.sh
  automation/workflow/sandbox-config.mjs
  automation/workflow/update-vscode-worktree.py
  automation/workflow/worktree.sh
  automation/runtime/use-runtime.sh
  automation/runtime/build-notifier-app.sh
  automation/tests/test-workflow.sh
  automation/tests/test-sandbox.ts
  automation/tests/test-prompt-consistency.mjs
  automation/tests/tsconfig.types.json
  automation/tests/types/pi-stubs.d.ts
  tools/watch_trace.py
)
missing_files=()
for f in "${required_files[@]}"; do
  [[ -f "$root/$f" ]] || missing_files+=("$f")
done
if [[ ${#missing_files[@]} -eq 0 ]]; then
  ok "workflow extension/script files present (${#required_files[@]})"
else
  bad "missing workflow files: ${missing_files[*]}"
fi
if [[ "$autonomy" == 1 ]]; then
  untracked_required=()
  for f in "${required_files[@]}"; do
    git -C "$root" ls-files --error-unmatch "$f" >/dev/null 2>&1 || untracked_required+=("$f")
  done
  if [[ ${#untracked_required[@]} -eq 0 ]]; then
    ok "required workflow files are tracked"
  else
    bad "required workflow files are not tracked: ${untracked_required[*]}"
  fi
fi

if command -v node >/dev/null 2>&1; then
  ok "node: $(node --version 2>/dev/null || echo unknown)"
  prompt_log="${TMPDIR:-/tmp}/socius-preflight-prompts.log"
  if node "$root/automation/tests/test-prompt-consistency.mjs" >"$prompt_log" 2>&1; then
    ok "$(tail -1 "$prompt_log")"
  else
    bad "prompt/template consistency check failed; see $prompt_log"
  fi
else
  if [[ "$autonomy" == 1 ]]; then
    bad "node is required for headless approvals/notify tooling"
  else
    note "node not on PATH; approvals.mjs/notify.mjs unavailable"
  fi
fi

user_ext="$HOME/.pi/agent/extensions"
if [[ -e "$user_ext/local-sandbox.ts" || -e "$user_ext/local-sandbox/index.ts" ]]; then
  msg="duplicate local-sandbox in ~/.pi/agent/extensions; disable the user copy (two copies = two proxies/wrappers)"
  if [[ "$autonomy" == 1 ]]; then bad "$msg"; else note "$msg"; fi
else
  ok "no duplicate user-level local-sandbox"
fi

case "$(host_os)" in
  Darwin)
    if [[ -x /usr/bin/sandbox-exec ]]; then ok "macOS Seatbelt available"; else bad "macOS Seatbelt (/usr/bin/sandbox-exec) missing"; fi
    ;;
  Linux*)
    if command -v bwrap >/dev/null 2>&1; then
      ok "bubblewrap available ($(command -v bwrap))"
      if [[ -r /proc/sys/kernel/unprivileged_userns_clone ]] && [[ "$(cat /proc/sys/kernel/unprivileged_userns_clone 2>/dev/null)" == "0" ]]; then
        bad "unprivileged user namespaces are disabled; bubblewrap layer 1 will be OFF"
      fi
    else
      bad "bubblewrap (bwrap) missing; Linux kernel layer will be OFF (install bubblewrap)"
    fi
    ;;
  MINGW*|MSYS*|CYGWIN*)
    if [[ "$autonomy" == 1 ]]; then
      if command -v wsl.exe >/dev/null 2>&1 || command -v wsl >/dev/null 2>&1; then
        distro_list="$(wsl_candidate_distros 2>/dev/null || true)"
        if [[ -n "$distro_list" ]]; then
          ok "Windows host: WSL2 distro detected; role.sh re-execs there for kernel sandbox"
        else
          bad "Windows host: no usable WSL2 distro; autonomous roles would run with kernel layer OFF"
        fi
      else
        bad "Windows host: WSL2 not available; autonomous roles would run with kernel layer OFF"
      fi
    else
      note "Windows host: native shell is not kernel-sandboxed; role.sh re-execs WSL2 when available"
    fi
    ;;
  *)
    note "unknown OS: kernel sandbox support not checked ($(host_os))"
    ;;
esac

denial_log="$root/.runtime/sandbox-denials.jsonl"
if [[ -s "$denial_log" ]]; then
  note "$(wc -l < "$denial_log" | tr -d ' ') headless sandbox network denial(s) recorded in .runtime/sandbox-denials.jsonl"
fi

if command -v node >/dev/null 2>&1 && [[ -f "$root/automation/workflow/approvals.mjs" ]]; then
  active_gate="$(read_field_clean "$root/docs/engineering/TASKS.md" Gate)"
  active_gate="${active_gate% (merged)}"
  if [[ -n "$active_gate" ]]; then
    pending_count="$(node "$root/automation/workflow/approvals.mjs" pending --gate "$active_gate" --json 2>/dev/null | grep -c '"id"' || true)"
    if [[ "${pending_count:-0}" -gt 0 ]]; then
      note "$pending_count pending architect approval(s) for $active_gate; answer before resuming gate-loop"
    else
      ok "no pending approvals for $active_gate"
    fi
  fi
fi

say ""
say "preflight: $fail fail, $warn warn"
exit $((fail > 0))
exit $((fail > 0))
