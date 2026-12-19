#!/usr/bin/env bash
# Self-test for the autonomy workflow scripts.
#
# Creates a throwaway git repo with fake role runner and exercises:
#   - approvals queue (request/pending/answer/architect-only guard)
#   - gate-loop feature pass: implement -> FAIL audit -> remediate -> PASS (merge-ready stop)
#   - gate-loop approval pause
#   - gate-loop cleanup pass: cleaner -> cleanup audit (merge-ready stop)
#   - role scope violation stop
#   - notifier CLI smoke (notifications disabled)
set -euo pipefail

repo_root="$(cd "$(dirname "$(printf '%s' "$0" | tr '\\' '/')")/../.." && pwd -P)"
tmp="$(mktemp -d "${TMPDIR:-/tmp}/socius-workflow-test.XXXXXX")"
cleanup() {
  cd "$repo_root" 2>/dev/null || true
  rm -rf "$tmp" 2>/dev/null || true
}
trap cleanup EXIT

pass() { printf 'PASS  %s\n' "$*"; }
fail() { printf 'FAIL  %s\n' "$*" >&2; exit 1; }

command -v git >/dev/null 2>&1 || fail "git is required"
command -v node >/dev/null 2>&1 || fail "node is required for approvals/notify tests"

cd "$tmp"
if ! git init -q -b main 2>/dev/null; then
  git init -q
  git checkout -q -b main
fi
git config user.email "workflow-test@example.com"
git config user.name "workflow test"
mkdir -p automation/workflow automation/runtime automation/tests docs/engineering .pi/prompts .pi/roles .runtime

for f in _common.sh approvals.mjs notify.mjs check-role-scope.sh gate-loop.sh gate-state.mjs gate-supervisor.mjs merge-gate.sh worktree.sh sandbox-config.mjs; do
  cp "$repo_root/automation/workflow/$f" "$tmp/automation/workflow/$f"
done
cat > "$tmp/docs/engineering/TASKS.md" <<'EOF'
# TASKS

Gate: T1
Worktree: .worktrees/t1
Branch: feature/t1
Lifecycle: implementing
EOF

# Fake role runner: writes minimal evidence and commits in the worktree.
cat > "$tmp/automation/workflow/run-role.sh" <<'FAKE'
#!/usr/bin/env bash
set -euo pipefail
role="$1"; shift
workdir="$1"; shift
command=""
gate=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --command) command="$2"; shift 2 ;;
    --command=*) command="${1#*=}"; shift ;;
    --gate) gate="$2"; shift 2 ;;
    --gate=*) gate="${1#*=}"; shift ;;
    --timeout) shift 2 ;;
    --timeout=*) shift ;;
    *) shift ;;
  esac
done
root="$(cd "$(dirname "$0")/../.." && pwd -P)"
mkdir -p "$root/.runtime"
printf '%s/%s\n' "$role" "$command" >> "$root/.runtime/fake-role-log"
printf '%s\n' "${PI_CONDUCTOR:-}" >> "$root/.runtime/fake-conductor-log"
if [[ -n "${FAKE_SLEEP:-}" && "$role" == "implementer" && "$command" == "implement" ]]; then
  sleep "$FAKE_SLEEP"
fi
cd "$workdir"
head="$(git rev-parse HEAD)"
case "$role:$command" in
  implementer:implement)
    mkdir -p src
    printf 'impl\n' > src/impl.txt
    cat > docs/engineering/AUDIT_ANSWERS.md <<EOF
# Audit answers

Gate: $gate
Round: $gate-R1
Status: READY_FOR_AUDIT
EOF
    git add -A
    git commit -q -m "fake implement"
    if [[ -n "${FAKE_SCOPE_VIOLATION:-}" ]]; then
      printf 'violation\n' >> docs/engineering/TASKS.md
      git add -A
      git commit -q -m "violate scope"
    fi
    ;;
  implementer:remediate)
    printf 'fix\n' >> src/impl.txt
    cat > docs/engineering/AUDIT_ANSWERS.md <<EOF
# Audit answers

Gate: $gate
Round: $gate-R2
Status: READY_FOR_AUDIT
EOF
    git add -A
    git commit -q -m "fake remediate"
    ;;
  auditor:audit)
    if [[ -n "${FAKE_AUDIT_VERDICT:-}" ]]; then
      verdict="$FAKE_AUDIT_VERDICT"
      ready="${FAKE_AUDIT_READY:-no}"
    elif [[ ! -f "$root/.runtime/fake-audited" ]]; then
      verdict="FAIL"
      ready="no"
      touch "$root/.runtime/fake-audited"
    else
      verdict="PASS"
      ready="yes"
    fi
    cat > docs/engineering/AUDIT_REPORT.md <<EOF
# Audit report

Gate: $gate
Commit: $head
Verdict: $verdict
Ready for merge: $ready
EOF
    git add docs/engineering/AUDIT_REPORT.md
    git commit -q -m "fake audit $head"
    ;;
  cleaner:cleanup)
    cat > docs/engineering/CLEANUP_ANSWERS.md <<EOF
# Cleanup answers

Gate: cleanup-$gate
Verdict: READY
EOF
    git add -A
    git commit -q -m "fake cleanup"
    ;;
  auditor:audit-cleanup)
    cat > docs/engineering/AUDIT_REPORT.md <<EOF
# Audit report

Gate: cleanup-$gate
Commit: $head
Verdict: PASS
Ready for merge: yes
EOF
    git add docs/engineering/AUDIT_REPORT.md
    git commit -q -m "fake cleanup audit $head"
    ;;
  *)
    printf 'fake run-role: unexpected %s/%s\n' "$role" "$command" >&2
    exit 1
    ;;
esac
FAKE
chmod +x "$tmp/automation/workflow/run-role.sh"
chmod +x "$tmp/automation/workflow/gate-loop.sh" "$tmp/automation/workflow/check-role-scope.sh" "$tmp/automation/workflow/approvals.mjs" "$tmp/automation/workflow/notify.mjs"

git add -A
git commit -q -m "seed workflow test repo"
mkdir -p "$tmp/.worktrees"
git worktree add -q -b feature/t1 "$tmp/.worktrees/t1" main

# --- Windows Git Bash -> WSL2 role.sh re-exec keeps positional args ---------
if [[ "$(uname -s)" == MINGW* || "$(uname -s)" == MSYS* || "$(uname -s)" == CYGWIN* ]]; then
  if command -v wsl.exe >/dev/null 2>&1 || command -v wsl >/dev/null 2>&1; then
    wsl_cli_bin="$(command -v wsl.exe 2>/dev/null || command -v wsl)"
    if WSL_UTF8=1 "$wsl_cli_bin" -l -q 2>/dev/null | tr -d '\r\000' | grep -q .; then
      wsl_role_out="$(cd "$repo_root" && SOCIUS_ROLE_HOST=wsl bash ./automation/workflow/role.sh __invalid__ 2>&1 || true)"
      printf '%s' "$wsl_role_out" | grep -q "unknown role: __invalid__" || \
        fail "role.sh WSL re-exec did not forward arguments: $wsl_role_out"
      pass "role.sh WSL re-exec forwards arguments from Windows Git Bash"
    fi
  fi
fi

# --- role-specific worktree sandbox policies deny contract/source writes ---
py_bin=""
for candidate in python3 python; do
  if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -c "import sys" >/dev/null 2>&1; then
    py_bin="$candidate"
    break
  fi
done
if [[ -n "$py_bin" ]]; then
  for role in architect implementer auditor cleaner; do
    "$py_bin" "$repo_root/automation/workflow/prepare-worktree-sandbox.py" "$tmp/.worktrees/t1" "$role" >/dev/null || fail "prepare-worktree-sandbox failed for $role"
    node -e '
const fs = require("fs");
const [file, role] = process.argv.slice(1);
const policy = JSON.parse(fs.readFileSync(file, "utf8"));
const deny = policy.filesystem.denyWrite || [];
const allow = policy.filesystem.allowWrite || [];
const net = policy.network || {};
const must = {
  implementer: ["docs/engineering/TASKS.md", "docs/engineering/AUDIT_REPORT.md", "docs/engineering/TECH_DEBT.md", "docs/thesis"],
  auditor: ["src", "tests", "docs/engineering/TASKS.md", "docs/engineering/AUDIT_ANSWERS.md"],
  cleaner: ["docs/engineering/AUDIT_ANSWERS.md", "docs/engineering/AUDIT_REPORT.md", "docs/engineering/TASKS.md"],
};
if (must[role] && !must[role].every((entry) => deny.includes(entry))) process.exit(1);
if (role === "implementer" && deny.includes("docs/engineering/AUDIT_ANSWERS.md")) process.exit(1);
if (role === "auditor" && deny.includes("docs/engineering/AUDIT_REPORT.md")) process.exit(1);
if (role === "cleaner" && deny.includes("docs/engineering/TECH_DEBT.md")) process.exit(1);
if (role === "implementer" && !(deny.includes("world") && deny.includes("benchmarks/results"))) process.exit(1);
if (allow.length < 2) process.exit(1);
if (policy.requireKernelSandbox !== true) process.exit(1);
if (net.mode !== "proxy") process.exit(1);
if (!Array.isArray(net.allowDomains) || !net.allowDomains.includes("api.deepseek.com")) process.exit(1);
if (!Array.isArray(net.allowLoopbackPorts) || !net.allowLoopbackPorts.includes(7687) || net.allowLoopbackPorts.includes(2375)) process.exit(1);
if (!Array.isArray(net.allowUnixSockets)) process.exit(1);
' "$tmp/.worktrees/t1/.pi/local-sandbox.json" "$role" || fail "role sandbox policy invalid for $role"
  done
  rm -f "$tmp/.worktrees/t1/.pi/local-sandbox.json"
  # D31: PI_SANDBOX_ALLOW_UNIX_SOCKETS override (and DOCKER_SOCKET on macOS) reaches allowUnixSockets.
  env -u DOCKER_HOST -u DOCKER_SOCKET \
    PI_SANDBOX_ALLOW_UNIX_SOCKETS="$tmp/d31-extra.sock,unix://$tmp/d31-other.sock" \
    "$py_bin" "$repo_root/automation/workflow/prepare-worktree-sandbox.py" "$tmp/.worktrees/t1" implementer >/dev/null || fail "D31 policy generation failed"
  node -e '
const fs = require("fs");
const net = JSON.parse(fs.readFileSync(process.argv[1], "utf8")).network;
const norm = (p) => p.replace(/\\/g, "/");
if (!Array.isArray(net.allowUnixSockets)) process.exit(1);
if (net.allowLoopbackPorts.includes(2375)) process.exit(1);
if (!net.allowUnixSockets.some((p) => norm(p).endsWith("/d31-extra.sock"))) process.exit(1);
if (!net.allowUnixSockets.some((p) => norm(p).endsWith("/d31-other.sock"))) process.exit(1);
if (!net.allowUnixSockets.every((p) => norm(p).startsWith("/") || /^[A-Za-z]:\//.test(norm(p)))) process.exit(1);
' "$tmp/.worktrees/t1/.pi/local-sandbox.json" || fail "D31 allowUnixSockets override missing or not resolved"
  if [[ "$(uname -s)" == "Darwin" ]]; then
    env -u DOCKER_HOST DOCKER_SOCKET="$tmp/d31-docker.sock" \
      "$py_bin" "$repo_root/automation/workflow/prepare-worktree-sandbox.py" "$tmp/.worktrees/t1" implementer >/dev/null || fail "D31 macOS docker socket policy generation failed"
    node -e '
const fs = require("fs");
const net = JSON.parse(fs.readFileSync(process.argv[1], "utf8")).network;
if (!net.allowUnixSockets.some((p) => p.endsWith("/d31-docker.sock"))) process.exit(1);
' "$tmp/.worktrees/t1/.pi/local-sandbox.json" || fail "D31 macOS DOCKER_SOCKET not resolved into allowUnixSockets"
  fi
  rm -f "$tmp/.worktrees/t1/.pi/local-sandbox.json"
  # Gate-scoped exception: D23 needs world/demo_v1.json and benchmarks/results writes.
  cp "$tmp/docs/engineering/TASKS.md" "$tmp/.runtime/TASKS.bak"
  awk '{ if ($0 == "Gate: T1") { print "Gate: D23"; print "ImplementerWrite: world/demo_v1.json, benchmarks/results" } else print }' "$tmp/.runtime/TASKS.bak" > "$tmp/docs/engineering/TASKS.md"
  "$py_bin" "$repo_root/automation/workflow/prepare-worktree-sandbox.py" "$tmp/.worktrees/t1" implementer >/dev/null || fail "D23 policy generation failed"
  node -e '
const fs = require("fs");
const policy = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
const deny = policy.filesystem.denyWrite || [];
if (deny.includes("world") || deny.includes("benchmarks/results")) process.exit(1);
if (!deny.includes("benchmarks/evidence") || !deny.includes("docs/engineering/TASKS.md")) process.exit(1);
' "$tmp/.worktrees/t1/.pi/local-sandbox.json" || fail "D23 policy should allow world/demo_v1.json and benchmarks/results only"
  mkdir -p "$tmp/.worktrees/t1/world" "$tmp/.worktrees/t1/benchmarks/results/external"
  printf '{}
' > "$tmp/.worktrees/t1/world/demo_v1.json"
  printf '{}
' > "$tmp/.worktrees/t1/benchmarks/results/external/d23-test.json"
  (cd "$tmp/.worktrees/t1" && "$tmp/automation/workflow/check-role-scope.sh" implementer main >/dev/null 2>&1) || {
    cp "$tmp/.runtime/TASKS.bak" "$tmp/docs/engineering/TASKS.md"
    fail "check-role-scope should allow D23 world/demo_v1.json and benchmarks/results"
  }
  cp "$tmp/.runtime/TASKS.bak" "$tmp/docs/engineering/TASKS.md"
  if (cd "$tmp/.worktrees/t1" && "$tmp/automation/workflow/check-role-scope.sh" implementer main >/dev/null 2>&1); then
    fail "check-role-scope should reject world/benchmarks writes outside D23"
  fi
  rm -f "$tmp/.worktrees/t1/world/demo_v1.json" "$tmp/.worktrees/t1/benchmarks/results/external/d23-test.json" "$tmp/.worktrees/t1/.pi/local-sandbox.json"
  rmdir "$tmp/.worktrees/t1/world" "$tmp/.worktrees/t1/benchmarks/results/external" "$tmp/.worktrees/t1/benchmarks/results" "$tmp/.worktrees/t1/benchmarks" 2>/dev/null || true
  rm -f "$tmp/.runtime/TASKS.bak"
  pass "gate-declared implementer writes (D23): world/demo_v1.json + benchmarks/results allowed, others still denied"
  # Gate-scoped exception: D27 may re-stamp benchmarks/results; world stays read-only.
  cp "$tmp/docs/engineering/TASKS.md" "$tmp/.runtime/TASKS.bak"
  awk '{ if ($0 == "Gate: T1") { print "Gate: D27"; print "ImplementerWrite: benchmarks/results" } else print }' "$tmp/.runtime/TASKS.bak" > "$tmp/docs/engineering/TASKS.md"
  "$py_bin" "$repo_root/automation/workflow/prepare-worktree-sandbox.py" "$tmp/.worktrees/t1" implementer >/dev/null || fail "D27 policy generation failed"
  node -e '
const fs = require("fs");
const policy = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
const deny = policy.filesystem.denyWrite || [];
if (deny.includes("benchmarks/results")) process.exit(1);
if (!deny.includes("world") || !deny.includes("benchmarks/evidence")) process.exit(1);
' "$tmp/.worktrees/t1/.pi/local-sandbox.json" || fail "D27 policy should allow benchmarks/results but keep world denied"
  mkdir -p "$tmp/.worktrees/t1/benchmarks/results/external"
  printf '{}
' > "$tmp/.worktrees/t1/benchmarks/results/external/d27-test.json"
  (cd "$tmp/.worktrees/t1" && "$tmp/automation/workflow/check-role-scope.sh" implementer main >/dev/null 2>&1) || {
    cp "$tmp/.runtime/TASKS.bak" "$tmp/docs/engineering/TASKS.md"
    fail "check-role-scope should allow D27 benchmarks/results"
  }
  mkdir -p "$tmp/.worktrees/t1/world"
  printf '{}
' > "$tmp/.worktrees/t1/world/demo_v1.json"
  if (cd "$tmp/.worktrees/t1" && "$tmp/automation/workflow/check-role-scope.sh" implementer main >/dev/null 2>&1); then
    cp "$tmp/.runtime/TASKS.bak" "$tmp/docs/engineering/TASKS.md"
    fail "check-role-scope should keep world denied for D27"
  fi
  cp "$tmp/.runtime/TASKS.bak" "$tmp/docs/engineering/TASKS.md"
  rm -f "$tmp/.worktrees/t1/world/demo_v1.json" "$tmp/.worktrees/t1/benchmarks/results/external/d27-test.json" "$tmp/.worktrees/t1/.pi/local-sandbox.json"
  rmdir "$tmp/.worktrees/t1/world" "$tmp/.worktrees/t1/benchmarks/results/external" "$tmp/.worktrees/t1/benchmarks/results" "$tmp/.worktrees/t1/benchmarks" 2>/dev/null || true
  rm -f "$tmp/.runtime/TASKS.bak"
  pass "gate-declared implementer writes (D27): benchmarks/results allowed, world still denied"
  pass "role-specific sandbox policies: deny contract/source writes + fail-closed proxy network"
fi
# --- D32: socket suffix predicate is separator-portable -------------------
node -e '
const norm = (p) => p.replace(/\\/g, "/");
const endsWithSocket = (p, name) => norm(p).endsWith(`/${name}`);
if (!endsWithSocket("/tmp/x.sock", "x.sock")) process.exit(1);
if (!endsWithSocket("C:\\tmp\\x.sock", "x.sock")) process.exit(1);
if (endsWithSocket("/tmp/xy.sock", "x.sock")) process.exit(2);
if (endsWithSocket("/tmp/x.sock.bak", "x.sock")) process.exit(3);
' || fail "D32 socket suffix predicate is not separator-portable across POSIX and Windows paths"
pass "D32 socket suffix predicate portable across POSIX and Windows paths"
# --- kernel-sandbox guard: refuses unknown OS, allows explicit override ----
fakebin="$tmp/fakebin"
mkdir -p "$fakebin"
cat > "$fakebin/uname" <<'EOF'
#!/usr/bin/env bash
printf 'Plan9
'
EOF
chmod +x "$fakebin/uname"
printf '# implement
' > "$tmp/.pi/prompts/implement.md"
cat > "$tmp/automation/workflow/role.sh" <<'EOF'
#!/usr/bin/env bash
printf 'ROLE_STUB %s
' "$*"
EOF
chmod +x "$tmp/automation/workflow/role.sh"
set +e
guard_out="$(cd "$tmp" && PATH="$fakebin:$PATH" "$repo_root/automation/workflow/run-role.sh"   implementer "$tmp/.worktrees/t1" --command implement --gate T1 --timeout 0 2>&1)"
guard_rc=$?
set -e
[[ "$guard_rc" -eq 2 ]] || fail "run-role should refuse unknown-OS sandbox (rc=$guard_rc): $guard_out"
printf '%s' "$guard_out" | grep -q "refusing unsandboxed" || fail "run-role refusal message missing: $guard_out"
override_out="$(cd "$tmp" && PATH="$fakebin:$PATH" "$repo_root/automation/workflow/run-role.sh"   implementer "$tmp/.worktrees/t1" --command implement --gate T1 --timeout 0 --allow-unsandboxed 2>&1)" ||   fail "run-role --allow-unsandboxed should bypass guard: $override_out"
printf '%s' "$override_out" | grep -q "run-role: role=implementer" || fail "override run did not complete: $override_out"
env_out="$(cd "$tmp" && PATH="$fakebin:$PATH" PI_ALLOW_UNSANDBOXED=1 "$repo_root/automation/workflow/run-role.sh"   implementer "$tmp/.worktrees/t1" --command implement --gate T1 --timeout 0 2>&1)" ||   fail "PI_ALLOW_UNSANDBOXED should bypass guard: $env_out"
rm -f "$tmp/automation/workflow/role.sh" "$tmp/.pi/prompts/implement.md"
pass "kernel-sandbox guard refuses unsandboxed runs and honors explicit override"

# --- worktree .env automation + safe env loader ---------------------------
printf 'NEO4J_DATABASE=neo4j\r
LLM_BASE_URL=https://api.deepseek.com\r
LLM_API_KEY=sk-test\r
malformed line without equals\r
' > "$tmp/.env"
env_out="$("$tmp/automation/workflow/worktree.sh" envgate 2>&1)"
[[ -f "$tmp/.worktrees/envgate/.env" ]] || fail "worktree .env was not created: $env_out"
grep -qx 'NEO4J_DATABASE=socius_envgate' "$tmp/.worktrees/envgate/.env" || fail "worktree DB override missing"
if grep -q $'\r' "$tmp/.worktrees/envgate/.env"; then fail "worktree .env still contains CR"; fi
env_loaded="$(bash -c '. "$1"; load_dotenv_file "$2"; printf "db=%s key=%s" "${NEO4J_DATABASE:-}" "${LLM_API_KEY:-}"' _ "$tmp/automation/workflow/_common.sh" "$tmp/.env")"
[[ "$env_loaded" == "db=neo4j key=sk-test" ]] || fail "safe env loader failed: $env_loaded"
cfg_out="$(cd "$tmp" && node "$tmp/automation/workflow/sandbox-config.mjs" --allow-host extra.example.com)"
printf '%s' "$cfg_out" | grep -q '"api.deepseek.com"' || fail "sandbox-config did not derive provider host"
printf '%s' "$cfg_out" | grep -q '"extra.example.com"' || fail "sandbox-config did not include --allow-host"
printf '%s' "$cfg_out" | grep -q '"allowUnixSockets"' || fail "sandbox-config missing allowUnixSockets field"
if printf '%s' "$cfg_out" | grep -q '2375'; then fail "sandbox-config still allowlists retired port 2375"; fi
cfg_sock="$(cd "$tmp" && env -u DOCKER_HOST PI_SANDBOX_ALLOW_UNIX_SOCKETS="$tmp/d31-cfg.sock" node "$tmp/automation/workflow/sandbox-config.mjs" --allow-host extra.example.com)"
printf '%s' "$cfg_sock" | grep -q 'd31-cfg.sock' || fail "sandbox-config ignored PI_SANDBOX_ALLOW_UNIX_SOCKETS"
# D32/TD-025: unix:// form normalizes identically to the plain path.
cfg_sock_plain="$(cd "$tmp" && env -u DOCKER_HOST DOCKER_SOCKET="$tmp/d32-docker.sock" PI_SANDBOX_ALLOW_UNIX_SOCKETS="$tmp/d32-cfg.sock" node "$tmp/automation/workflow/sandbox-config.mjs" --allow-host extra.example.com)"
cfg_sock_unix="$(cd "$tmp" && env -u DOCKER_HOST DOCKER_SOCKET="$tmp/d32-docker.sock" PI_SANDBOX_ALLOW_UNIX_SOCKETS="unix://$tmp/d32-cfg.sock" node "$tmp/automation/workflow/sandbox-config.mjs" --allow-host extra.example.com)"
node -e '
const [a, b] = process.argv.slice(1).map((t) => JSON.parse(t).network.allowUnixSockets);
if (!Array.isArray(a) || !Array.isArray(b)) process.exit(1);
if (JSON.stringify(a) !== JSON.stringify(b)) process.exit(2);
if (a.some((p) => p.includes("unix:"))) process.exit(3);
const norm = (p) => p.replace(/\\/g, "/");
if (!a.some((p) => norm(p).endsWith("/d32-cfg.sock"))) process.exit(4);
' "$cfg_sock_plain" "$cfg_sock_unix" || fail "sandbox-config unix:// form does not normalize identically to the plain path"
pass "D32/TD-025: sandbox-config unix:// socket normalizes identically to the plain path"
pass "worktree .env + safe loader + portable sandbox config"

# --- D31: Docker host resolution (macOS unix socket, overrides, Windows/WSL unchanged) ---
d31_home="$tmp/d31-home"
d31_bash="$(command -v bash)"
mkdir -p "$d31_home/.docker/run"
d31_emptybin="$tmp/d31-emptybin"
mkdir -p "$d31_emptybin"
d31_fakebin="$tmp/d31-fakebin"
mkdir -p "$d31_fakebin"
cat > "$d31_fakebin/docker" <<'EOF'
#!/bin/bash
printf '%s\n' "${FAKE_DOCKER_CONTEXT_HOST:-unix:///tmp/d31-context.sock}"
EOF
chmod +x "$d31_fakebin/docker"

d31_mac_default="$(env -u DOCKER_HOST -u DOCKER_SOCKET HOME="$d31_home" PATH="$d31_emptybin" "$d31_bash" -c '
  . "$1"
  host_os() { printf "Darwin\n"; }
  is_wsl() { return 1; }
  default_docker_host
' _ "$repo_root/automation/workflow/_common.sh")"
[[ "$d31_mac_default" == "unix://$d31_home/.docker/run/docker.sock" ]] || fail "macOS default DOCKER_HOST mismatch: $d31_mac_default"

d31_mac_override="$(env -u DOCKER_HOST HOME="$d31_home" PATH="$d31_emptybin" DOCKER_SOCKET="unix:///tmp/d31-override.sock" "$d31_bash" -c '
  . "$1"
  host_os() { printf "Darwin\n"; }
  is_wsl() { return 1; }
  default_docker_host
' _ "$repo_root/automation/workflow/_common.sh")"
[[ "$d31_mac_override" == "unix:///tmp/d31-override.sock" ]] || fail "DOCKER_SOCKET override mismatch: $d31_mac_override"

d31_mac_context="$(env -u DOCKER_HOST -u DOCKER_SOCKET HOME="$d31_home" PATH="$d31_fakebin:$d31_emptybin" "$d31_bash" -c '
  . "$1"
  host_os() { printf "Darwin\n"; }
  is_wsl() { return 1; }
  default_docker_host
' _ "$repo_root/automation/workflow/_common.sh")"
[[ "$d31_mac_context" == "unix:///tmp/d31-context.sock" ]] || fail "macOS docker context socket mismatch: $d31_mac_context"

d31_mac_tcp_context="$(env -u DOCKER_HOST -u DOCKER_SOCKET HOME="$d31_home" PATH="$d31_fakebin:$d31_emptybin" FAKE_DOCKER_CONTEXT_HOST=tcp://localhost:2375 "$d31_bash" -c '
  . "$1"
  host_os() { printf "Darwin\n"; }
  is_wsl() { return 1; }
  default_docker_host
' _ "$repo_root/automation/workflow/_common.sh")"
[[ "$d31_mac_tcp_context" == "unix://$d31_home/.docker/run/docker.sock" ]] || fail "macOS tcp context must fall back to the socket: $d31_mac_tcp_context"

d31_win="$(env -u DOCKER_HOST -u DOCKER_SOCKET HOME="$d31_home" PATH="$d31_emptybin" "$d31_bash" -c '
  . "$1"
  host_os() { printf "MINGW64_NT\n"; }
  is_wsl() { return 1; }
  default_docker_host
' _ "$repo_root/automation/workflow/_common.sh")"
[[ "$d31_win" == "npipe:////./pipe/docker_engine" ]] || fail "Windows npipe default changed: $d31_win"

d31_wsl="$(env -u DOCKER_HOST -u DOCKER_SOCKET HOME="$d31_home" PATH="$d31_emptybin" "$d31_bash" -c '
  . "$1"
  host_os() { printf "Linux\n"; }
  is_wsl() { return 0; }
  wsl_has_docker_socket() { return 0; }
  default_docker_host
' _ "$repo_root/automation/workflow/_common.sh")"
[[ "$d31_wsl" == "unix:///var/run/docker.sock" ]] || fail "WSL2 socket default changed: $d31_wsl"

preflight_unix="$(cd "$tmp" && env -u DOCKER_HOST DOCKER_HOST="unix://$tmp/d31-missing.sock" bash "$repo_root/automation/workflow/preflight.sh" 2>&1 || true)"
printf '%s' "$preflight_unix" | grep -q "Docker socket not found: $tmp/d31-missing.sock" || fail "preflight did not handle unix:// DOCKER_HOST: $preflight_unix"
pass "D31: macOS default Docker socket, overrides, Windows/WSL2 defaults and unix:// preflight"

# --- notifier smoke -------------------------------------------------------
PI_NOTIFY=0 node "$tmp/automation/workflow/notify.mjs" --title "test" --body "hello" || fail "notify CLI failed"
pass "notify CLI (disabled mode)"

# Capture conductor notifications without touching the tracked repo scripts.
notify_log="$tmp/.runtime/notify-log"
export NOTIFY_LOG="$notify_log"
export REAL_NODE="$(command -v node)"
fake_node_dir="$tmp/fake-node-bin"
mkdir -p "$fake_node_dir"
cat > "$fake_node_dir/node" <<'EOF'
#!/usr/bin/env bash
if [[ "${1:-}" == */automation/workflow/notify.mjs ]]; then
  title=""; body=""
  shift
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --title) title="${2:-}"; shift 2 ;;
      --body) body="${2:-}"; shift 2 ;;
      *) shift ;;
    esac
  done
  printf '%s\t%s\n' "$title" "$body" >> "${NOTIFY_LOG:?}"
  exit 0
fi
exec "${REAL_NODE:?}" "$@"
EOF
chmod +x "$fake_node_dir/node"

# --- approval queue -------------------------------------------------------
id="$(node "$tmp/automation/workflow/approvals.mjs" request --gate T1 --role cleaner \
  --question "Delete helper?" --options "keep,delete" --default keep --blocking)"
[[ -n "$id" ]] || fail "approval request returned no id"
node "$tmp/automation/workflow/approvals.mjs" pending --gate T1 | grep -q "$id" || fail "pending missing request"
if node "$tmp/automation/workflow/approvals.mjs" answer --gate T1 --id "$id" --decision keep --by implementer >/dev/null 2>&1; then
  fail "non-architect answer should be rejected"
fi
node "$tmp/automation/workflow/approvals.mjs" answer --gate T1 --id "$id" --decision keep --by architect --note "test" >/dev/null
node "$tmp/automation/workflow/approvals.mjs" get --gate T1 --id "$id" --json | grep -q '"status": "answered"' || fail "answer not recorded"
pass "approval queue request/pending/answer + architect guard"

# Pending approval pauses the conductor before any role runs.
pending_id="$(node "$tmp/automation/workflow/approvals.mjs" request --gate T1 --role cleaner --question "Pause?")"
out="$("$tmp/automation/workflow/gate-loop.sh" --worktree "$tmp/.worktrees/t1" --gate T1 --no-notify 2>&1)"
printf '%s' "$out" | grep -q "PAUSED" || fail "gate-loop did not pause for pending approval"
node "$tmp/automation/workflow/approvals.mjs" answer --gate T1 --id "$pending_id" --decision defer --by architect >/dev/null
rm -f "$tmp/.runtime/approvals/T1.jsonl"
pass "gate-loop pauses on pending approval"

# Stale evidence from an older gate must not skip implementer or trigger remediation.
cat > "$tmp/.worktrees/t1/docs/engineering/AUDIT_ANSWERS.md" <<'EOF'
# stale answers
Status: READY_FOR_AUDIT
Round: OLD-R1
Gate: OLD
EOF
cat > "$tmp/.worktrees/t1/docs/engineering/AUDIT_REPORT.md" <<'EOF'
Gate: T1
Commit: 0000000
Verdict: FAIL
Ready for merge: no
EOF
git -C "$tmp/.worktrees/t1" add docs/engineering/AUDIT_ANSWERS.md docs/engineering/AUDIT_REPORT.md
git -C "$tmp/.worktrees/t1" commit -q -m "stale evidence"
stale_dry="$("$tmp/automation/workflow/gate-loop.sh" --worktree "$tmp/.worktrees/t1" --gate T1 --dry-run --no-notify 2>&1)"
printf '%s' "$stale_dry" | grep -q "role=implementer command=implement" || fail "gate-loop trusted stale evidence instead of running implementer: $stale_dry"
pass "gate-loop ignores stale AUDIT_ANSWERS/AUDIT_REPORT from another gate"

# --- feature gate: implement -> FAIL -> remediate -> PASS ---------------
out="$("$tmp/automation/workflow/gate-loop.sh" --worktree "$tmp/.worktrees/t1" --gate T1 \
  --max-rounds 2 --timeout 5 --no-notify 2>&1)"
printf '%s' "$out" | grep -q "merge-ready" || fail "feature gate did not reach merge-ready: $out"
for expected in "implementer/implement" "auditor/audit" "implementer/remediate" "auditor/audit"; do
  grep -qx "$expected" "$tmp/.runtime/fake-role-log" || fail "missing role step $expected"
done
[[ "$(grep -c '^auditor/audit$' "$tmp/.runtime/fake-role-log")" == "2" ]] || fail "expected two auditor runs"
pass "feature gate loop (FAIL -> remediate -> PASS, stops at merge-ready)"

# --- notification hygiene: one notification per conductor transition -----
git worktree add -q -b feature/t7 "$tmp/.worktrees/t7" main
: > "$notify_log"
: > "$tmp/.runtime/fake-conductor-log"
touch "$tmp/.runtime/fake-audited"
out="$(PATH="$fake_node_dir:$PATH" "$tmp/automation/workflow/gate-loop.sh" --worktree "$tmp/.worktrees/t7" --gate T7 \
  --max-rounds 1 --timeout 5 2>&1)"
printf '%s' "$out" | grep -q "merge-ready" || fail "T7 did not reach merge-ready: $out"
[[ "$(wc -l < "$notify_log" | tr -d ' ')" == "1" ]] || fail "PASS->merge-ready must notify once: $(cat "$notify_log")"
[[ "$(cut -f1 "$notify_log")" == "socius-engine: merge ready" ]] || fail "unexpected merge-ready notification: $(cat "$notify_log")"
grep -q '"type":"audit_verdict"' "$tmp/.runtime/gate-loop/T7/events.jsonl" || fail "audit_verdict event missing"
grep -q '"type":"merge_ready"' "$tmp/.runtime/gate-loop/T7/events.jsonl" || fail "merge_ready event missing"
[[ -s "$tmp/.runtime/fake-conductor-log" && "$(sort -u "$tmp/.runtime/fake-conductor-log")" == "1" ]] || \
  fail "gate-loop did not mark child roles with PI_CONDUCTOR=1: $(cat "$tmp/.runtime/fake-conductor-log")"
pass "notification: PASS->merge-ready notifies once and emits audit_verdict + merge_ready"

git worktree add -q -b feature/t8 "$tmp/.worktrees/t8" main
: > "$notify_log"
set +e
out="$(PATH="$fake_node_dir:$PATH" FAKE_AUDIT_VERDICT=PASS FAKE_AUDIT_READY=no "$tmp/automation/workflow/gate-loop.sh" \
  --worktree "$tmp/.worktrees/t8" --gate T8 --max-rounds 1 --timeout 5 2>&1)"
rc=$?
set -e
[[ "$rc" == "1" ]] || fail "PASS with ready=no should end blocked (exit 1, got $rc): $out"
[[ "$(wc -l < "$notify_log" | tr -d ' ')" == "1" ]] || fail "PASS->blocked must notify once: $(cat "$notify_log")"
[[ "$(cut -f1 "$notify_log")" == "socius-engine: gate blocked" ]] || fail "unexpected blocked notification: $(cat "$notify_log")"
pass "notification: PASS with ready=no -> blocked notifies once"

git worktree add -q -b feature/t9 "$tmp/.worktrees/t9" main
rm -f "$tmp/.runtime/fake-audited"
: > "$notify_log"
out="$(PATH="$fake_node_dir:$PATH" "$tmp/automation/workflow/gate-loop.sh" --worktree "$tmp/.worktrees/t9" --gate T9 \
  --max-rounds 2 --timeout 5 2>&1)"
printf '%s' "$out" | grep -q "merge-ready" || fail "T9 did not reach merge-ready: $out"
[[ "$(wc -l < "$notify_log" | tr -d ' ')" == "2" ]] || fail "FAIL->PASS must notify once per transition: $(cat "$notify_log")"
[[ "$(cut -f1 "$notify_log")" == "$(printf 'socius-engine: audit FAIL\nsocius-engine: merge ready')" ]] || \
  fail "unexpected FAIL->PASS notifications: $(cat "$notify_log")"
pass "notification: FAIL remediation notifies once and PASS->merge-ready notifies once"

git worktree add -q -b chore/t10 "$tmp/.worktrees/chore-t10" main
: > "$notify_log"
out="$(PATH="$fake_node_dir:$PATH" "$tmp/automation/workflow/gate-loop.sh" --worktree "$tmp/.worktrees/chore-t10" --gate T10 \
  --max-rounds 1 --timeout 5 2>&1)"
printf '%s' "$out" | grep -q "merge-ready" || fail "T10 cleanup gate did not reach merge-ready: $out"
[[ "$(wc -l < "$notify_log" | tr -d ' ')" == "2" ]] || fail "cleanup READY + merge-ready must notify once each: $(cat "$notify_log")"
[[ "$(cut -f1 "$notify_log")" == "$(printf 'socius-engine: cleanup ready\nsocius-engine: merge ready')" ]] || \
  fail "unexpected cleanup notifications: $(cat "$notify_log")"
pass "notification: cleanup READY and merge-ready notify once each"

# --- merge-gate blocks on pending architect approval ---------------------
merge_pending="$(node "$tmp/automation/workflow/approvals.mjs" request --gate T1 --role implementer --question "Approve merge?") "
merge_pending="${merge_pending% }"
if "$tmp/automation/workflow/merge-gate.sh" feature/t1 >/dev/null 2>&1; then
  fail "merge-gate should block while an approval is pending"
fi
node "$tmp/automation/workflow/approvals.mjs" answer --gate T1 --id "$merge_pending" --decision defer --by architect >/dev/null
rm -f "$tmp/.runtime/approvals/T1.jsonl"
mg_out="$("$tmp/automation/workflow/merge-gate.sh" feature/t1 2>&1 || true)"
printf '%s' "$mg_out" | grep -q "OK for feature/t1" || fail "merge-gate should pass after approval queue is clear: $mg_out"
pass "merge-gate blocks on pending approval, passes after answer"

# --- merge approval is human-only and bound to gate/branch/HEAD ----------
head="$(git -C "$tmp/.worktrees/t1" rev-parse HEAD)"
if node "$tmp/automation/workflow/approvals.mjs" merge-approve --gate T1 --branch feature/t1   --commit "$head" --by architect >/dev/null 2>&1; then
  fail "merge-approve must reject non-human approver"
fi
if "$tmp/automation/workflow/merge-gate.sh" --require-human-approval feature/t1 >/dev/null 2>&1; then
  fail "merge-gate --require-human-approval should fail without recorded approval"
fi
if node "$tmp/automation/workflow/approvals.mjs" merge-approve --gate T1 --branch feature/t1   --commit "$(git rev-parse main)" --by human >/dev/null 2>&1; then
  fail "merge-approve should reject a commit that is not the branch HEAD"
fi
approval_id="$(node "$tmp/automation/workflow/approvals.mjs" merge-approve --gate T1 --branch feature/t1   --commit "$head" --by human --note "human approved merge")"
[[ -n "$approval_id" ]] || fail "merge-approve returned no id"
node "$tmp/automation/workflow/approvals.mjs" merge-check --gate T1 --branch feature/t1 --commit "$head" --json   | grep -q "$approval_id" || fail "merge-check did not find approval"
approved_out="$("$tmp/automation/workflow/merge-gate.sh" --require-human-approval --approval "$approval_id" feature/t1 2>&1 || true)"
printf '%s' "$approved_out" | grep -q "OK for feature/t1" || fail "merge-gate should pass with matching human approval: $approved_out"
if node "$tmp/automation/workflow/approvals.mjs" merge-check --gate T1 --branch feature/t1   --commit "$(git rev-parse main)" >/dev/null 2>&1; then
  fail "merge-check should reject stale commit"
fi
if "$tmp/automation/workflow/merge-gate.sh" --require-human-approval --approval wrong-id feature/t1 >/dev/null 2>&1; then
  fail "merge-gate should reject mismatched approval id"
fi
rm -f "$tmp/.runtime/approvals/T1.jsonl"
pass "merge approval human-only, gate/branch/HEAD-bound and stale-rejected"

# --- cleanup gate: cleaner -> cleanup auditor ----------------------------
git worktree add -q -b chore/t1 "$tmp/.worktrees/chore-t1" main
cat > "$tmp/.worktrees/chore-t1/docs/engineering/CLEANUP_ANSWERS.md" <<'EOF'
# stale cleanup answers
Gate: cleanup-OLD
Verdict: READY
EOF
chore_dry="$("$tmp/automation/workflow/gate-loop.sh" --worktree "$tmp/.worktrees/chore-t1" --gate T1 --dry-run --no-notify 2>&1)"
printf '%s' "$chore_dry" | grep -q "role=cleaner command=cleanup" || fail "cleanup loop trusted stale CLEANUP_ANSWERS: $chore_dry"
out="$("$tmp/automation/workflow/gate-loop.sh" --worktree "$tmp/.worktrees/chore-t1" --gate T1 \
  --max-rounds 2 --timeout 5 --no-notify 2>&1)"
printf '%s' "$out" | grep -q "merge-ready" || fail "cleanup gate did not reach merge-ready: $out"
grep -qx "cleaner/cleanup" "$tmp/.runtime/fake-role-log" || fail "missing cleaner/cleanup"
grep -qx "auditor/audit-cleanup" "$tmp/.runtime/fake-role-log" || fail "missing auditor/audit-cleanup"
pass "cleanup gate loop (cleaner -> cleanup audit, stops at merge-ready)"

# --- detached supervisor: start returns, wait completes, events recorded ---
git worktree add -q -b feature/t3 "$tmp/.worktrees/t3" main
start_out="$(node "$tmp/automation/workflow/gate-supervisor.mjs" start --gate T3   --worktree "$tmp/.worktrees/t3" --max-rounds 1 --timeout 5 --no-notify --json)"
printf '%s' "$start_out" | grep -q '"pid"' || fail "supervisor start returned no pid: $start_out"
wait_out="$(node "$tmp/automation/workflow/gate-supervisor.mjs" wait --gate T3 --timeout 20 --json 2>&1)" || \
  fail "detached gate loop did not reach a terminal state: $wait_out; status=$(cat "$tmp/.runtime/gate-loop/T3/status.json" 2>/dev/null); log=$(cat "$tmp/.runtime/gate-loop/T3/loop.log" 2>/dev/null)"
node -e "const s=JSON.parse(require('fs').readFileSync(process.argv[1],'utf8')); if(s.status!=='merge-ready') process.exit(1)"   "$tmp/.runtime/gate-loop/T3/status.json" || fail "detached loop status is not merge-ready"
grep -q '"type":"role_start"' "$tmp/.runtime/gate-loop/T3/events.jsonl" || fail "missing role_start event"
grep -q '"type":"merge_ready"' "$tmp/.runtime/gate-loop/T3/events.jsonl" || fail "missing merge_ready event"
pass "detached supervisor start/wait/status/events"

# --- detached supervisor pauses for approval and resumes -------------------
git worktree add -q -b feature/t4 "$tmp/.worktrees/t4" main
detached_pending="$(node "$tmp/automation/workflow/approvals.mjs" request --gate T4 --role cleaner --question "Detached pause?")"
node "$tmp/automation/workflow/gate-supervisor.mjs" start --gate T4 --worktree "$tmp/.worktrees/t4"   --max-rounds 1 --timeout 5 --no-notify --json >/dev/null
node "$tmp/automation/workflow/gate-supervisor.mjs" wait --gate T4 --timeout 20 --json >/dev/null
node -e "const s=JSON.parse(require('fs').readFileSync(process.argv[1],'utf8')); if(s.status!=='awaiting-approval') process.exit(1)"   "$tmp/.runtime/gate-loop/T4/status.json" || fail "detached loop did not pause awaiting approval"
node "$tmp/automation/workflow/approvals.mjs" answer --gate T4 --id "$detached_pending" --decision defer --by architect >/dev/null
node "$tmp/automation/workflow/gate-supervisor.mjs" resume --gate T4 --worktree "$tmp/.worktrees/t4"   --max-rounds 1 --timeout 5 --no-notify --json >/dev/null
node "$tmp/automation/workflow/gate-supervisor.mjs" wait --gate T4 --timeout 20 --json >/dev/null
node -e "const s=JSON.parse(require('fs').readFileSync(process.argv[1],'utf8')); if(s.status!=='merge-ready') process.exit(1)"   "$tmp/.runtime/gate-loop/T4/status.json" || fail "resumed detached loop did not reach merge-ready"
pass "detached supervisor approval pause/resume"

# --- detached supervisor pause / stop --------------------------------------
git worktree add -q -b feature/t5 "$tmp/.worktrees/t5" main
FAKE_SLEEP=2 node "$tmp/automation/workflow/gate-supervisor.mjs" start --gate T5 \
  --worktree "$tmp/.worktrees/t5" --max-rounds 1 --timeout 10 --no-notify --json >/dev/null
sleep 0.4
node "$tmp/automation/workflow/gate-supervisor.mjs" pause --gate T5 >/dev/null
node "$tmp/automation/workflow/gate-supervisor.mjs" wait --gate T5 --timeout 15 --json >/dev/null \
  || fail "paused loop did not stop at a safe boundary"
node -e "const s=JSON.parse(require('fs').readFileSync(process.argv[1],'utf8')); if(s.status!=='paused') process.exit(1)" \
  "$tmp/.runtime/gate-loop/T5/status.json" || fail "loop did not report paused"
pass "detached supervisor pause at step boundary"

git worktree add -q -b feature/t6 "$tmp/.worktrees/t6" main
FAKE_SLEEP=20 node "$tmp/automation/workflow/gate-supervisor.mjs" start --gate T6 \
  --worktree "$tmp/.worktrees/t6" --max-rounds 1 --timeout 30 --no-notify --json >/dev/null
sleep 0.4
node "$tmp/automation/workflow/gate-supervisor.mjs" stop --gate T6 >/dev/null || fail "supervisor stop failed"
node "$tmp/automation/workflow/gate-supervisor.mjs" wait --gate T6 --timeout 10 --json >/dev/null \
  || fail "stopped loop did not reach a terminal state"
node -e "const s=JSON.parse(require('fs').readFileSync(process.argv[1],'utf8')); if(s.status==='merge-ready') process.exit(1)" \
  "$tmp/.runtime/gate-loop/T6/status.json" || fail "stopped loop unexpectedly completed"
pass "detached supervisor stop terminates the loop"

# --- scope violation stops the loop --------------------------------------
git worktree add -q -b feature/t2 "$tmp/.worktrees/t2" main
set +e
out="$(FAKE_SCOPE_VIOLATION=1 "$tmp/automation/workflow/gate-loop.sh" --worktree "$tmp/.worktrees/t2" --gate T2 \
  --max-rounds 1 --timeout 5 --no-notify 2>&1)"
rc=$?
set -e
[[ "$rc" == "1" ]] || fail "scope violation should exit 1 (got $rc)"
printf '%s' "$out" | grep -q "write-scope check failed" || fail "scope violation message missing: $out"
pass "role scope violation stops the conductor"

printf '\nAll workflow script tests passed.\n'
