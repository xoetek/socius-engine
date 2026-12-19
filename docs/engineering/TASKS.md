# TASKS — active work contract

This file is the active work contract. The **architect** owns it and the **auditor** verifies it; the implementer must not edit it. If a requirement is wrong or impossible, say so in `docs/engineering/AUDIT_ANSWERS.md` and the architect will reconcile it. Ownership and the full loop are in [`docs/engineering/WORKFLOW.md`](WORKFLOW.md).

**Evidence format for every task:** claim + `file:line` + test name + the command you ran and its output. "Implemented" without a test that fails if the code is removed is not accepted. One commit per gate that contains the whole gate (code, tests, evidence, thesis), README status row updated in it. History is in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md); do not append per-round narrative here.

Status: **all required gates accepted (M0–M9)**; submission artefact `v1.0-thesis`. P0-2 event injection (Round 31, `4386cac`). X2 (Round 41, merged `5b49a3e`); cleanup-X2 (`79374c5`); **D16** (Round 44, `99ef2b2`) — no measured repair-rate improvement; **D20** (Round 46, `a4c1d2a`) — classes classified, repeat gate wired, degeneracy not improved; **D21** (Round 48, `5e1d837`) — `rationale` advertised once, ambiguity moved not eliminated; **D25** (Round 49, `1bfdbb6`) — the instruments are now honest and they say **no run has ever changed the world**; **D23** (Round 51, `3ca01b5`) — accepted as an honestly reported **negative result**, **not merged** per A15 (`merge nothing`); **D27** (Round 52, merged `8610093`; cleanup-D27 Round 53, merged `ce06d95`); **D28** (Round 54, merged `96f0d29`; cleanup-D28 Round 55, merged `753f61a`) — CI Python 3.11 pin, script modes, extension-test deps, first notification dedupe; post-merge CI was 9/10, Windows `workflow-scripts` failure queued as D29; **D29** (Round 56, merged `da80ce7`; cleanup-D29 Round 57, merged `71d6ef2`) — Windows `expand` path test + gate-watch seen-marking/busy coalescing; A7 verified: run `50518359301` 10/10 green; **D31** (Round 58, merged `05e2ed8`; cleanup-D31 Round 59, merged `a2e1f02`) — Seatbelt Unix-socket allowlist, `DOCKER_HOST=unix://…` on macOS, relay retired; **A8 CI run `50521434284` was 9/10 — `workflow-scripts (windows-latest)` red → D32 was the remediation**; **D32** (Round 60 FAIL on `--require-main` precondition, Round 61 PASS, merged `fd5535e`) — separator-portable socket assertions + TD-025 `unix://` strip; **A6 CI run `50524046958` is still 9/10 — `workflow-scripts (windows-latest)` fails again at `bash automation/tests/test-workflow.sh` step 8 (remaining assertion not yet identified; the architect cannot reach the log blob host)**. Full records in `archive/TASKS-HISTORY.md`. Optional post-submission extension: **X1**. **Active gate: cleanup-D32 — docs/dead-code cleanup of D32.** **Next gate: D33 — workflow ergonomics + remaining Windows `test-workflow.sh` fix.** **D32 round labels:** `D32-R1`, `D32-R2`, … in `AUDIT_ANSWERS.md`; do not reuse the auditor's `Round N` namespace. D30 (D23 agency capability) stays queued in `BACKLOG.md` behind D33.

Gate: cleanup-D32
Worktree: .worktrees/chore-d32
Branch: chore/d32
Contract root: main (this file and BACKLOG.md)
Evidence root: .worktrees/chore-d32 (CLEANUP_ANSWERS.md, AUDIT_REPORT.md, TECH_DEBT.md)
Lifecycle: cleanup-audit
Baseline: none — test/workflow-tooling gate; no product behaviour, benchmark or provider-arm change. D23's retained branch is untouched; D30 is queued in `BACKLOG.md`.

---

# D32 (active) — D31 A8 remediation: Windows `workflow-scripts` green

D31's post-merge CI is **red, 9/10** (GitHub Actions run `50521434284` on merge `05e2ed8`). Per D31
A8 a red job is remediation, not a pass. This gate fixes the failure, closes two cheap follow-ups from
the D31 cleanup, and verifies **10/10** on `main` after the merge push.

## Where this gate starts (measured on `main` at the D31/cleanup-D31 merges)

1. **Red job.** Run `50521434284`, job `workflow-scripts (windows-latest)` (job id `155887461985`),
   failed at step 8 `bash automation/tests/test-workflow.sh`; steps 9–11 (`npx --yes tsx
   automation/tests/test-sandbox.ts`, `esbuild`, `tsc`) were skipped. Green in the same run: `unit`,
   `integration`, `concurrency`, `lint`, `typecheck`, `shellcheck`, `audit`, and `workflow-scripts` on
   `ubuntu-latest` and `macos-latest` (the macOS job is the kernel verifier for D31's new Unix-socket
   probe — it passed).
2. **Confirmed cause (owner-pasted Windows CI log, 2026-12-19; the CI log bytes are unreachable from
the architect sandbox — GitHub redirects the log to `productionresultssa7.blob.core.windows.net`,
which the proxy denies).** `workflow-scripts (windows-latest)` step 8 prints:

   ```text
   FAIL  D31 allowUnixSockets override missing or not resolved
   ```

   That is the message attached to the node assertions D31 added in
   `automation/tests/test-workflow.sh` inside the `prepare-worktree-sandbox.py` block:

   ```js
   if (!net.allowUnixSockets.some((p) => p.endsWith("/d31-extra.sock"))) process.exit(1);
   if (!net.allowUnixSockets.some((p) => p.endsWith("/d31-other.sock"))) process.exit(1);
   ```

   while `automation/workflow/prepare-worktree-sandbox.py:unix_sockets()` emits
   `os.path.realpath(os.path.expanduser(raw))`. On Windows that is `C:\...\d31-extra.sock` (backslash),
   so `endsWith("/d31-extra.sock")` is false. Verified as a logic bug on macOS with node:
   `["C:\\tmp\\t\\d31-extra.sock"].some(p => p.endsWith("/d31-extra.sock")) === false`, while the
   companion `every()` check in the same block (`p.startsWith("/") || /^[A-Za-z]:[\\/]/.test(p)`) is
   already drive-letter/separator aware. The A1 evidence may quote this owner-pasted excerpt; if the
   implementer finds a second failure in the same block or in `test-sandbox.ts`, fix that too and say so
   in `AUDIT_ANSWERS.md`.
3. **Riders from cleanup-D31 (`docs/engineering/TECH_DEBT.md`):**
   - **TD-025** — `automation/workflow/sandbox-config.mjs:104-114` `add(item)` calls
     `expandUnixSocketPath(value)` without stripping a leading `unix://`, whereas
     `prepare-worktree-sandbox.py:203-208` and `sandbox-config.mjs:84` do strip it. (TD-024 — the stale
     `tools/docker_tcp_relay.py` mention in `.pi/agents/impl-tooling.md:11` — was already fixed by the
     architect in the housekeeping commit that opened this gate; nothing to do.)

## D32-T1. Make `automation/tests/test-workflow.sh` pass on windows-latest

Find the failing assertion from the actual Windows run, then make the D31-added socket-path checks
**separator-portable**: compare normalized paths (replace `\\` with `/` before the suffix check) or
compare the basename, and add a node-only cross-platform case that feeds both POSIX and Windows-style
paths through the same predicate. Audit the rest of the D31 additions in `test-workflow.sh` for the
same class of bug (`grep -n 'endsWith("' automation/tests/test-workflow.sh`; the
`endsWith("/d31-docker.sock")` check is inside the `uname -s == Darwin` branch, so it is safe, but say
so explicitly). Do **not** weaken any assertion, skip the block on Windows, or drop a CI step.

## D32-T2. Close TD-025 (strip `unix://` in `sandbox-config.mjs`)

Make `sandbox-config.mjs`'s `add(item)` strip an optional `unix://` prefix exactly like
`prepare-worktree-sandbox.py:203-208`, so `PI_SANDBOX_ALLOW_UNIX_SOCKETS=unix:///x.sock` and
`/x.sock` normalize identically. Add an assertion to `test-workflow.sh` covering the `unix://` form for
`sandbox-config.mjs` (the D31 test only passes a plain path there).

## Acceptance (binding)

| # | Requirement | Evidence |
|---|---|---|
| A1 | Windows `workflow-scripts` failure diagnosed from the real log | the failing step's output quoted in `AUDIT_ANSWERS.md` — the owner-pasted excerpt `FAIL  D31 allowUnixSockets override missing or not resolved` from run `50521434284` job `155887461985` step 8 is in this contract ("Confirmed cause"); if the implementer finds an additional failure in the same block or in `test-sandbox.ts`, the actual cause is stated and fixed |
| A2 | `test-workflow.sh` separator-portable | the offending assertion(s) fixed; a node-only predicate check covering both `/tmp/x.sock` and `C:\tmp\x.sock` forms; no assertion weakened, no block skipped on Windows, no CI step removed |
| A3 | TD-025 closed | `sandbox-config.mjs` strips `unix://`; `test-workflow.sh` asserts the `unix://` form for `sandbox-config.mjs`; `TECH_DEBT.md` untouched by this gate (the next cleanup marks it `done`) |
| A4 | Mechanical gate | `bash automation/tests/test-workflow.sh` all green locally, `node automation/tests/test-prompt-consistency.mjs`, `bash -n` on automation scripts, `node --check automation/workflow/sandbox-config.mjs`, ruff check+format, mypy strict, pytest unit/contract/e2e (Docker-dependent integration/concurrency only if the daemon socket is reachable), `python3 tools/audit_repo.py` 0 fail |
| A5 | Scope | only `automation/tests/test-workflow.sh`, `automation/workflow/sandbox-config.mjs` (and `automation/tests/test-sandbox.ts` if a pure predicate test belongs there), `docs/engineering/AUDIT_ANSWERS.md`; **no** `src/**`, `tests/**`, `benchmarks/**`, `world/**`, `docs/thesis/**`, DOCX, `TASKS.md`/`BACKLOG.md`/`TECH_DEBT.md`, CI step removal or warning/shellcheck/ruff/mypy weakening; benchmark stamps remain valid without a re-stamp |
| A6 | Post-merge CI verification | after the merge push, **all 10** GitHub Actions jobs on `main` (ubuntu/macos/**windows** `workflow-scripts` included) conclude success; the architect records the run id/URL in the merge record (any red job = remediation, not a pass) |

**BLOCKED, not FAIL, when:** the Windows runner cannot be reproduced locally (it cannot — the
implementer runs macOS/Linux); the fix is proven cross-platform by the node-only predicate check plus
the CI `workflow-scripts (windows-latest)` job, which is the final verifier. If the actual Windows log
shows a cause that needs a file outside A5, stop and record it as `BLOCKED` with the log excerpt.

## Evidence format (binding for D32)

```text
claim
file:line
test name
command + output
```

Plus the quoted failing Windows step output (A1) and the exact predicate check output for both path
forms (A2).

## Out of scope (explicit)

- D30 agency work, `feature/d23-settleable-debt`, D26 sampling probe, TD-017, TD-018, TD-019, TD-022
  (`gate-watch.ts:178`), TD-023 (cleaner main-sync sandbox denyWrite), TD-024 (already fixed in
  housekeeping).
- No change to the D31 sandbox policy semantics (allowlist rules, ports, `DOCKER_HOST` defaults);
  this gate only fixes the test assertions and the `unix://` normalization in `sandbox-config.mjs`.
- No product behaviour change, no benchmark re-stamp, no thesis/DOCX change, no CI job/step removed.

## D32 scope-violation triage (architect, 2026-12-19)

**Trigger.** The loop stopped after `implementer/implement` with
`check-role-scope: implementer has out-of-scope changes since 52ac7cc: docs/engineering/TASKS.md`.

**Verified (in `.worktrees/d32-a8-remediation`, HEAD `020ea4b`).** That is the known **TD-019** false
positive: the implementer merged current `main` as WORKFLOW requires, and `main` had advanced to
`5d399ed` (the architect's owner-pasted Windows CI excerpt, `docs/engineering/TASKS.md` only). The
contract file is main's own blob — `git diff main..HEAD -- docs/engineering/TASKS.md` is **empty**.
The real implementer delta is exactly the in-scope set:

```text
$ git diff --name-status main..HEAD
M	automation/tests/test-workflow.sh
M	automation/workflow/sandbox-config.mjs
M	docs/engineering/AUDIT_ANSWERS.md
$ git merge-base --is-ancestor main HEAD   # rc=0
```

**Decision: no remediation; resume to audit.** Implementer evidence status is `READY_FOR_AUDIT`
(commit `020ea4b`). TD-019 stays open in `BACKLOG.md`; this note is the architect record the auditor
will confirm (`git diff main..HEAD -- docs/engineering/TASKS.md` empty).

**Second occurrence — remediation round (2026-12-19, Round 60 FAIL → `implementer/remediate`, commit
`6d3e345` above merge `87816ee`).** The auditor correctly FAILed round 60 on the `--require-main`
precondition only: `main` had moved to `c4e3203` (this triage note) after the branch's sync. The
remediation merged `main` (`87816ee`) and re-verified the mechanical gate (`6d3e345`), and the loop
again flagged `docs/engineering/TASKS.md` in the pre-remediation delta (`8a371da..HEAD`) — same TD-019
pattern, not a role edit. Verified: `git diff main..HEAD` = `automation/tests/test-workflow.sh`,
`automation/workflow/sandbox-config.mjs`, `docs/engineering/AUDIT_ANSWERS.md`, `AUDIT_REPORT.md`;
`git diff main..HEAD -- docs/engineering/TASKS.md` empty; `git merge-base --is-ancestor main HEAD`
rc=0. The implementer's `git update-index --skip-worktree docs/engineering/TASKS.md` workaround left
the on-disk contract stale; the architect cleared the flag and restored the file to the branch HEAD
blob (`disk == main`), tree clean. Decision: no remediation; resume to re-audit. Recorded as **TD-026**
(skip-worktree/stale-contract hazard) and queued with the rest in **D33**.

---

## Definition of done

A1–A6 hold; `bash automation/tests/test-workflow.sh` passes on all three OSes; TD-025 is closed; CI on
`main` is **10/10 green** after the merge push (run id/URL recorded); the auditor's PASS is the only
thing that closes D32.

---

## D32 acceptance and merge record (architect, Rounds 60–61)

**Auditor verdict.** `AUDIT_REPORT.md` Round 60 on `020ea4b`: **FAIL**, but only on the mechanical
`--require-main` precondition (`main` had moved to `c4e3203` after the branch's sync; A1–A5 all passed
on the audited bytes). After the implementer/remediate synced `main` (`87816ee`, `6d3e345`) and the
architect triaged a second TD-019 scope false positive (`skip-worktree` workaround cleared, on-disk
`TASKS.md` restored, main synced `3cf780e`), Round 61 at `3cf780eed04ed0af6cb33e5c2b4ea5592fa15d1a`:
**PASS**, `Ready for merge: yes`, `Waiver: none`; branch tip `3779183` adds only `AUDIT_REPORT.md`.

**Human approval.** `approvals.mjs merge-approve` record `M-mxur78qy-46c0`, approved by **human**,
bound to `feature/d32-a8-remediation@37791830f1b4e3c9cc4f1cba2fcd0a161adeec26` ("Y");
`merge-gate.sh --require-human-approval` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `fd5535ea9b8ebc3f3ffc018986dd59be85d1dc22`
(`--no-ff` of `feature/d32-a8-remediation` into `main`), pushed (`origin/main` `7e66383..fd5535e`).

```text
$ git rev-parse HEAD^{tree} feature/d32-a8-remediation^{tree}
2dfd881abdd5636107d7ff5b5dfb63cbaedb9459  (merge tree == audited branch tree)
2dfd881abdd5636107d7ff5b5dfb63cbaedb9459
$ git diff --stat 3cf780e..fd5535e
docs/engineering/AUDIT_REPORT.md | 164 +++++-----  (audit artefact only)
$ git ls-files benchmarks/results/external benchmarks/evidence | wc -l
17                                          (untouched)
$ .venv/bin/python tools/audit_repo.py
audit: 0 fail, 0 warn, 8 info
```

**What shipped.** `automation/tests/test-workflow.sh`: the D31 socket-path assertions normalize
`\` → `/` before the suffix check and the drive-letter test accepts `C:/...`; a node-only
cross-platform predicate case (POSIX + Windows paths, plus negative cases) added. TD-025:
`automation/workflow/sandbox-config.mjs` strips a leading `unix://` in `add(item)`, with a
`test-workflow.sh` case asserting the `unix://` and plain forms normalize identically. No product,
benchmark, thesis, CI or contract change; stamps valid.

**A6 post-merge CI check (RED again — 9/10).** GitHub Actions run **`50524046958`** on `fd5535e`
(<https://github.com/xoetek/socius-engine/actions/runs/50524046958>): green `lint`, `unit`, `typecheck`,
`shellcheck`, `audit`, `integration`, `concurrency`, `workflow-scripts` ubuntu + macos; **red:
`workflow-scripts (windows-latest)`**, step 8 `bash automation/tests/test-workflow.sh`, steps 9–11
skipped. The log download is blocked for the architect (GitHub redirects to
`productionresultssa7.blob.core.windows.net`, proxy denies; `curl` -> `000`), and the check-run
annotation only reports exit code 1, so the exact `FAIL ...` line is not yet identified. The prior
known failure (`FAIL  D31 allowUnixSockets override missing or not resolved`) is fixed by this gate,
so the remaining failure is a **later** assertion in the same script (the D31 host-resolution or D32
`unix://` block are the candidates). Recorded honestly as RED; the fix is folded into **D33** as
its T0 task.

**Post-merge cleanup.** `feature/d32-a8-remediation` worktree and branch removed after the merge;
cleanup worktree `chore-d32` (branch `chore/d32`) created for the docs/dead-code pass. D23's unmerged
branch retained.

---

## Gate history index

Full text (acceptance and merge records, D31/cleanup-D31, D29/cleanup-D29, D28/cleanup-D28,
D27/cleanup-D27, D23, D25, D21, D20, D16, the X2/X1 gates, M9–M4) is in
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
| D28 CI green + notification hygiene | Round 54 | accepted; merged `96f0d29` — Python 3.11 pin, script modes, deps order, notification dedupe; CI 9/10 | archive |
| cleanup-D28 | cleanup Round 55 | accepted; merged `753f61a` — docs-only (TD-020/TD-021 candidates), benchmark-neutral | archive |
| D29 CI Windows green + gate-watch hardening | Round 56 | accepted; merged `da80ce7` — Windows `expand` test, seen-marking, busy coalescing; A7 verified run `50518359301` 10/10 | archive |
| cleanup-D29 | cleanup Round 57 | accepted; merged `71d6ef2` — docs-only (TD-020/021 done, TD-022 candidate), benchmark-neutral | archive |
| D31 Docker socket without the TCP relay | Round 58 | accepted; merged `05e2ed8` — Seatbelt Unix-socket allowlist, macOS `DOCKER_HOST=unix://…`, relay deleted, port 2375 dropped; **A8 RED** run `50521434284` 9/10 (Windows `test-workflow.sh`) | archive |
| cleanup-D31 | cleanup Round 59 | accepted; merged `a2e1f02` — docs-only (TD-024/TD-025 candidates), benchmark-neutral | archive |
| D32 D31 A8 remediation (Windows `test-workflow.sh`) | Rounds 60 (FAIL precondition), 61 (PASS) | accepted; merged `fd5535e` — separator-portable socket assertions, TD-025 `unix://` strip; A6 RED again (run `50524046958` 9/10, Windows step 8) | archive |
| cleanup-D32 | — | in progress, this file | — |
| **D32 D31 A8 remediation (Windows `workflow-scripts`)** | — | **active, this file** | — |

Round numbers are not contiguous and the archive is not a substitute for `AUDIT_REPORT.md`; when they
disagree, the audit log wins.
