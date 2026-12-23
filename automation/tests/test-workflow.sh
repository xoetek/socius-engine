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

for f in _common.sh approvals.mjs notify.mjs check-role-scope.sh gate-loop.sh gate-state.mjs gate-supervisor.mjs merge-gate.sh worktree.sh sandbox-config.mjs gate-key.mjs; do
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
  implementer: ["docs/engineering/TASKS.md", "docs/engineering/AUDIT_REPORT.md", "docs/engineering/TECH_DEBT.md", "docs/thesis", "README.md"],
  auditor: ["src", "tests", "docs/engineering/TASKS.md", "docs/engineering/AUDIT_ANSWERS.md", "README.md"],
  cleaner: ["docs/engineering/AUDIT_ANSWERS.md", "docs/engineering/AUDIT_REPORT.md", "docs/engineering/TASKS.md", "README.md"],
};
if (must[role] && !must[role].every((entry) => deny.includes(entry))) process.exit(1);
if (role === "architect" && deny.includes("README.md")) process.exit(1);
if (role === "implementer" && deny.includes("docs/engineering/AUDIT_ANSWERS.md")) process.exit(1);
if (role === "auditor" && deny.includes("docs/engineering/AUDIT_REPORT.md")) process.exit(1);
if (role === "cleaner" && deny.includes("docs/engineering/TECH_DEBT.md")) process.exit(1);
if (role === "implementer" && !(deny.includes("world") && deny.includes("benchmarks/results"))) process.exit(1);
if ((role === "implementer" || role === "cleaner" || role === "auditor") && !(deny.includes("automation") && deny.includes(".pi"))) process.exit(1);
if (allow.includes("~/.pi/agent")) process.exit(1);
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
printf '%s' "$env_out" | grep -q "node toolchain cache" || fail "worktree.sh did not print the node toolchain hint: $env_out"
mkdir -p "$tmp/.runtime/node-toolchain/node_modules/typescript"
printf '{"name":"typescript"}\n' > "$tmp/.runtime/node-toolchain/node_modules/typescript/package.json"
env_out2="$("$tmp/automation/workflow/worktree.sh" envgate2 2>&1)"
[[ -e "$tmp/.worktrees/envgate2/node_modules/typescript" ]] || fail "worktree.sh did not warm node_modules from the shared toolchain cache: $env_out2"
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
if (a.length !== b.length) process.exit(2);
if (a.some((p) => p.includes("unix:")) || b.some((p) => p.includes("unix:"))) process.exit(3);
const norm = (p) => p.replace(/\\/g, "/");
const cfgA = a.filter((p) => norm(p).endsWith("/d32-cfg.sock"));
const cfgB = b.filter((p) => norm(p).endsWith("/d32-cfg.sock"));
if (cfgA.length !== 1 || cfgB.length !== 1) process.exit(4);
const othersA = a.filter((p) => !norm(p).endsWith("/d32-cfg.sock")).map(norm).sort();
const othersB = b.filter((p) => !norm(p).endsWith("/d32-cfg.sock")).map(norm).sort();
if (JSON.stringify(othersA) !== JSON.stringify(othersB)) process.exit(5);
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
grep -q '"type":"audit_verdict"' "$tmp/.runtime/gate-loop/T7-feature/events.jsonl" || fail "audit_verdict event missing"
grep -q '"type":"merge_ready"' "$tmp/.runtime/gate-loop/T7-feature/events.jsonl" || fail "merge_ready event missing"
[[ -f "$tmp/.runtime/gate-loop/T7-feature/status.json" ]] || fail "feature state dir missing"
[[ ! -e "$tmp/.runtime/gate-loop/T7-cleanup" ]] || fail "feature run wrote cleanup state dir"
[[ -f "$tmp/.runtime/gate-loop/T7/status.json" && -f "$tmp/.runtime/gate-loop/T7/events.jsonl" ]] || \
  fail "legacy gate-watch mirror missing for feature phase"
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
[[ -f "$tmp/.runtime/gate-loop/T10-cleanup/events.jsonl" ]] || fail "cleanup state dir missing"
[[ ! -e "$tmp/.runtime/gate-loop/T10-feature" ]] || fail "cleanup run wrote feature state dir"
grep -q '"role":"cleaner"' "$tmp/.runtime/gate-loop/T10-cleanup/events.jsonl" || fail "cleanup events missing cleaner"
grep -q '"role":"cleaner"' "$tmp/.runtime/gate-loop/T10/events.jsonl" || fail "legacy gate-watch mirror not updated for cleanup"
pass "notification: cleanup READY and merge-ready notify once each"

git worktree add -q -b feature/t10f "$tmp/.worktrees/t10f" main
out="$("$tmp/automation/workflow/gate-loop.sh" --worktree "$tmp/.worktrees/t10f" --gate T10 \
  --once --timeout 5 --no-notify 2>&1)"
grep -q '"role":"implementer"' "$tmp/.runtime/gate-loop/T10-feature/events.jsonl" || fail "feature T10 events missing implementer"
grep -q '"role":"cleaner"' "$tmp/.runtime/gate-loop/T10-cleanup/events.jsonl" || fail "cleanup T10 events missing cleaner"
if grep -q '"role":"cleaner"' "$tmp/.runtime/gate-loop/T10-feature/events.jsonl"; then fail "feature/cleanup T10 events share implementer file"; fi
if grep -q '"role":"implementer"' "$tmp/.runtime/gate-loop/T10-cleanup/events.jsonl"; then fail "feature/cleanup T10 events share cleaner file"; fi
t10_status="$(node "$tmp/automation/workflow/gate-supervisor.mjs" status --gate T10 --worktree "$tmp/.worktrees/chore-t10" --json)"
printf '%s' "$t10_status" | grep -q "T10-cleanup" || fail "supervisor status did not resolve cleanup state dir"
t10_events="$(node "$tmp/automation/workflow/gate-supervisor.mjs" events --gate T10 --worktree "$tmp/.worktrees/chore-t10" --json)"
printf '%s' "$t10_events" | grep -q '"role":"cleaner"' || fail "supervisor events did not read cleanup state dir"
pass "per-branch loop state separates feature and cleanup dirs"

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
  fail "detached gate loop did not reach a terminal state: $wait_out; status=$(cat "$tmp/.runtime/gate-loop/T3-feature/status.json" 2>/dev/null); log=$(cat "$tmp/.runtime/gate-loop/T3-feature/loop.log" 2>/dev/null)"
node -e "const s=JSON.parse(require('fs').readFileSync(process.argv[1],'utf8')); if(s.status!=='merge-ready') process.exit(1)"   "$tmp/.runtime/gate-loop/T3-feature/status.json" || fail "detached loop status is not merge-ready"
grep -q '"type":"role_start"' "$tmp/.runtime/gate-loop/T3-feature/events.jsonl" || fail "missing role_start event"
grep -q '"type":"merge_ready"' "$tmp/.runtime/gate-loop/T3-feature/events.jsonl" || fail "missing merge_ready event"
pass "detached supervisor start/wait/status/events"

# --- detached supervisor pauses for approval and resumes -------------------
git worktree add -q -b feature/t4 "$tmp/.worktrees/t4" main
detached_pending="$(node "$tmp/automation/workflow/approvals.mjs" request --gate T4 --role cleaner --question "Detached pause?")"
node "$tmp/automation/workflow/gate-supervisor.mjs" start --gate T4 --worktree "$tmp/.worktrees/t4"   --max-rounds 1 --timeout 5 --no-notify --json >/dev/null
node "$tmp/automation/workflow/gate-supervisor.mjs" wait --gate T4 --timeout 20 --json >/dev/null
node -e "const s=JSON.parse(require('fs').readFileSync(process.argv[1],'utf8')); if(s.status!=='awaiting-approval') process.exit(1)"   "$tmp/.runtime/gate-loop/T4-feature/status.json" || fail "detached loop did not pause awaiting approval"
node "$tmp/automation/workflow/approvals.mjs" answer --gate T4 --id "$detached_pending" --decision defer --by architect >/dev/null
node "$tmp/automation/workflow/gate-supervisor.mjs" resume --gate T4 --worktree "$tmp/.worktrees/t4"   --max-rounds 1 --timeout 5 --no-notify --json >/dev/null
node "$tmp/automation/workflow/gate-supervisor.mjs" wait --gate T4 --timeout 20 --json >/dev/null
node -e "const s=JSON.parse(require('fs').readFileSync(process.argv[1],'utf8')); if(s.status!=='merge-ready') process.exit(1)"   "$tmp/.runtime/gate-loop/T4-feature/status.json" || fail "resumed detached loop did not reach merge-ready"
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
  "$tmp/.runtime/gate-loop/T5-feature/status.json" || fail "loop did not report paused"
pass "detached supervisor pause at step boundary"

git worktree add -q -b feature/t6 "$tmp/.worktrees/t6" main
FAKE_SLEEP=20 node "$tmp/automation/workflow/gate-supervisor.mjs" start --gate T6 \
  --worktree "$tmp/.worktrees/t6" --max-rounds 1 --timeout 30 --no-notify --json >/dev/null
sleep 0.4
node "$tmp/automation/workflow/gate-supervisor.mjs" stop --gate T6 >/dev/null || fail "supervisor stop failed"
node "$tmp/automation/workflow/gate-supervisor.mjs" wait --gate T6 --timeout 10 --json >/dev/null \
  || fail "stopped loop did not reach a terminal state"
node -e "const s=JSON.parse(require('fs').readFileSync(process.argv[1],'utf8')); if(s.status==='merge-ready') process.exit(1)" \
  "$tmp/.runtime/gate-loop/T6-feature/status.json" || fail "stopped loop unexpectedly completed"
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

# --- D33-T2: role delta excludes main-side blobs --------------------------
git worktree add -q -b feature/t2scope "$tmp/.worktrees/t2scope" main
pre_scope="$(git -C "$tmp/.worktrees/t2scope" rev-parse HEAD)"
printf '\n<!-- main moves TASKS for D33-T2 -->\n' >> "$tmp/docs/engineering/TASKS.md"
git -C "$tmp" add docs/engineering/TASKS.md
git -C "$tmp" commit -q -m "main moves contract file (T2)"
git -C "$tmp/.worktrees/t2scope" merge -q --no-edit main
(cd "$tmp/.worktrees/t2scope" && "$tmp/automation/workflow/check-role-scope.sh" implementer "$pre_scope") >/dev/null 2>&1 || \
  fail "check-role-scope flagged a main-side contract commit after merge"
printf '\n<!-- role edit to TASKS -->\n' >> "$tmp/.worktrees/t2scope/docs/engineering/TASKS.md"
git -C "$tmp/.worktrees/t2scope" add docs/engineering/TASKS.md
git -C "$tmp/.worktrees/t2scope" commit -q -m "role edits contract"
if (cd "$tmp/.worktrees/t2scope" && "$tmp/automation/workflow/check-role-scope.sh" implementer "$pre_scope") >/dev/null 2>&1; then
  fail "check-role-scope did not flag a role edit to TASKS.md"
fi
pass "D33-T2 scope delta: main-side contract moved OK, role edit flagged"

# --- D33-T5: architect owns README, auditor may not ----------------------
git worktree add -q -b feature/readme "$tmp/.worktrees/readme" main
printf 'status row\n' > "$tmp/.worktrees/readme/README.md"
(cd "$tmp/.worktrees/readme" && "$tmp/automation/workflow/check-role-scope.sh" architect main) >/dev/null 2>&1 || \
  fail "architect should be allowed to write README.md"
if (cd "$tmp/.worktrees/readme" && "$tmp/automation/workflow/check-role-scope.sh" auditor main) >/dev/null 2>&1; then
  fail "auditor must not be allowed to write README.md"
fi
if (cd "$tmp/.worktrees/readme" && "$tmp/automation/workflow/check-role-scope.sh" implementer main) >/dev/null 2>&1; then
  fail "implementer must not be allowed to write README.md"
fi
pass "D33-T5 README ownership: architect allowed, auditor/implementer denied"

# --- D33-T1: conductor-side main sync ------------------------------------
git worktree add -q -b feature/t11 "$tmp/.worktrees/t11" main
printf 'branch work\n' > "$tmp/.worktrees/t11/branch-note.txt"
git -C "$tmp/.worktrees/t11" add branch-note.txt
git -C "$tmp/.worktrees/t11" commit -q -m "branch work before sync"
t11_head="$(git -C "$tmp/.worktrees/t11" rev-parse HEAD)"
printf '\n<!-- main moves TASKS for D33-T1 sync -->\n' >> "$tmp/docs/engineering/TASKS.md"
git -C "$tmp" add docs/engineering/TASKS.md
git -C "$tmp" commit -q -m "main moves contract file (T1 sync)"
if git -C "$tmp/.worktrees/t11" merge-base --is-ancestor main HEAD; then fail "T11 setup unexpectedly contains main"; fi
dry="$("$tmp/automation/workflow/gate-loop.sh" --worktree "$tmp/.worktrees/t11" --gate T11 --dry-run --no-notify 2>&1)"
printf '%s' "$dry" | grep -q "would sync main" || fail "dry-run did not report pending main sync: $dry"
[[ "$(git -C "$tmp/.worktrees/t11" rev-parse HEAD)" == "$t11_head" ]] || fail "dry-run touched the worktree"
if git -C "$tmp/.worktrees/t11" merge-base --is-ancestor main HEAD; then fail "dry-run merged main into the worktree"; fi
out="$("$tmp/automation/workflow/gate-loop.sh" --worktree "$tmp/.worktrees/t11" --gate T11 --once --timeout 5 --no-notify 2>&1)"
printf '%s' "$out" | grep -q "synced main" || fail "loop did not report conductor sync: $out"
git -C "$tmp/.worktrees/t11" merge-base --is-ancestor main HEAD || fail "loop did not sync main before the role"
grep -q "main moves TASKS for D33-T1 sync" "$tmp/.worktrees/t11/docs/engineering/TASKS.md" || fail "role tree missing main-side contract change"
t11_log="$(git -C "$tmp/.worktrees/t11" log --pretty=%s)"
printf '%s\n' "$t11_log" | grep -Fq "Merge branch 'main' into feature/t11 (conductor sync)" || \
  fail "sync commit missing from branch log"
grep -q '"type":"main_sync"' "$tmp/.runtime/gate-loop/T11-feature/events.jsonl" || fail "main_sync event missing"
[[ -f "$tmp/.worktrees/t11/src/impl.txt" ]] || fail "role did not run after main sync"
pass "D33-T1 sync before role (dry-run reports, sync commit in branch log, role runs)"

git worktree add -q -b feature/t12 "$tmp/.worktrees/t12" main
out12="$("$tmp/automation/workflow/gate-loop.sh" --worktree "$tmp/.worktrees/t12" --gate T12 --once --timeout 5 --no-notify 2>&1)"
if printf '%s' "$out12" | grep -q "synced main"; then fail "already-contained main should not trigger sync: $out12"; fi
t12_log="$(git -C "$tmp/.worktrees/t12" log --pretty=%s)"
if printf '%s\n' "$t12_log" | grep -Fq "conductor sync"; then fail "unexpected sync commit when main was already contained"; fi
pass "D33-T1 already-contained main is a no-op"

git worktree add -q -b feature/t13 "$tmp/.worktrees/t13" main
printf 'branch\n' > "$tmp/.worktrees/t13/conflict.txt"
git -C "$tmp/.worktrees/t13" add conflict.txt
git -C "$tmp/.worktrees/t13" commit -q -m "branch conflict change"
printf 'main\n' > "$tmp/conflict.txt"
git -C "$tmp" add conflict.txt
git -C "$tmp" commit -q -m "main conflict change"
set +e
conflict_out="$("$tmp/automation/workflow/gate-loop.sh" --worktree "$tmp/.worktrees/t13" --gate T13 --once --timeout 5 --no-notify 2>&1)"
conflict_rc=$?
set -e
[[ "$conflict_rc" == "1" ]] || fail "conflict should stop the loop blocked (exit 1, got $conflict_rc): $conflict_out"
printf '%s' "$conflict_out" | grep -qi "conflict\|BLOCKED" || fail "conflict output missing conflict/BLOCKED message: $conflict_out"
node -e "const s=JSON.parse(require('fs').readFileSync(process.argv[1],'utf8')); if(s.status!=='blocked'||!/conflict/i.test(s.message||'')) process.exit(1)" \
  "$tmp/.runtime/gate-loop/T13-feature/status.json" || fail "conflict did not write blocked status with git output"
grep -q '"type":"blocked"' "$tmp/.runtime/gate-loop/T13-feature/events.jsonl" || fail "conflict did not emit blocked event"
[[ -z "$(git -C "$tmp/.worktrees/t13" status --porcelain)" ]] || fail "conflict left the worktree dirty after abort"
pass "D33-T1 conflicting main stops the loop blocked with git output"

git worktree add -q -b feature/t14 "$tmp/.worktrees/t14" main
printf 'branch work\n' > "$tmp/.worktrees/t14/branch-note.txt"
git -C "$tmp/.worktrees/t14" add branch-note.txt
git -C "$tmp/.worktrees/t14" commit -q -m "branch work before dirty sync"
printf '\n<!-- main moves TASKS for D33-T1 dirty -->\n' >> "$tmp/docs/engineering/TASKS.md"
git -C "$tmp" add docs/engineering/TASKS.md
git -C "$tmp" commit -q -m "main moves contract file (T1 dirty)"
printf 'uncommitted\n' > "$tmp/.worktrees/t14/dirty.txt"
set +e
dirty_out="$("$tmp/automation/workflow/gate-loop.sh" --worktree "$tmp/.worktrees/t14" --gate T14 --once --timeout 5 --no-notify 2>&1)"
dirty_rc=$?
set -e
[[ "$dirty_rc" == "1" ]] || fail "dirty worktree should stop the loop blocked (exit 1, got $dirty_rc): $dirty_out"
node -e "const s=JSON.parse(require('fs').readFileSync(process.argv[1],'utf8')); if(s.status!=='blocked'||!/dirty/i.test(s.message||'')) process.exit(1)" \
  "$tmp/.runtime/gate-loop/T14-feature/status.json" || fail "dirty worktree did not write blocked status"
grep -q '"type":"blocked"' "$tmp/.runtime/gate-loop/T14-feature/events.jsonl" || fail "dirty worktree did not emit blocked event"
if git -C "$tmp/.worktrees/t14" merge-base --is-ancestor main HEAD; then fail "dirty worktree was synced anyway"; fi
pass "D33-T1 dirty worktree blocks the conductor before role"

# --- D33-T3: cleanup merge-gate uses cleanup-<gate> without a TASKS rename ---
cp "$tmp/docs/engineering/TASKS.md" "$tmp/.runtime/TASKS.t3.bak"
cat > "$tmp/docs/engineering/TASKS.md" <<'EOF'
# TASKS

Gate: D33
Worktree: .worktrees/chore-d33
Branch: chore/d33
Lifecycle: cleanup
EOF
git worktree add -q -b chore/d33 "$tmp/.worktrees/chore-d33" main
t3_head0="$(git -C "$tmp/.worktrees/chore-d33" rev-parse HEAD)"
cat > "$tmp/.worktrees/chore-d33/docs/engineering/AUDIT_REPORT.md" <<EOF
# Audit report

Gate: cleanup-D33
Commit: $t3_head0
Verdict: PASS
Ready for merge: yes
EOF
git -C "$tmp/.worktrees/chore-d33" add docs/engineering/AUDIT_REPORT.md
git -C "$tmp/.worktrees/chore-d33" commit -q -m "cleanup D33 audit"
t3_head="$(git -C "$tmp/.worktrees/chore-d33" rev-parse HEAD)"
missing_out="$("$tmp/automation/workflow/merge-gate.sh" --require-human-approval chore/d33 2>&1 || true)"
printf '%s' "$missing_out" | grep -q -- "--gate cleanup-D33" || \
  fail "merge-gate hint did not use cleanup-D33: $missing_out"
pending_cleanup="$(node "$tmp/automation/workflow/approvals.mjs" request --gate cleanup-D33 --role cleaner --question "Pending cleanup?") "
pending_cleanup="${pending_cleanup% }"
if "$tmp/automation/workflow/merge-gate.sh" --require-human-approval chore/d33 >/dev/null 2>&1; then
  fail "merge-gate did not block on a pending cleanup-D33 approval"
fi
node "$tmp/automation/workflow/approvals.mjs" answer --gate cleanup-D33 --id "$pending_cleanup" --decision defer --by architect >/dev/null
node "$tmp/automation/workflow/approvals.mjs" merge-approve --gate cleanup-D33 --branch chore/d33 --commit "$t3_head" --by human --note "cleanup test" >/dev/null
cleanup_mg="$("$tmp/automation/workflow/merge-gate.sh" --require-human-approval chore/d33 2>&1)" || \
  fail "merge-gate should accept cleanup-D33 while TASKS still says Gate: D33: $cleanup_mg"
printf '%s' "$cleanup_mg" | grep -q "OK for chore/d33" || fail "cleanup merge-gate did not report OK: $cleanup_mg"
printf '%s' "$cleanup_mg" | grep -q "gate: cleanup-D33" || fail "cleanup merge-gate gate line wrong: $cleanup_mg"
cat > "$tmp/.worktrees/chore-d33/docs/engineering/AUDIT_REPORT.md" <<EOF
# Audit report

Gate: cleanup-D32
Commit: $t3_head
Verdict: PASS
Ready for merge: yes
EOF
if stale_out="$("$tmp/automation/workflow/merge-gate.sh" chore/d33 2>&1)"; then
  fail "merge-gate accepted a foreign/stale cleanup report: $stale_out"
fi
printf '%s' "$stale_out" | grep -q "not the active gate" || fail "stale cleanup report failure message missing: $stale_out"
cp "$tmp/.runtime/TASKS.t3.bak" "$tmp/docs/engineering/TASKS.md"
rm -f "$tmp/.runtime/TASKS.t3.bak" "$tmp/.runtime/approvals/cleanup-D33.jsonl"
pass "D33-T3 cleanup merge-gate: cleanup-D33 report/approval OK while TASKS Gate: D33, stale report fails"

# --- D61-T1: cleanup allowance guard -------------------------------------
cp "$tmp/docs/engineering/TASKS.md" "$tmp/.runtime/TASKS.d61.bak"
mkdir -p "$tmp/src"
awk 'BEGIN { for (i = 1; i <= 50; i++) printf "value_%d = %d\n", i, i }' > "$tmp/src/cleanup.py"
printf 'line_one = 1\nline_two = 2\nline_three = 3\n' > "$tmp/src/other.py"
git -C "$tmp" add src/cleanup.py src/other.py
git -C "$tmp" commit -q -m "D61 cleanup base files"
cat > "$tmp/docs/engineering/TASKS.md" <<'EOF'
# TASKS

Gate: D61-cleanup
Worktree: .worktrees/d61
Branch: feature/d61
Lifecycle: implementing
CleanupAllowance: src/cleanup.py -- deletions/dedupe/rename only, <=40 changed lines, revert test per deletion
EOF
d61_wt="$tmp/.worktrees/d61"
git -C "$tmp" worktree add -q -b feature/d61 "$d61_wt" main
# (1) declared clean deletion: delete 2 lines from the declared cleanup file -> PASS.
awk 'NR <= 48' "$d61_wt/src/cleanup.py" > "$tmp/.runtime/d61.tmp" && mv "$tmp/.runtime/d61.tmp" "$d61_wt/src/cleanup.py"
(cd "$d61_wt" && "$tmp/automation/workflow/check-role-scope.sh" implementer main) >/dev/null 2>&1 || \
  fail "D61 cleanup guard rejected a declared clean deletion"
git -C "$d61_wt" checkout -- src/cleanup.py
# (2) undeclared deletion-only change -> FAIL.
awk 'NR <= 1' "$d61_wt/src/other.py" > "$tmp/.runtime/d61.tmp" && mv "$tmp/.runtime/d61.tmp" "$d61_wt/src/other.py"
if (cd "$d61_wt" && "$tmp/automation/workflow/check-role-scope.sh" implementer main) >/dev/null 2>&1; then
  fail "D61 cleanup guard accepted an undeclared deletion-only change"
fi
git -C "$d61_wt" checkout -- src/other.py
# (3) adding an executable line to the declared cleanup file -> FAIL.
printf 'added = 1\n' >> "$d61_wt/src/cleanup.py"
if (cd "$d61_wt" && "$tmp/automation/workflow/check-role-scope.sh" implementer main) >/dev/null 2>&1; then
  fail "D61 cleanup guard accepted an executable added line in a cleanup file"
fi
git -C "$d61_wt" checkout -- src/cleanup.py
# (4) deleting 45 lines from the declared cleanup file (>40 changed lines) -> FAIL.
awk 'NR <= 5' "$d61_wt/src/cleanup.py" > "$tmp/.runtime/d61.tmp" && mv "$tmp/.runtime/d61.tmp" "$d61_wt/src/cleanup.py"
if (cd "$d61_wt" && "$tmp/automation/workflow/check-role-scope.sh" implementer main) >/dev/null 2>&1; then
  fail "D61 cleanup guard accepted more than 40 changed lines"
fi
git -C "$d61_wt" checkout -- src/cleanup.py
cp "$tmp/.runtime/TASKS.d61.bak" "$tmp/docs/engineering/TASKS.md"
rm -f "$tmp/.runtime/TASKS.d61.bak" "$tmp/.runtime/d61.tmp"
git -C "$tmp" worktree remove --force "$d61_wt" 2>/dev/null || true
pass "D61-T1 cleanup allowance: declared deletion OK; undeclared, executable add, >40 lines rejected"

# --- D78-D7: report_is_current allows CLEANUP_ANSWERS.md delta --------
git worktree add -q -b chore/t15 "$tmp/.worktrees/chore-t15" main
t15_wt="$tmp/.worktrees/chore-t15"
mkdir -p "$t15_wt/src"
printf 'base\n' > "$t15_wt/src/base.txt"
git -C "$t15_wt" add src/base.txt
git -C "$t15_wt" commit -q -m "D7 base"
t15_base="$(git -C "$t15_wt" rev-parse HEAD)"
cat > "$t15_wt/docs/engineering/AUDIT_REPORT.md" <<EOF
# Audit report

Gate: cleanup-T15
Commit: $t15_base
Verdict: PASS
Ready for merge: yes
EOF
git -C "$t15_wt" add docs/engineering/AUDIT_REPORT.md
git -C "$t15_wt" commit -q -m "D7 cleanup audit"
cat > "$t15_wt/docs/engineering/CLEANUP_ANSWERS.md" <<'EOF'
# Cleanup answers

Gate: cleanup-T15
Verdict: READY
EOF
git -C "$t15_wt" add docs/engineering/CLEANUP_ANSWERS.md
git -C "$t15_wt" commit -q -m "D7 cleanup answers sha record"
d7_current="$($tmp/automation/workflow/gate-loop.sh --worktree "$t15_wt" --gate T15 --dry-run --no-notify 2>&1)"
printf '%s' "$d7_current" | grep -q "merge-ready" || \
  fail "D78-D7: CLEANUP_ANSWERS-only post-report delta should stay current: $d7_current"
printf 'substantive\n' > "$t15_wt/src/substantive.txt"
git -C "$t15_wt" add src/substantive.txt
git -C "$t15_wt" commit -q -m "D7 substantive change after report"
d7_stale="$($tmp/automation/workflow/gate-loop.sh --worktree "$t15_wt" --gate T15 --dry-run --no-notify 2>&1)"
if printf '%s' "$d7_stale" | grep -q "merge-ready"; then
  fail "D78-D7: substantive post-report delta should make the report stale: $d7_stale"
fi
printf '%s' "$d7_stale" | grep -q "dry-run would run role=" || \
  fail "D78-D7: stale report should fall through to a role run: $d7_stale"
pass "D78-D7 report_is_current allows CLEANUP_ANSWERS.md delta, rejects substantive delta"

# --- D85: sandbox-config template excludes ~/.pi/agent from allowWrite ----
d85_cfg_out="$(cd "$tmp" && node "$tmp/automation/workflow/sandbox-config.mjs" --allow-host extra.example.com)"
node -e '
const cfg = JSON.parse(process.argv[1]);
const allow = cfg.filesystem.allowWrite || [];
if (allow.includes("~/.pi/agent")) process.exit(1);
if (!allow.includes(".") || !allow.includes("/tmp")) process.exit(2);
' "$d85_cfg_out" || fail "D85 sandbox-config allowWrite must not include ~/.pi/agent"
pass "D85 sandbox-config allowWrite excludes ~/.pi/agent"

# --- D85: WorkflowWrite policies + role scope + merge-gate refusal --------
d85_scope_wt="$tmp/.worktrees/d85scope"
git worktree add -q -b feature/d85scope "$d85_scope_wt" main
cp "$tmp/docs/engineering/TASKS.md" "$tmp/.runtime/TASKS.d85.bak"
restore_d85_tasks() { cp "$tmp/.runtime/TASKS.d85.bak" "$tmp/docs/engineering/TASKS.md"; }
set_d85_workflow_write() {
  awk -v extra="$1" 'BEGIN { done = 0 } /^Gate:/ && !done { print; if (extra != "") print extra; done = 1; next } { print }' \
    "$tmp/.runtime/TASKS.d85.bak" > "$tmp/docs/engineering/TASKS.md"
}
d85_policy="$d85_scope_wt/.pi/local-sandbox.json"

if [[ -n "$py_bin" ]]; then
  set_d85_workflow_write "WorkflowWrite: automation, .pi"
  for role in implementer cleaner auditor; do
    "$py_bin" "$repo_root/automation/workflow/prepare-worktree-sandbox.py" "$d85_scope_wt" "$role" >/dev/null || fail "D85 WorkflowWrite policy generation failed for $role"
    node -e '
const fs = require("fs");
const [file, role] = process.argv.slice(1);
const deny = JSON.parse(fs.readFileSync(file, "utf8")).filesystem.denyWrite || [];
if (role === "implementer" || role === "cleaner") {
  if (deny.includes("automation") || deny.includes(".pi")) process.exit(1);
} else if (role === "auditor") {
  if (!deny.includes("automation") || !deny.includes(".pi")) process.exit(2);
}
' "$d85_policy" "$role" || fail "D85 WorkflowWrite policy wrong for $role"
    rm -f "$d85_policy"
  done
  set_d85_workflow_write "WorkflowWrite: automation"
  for role in implementer cleaner; do
    "$py_bin" "$repo_root/automation/workflow/prepare-worktree-sandbox.py" "$d85_scope_wt" "$role" >/dev/null || fail "D85 partial WorkflowWrite policy generation failed for $role"
    node -e '
const fs = require("fs");
const deny = JSON.parse(fs.readFileSync(process.argv[1], "utf8")).filesystem.denyWrite || [];
if (deny.includes("automation")) process.exit(1);
if (!deny.includes(".pi")) process.exit(2);
' "$d85_policy" || fail "D85 partial WorkflowWrite policy should still deny .pi for $role"
    rm -f "$d85_policy"
  done
  restore_d85_tasks
  pass "D85 WorkflowWrite policy exception: implementer/cleaner allowed automation+.pi, auditor still denied; partial header keeps .pi denied"
fi

create_d85_scope_probes() {
  mkdir -p "$d85_scope_wt/automation/workflow" "$d85_scope_wt/.pi"
  printf 'probe\n' > "$d85_scope_wt/automation/workflow/d85-probe.txt"
  printf 'probe\n' > "$d85_scope_wt/.pi/d85-probe.txt"
}
remove_d85_scope_probes() {
  rm -f "$d85_scope_wt/automation/workflow/d85-probe.txt" "$d85_scope_wt/.pi/d85-probe.txt"
}

# No WorkflowWrite header: implementer and cleaner are rejected for automation/.pi edits.
create_d85_scope_probes
restore_d85_tasks
if (cd "$d85_scope_wt" && "$tmp/automation/workflow/check-role-scope.sh" implementer main) >/dev/null 2>&1; then
  remove_d85_scope_probes
  fail "D85 scope: implementer must be denied automation/.pi without WorkflowWrite"
fi
if (cd "$d85_scope_wt" && "$tmp/automation/workflow/check-role-scope.sh" cleaner main) >/dev/null 2>&1; then
  remove_d85_scope_probes
  fail "D85 scope: cleaner must be denied automation/.pi without WorkflowWrite"
fi
remove_d85_scope_probes
restore_d85_tasks

# Full WorkflowWrite header: implementer and cleaner may edit automation/.pi.
create_d85_scope_probes
set_d85_workflow_write "WorkflowWrite: automation, .pi"
(cd "$d85_scope_wt" && "$tmp/automation/workflow/check-role-scope.sh" implementer main) >/dev/null 2>&1 || {
  remove_d85_scope_probes
  restore_d85_tasks
  fail "D85 scope: implementer should be allowed automation/.pi with WorkflowWrite"
}
(cd "$d85_scope_wt" && "$tmp/automation/workflow/check-role-scope.sh" cleaner main) >/dev/null 2>&1 || {
  remove_d85_scope_probes
  restore_d85_tasks
  fail "D85 scope: cleaner should be allowed automation/.pi with WorkflowWrite"
}
if (cd "$d85_scope_wt" && "$tmp/automation/workflow/check-role-scope.sh" auditor main) >/dev/null 2>&1; then
  remove_d85_scope_probes
  restore_d85_tasks
  fail "D85 scope: auditor must stay denied .pi even with WorkflowWrite"
fi
remove_d85_scope_probes
restore_d85_tasks

# Partial header: .pi remains rejected.
create_d85_scope_probes
set_d85_workflow_write "WorkflowWrite: automation"
if (cd "$d85_scope_wt" && "$tmp/automation/workflow/check-role-scope.sh" implementer main) >/dev/null 2>&1; then
  remove_d85_scope_probes
  restore_d85_tasks
  fail "D85 scope: implementer must still be denied .pi with only automation declared"
fi
if (cd "$d85_scope_wt" && "$tmp/automation/workflow/check-role-scope.sh" cleaner main) >/dev/null 2>&1; then
  remove_d85_scope_probes
  restore_d85_tasks
  fail "D85 scope: cleaner must still be denied .pi with only automation declared"
fi
remove_d85_scope_probes
restore_d85_tasks
pass "D85 role scope: automation/.pi denied without WorkflowWrite, allowed with it, .pi still denied with partial header"

# merge-gate refuses branch deltas touching automation/.pi unless WorkflowWrite covers them.
d85_mg_wt="$tmp/.worktrees/d85mg"
git worktree add -q -b feature/d85mg "$d85_mg_wt" main
mkdir -p "$d85_mg_wt/automation/workflow" "$d85_mg_wt/.pi"
printf 'mg automation\n' > "$d85_mg_wt/automation/workflow/d85-mg.txt"
printf 'mg pi\n' > "$d85_mg_wt/.pi/d85-mg.txt"
git -C "$d85_mg_wt" add automation/workflow/d85-mg.txt .pi/d85-mg.txt
git -C "$d85_mg_wt" commit -q -m "D85 workflow branch delta"
d85_mg_commit="$(git -C "$d85_mg_wt" rev-parse HEAD)"
cat > "$d85_mg_wt/docs/engineering/AUDIT_REPORT.md" <<EOF
# Audit report

Gate: D85MG
Commit: $d85_mg_commit
Verdict: PASS
Ready for merge: yes
EOF
git -C "$d85_mg_wt" add docs/engineering/AUDIT_REPORT.md
git -C "$d85_mg_wt" commit -q -m "D85 merge-gate audit report"

set_d85_mg_tasks() {
  {
    printf '# TASKS\n\nGate: D85MG\nWorktree: .worktrees/d85mg\nBranch: feature/d85mg\nLifecycle: implementing\n'
    if [[ -n "${1:-}" ]]; then printf '%s\n' "$1"; fi
  } > "$tmp/docs/engineering/TASKS.md"
}

set_d85_mg_tasks ""
if "$tmp/automation/workflow/merge-gate.sh" feature/d85mg >"$tmp/.runtime/d85-mg.out" 2>&1; then
  restore_d85_tasks
  fail "D85 merge-gate: branch touching automation/.pi without WorkflowWrite should fail"
fi
grep -q "WorkflowWrite" "$tmp/.runtime/d85-mg.out" || {
  restore_d85_tasks
  fail "D85 merge-gate: refusal message did not mention WorkflowWrite: $(cat "$tmp/.runtime/d85-mg.out")"
}
set_d85_mg_tasks "WorkflowWrite: automation"
if "$tmp/automation/workflow/merge-gate.sh" feature/d85mg >"$tmp/.runtime/d85-mg.out" 2>&1; then
  restore_d85_tasks
  fail "D85 merge-gate: partial WorkflowWrite should fail for .pi delta"
fi
grep -q "WorkflowWrite" "$tmp/.runtime/d85-mg.out" || {
  restore_d85_tasks
  fail "D85 merge-gate: partial refusal message did not mention WorkflowWrite: $(cat "$tmp/.runtime/d85-mg.out")"
}
set_d85_mg_tasks "WorkflowWrite: automation, .pi"
d85_mg_ok="$("$tmp/automation/workflow/merge-gate.sh" feature/d85mg 2>&1)" || {
  restore_d85_tasks
  fail "D85 merge-gate: full WorkflowWrite should pass: $d85_mg_ok"
}
printf '%s' "$d85_mg_ok" | grep -q "OK for feature/d85mg" || {
  restore_d85_tasks
  fail "D85 merge-gate: unexpected pass output: $d85_mg_ok"
}
restore_d85_tasks
rm -f "$tmp/.runtime/d85-mg.out"
pass "D85 merge-gate refuses undeclared automation/.pi branch delta and passes with WorkflowWrite"

# --- D85: approvals.mjs answer requires explicit --by ----------------------
d85_by_id="$(node "$tmp/automation/workflow/approvals.mjs" request --gate D85BY --role cleaner --question "By test?")"
if env -u PI_ROLE node "$tmp/automation/workflow/approvals.mjs" answer --gate D85BY --id "$d85_by_id" --decision keep >/dev/null 2>&1; then
  fail "D85 approvals: answer without --by or PI_ROLE should fail"
fi
if node "$tmp/automation/workflow/approvals.mjs" answer --gate D85BY --id "$d85_by_id" --decision keep --by cleaner >/dev/null 2>&1; then
  fail "D85 approvals: --by cleaner should fail"
fi
env PI_ROLE=architect node "$tmp/automation/workflow/approvals.mjs" answer --gate D85BY --id "$d85_by_id" --decision keep --note "role env" >/dev/null || \
  fail "D85 approvals: PI_ROLE=architect should succeed"
rm -f "$tmp/.runtime/approvals/D85BY.jsonl"
pass "D85 approvals answer: missing --by fails, non-architect fails, PI_ROLE=architect succeeds"

# --- D85: persisted remediation rounds/steps cap across resume ------------
d85_cap_wt="$tmp/.worktrees/d85cap"
git worktree add -q -b feature/d85cap "$d85_cap_wt" main
: > "$tmp/.runtime/fake-role-log"
set +e
d85_cap_out1="$(FAKE_AUDIT_VERDICT=FAIL "$tmp/automation/workflow/gate-loop.sh" --worktree "$d85_cap_wt" --gate D85CAP --max-rounds 1 --max-steps 3 --timeout 5 --no-notify 2>&1)"
d85_cap_rc1=$?
set -e
[[ "$d85_cap_rc1" == "1" ]] || fail "D85 cap: first run should stop at max-steps (rc=$d85_cap_rc1): $d85_cap_out1"
node -e '
const fs = require("fs");
const s = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
if (s.remediation_rounds !== 1 || s.steps !== 3) process.exit(1);
' "$tmp/.runtime/gate-loop/D85CAP-feature/status.json" || fail "D85 cap: first run did not persist remediation_rounds=1 steps=3: $(cat "$tmp/.runtime/gate-loop/D85CAP-feature/status.json" 2>/dev/null)"
set +e
d85_cap_out2="$(FAKE_AUDIT_VERDICT=FAIL "$tmp/automation/workflow/gate-loop.sh" --worktree "$d85_cap_wt" --gate D85CAP --max-rounds 1 --timeout 5 --no-notify 2>&1)"
d85_cap_rc2=$?
set -e
[[ "$d85_cap_rc2" == "1" ]] || fail "D85 cap: resume should stop at max-rounds (rc=$d85_cap_rc2): $d85_cap_out2"
node -e '
const fs = require("fs");
const s = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
if (s.status !== "max-rounds" || s.remediation_rounds !== 1) process.exit(1);
' "$tmp/.runtime/gate-loop/D85CAP-feature/status.json" || fail "D85 cap: resume did not stop at max-rounds with remediation_rounds=1: $(cat "$tmp/.runtime/gate-loop/D85CAP-feature/status.json" 2>/dev/null)"
[[ "$(grep -c '^implementer/implement$' "$tmp/.runtime/fake-role-log" || true)" == "1" ]] || fail "D85 cap: expected one implementer/implement run: $(cat "$tmp/.runtime/fake-role-log")"
[[ "$(grep -c '^implementer/remediate$' "$tmp/.runtime/fake-role-log" || true)" == "1" ]] || fail "D85 cap: resume ran another remediation: $(cat "$tmp/.runtime/fake-role-log")"
pass "D85 persisted remediation cap: remediation_rounds/steps survive resume and --max-rounds trips without another remediation"

# gate-state set --reset clears counters unless passed explicitly; --exit-code maps to exitCode.
d85_gs_dir="$tmp/.runtime/gate-state-d85"
node "$tmp/automation/workflow/gate-state.mjs" set --state-dir "$d85_gs_dir" --gate G1 --status running --remediation-rounds 2 --steps 4 --exit-code 7 || fail "D85 gate-state set counters failed"
node -e '
const fs = require("fs");
const s = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
if (s.remediation_rounds !== 2 || s.steps !== 4 || s.exitCode !== 7) process.exit(1);
' "$d85_gs_dir/status.json" || fail "D85 gate-state did not persist counters/exitCode"
node "$tmp/automation/workflow/gate-state.mjs" set --state-dir "$d85_gs_dir" --reset --gate G1 --status starting || fail "D85 gate-state reset failed"
node -e '
const fs = require("fs");
const s = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
if ("remediation_rounds" in s || "steps" in s) process.exit(1);
' "$d85_gs_dir/status.json" || fail "D85 gate-state --reset did not clear counters"
node "$tmp/automation/workflow/gate-state.mjs" set --state-dir "$d85_gs_dir" --reset --gate G1 --status starting --remediation-rounds 1 --steps 3 || fail "D85 gate-state reset with counters failed"
node -e '
const fs = require("fs");
const s = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
if (s.remediation_rounds !== 1 || s.steps !== 3) process.exit(1);
' "$d85_gs_dir/status.json" || fail "D85 gate-state --reset should keep explicitly passed counters"
node "$tmp/automation/workflow/gate-state.mjs" set --state-dir "$d85_gs_dir" --gate G1 --remediation_rounds 5 || fail "D85 gate-state snake alias failed"
node -e '
const fs = require("fs");
const s = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
if (s.remediation_rounds !== 5) process.exit(1);
' "$d85_gs_dir/status.json" || fail "D85 gate-state snake alias not persisted"
pass "D85 gate-state: persists counters/exitCode, --reset clears counters (explicit values kept), snake alias works"

# A new gate id starts counters at zero even in a reused state dir.
d85_new_wt="$tmp/.worktrees/d85new"
git worktree add -q -b feature/d85new "$d85_new_wt" main
mkdir -p "$tmp/.runtime/gate-loop/D85NEW-feature"
printf '{"gate":"OLDGATE","remediation_rounds":5,"steps":9}\n' > "$tmp/.runtime/gate-loop/D85NEW-feature/status.json"
"$tmp/automation/workflow/gate-loop.sh" --worktree "$d85_new_wt" --gate D85NEW --dry-run --no-notify >/dev/null 2>&1 || fail "D85 new gate dry-run failed"
node -e '
const fs = require("fs");
const s = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
if (s.gate !== "D85NEW" || s.remediation_rounds !== 0 || s.steps !== 0) process.exit(1);
' "$tmp/.runtime/gate-loop/D85NEW-feature/status.json" || fail "D85 new gate id did not start counters at 0: $(cat "$tmp/.runtime/gate-loop/D85NEW-feature/status.json")"
pass "D85 new gate id starts persisted counters at 0"

# --- D85: shared gate-key sanitiser + real worktree phase -----------------
d85_space_wt="$tmp/.worktrees/d85space"
git worktree add -q -b feature/d85space "$d85_space_wt" main
cat > "$tmp/docs/engineering/TASKS.md" <<'EOF'
# TASKS

Gate: G 9(x)
Worktree: .worktrees/d85space
Branch: feature/d85space
Lifecycle: implementing
EOF
d85_space_out="$("$tmp/automation/workflow/gate-loop.sh" --worktree "$d85_space_wt" --dry-run --no-notify 2>&1)" || fail "D85 space gate dry-run failed: $d85_space_out"
printf '%s' "$d85_space_out" | grep -q "dry-run would run role=implementer" || fail "D85 space gate dry-run unexpected output: $d85_space_out"
[[ -f "$tmp/.runtime/gate-loop/G_9_x_-feature/status.json" ]] || fail "D85 space gate did not write G_9_x_-feature state dir"
d85_space_status="$(node "$tmp/automation/workflow/gate-supervisor.mjs" status --json)"
node -e '
const data = JSON.parse(process.argv[1]);
const norm = (p) => p.replace(/\\/g, "/");
if (!norm(data.stateDir).endsWith("/.runtime/gate-loop/G_9_x_-feature")) process.exit(1);
if (!data.status || data.status.gate !== "G 9(x)") process.exit(2);
' "$d85_space_status" || fail "D85 space gate supervisor resolved another state dir: $d85_space_status"
restore_d85_tasks
pass "D85 gate-key: gate id G 9(x) maps to the same G_9_x_-feature state dir in loop and supervisor"

# Stale Branch: header must not change the supervisor phase when the real worktree branch is known.
cat > "$tmp/docs/engineering/TASKS.md" <<'EOF'
# TASKS

Gate: T10
Worktree: .worktrees/chore-t10
Branch: feature/stale
Lifecycle: cleanup
EOF
d85_stale_status="$(node "$tmp/automation/workflow/gate-supervisor.mjs" status --gate T10 --json)"
node -e '
const data = JSON.parse(process.argv[1]);
const norm = (p) => p.replace(/\\/g, "/");
if (!norm(data.stateDir).endsWith("/.runtime/gate-loop/T10-cleanup")) process.exit(1);
' "$d85_stale_status" || fail "D85 stale Branch header changed supervisor phase: $d85_stale_status"
d85_stale_events="$(node "$tmp/automation/workflow/gate-supervisor.mjs" events --gate T10 --json)"
printf '%s' "$d85_stale_events" | grep -q '"role":"cleaner"' || fail "D85 stale Branch header events did not resolve cleanup state dir"
restore_d85_tasks
rm -f "$tmp/.runtime/TASKS.d85.bak"
pass "D85 real phase: stale Branch: header does not change the phase when the worktree branch is chore/*"

printf '\nAll workflow script tests passed.\n'
