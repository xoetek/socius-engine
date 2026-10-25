#!/usr/bin/env bash
# Read-only workflow preflight: runtime, Docker relay, state files, worktree sync.
# Usage: scripts/preflight.sh
set -uo pipefail

root="$(git rev-parse --show-toplevel)"
cd "$root"
fail=0
warn=0

say()  { printf '%s\n' "$*"; }
ok()   { printf '  OK   %s\n' "$*"; }
note() { printf '  WARN %s\n' "$*"; warn=$((warn + 1)); }
bad()  { printf '  FAIL %s\n' "$*"; fail=$((fail + 1)); }

say "preflight: $root"
say "HEAD: $(git rev-parse --short HEAD) ($(git branch --show-current))"

# 1. Runtime
if [[ -x "$root/.runtime/bin/uv" ]]; then
  ok "bundled runtime: .runtime/bin/uv"
else
  bad "missing .runtime/bin/uv (clone the runtime or install uv)"
fi

# 2. Docker relay
if command -v python3 >/dev/null 2>&1; then
  if python3 - <<'PY' >/dev/null 2>&1
import socket
s = socket.socket(); s.settimeout(0.5)
s.connect(("127.0.0.1", 2375)); s.close()
PY
  then
    ok "Docker relay reachable on 127.0.0.1:2375"
  else
    note "Docker relay not reachable; start: python3 tools/docker_tcp_relay.py"
  fi
fi
if [[ -n "${DOCKER_HOST:-}" ]]; then
  ok "DOCKER_HOST=$DOCKER_HOST"
else
  note "DOCKER_HOST is unset; role.sh will set tcp://localhost:2375"
fi

# 2b. Provider reachability (opt-in: PREFLIGHT_NET=1).
# A benchmark/provider gate is worthless if the session's network approval never arrived: every host
# then resolves to 000 and the role discovers it *after* implementing. This probe is opt-in because it
# makes an outbound request (and may itself raise an approval prompt), and it is a note, never a FAIL.
if [[ "${PREFLIGHT_NET:-0}" == "1" ]]; then
  if [[ -f "$root/.env" ]]; then
    set -a; . "$root/.env"; set +a
  fi
  code="$(curl -sS -m 8 -o /dev/null -w '%{http_code}' "${LLM_BASE_URL:-https://api.deepseek.com}/v1/models" \
    ${LLM_API_KEY:+-H "Authorization: Bearer $LLM_API_KEY"} 2>/dev/null || true)"
  case "$code" in
    200|401) ok "provider reachable: ${LLM_BASE_URL:-https://api.deepseek.com}/v1/models → $code" ;;
    *) note "provider NOT reachable (HTTP '$code'): a provider gate will BLOCK. Check this session's network approval — it can expire unattended; see WORKFLOW.md 'Unattended sessions'." ;;
  esac
fi

# 3. Main tree
if [[ -z "$(git status --porcelain -- src tests bench tools scripts .pi .vscode Makefile .github 2>/dev/null)" ]]; then
  ok "main source/config tree clean"
else
  note "main has uncommitted source/config changes; commit before creating a worktree"
fi
if git status --porcelain -- docs/engineering/TASKS.md docs/engineering/BACKLOG.md 2>/dev/null | grep -q .; then
  note "TASKS.md or BACKLOG.md is modified; commit it before creating/syncing a worktree"
fi

# 4. Active worktree metadata
worktree="$(awk -F': *' '/^Worktree:/{print $2; exit}' docs/engineering/TASKS.md 2>/dev/null || true)"
branch="$(awk -F': *' '/^Branch:/{print $2; exit}' docs/engineering/TASKS.md 2>/dev/null || true)"
lifecycle="$(awk -F': *' '/^Lifecycle:/{print $2; exit}' docs/engineering/TASKS.md 2>/dev/null || true)"
if [[ -z "$worktree" || -z "$branch" ]]; then
  note "TASKS.md has no Worktree:/Branch: header; architect should create and record it"
else
  ok "active branch: $branch"
  if evidence_root="$("$root/scripts/gate-root.sh" 2>/dev/null)"; then
    ok "evidence root: ${evidence_root#"$root/"}"
  else
    note "cannot resolve evidence root; run scripts/gate-root.sh --status"
  fi
  if [[ -d "$root/$worktree" ]]; then
    ok "active worktree: $worktree"
    if [[ "$lifecycle" == "merged" ]]; then
      ok "active gate is merged; the worktree is retained as historical evidence"
      ok "worktree/main sync is not required for a closed gate"
    else
      if [[ -n "$(git -C "$root/$worktree" status --porcelain 2>/dev/null)" ]]; then
        note "feature worktree has uncommitted changes"
      fi
      if git -C "$root/$worktree" merge-base --is-ancestor main HEAD 2>/dev/null; then
        ok "worktree contains main"
      else
        base="$(git -C "$root/$worktree" merge-base main HEAD 2>/dev/null || true)"
        workflow_re='^(scripts/(merge-gate|preflight|role|gate-root)\.sh|docs/engineering/(WORKFLOW|TASKS|BACKLOG|README)\.md|docs/engineering/archive/.*\.md|\.vscode/tasks\.json|\.pi/(roles|prompts)/.*\.md)$'
        main_bad="$(git diff --name-only "$base"..main 2>/dev/null | grep -vE "$workflow_re" || true)"
        if [[ -z "$main_bad" ]]; then
          ok "main is ahead only by workflow tooling (allowed before merge)"
        else
          bad "worktree does not contain main; run: git -C $worktree merge main"
        fi
      fi
      workflow_re='^(scripts/(merge-gate|preflight|role|gate-root)\.sh|docs/engineering/(WORKFLOW|TASKS|BACKLOG|README)\.md|docs/engineering/archive/.*\.md|\.vscode/tasks\.json|\.pi/(roles|prompts)/.*\.md)$'
      wf_delta="$(git -C "$root/$worktree" diff --name-only main -- .pi .vscode scripts 2>/dev/null | grep -vE "$workflow_re" || true)"
      if [[ -z "$wf_delta" ]]; then
        ok "worktree workflow files match main (workflow tooling may be ahead)"
      else
        note "worktree .pi/.vscode/scripts differ from main; sync before starting the role"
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
if python3 tools/audit_repo.py >/tmp/socius-preflight-audit.log 2>&1; then
  ok "audit: 0 fail ($(grep -c '^INFO' /tmp/socius-preflight-audit.log 2>/dev/null || echo 0) info)"
else
  bad "audit failed; see /tmp/socius-preflight-audit.log"
fi

say ""
say "preflight: $fail fail, $warn warn"
exit $((fail > 0))
