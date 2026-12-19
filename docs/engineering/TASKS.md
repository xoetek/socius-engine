# TASKS — active work contract

This file is the active work contract. The **architect** owns it and the **auditor** verifies it; the implementer must not edit it. If a requirement is wrong or impossible, say so in `docs/engineering/AUDIT_ANSWERS.md` and the architect will reconcile it. Ownership and the full loop are in [`docs/engineering/WORKFLOW.md`](WORKFLOW.md).

**Evidence format for every task:** claim + `file:line` + test name + the command you ran and its output. "Implemented" without a test that fails if the code is removed is not accepted. One commit per gate that contains the whole gate (code, tests, evidence, thesis), README status row updated in it. History is in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md); do not append per-round narrative here.

Status: **all required gates accepted (M0–M9)**; submission artefact `v1.0-thesis`. P0-2 event injection (Round 31, `4386cac`). X2 (Round 41, merged `5b49a3e`); cleanup-X2 (`79374c5`); **D16** (Round 44, `99ef2b2`) — no measured repair-rate improvement; **D20** (Round 46, `a4c1d2a`) — classes classified, repeat gate wired, degeneracy not improved; **D21** (Round 48, `5e1d837`) — `rationale` advertised once, ambiguity moved not eliminated; **D25** (Round 49, `1bfdbb6`) — the instruments are now honest and they say **no run has ever changed the world**; **D23** (Round 51, `3ca01b5`) — accepted as an honestly reported **negative result**, **not merged** per A15 (`merge nothing`); **D27** (Round 52, merged `8610093`; cleanup-D27 Round 53, merged `ce06d95`); **D28** (Round 54, merged `96f0d29`; cleanup-D28 Round 55, merged `753f61a`) — CI Python 3.11 pin, script modes, extension-test deps, first notification dedupe; post-merge CI was 9/10, Windows `workflow-scripts` failure queued as D29. **D29** (Round 56, merged `da80ce7`; cleanup-D29 in progress) — Windows path test + gate-watch seen-marking/busy coalescing; post-merge CI run id pending (A7). Full records in `archive/TASKS-HISTORY.md`. Optional post-submission extension: **X1**. **Active gate: cleanup-D29 — docs/dead-code cleanup of D29.** **Next gate (owner decision 2026-12-19): D31 — Docker access without the TCP relay**, queued in `BACKLOG.md` ahead of D30. **D29 round labels:** `D29-R1`, `D29-R2`, … in `AUDIT_ANSWERS.md`; do not reuse the auditor's `Round N` namespace.

Gate: cleanup-D29
Worktree: .worktrees/chore-d29
Branch: chore/d29
Contract root: main (this file and BACKLOG.md)
Evidence root: .worktrees/chore-d29 (CLEANUP_ANSWERS.md, AUDIT_REPORT.md, TECH_DEBT.md)
Lifecycle: cleanup-audit
Baseline: none — CI-test/notification-tooling-only gate; no product behaviour, benchmark or provider-arm change. D23's retained branch is untouched; D30 and D31 are queued in `BACKLOG.md`.

---

# D29 (active) — CI Windows green + gate-watch delivery hardening

Two follow-ups discovered during D28: one remaining red CI job on `main`, and the residual
“duplicate-feel” gate-watch injection the human owner pointed out (D28 fixed historical replay on
gate rename and OS-notification duplicates, not busy-time follow-up delivery).

## Where this gate starts (measured at D28 merge `96f0d29`, run `50480439778`)

1. **Windows `workflow-scripts` is red.** 9 of 10 jobs pass (`unit`, `integration`, `concurrency`,
   `lint`, `typecheck`, `shellcheck`, `audit`, `workflow-scripts` ubuntu + macos). The Windows job now
   reaches `npx --yes tsx automation/tests/test-sandbox.ts` (it previously died earlier on the missing
   `typebox`) and fails at `automation/tests/test-sandbox.ts:176`:

   ```text
   assert.equal(expand("sub/file", "/tmp/base"), join("/tmp/base", "sub/file"));
   actual:   'D:\\tmp\\base\\sub\\file'
   expected: '\\tmp\\base\\sub\\file'
   ```

   `expand()` (`expandPosixOnWindows` applies to `p` but not a POSIX-flavoured `cwd`; then
   `resolvePath(cwd, p)`) resolves relative to the current drive, while the test used POSIX `join` on
   Windows. The assertion is pre-existing; it is now reachable. Fix the test and/or the `expand()`
   semantics to match the documented rules in `.pi/extensions/local-sandbox/lib/policy.ts`
   (POSIX-flavoured config paths map onto native Windows paths; relative paths resolve from `cwd`),
   and cover both win32 and posix expectations in `test-sandbox.ts`.

2. **Gate-watch still delivers already-handled events after the turn (TD-020).**
   `gate-watch.ts` sends a follow-up (or `triggerTurn` message) for every attention event fresh in the
   event file. When the architect handles a burst through `gate_control status/resume` (observed in
   D28: `audit_verdict` at 11:06:46, `approval_needed` at 11:06:47, answered; `merge_ready` at
   11:06:57 after the architect resumed the loop), the queued messages still arrive after the turn —
   looking like duplicates/replays of a state already reported. D28's target-change baseline fixed
   historical replay on gate rename only.

## D29-T1. Make the Windows workflow-scripts job green

Fix the Windows path semantics/assertion above so `automation/tests/test-sandbox.ts` passes on
ubuntu-latest, macos-latest and windows-latest. Prefer fixing the test to exercise the documented
platform-neutral policy behaviour (and add a Windows-specific case for `expand("/tmp/...")`-style
mapping), or fix `expand()` to map a POSIX-flavoured `cwd` consistently with `policy.ts`'s comment if
the implementer judges that the right product semantics — state the choice in `AUDIT_ANSWERS.md`.
Do not skip the test or weaken the job. Keep all existing steps in `.github/workflows/ci.yml`.

## D29-T2. Gate-watch delivery hardening: seen-marking and busy-time coalescing

In `.pi/extensions/gate-watch.ts`:

1. **Seen-marking on `gate_control` tool execution.** Whenever the `gate_control` tool runs (any
   action: `status`, `events`, `start`, `resume`, `pause`, `stop` — especially `status`/`resume`),
   mark the current events file length as seen and clear any buffered/pending attention events, so an
   event the architect has already observed or acted on through the tool is never injected later as a
   queued follow-up.
2. **Coalesce/buffer while busy.** While the architect session is busy, buffer fresh attention events
   instead of queueing one `pi.sendMessage` per poll; flush **at most one combined** injection when the
   session becomes idle, dropping anything covered by the seen marker. Keep the existing
   target-change baseline (no historical replay on gate rename/file change; reset only on truncation),
   ordinary events silent, and non-architect roles not watching.
3. The `gate_loop` events and `gate_control` tool behaviour stay unchanged.

## Acceptance (binding)

| # | Requirement | Evidence |
|---|---|---|
| A1 | Windows path test fixed; cross-platform suite green | `automation/tests/test-sandbox.ts` updated (including a win32/posix-appropriate assertion for `expand`/POSIX mapping); local `test-sandbox.ts` passes (using the cached `tsx` at `~/.npm/_npx/.../node_modules/tsx/dist/cli.mjs` if the registry is unreachable — record the exact command); no test skipped and no CI step removed |
| A2 | Seen-marking on `gate_control` | test in `test-sandbox.ts`: an attention event appears while the session is busy, the architect handles it via `gate_control(status)`/`resume` during the turn, then when idle **no** follow-up message is injected for that event; a genuinely new event arriving after that is still injected once |
| A3 | Busy-time coalescing | test: two attention events arriving while busy produce at most **one** combined injected message when idle (not one per event); ordinary events still stay silent; gate-rename/file-change baseline still prevents replay; truncation still resets |
| A4 | Existing notification tests preserved | all D28 tests remain green (role-notify architect/conductor suppression, gate-loop one-notify-per-transition, gate-watch baseline/new-event/truncation); `bash automation/tests/test-workflow.sh` all cases pass |
| A5 | Mechanical gate | `node automation/tests/test-prompt-consistency.mjs`, `bash automation/tests/test-workflow.sh`, `test-sandbox.ts`, `tsc -p automation/tests/tsconfig.types.json` (with pinned deps), `bash -n` on automation scripts, ruff check+format, mypy strict on the CI paths, pytest unit/contract/e2e + integration + concurrency under Python 3.11, `python3 tools/audit_repo.py` 0 fail |
| A6 | Scope | only `.pi/extensions/gate-watch.ts`, `.pi/extensions/local-sandbox/lib/policy.ts` (if T1 requires it), `automation/tests/test-sandbox.ts` (and `test-workflow.sh` if needed), `docs/engineering/AUDIT_ANSWERS.md`; **no** `src/**`, `tests/**`, `benchmarks/**`, `world/**`, `docs/thesis/**`, DOCX, contract edits, CI step removal or warning-filter weakening; benchmark stamps remain valid without a re-stamp |
| A7 | Post-merge CI verification | after the merge push, **all 10** GitHub Actions jobs on `main` (ubuntu/macos/windows `workflow-scripts` included) conclude success; the architect records the run id/URL in the merge record (any red job = remediation, not a pass) |

**BLOCKED, not FAIL, when:** the implementer environment cannot reach the npm registry for `tsx`/deps
and no cached copy exists; record the exact limitation and continue with the cached/static checks — the
CI run is the final verifier for A7.

## Evidence format (binding for D29)

```text
claim
file:line
test name
command + output
```

Plus the failing Windows CI excerpt (run `50480439778`) and the busy-time notification reproduction
notes (D28 audit handoff: approval_needed at 11:06:47 while busy; merge_ready at 11:06:57 after resume).

## Out of scope (explicit)

- D23/D30 agency work, `feature/d23-settleable-debt`, TD-017 (`scripted.py:121` unpack/mypy defect),
  TD-018 (worktree `.venv` provisioning/per-platform uv cache), TD-019 (`check-role-scope` main-side
  contract false positive), D26 sampling probe.
- No changes to workflow notification semantics beyond gate-watch seen-marking/coalescing and the
  Windows path test/semantics; no CI job or test step removed; no `make audit`/shellcheck/ruff/mypy/
  pytest-warnings weakening; no product behaviour change; no branch-protection changes.

## Definition of done

A1–A7 hold; CI on `main` is **10/10 green** after the merge push; notification regression tests fail on
the old behaviour; `make audit` 0 fail; the auditor's PASS is the only thing that closes D29.

## D29 acceptance and merge record (architect, Round 56)

**Auditor verdict.** `AUDIT_REPORT.md` Round 56, audited commit
`9bf884fec11ff2bb2d92ca8b885d17a0fca165d4`, branch tip
`644827917326a3f0e524b1a962b4c8ac491e1cc5` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`. A1–A6 verified; A7 is the post-merge CI check. No remediation
required. Environment-only gaps recorded per the gate's BLOCKED clause: npm registry denied (no `tsx`/
`tsc` locally), Docker relay down for `tests/integration`/`tests/concurrency`, sandbox loopback bind
`EPERM` for the full `test-sandbox.ts` (a temp copy excluding only environment-bound tests passed all
15, including both new gate-watch tests).

**Human approval.** `approvals.mjs merge-approve` record `M-mxup8pvc-8800`, approved by **human**,
bound to `feature/d29-notify-ci@644827917326a3f0e524b1a962b4c8ac491e1cc5` ("Ok, add the relay change as
next gate and merge current gate"); `merge-gate.sh --require-human-approval` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `da80ce7603c7663fbe5f7d8572c7257f70627f32`
(`--no-ff` of `feature/d29-notify-ci` into `main`), pushed (`origin/main` `d217092..da80ce7`).

```text
$ git rev-parse HEAD^{tree} feature/d29-notify-ci^{tree}
e5d5d78733ede86887af04ee91606b9bb1f976f0  (merge tree == audited branch tree)
e5d5d78733ede86887af04ee91606b9bb1f976f0
$ git diff --stat 9bf884f..da80ce7
docs/engineering/AUDIT_REPORT.md | 214 +++++-----  (audit artefact only)
$ git ls-files benchmarks/results/external benchmarks/evidence | wc -l
17                                          (untouched)
$ .venv/bin/python tools/audit_repo.py
audit: 0 fail, 0 warn, 8 info
```

**What shipped.** `automation/tests/test-sandbox.ts` (Windows/posix `expand` assertions without POSIX
`join` on Windows; new gate-watch seen-marking and busy-coalescing regression tests),
`.pi/extensions/gate-watch.ts` (`markCurrentEventsSeen()` on every `gate_control` action;
`pendingAttention` buffer flushed as at most one combined `triggerTurn` message when idle; target-change
baseline and truncation reset preserved); `policy.ts` unchanged; `AUDIT_ANSWERS.md` evidence. No
`src/**`, `tests/**`, `benchmarks/**`, `world/**`, thesis/DOCX, CI or contract edit; benchmark stamps
remain valid without a re-stamp.

**A7 post-merge CI check (honest status: NOT YET VERIFIED).** The architect sandbox cannot reach
`api.github.com`/`github.com` (`curl` -> `000`, timeout), so the 10-job run on `da80ce7` must be
confirmed from the GitHub Actions tab; the run id/URL is recorded here when known. All 10 jobs
(including `workflow-scripts` on ubuntu/macos/windows) must conclude success — any red job is
remediation, not a pass.

**Post-merge cleanup.** `feature/d29-notify-ci` worktree and branch removed; cleanup worktree
`chore-d29` (branch `chore/d29`) created for the docs/dead-code pass. D23's unmerged branch retained.

## cleanup-D29 blocked-handoff triage (architect, 2026-12-19)

**Handoff.** `CLEANUP_ANSWERS.md` (cleanup commit `a837b45`, SHA record `c03d6aa`) reported
`Verdict: BLOCKED` for one mechanical reason: the cleaner sandbox `filesystem.denyWrite` protects
`docs/engineering/TASKS.md` and `docs/engineering/BACKLOG.md`, so the required `git merge main`
(`main` had advanced to `1076acf`) failed with `unable to unlink old ...: Operation not permitted`.
No content conflict. The docs-only cleanup work was complete on the branch (`TECH_DEBT.md`: TD-020 and
TD-021 `done`, TD-022 `candidate`); no source, test, benchmark, contract or audit file touched.

**Decision: resolve, not waiver.** This is not an external blocker under WORKFLOW "Waivers — external
exceptions only"; it is a sandbox/workflow friction the architect clears with a git operation.
Commit range under review: `da80ce7..c03d6aa` (cleaner commits `a837b45`, `c03d6aa`).

**Resolution.**

- Architect merged `main` into `chore/d29` (merge commit `388fc45`, then a second sync commit carrying
  this triage record); `git merge-base --is-ancestor main HEAD` rc=0.
- The stale `BLOCKED` handoff file was removed from the branch (content preserved in history at
  `c03d6aa`) so the conductor re-runs the cleaner; the cleaner re-verifies on the synced tree and
  rewrites `CLEANUP_ANSWERS.md` with `Verdict: READY`, `Main merge: <sha>`, `contains main=yes`.
- Missing evidence to produce: the synced-tree `CLEANUP_ANSWERS.md` (`Verdict: READY` + merge SHA) and
  the auditor's cleanup PASS.
- Void condition: if the synced tree changes anything beyond the docs-only delta
  (`docs/engineering/TECH_DEBT.md`, `docs/engineering/CLEANUP_ANSWERS.md`) plus the synced `main`
  contract files, or if the re-run checks fail, this triage is void and the auditor treats the
  handoff as FAIL.
- Recurring friction (also seen in cleanup-D28) recorded as **TD-023** in `BACKLOG.md`.

---

## Gate history index

Full text (acceptance and merge records, D28/cleanup-D28, D27/cleanup-D27, D23, D25, D21, D20, D16, the
X2/X1 gates, M9–M4) is in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). This table is the
index; it is not a contract.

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
| D28 CI green + notification hygiene | Round 54 | accepted; merged `96f0d29` — Python 3.11 pin, script modes, deps order, notification dedupe; CI 9/10 | archive |
| cleanup-D28 | cleanup Round 55 | accepted; merged `753f61a` — docs-only (TD-020/TD-021 candidates), benchmark-neutral | archive |
| **D29 CI Windows green + gate-watch hardening** | — | **active, this file** | — |

Round numbers are not contiguous and the archive is not a substitute for `AUDIT_REPORT.md`; when they
disagree, the audit log wins.
