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

repo_root="$(cd "$(dirname "$(printf '%s' "$0" | tr '\\' '/')")/.." && pwd -P)"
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
mkdir -p scripts docs/engineering .pi/prompts .pi/roles .runtime

for f in _common.sh approvals.mjs notify.mjs check-role-scope.sh gate-loop.sh merge-gate.sh; do
  cp "$repo_root/scripts/$f" "$tmp/scripts/$f"
done
cat > "$tmp/docs/engineering/TASKS.md" <<'EOF'
# TASKS

Gate: T1
Worktree: .worktrees/t1
Branch: feature/t1
Lifecycle: implementing
EOF

# Fake role runner: writes minimal evidence and commits in the worktree.
cat > "$tmp/scripts/run-role.sh" <<'FAKE'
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
root="$(cd "$(dirname "$0")/.." && pwd -P)"
mkdir -p "$root/.runtime"
printf '%s/%s\n' "$role" "$command" >> "$root/.runtime/fake-role-log"
cd "$workdir"
head="$(git rev-parse HEAD)"
case "$role:$command" in
  implementer:implement)
    mkdir -p src
    printf 'impl\n' > src/impl.txt
    cat > docs/engineering/AUDIT_ANSWERS.md <<EOF
# Audit answers

Status: READY_FOR_AUDIT
Round: T1-R1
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

Status: READY_FOR_AUDIT
Round: T1-R2
EOF
    git add -A
    git commit -q -m "fake remediate"
    ;;
  auditor:audit)
    if [[ ! -f "$root/.runtime/fake-audited" ]]; then
      cat > docs/engineering/AUDIT_REPORT.md <<EOF
# Audit report

Gate: T1
Commit: $head
Verdict: FAIL
Ready for merge: no
EOF
      touch "$root/.runtime/fake-audited"
    else
      cat > docs/engineering/AUDIT_REPORT.md <<EOF
# Audit report

Gate: T1
Commit: $head
Verdict: PASS
Ready for merge: yes
EOF
    fi
    git add docs/engineering/AUDIT_REPORT.md
    git commit -q -m "fake audit $head"
    ;;
  cleaner:cleanup)
    cat > docs/engineering/CLEANUP_ANSWERS.md <<EOF
# Cleanup answers

Verdict: READY
EOF
    git add -A
    git commit -q -m "fake cleanup"
    ;;
  auditor:audit-cleanup)
    cat > docs/engineering/AUDIT_REPORT.md <<EOF
# Audit report

Gate: cleanup-T1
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
chmod +x "$tmp/scripts/run-role.sh"
chmod +x "$tmp/scripts/gate-loop.sh" "$tmp/scripts/check-role-scope.sh" "$tmp/scripts/approvals.mjs" "$tmp/scripts/notify.mjs"

git add -A
git commit -q -m "seed workflow test repo"
mkdir -p "$tmp/.worktrees"
git worktree add -q -b feature/t1 "$tmp/.worktrees/t1" main

# --- notifier smoke -------------------------------------------------------
PI_NOTIFY=0 node "$tmp/scripts/notify.mjs" --title "test" --body "hello" || fail "notify CLI failed"
pass "notify CLI (disabled mode)"

# --- approval queue -------------------------------------------------------
id="$(node "$tmp/scripts/approvals.mjs" request --gate T1 --role cleaner \
  --question "Delete helper?" --options "keep,delete" --default keep --blocking)"
[[ -n "$id" ]] || fail "approval request returned no id"
node "$tmp/scripts/approvals.mjs" pending --gate T1 | grep -q "$id" || fail "pending missing request"
if node "$tmp/scripts/approvals.mjs" answer --gate T1 --id "$id" --decision keep --by implementer >/dev/null 2>&1; then
  fail "non-architect answer should be rejected"
fi
node "$tmp/scripts/approvals.mjs" answer --gate T1 --id "$id" --decision keep --by architect --note "test" >/dev/null
node "$tmp/scripts/approvals.mjs" get --gate T1 --id "$id" --json | grep -q '"status": "answered"' || fail "answer not recorded"
pass "approval queue request/pending/answer + architect guard"

# Pending approval pauses the conductor before any role runs.
pending_id="$(node "$tmp/scripts/approvals.mjs" request --gate T1 --role cleaner --question "Pause?")"
out="$("$tmp/scripts/gate-loop.sh" --worktree "$tmp/.worktrees/t1" --gate T1 --no-notify 2>&1)"
printf '%s' "$out" | grep -q "PAUSED" || fail "gate-loop did not pause for pending approval"
node "$tmp/scripts/approvals.mjs" answer --gate T1 --id "$pending_id" --decision defer --by architect >/dev/null
rm -f "$tmp/.runtime/approvals/T1.jsonl"
pass "gate-loop pauses on pending approval"

# --- feature gate: implement -> FAIL -> remediate -> PASS ---------------
out="$("$tmp/scripts/gate-loop.sh" --worktree "$tmp/.worktrees/t1" --gate T1 \
  --max-rounds 2 --timeout 5 --no-notify 2>&1)"
printf '%s' "$out" | grep -q "merge-ready" || fail "feature gate did not reach merge-ready: $out"
for expected in "implementer/implement" "auditor/audit" "implementer/remediate" "auditor/audit"; do
  grep -qx "$expected" "$tmp/.runtime/fake-role-log" || fail "missing role step $expected"
done
[[ "$(grep -c '^auditor/audit$' "$tmp/.runtime/fake-role-log")" == "2" ]] || fail "expected two auditor runs"
pass "feature gate loop (FAIL -> remediate -> PASS, stops at merge-ready)"

# --- merge-gate blocks on pending architect approval ---------------------
merge_pending="$(node "$tmp/scripts/approvals.mjs" request --gate T1 --role implementer --question "Approve merge?") "
merge_pending="${merge_pending% }"
if "$tmp/scripts/merge-gate.sh" feature/t1 >/dev/null 2>&1; then
  fail "merge-gate should block while an approval is pending"
fi
node "$tmp/scripts/approvals.mjs" answer --gate T1 --id "$merge_pending" --decision defer --by architect >/dev/null
rm -f "$tmp/.runtime/approvals/T1.jsonl"
mg_out="$("$tmp/scripts/merge-gate.sh" feature/t1 2>&1 || true)"
printf '%s' "$mg_out" | grep -q "OK for feature/t1" || fail "merge-gate should pass after approval queue is clear: $mg_out"
pass "merge-gate blocks on pending approval, passes after answer"

# --- cleanup gate: cleaner -> cleanup auditor ----------------------------
git worktree add -q -b chore/t1 "$tmp/.worktrees/chore-t1" main
out="$("$tmp/scripts/gate-loop.sh" --worktree "$tmp/.worktrees/chore-t1" --gate T1 \
  --max-rounds 2 --timeout 5 --no-notify 2>&1)"
printf '%s' "$out" | grep -q "merge-ready" || fail "cleanup gate did not reach merge-ready: $out"
grep -qx "cleaner/cleanup" "$tmp/.runtime/fake-role-log" || fail "missing cleaner/cleanup"
grep -qx "auditor/audit-cleanup" "$tmp/.runtime/fake-role-log" || fail "missing auditor/audit-cleanup"
pass "cleanup gate loop (cleaner -> cleanup audit, stops at merge-ready)"

# --- scope violation stops the loop --------------------------------------
git worktree add -q -b feature/t2 "$tmp/.worktrees/t2" main
set +e
out="$(FAKE_SCOPE_VIOLATION=1 "$tmp/scripts/gate-loop.sh" --worktree "$tmp/.worktrees/t2" --gate T2 \
  --max-rounds 1 --timeout 5 --no-notify 2>&1)"
rc=$?
set -e
[[ "$rc" == "1" ]] || fail "scope violation should exit 1 (got $rc)"
printf '%s' "$out" | grep -q "write-scope check failed" || fail "scope violation message missing: $out"
pass "role scope violation stops the conductor"

printf '\nAll workflow script tests passed.\n'
