# TASKS — active work contract

This file is the active work contract. The **architect** owns it and the **auditor** verifies it; the implementer must not edit it. If a requirement is wrong or impossible, say so in `docs/engineering/AUDIT_ANSWERS.md` and the architect will reconcile it. Ownership and the full loop are in [`docs/engineering/WORKFLOW.md`](WORKFLOW.md).

**Evidence format for every task:** claim + `file:line` + test name + the command you ran and its output. "Implemented" without a test that fails if the code is removed is not accepted. One commit per gate that contains the whole gate (code, tests, evidence, thesis); the README milestone/status row is written by the architect in housekeeping with the gate's merge record (D33-T5). History is in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md); do not append per-round narrative here.

Status: **all required gates accepted (M0–M9)**; submission artefact `v1.0-thesis`. P0-2 event injection (Round 31, `4386cac`). X2 (Round 41, merged `5b49a3e`); cleanup-X2 (`79374c5`); **D16** (Round 44, `99ef2b2`) — no measured repair-rate improvement; **D20** (Round 46, `a4c1d2a`) — classes classified, repeat gate wired, degeneracy not improved; **D21** (Round 48, `5e1d837`) — `rationale` advertised once, ambiguity moved not eliminated; **D25** (Round 49, `1bfdbb6`) — the instruments are now honest and they say **no run has ever changed the world**; **D23** (Round 51, `3ca01b5`) — accepted as an honestly reported **negative result**, **not merged** per A15 (`merge nothing`); **D27** (Round 52, merged `8610093`; cleanup-D27 Round 53, merged `ce06d95`); **D28** (Round 54, merged `96f0d29`; cleanup-D28 Round 55, merged `753f61a`); **D29** (Round 56, merged `da80ce7`; cleanup-D29 Round 57, merged `71d6ef2`) — A7 verified run `50518359301` 10/10; **D31** (Round 58, merged `05e2ed8`; cleanup-D31 Round 59, merged `a2e1f02`) — Seatbelt Unix-socket allowlist, macOS `DOCKER_HOST=unix://…`, relay retired; **D32** (Rounds 60–61, merged `fd5535e`; cleanup-D32 Round 62, merged `fae4efb`) — separator-portable socket assertions + TD-025 `unix://` strip; **A6 CI run `50524046958` was still 9/10 — `workflow-scripts (windows-latest)` fails at `bash automation/tests/test-workflow.sh` step 8 on a later, unidentified assertion → D33-T0**. D32's A6 was **closed by D33**: run `50527371115` on `f5dbe87` is **10/10 green** (Windows `workflow-scripts` included). **D33** (Rounds 63 PARTIAL → 64 FAIL precondition → 65 PASS, merged `f5dbe87`) — Windows `test-workflow.sh` fix; conductor-side `main` sync; role scope delta vs `main`; `merge-gate` accepts `cleanup-<gate>`; offline `make` caches + node-dep warm; README row → architect; headless approval wording; per-branch loop state. Full records in `archive/TASKS-HISTORY.md`. Optional post-submission extension: **X1**. **cleanup-D33** (Round 66, merged `3461482`) — docs-only cleanup, benchmark-neutral (TD-028 done). **No active gate** — **D30** (ship the D23 agency capability) is queued in `BACKLOG.md` for promotion. **D33 round labels:** `D33-R1`, `D33-R2`, … in `AUDIT_ANSWERS.md`; do not reuse the auditor's `Round N` namespace. No further feature gate is open; D30 (D23 agency capability) stays queued in `BACKLOG.md`.

Gate: cleanup-D33 (merged)
Worktree: none — merged at `3461482` and removed
Branch: chore/d33
Contract root: main (this file and BACKLOG.md)
Evidence root: main (CLEANUP_ANSWERS.md, TECH_DEBT.md, AUDIT_REPORT.md; the chore worktree was removed after merge)
Lifecycle: merged
Merge commit: 3461482
Closed: 2026-12-19 — cleanup-D33 accepted and merged; no active gate
Baseline: none — workflow/test-tooling gate; no product behaviour, benchmark or provider-arm change. D23's retained branch is untouched; D30 is queued in `BACKLOG.md`.

---

# D33 (active) — workflow ergonomics + remaining Windows `test-workflow.sh` fix

Owner decision 2026-12-19 ("Queue the workflow improvements as next gate"). The D29–D32 session hit
the same structural workflow mismatches repeatedly; this gate removes them, and finishes the one
Windows CI failure D32 could not diagnose (T0) so `main` returns to 10/10.

## Where this gate starts (measured in the D29–D32 session)

1. **D32 A6 still red (T0).** Run `50524046958` on `fd5535e`: 9/10; `workflow-scripts (windows-latest)`
   step 8 `bash automation/tests/test-workflow.sh` fails; steps 9–11 skipped. The earlier known
   failure (`FAIL  D31 allowUnixSockets override missing or not resolved`, line ~226 in the D31 block)
   is fixed by D32, so this is a **later** assertion in the same script. The architect cannot read the
   log bytes (GitHub redirects to `productionresultssa7.blob.core.windows.net`, proxy denies; check-run
   annotation only says exit code 1). Candidates: the D31 host-resolution tests
   (`test-workflow.sh` ~355-420: `d31_mac_default`/`d31_mac_override`/`d31_mac_context`/`d31_win`/
   `d31_wsl`, `preflight_unix` grep) and the D32 TD-025 block (`cfg_sock_plain`/`cfg_sock_unix` JSON
   strings passed as argv to `node -e`, which MSYS may path-convert). **Diagnose from real output
   first** (owner runs `bash automation/tests/test-workflow.sh` on Windows or pastes the `FAIL ...`
   line); do not guess-fix.
2. **TD-023 — "merge current `main`" vs `denyWrite` on contract files.** WORKFLOW requires implementer
   and cleaner to merge `main` before their final commit/audit; `prepare-worktree-sandbox.py:31-65`
   (`ROLE_DENY_WRITE`) denies writing `docs/engineering/TASKS.md`/`BACKLOG.md` for both. When `main`
   moved those files mid-gate the merge failed (`unable to unlink old ...: Operation not permitted`) →
   role `BLOCKED` → architect synced by hand. Occurrences: cleanup-D28, cleanup-D29, cleanup-D31; the
   D32 implementer worked around it with `git update-index --skip-worktree docs/engineering/TASKS.md`
   and left the on-disk contract stale (**TD-026**, cleared by the architect).
3. **TD-019 — `check-role-scope.sh` counts `main`'s own commits as role edits.** The loop calls
   `check-role-scope.sh <role> <pre-run-head>`; `check-role-scope.sh:58` takes
   `git merge-base "<base>" HEAD`, so a main-side contract commit merged into the branch appears in the
   delta. Hit in D27 and **twice** in D32 (`scope_violation` after `020ea4b` and after remediation
   `6d3e345`), both times `git diff main..HEAD -- docs/engineering/TASKS.md` empty.
4. **Cleanup gate-name dance.** The cleanup auditor writes `Gate: cleanup-<gate>`;
   `merge-gate.sh:69-75` requires the report gate to match TASKS.md's `Gate:`, so the architect renames
   `Gate: D28|D29|D31|D32` → `cleanup-…` before every cleanup merge (and then `gate_control`'s default
   gate id no longer finds the loop state dir). `gate-loop.sh:50-64` already accepts the `cleanup-`
   prefix for `CLEANUP_ANSWERS.md`; `merge-gate.sh` should mirror it.
5. **Roles cannot run the mechanical gate first try.** Bare `make audit/lint/typecheck` fail on the
   read-only `.runtime/cache` (`Could not acquire lock ... Operation not permitted`) so every role
   rediscovers `UV_CACHE_DIR=/tmp/...`; no `tsx`/`typebox`/`typescript` exists locally and the registry
   is denied (auditors fell back to temp copies with stubs); loopback-bind tests and the D31 kernel
   probe cannot run in the role Seatbelt (correctly CI-only, but WORKFLOW never says so).
6. **README status row has no owner with scope.** The preamble above puts "README status row updated in
   it" in the gate commit; `check-role-scope.sh:95-99` names only the auditor as a README writer;
   per-gate A5/A6 lists (D29, D32) exclude `README.md`; in practice the architect wrote every row in
   housekeeping.
7. **Headless approval queue offers `allow | deny` where `allow` is a no-op**
   (`local-sandbox/lib/headless-approvals.ts:8-11`: "The queue answer does not silently grant network
   access"). Five entries in the session, all answered `deny`.
8. **Loop state mixes feature and cleanup runs** (`.runtime/gate-loop/<gate>/` is one dir for both
   phases), which let `gate-watch` deliver an already-triaged `cleanup_result BLOCKED` after a resume.

## D33-T0. Finish the Windows `workflow-scripts` fix

**Confirmed failure (owner ran `bash automation/tests/test-workflow.sh` on Windows, 2026-12-19).**
After `PASS  role-specific sandbox policies`, `PASS  D32 socket suffix predicate portable across
POSIX and Windows paths`, `PASS  kernel-sandbox guard refuses unsandboxed runs and honors explicit
override`, it stops at:

```text
FAIL  sandbox-config unix:// form does not normalize identically to the plain path
Error: Process completed with exit code 1.
```

That is the D32/TD-025 block in `automation/tests/test-workflow.sh` (~lines 358-369): two
`sandbox-config.mjs` runs, `PI_SANDBOX_ALLOW_UNIX_SOCKETS="$tmp/d32-cfg.sock"` (plain) vs
`"unix://$tmp/d32-cfg.sock"` (unix form), compared with `JSON.stringify(a) !== JSON.stringify(b)`
(exit 2) before the suffix checks. **Mechanism (Git Bash/MSYS):** when bash launches native
`node.exe`, MSYS converts a POSIX-looking env value to a Windows path — the plain value
`/tmp/tmp.X/d32-cfg.sock` becomes `C:\Users\…\AppData\Local\Temp\tmp.X\d32-cfg.sock`, while
`unix:///tmp/tmp.X/d32-cfg.sock` is not recognised as a path list and reaches node verbatim, so after
`unix://` is stripped `expandUnixSocketPath()` resolves `/tmp/...` against the current drive
(`D:\tmp\…\d32-cfg.sock`). `sandbox-config.mjs`'s `unix://` strip (TD-025) works; the test's **exact
JSON equality** is what is not Windows-portable. The earlier D31 block and the D32 predicate test both
pass on this run — they are not the problem.

Fix the test, not the assertion's intent: compare what the contract actually promises — both forms
produce a list whose single entry has the `d32-cfg.sock` basename (separator-normalized), neither
entry contains `unix:` — instead of raw path equality across an MSYS conversion boundary (or pin the
env conversion with `MSYS2_ENV_CONV_EXCL`/`MSYS_NO_PATHCONV` for those two invocations if the
implementer prefers exact equality; state the choice). Then confirm
`bash automation/tests/test-workflow.sh` is green on ubuntu-latest, macos-latest **and**
windows-latest; record the diagnosis + the exact `FAIL ...` excerpt above in `AUDIT_ANSWERS.md`. Do not
weaken/skip an assertion, do not drop a CI step. If the real cause needs a file outside A8, stop and
report `BLOCKED` with the excerpt.

## D33-T1. Conductor-side `main` sync (kills the TD-023/TD-026 class)

`automation/workflow/gate-loop.sh` runs as the conductor (outside the role sandbox): before starting
any role step (`run-implementer`, `run-remediate`, `run-auditor`, `run-cleaner`,
`run-cleanup-remediate`, `run-cleanup-auditor`), if `main` is not an ancestor of the worktree HEAD,
run `git -C <workdir> merge main --no-edit -m "Merge branch 'main' into <branch> (conductor sync)"`.
- dirty worktree or a real merge conflict → write `blocked` state + `blocked` event with the git
  output, stop the loop (never resolve conflicts);
- emit one event per sync (e.g. `main_sync`);
- never run for the architect worktree (only the loop's recorded `workdir`);
- `--dry-run` must report the sync it would do without touching the tree.

Tests (`automation/tests/test-workflow.sh`, throwaway repo + fake role runner): main moves a contract
file → loop syncs before the role → the role's tree contains main and the role is not blocked; a
conflicting main commit → loop stops `blocked` with the conflict message; already-contained main → no
extra commit.

## D33-T2. Role delta against `main` (closes TD-019)

`automation/workflow/check-role-scope.sh`: exclude paths whose current blob equals `main`'s blob (the
same rule `merge-gate.sh` uses for post-audit deltas) so a main-side contract commit merged into the
branch is never counted as a role change — while a role edit to the same path is still flagged.
Keep the `ImplementerWrite:` allowance and untracked-file handling. Test: main moves `TASKS.md`, role
merges main → `OK`; role edits `TASKS.md` → flagged.

## D33-T3. `merge-gate.sh` accepts `cleanup-<gate>` for `chore/*` branches

When `TASKS.md Branch:` starts with `chore/`, the effective gate is `cleanup-<Gate:>`: use it for the
report-gate match (`AUDIT_REPORT.md` `Gate: cleanup-<gate>`), the pending-approval query
(`approvals.mjs pending --gate …`), the human-approval check (`merge-check --gate …`) and the printed
`merge-approve` hint. No `Gate:` header rename before cleanup merges. Test in `test-workflow.sh`:
`chore/*` branch + report `Gate: cleanup-D33` + approval bound to `cleanup-D33` → OK while TASKS.md
still says `Gate: D33`; a stale report from another gate still fails.

## D33-T4. Offline deps, writable caches, and the CI-only list

- `Makefile`: `audit`/`lint`/`typecheck` must work first try in a role sandbox — default
  `UV_CACHE_DIR`/`RUFF_CACHE_DIR`/`MYPY_CACHE_DIR` to a writable per-worktree path (e.g.
  `$(CURDIR)/.cache/...`) or fall back when `.runtime/cache` is read-only; keep honouring explicit
  overrides.
- `automation/workflow/worktree.sh`: warm the extension test deps from a shared cache if one exists
  (the set CI installs: `typescript@7.1.2 @types/node@26.6.12 typebox@1.3.27 tsx`) into the worktree's
  `node_modules`, non-fatal and offline-safe like the `.venv` warm (link/copy from
  `.runtime/node-toolchain` or an explicit env cache dir; print the one-time host command that fills
  it). Do not add a standing network allowlist.
- `docs/engineering/WORKFLOW.md`: one short "CI-only verifications" subsection — loopback-bind tests
  (`test-sandbox.ts` proxy suite), the nested-Seatbelt kernel probe, and Windows-only runner behaviour
  are verified by `workflow-scripts` in CI; a role that cannot run them on its host records the named
  skip and the exact error.

## D33-T5. One owner for the README status row

The **architect** owns the README milestone row (written in housekeeping with the gate's merge
record). Align: the preamble sentence above, `check-role-scope.sh` (architect may write `README.md`,
auditor may not), and the role prompts that mention it.

## D33-T6. Riders

- `local-sandbox/lib/headless-approvals.ts`: the queued option that cannot grant anything is renamed
  (e.g. `acknowledge` alongside `deny`) so the architect is not offered a no-op `allow`; keep the
  fail-closed behaviour and the queue schema/`approvals.mjs` compatibility.
- Per-branch loop state: `.runtime/gate-loop/<gate>-<feature|cleanup>` (or an equivalent suffix) so
  feature and cleanup runs do not share `events.jsonl`/`status.json`; keep `gate-supervisor.mjs status`
  / `events` and `gate-watch` working for both phases.

## Acceptance (binding)

| # | Requirement | Evidence |
|---|---|---|
| A1 | Windows failure diagnosed from real output and fixed | the failing `FAIL ...` line quoted in `AUDIT_ANSWERS.md` (this contract's "Confirmed failure" excerpt: `FAIL  sandbox-config unix:// form does not normalize identically to the plain path`); the TD-025 test fixed to be Windows-portable while keeping its intent; no assertion weakened, no block skipped on Windows, no CI step removed; the D31/D32 socket assertions still present and passing locally |
| A2 | Conductor-side `main` sync | T1 implemented in `gate-loop.sh`; `test-workflow.sh` cases: sync-before-role, conflict → `blocked`, already-contained → no-op, `--dry-run` reports without writing; a run in which the loop's own worktree was behind main shows the sync commit in the branch log |
| A3 | Scope delta excludes main-side blobs | T2 implemented in `check-role-scope.sh`; tests: main-side contract commit + role merge → `OK`; role edit of `TASKS.md` → flagged; `ImplementerWrite:` still honoured |
| A4 | Cleanup naming without a header rename | T3 implemented; tests: `chore/*` + `Gate: cleanup-D33` report + `cleanup-D33` approval → OK while TASKS says `Gate: D33`; foreign/stale report → fail; feature-branch behaviour unchanged |
| A5 | Mechanical gate runs first try offline | `make audit/lint/typecheck` succeed in a fresh worktree without env overrides (or with the documented default), `worktree.sh` offline warm is non-fatal and documented, WORKFLOW "CI-only verifications" present |
| A6 | README ownership aligned | preamble + `check-role-scope.sh` + prompts agree (architect owns the row); a scope test covers architect/auditor README handling |
| A7 | Riders | headless approval options updated with a test (`test-sandbox.ts` or `test-workflow.sh`); per-branch loop state implemented with `test-workflow.sh` coverage of feature vs cleanup state dirs |
| A8 | Scope | only `automation/workflow/**`, `automation/tests/{test-workflow.sh,test-sandbox.ts}`, `automation/runtime/**`, `Makefile`, `.pi/extensions/local-sandbox/lib/headless-approvals.ts`, `.pi/prompts/**`, `.pi/roles/**`, `docs/engineering/WORKFLOW.md`, `docs/engineering/AUDIT_ANSWERS.md`; **no** `src/**`, `tests/**`, `benchmarks/**`, `world/**`, `docs/thesis/**`, DOCX, `TASKS.md`/`BACKLOG.md`, CI step removal or warning/shellcheck/ruff/mypy weakening; benchmark stamps remain valid without a re-stamp |
| A9 | Post-merge CI verification | after the merge push, **all 10** GitHub Actions jobs on `main` (ubuntu/macos/**windows** `workflow-scripts` included) conclude success; the architect records the run id/URL in the merge record — this also closes D32's outstanding A6 (any red job = remediation, not a pass) |

**BLOCKED, not FAIL, when:** the Windows runner cannot be reproduced locally (it cannot — the
implementer runs macOS/Linux) and the owner cannot paste the failing line; record the exact limitation
and leave the committed test/CI run as the verifier. Loopback-bind and kernel-probe checks stay
CI-only per T4.

## Evidence format (binding for D33)

```text
claim
file:line
test name
command + output
```

Plus the Windows `FAIL ...` excerpt (A1), and for A2/A3/A4 the `test-workflow.sh` case names and their
output.

## Out of scope (explicit)

- D30 agency work, `feature/d23-settleable-debt`, D26 sampling probe, TD-017, TD-018, TD-019/TD-023
  (closed by T2/T1), TD-022 (`gate-watch.ts:178`), TD-024/TD-025 (done), TD-026 (closed by T1).
- No change to gate verdict semantics, to what counts as PASS/FAIL, or to the merge-authority rules;
  no widening of the sandbox allowlist; no product behaviour, benchmark, thesis or DOCX change.
- Optional follow-up parked as **TD-027** in `BACKLOG.md`: a generic dead-reference check in
  `tools/audit_repo.py` (do not implement it here).

## Definition of done

A1–A9 hold; a role that merges a moved `main` never blocks or false-flags; cleanup merges need no
`Gate:` header rename; `make` works first try offline in a worktree; `test-workflow.sh` passes on all
three OSes; CI on `main` is **10/10 green** after the merge push (run id/URL recorded); the auditor's
PASS is the only thing that closes D33.

---

## D33 acceptance and merge record (architect, Rounds 63–65)

**Auditor verdict.** Round 63 on `d097b89`: **PARTIAL** — A1–A5, A7, A8 PASS; A6 blocked on the
architect-owned `TASKS.md` preamble (README row ownership) which the implementer cannot edit. Architect
reconciled the preamble on `main` (`24826f4`). Round 64 on `7a173b9`: **FAIL** only on the
`--require-main` precondition (`main` had moved to `24826f4`; the conductor-side sync from D33-T1 is
not yet in the running loop's code). Architect synced `main` into the branch (`3b3ce05`), remediation
`0843e3d` → Round 65 at `0843e3df9d8cbec1a3f4a77b771287db2a61b78c`: **PASS**, `Ready for merge: yes`,
`Waiver: none`; branch tip `6be4161` adds only `AUDIT_REPORT.md`.

**Human approval.** `approvals.mjs merge-approve` record `M-mxuscq47-870d`, approved by **human**,
bound to `feature/d33-workflow-ergonomics@6be4161d5049f269a8e147372625411b01023fc6` ("y, and are there
any fixes for the stale replaying notifications?"); `merge-gate.sh --require-human-approval` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `f5dbe877c39ba6c2b2f6a7fe87028066871018ac`
(`--no-ff` of `feature/d33-workflow-ergonomics` into `main`), pushed (`origin/main` `24826f4..f5dbe87`).

```text
$ git rev-parse HEAD^{tree} feature/d33-workflow-ergonomics^{tree}
3ac0b1e3e50907faec445cdd431daf03abe7f227  (merge tree == audited branch tree)
3ac0b1e3e50907faec445cdd431daf03abe7f227
$ git diff --stat 0843e3d..f5dbe87
docs/engineering/AUDIT_REPORT.md | 162 +++++-----  (audit artefact only)
$ .venv/bin/python tools/audit_repo.py
audit: 0 fail, 0 warn, 8 info
```

**What shipped.** `gate-loop.sh` conductor-side `main` sync before each role (`sync_main_before_role`:
no-op/blocked-conflict/`--dry-run`/`main_sync` event); `check-role-scope.sh` excludes paths whose blob
equals `main`'s (TD-019); `merge-gate.sh` derives `effective_gate=cleanup-<Gate:>` for `chore/*`
branches (no `Gate:` rename); `Makefile` writable per-worktree cache defaults + `worktree.sh`
offline-safe node-dep warm + WORKFLOW "CI-only verifications"; README milestone/status row owned by
the architect (preamble + `check-role-scope.sh` + prompts + WORKFLOW); headless approvals emit
`["acknowledge","deny"]`; per-branch loop state dirs; `test-workflow.sh` TD-025 assertion made
Windows-portable (D33-T0) so the Windows job passes. No product/benchmark/DOCX/CI change.

**A9 post-merge CI check (VERIFIED — 10/10).** GitHub Actions run **`50527371115`** on `f5dbe87`
(<https://github.com/xoetek/socius-engine/actions/runs/50527371115>) — **10/10 jobs success**: `lint`,
`unit`, `typecheck`, `shellcheck`, `audit`, `integration`, `concurrency`, and `workflow-scripts` on
`ubuntu-latest`, `macos-latest` and **`windows-latest`**. This also closes D32's outstanding A6.

**Post-merge cleanup.** `feature/d33-workflow-ergonomics` worktree and branch removed; cleanup
worktree `chore-d33` (branch `chore/d33`) created. D23's unmerged branch retained.

---

## cleanup-D33 acceptance and merge record (architect, cleanup Round 66)

**Auditor verdict.** `AUDIT_REPORT.md` Round 66 (`Gate: cleanup-D33`), audited commit
`866456e48eacc60db6f330e64ea7cdf51db0eb46` (cleanup commit `afd6e2a`), branch tip
`e6b374cfc8f86c5241c5f7fcbed3fccef4be1512` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Benchmark: neutral — no re-stamp`, `Waiver: none`. No remediation required.
Branch based at `3334bf4` = current `main`; clean; `contains main=yes`.

**Cleanup scope.** Text/docs only: **TD-028 (done)** — `.pi/agents/impl-docs.md:19` (README row is
architect-owned), `.pi/roles/auditor.md:67-69` (removes the stale "two `FAIL link` entries" claim;
describes the real DOCX checkout-mtime WARN + shallow-clone bench-stamp caveat),
`automation/workflow/merge-gate.sh:114-115` (**comment-only**, executable bytes identical), plus
`docs/engineering/TECH_DEBT.md` (TD-028 done + cleanup-D33 review) and `CLEANUP_ANSWERS.md`
(`Verdict: READY`, `Benchmark: neutral`, `Waiver: none`). No `src/**`, `tests/**`, extensions, CI,
benchmark, thesis or DOCX change; stamps valid, no re-stamp. Architect fixed the one stale phrase
outside cleaner scope (`docs/engineering/BACKLOG.md` "README wording (auditor-owned)" → architect).

**Human approval.** `approvals.mjs merge-approve` record `M-mxusn478-80d1`, approved by **human**,
bound to `cleanup-D33` / `chore/d33@e6b374cfc8f86c5241c5f7fcbed3fccef4be1512` ("y");
`merge-gate.sh --require-human-approval` -> `OK`. **No `Gate:` header rename was needed** — D33-T3's
`effective_gate=cleanup-<Gate:>` for `chore/*` branches worked on the first cleanup merge.

**Merge record (no post-merge audit).** Merge commit `34614824d2aebc16177058b1ebab808ad4eaf22d`
(`--no-ff` of `chore/d33` into `main`), pushed (`origin/main` `3334bf4..3461482`).

```text
$ git rev-parse HEAD^{tree} chore/d33^{tree}
2e52be2ea01da8241f98f390402a99cc981dd498  (merge tree == branch tree)
2e52be2ea01da8241f98f390402a99cc981dd498
$ git diff --stat chore/d33..3461482
(empty — no main-side delta during the cleanup)
$ .venv/bin/python tools/audit_repo.py
audit: 0 fail, 0 warn, 8 info
```

**Post-merge.** `.worktrees/chore-d33` removed; branch `chore/d33` merged and deleted. D33 +
cleanup-D33 closed; **no active gate**. D30 (D23 agency capability) is queued in `BACKLOG.md` for
promotion; TD-029 (gate-watch residuals: re-validate before `sendMessage`, debounce idle, mark seen on
approvals-file change) is a candidate awaiting owner decision.

---

## Gate history index

Full text (acceptance and merge records, D32/cleanup-D32, D31/cleanup-D31, D29/cleanup-D29,
D28/cleanup-D28, D27/cleanup-D27, D23, D25, D21, D20, D16, the X2/X1 gates, M9–M4) is in
[`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). This table is the index; it is not a contract.

| Gate | Verdict round | Outcome | Where |
|---|---|---|---|
| M4 inference client (API-only) | Round 10 | accepted | archive |
| M5 turn pipeline, S2 endpoint | Round 13 | accepted | archive |
| M6 activation, batching, scale, CI | Round 16 | accepted | archive |
| M7 replay, view, 50-tick evidence | Round 18 | accepted | archive |
| M8 consistency checker, baselines, matrix | Round 23 | accepted | archive |
| M9 submission readiness | Round 25 | accepted | archive |
| X1 external provider pilot | Round 26 | delivered post-submission; archived | archive |
| X2 narrator + repair A/B | Rounds 30–41 | accepted; merged `5b49a3e` | archive |
| cleanup-X2 | cleanup audits 1–2 | accepted; merged `79374c5` | archive |
| D16 decision-envelope normalisation | Round 44 | accepted; merged `99ef2b2` — no measured improvement | archive |
| D20 technical soundness | Round 46 | accepted; merged `a4c1d2a` — classes classified, degeneracy not improved | archive |
| D21 prompt-contract clarity | Round 48 | accepted; merged `5e1d837` — mechanism confirmed, ambiguity moved | archive |
| D25 measurement honesty | Round 49 | accepted; merged `1bfdbb6` — **no run ever changed the world**; A13 review gap | archive |
| D23 settleable debt | Round 51 | accepted as **negative result; not merged** (A15 `merge nothing`) | archive |
| D27 benchmark/test runtime | Round 52 | accepted; merged `8610093` — one-row bench 5.2 s, re-stamp 8.8 min, 0 diffs | archive |
| cleanup-D27 | cleanup Round 53 | accepted; merged `ce06d95` — docs-only, benchmark-neutral | archive |
| D28 CI green + notification hygiene | Round 54 | accepted; merged `96f0d29` — CI 9/10 (Windows `expand` test) | archive |
| cleanup-D28 | cleanup Round 55 | accepted; merged `753f61a` — docs-only, benchmark-neutral | archive |
| D29 CI Windows green + gate-watch hardening | Round 56 | accepted; merged `da80ce7` — A7 verified run `50518359301` 10/10 | archive |
| cleanup-D29 | cleanup Round 57 | accepted; merged `71d6ef2` — docs-only, benchmark-neutral | archive |
| D31 Docker socket without the TCP relay | Round 58 | accepted; merged `05e2ed8` — A8 RED run `50521434284` 9/10 (Windows `test-workflow.sh`) | archive |
| cleanup-D31 | cleanup Round 59 | accepted; merged `a2e1f02` — docs-only, benchmark-neutral | archive |
| D32 D31 A8 remediation | Rounds 60–61 | accepted; merged `fd5535e` — socket assertions + TD-025; A6 RED again (run `50524046958` 9/10, Windows step 8) | archive |
| cleanup-D32 | cleanup Round 62 | accepted; merged `fae4efb` — docs-only (TD-024/TD-025 done), benchmark-neutral | archive |
| D33 workflow ergonomics + Windows `test-workflow.sh` fix | Rounds 63/64/65 | accepted; merged `f5dbe87` — conductor sync, scope delta, cleanup naming, offline caches, README owner, riders; **A9 10/10 green** run `50527371115` (closes D32 A6) | archive |
| cleanup-D33 | cleanup Round 66 | accepted; merged `3461482` — docs-only (TD-028 done), benchmark-neutral | archive |

Round numbers are not contiguous and the archive is not a substitute for `AUDIT_REPORT.md`; when they
disagree, the audit log wins.
