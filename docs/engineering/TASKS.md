# TASKS — active work contract

This file is the active work contract. The **architect** owns it and the **auditor** verifies it; the implementer must not edit it. If a requirement is wrong or impossible, say so in `docs/engineering/AUDIT_ANSWERS.md` and the architect will reconcile it. Ownership and the full loop are in [`docs/engineering/WORKFLOW.md`](WORKFLOW.md).

**Evidence format for every task:** claim + `file:line` + test name + the command you ran and its output. "Implemented" without a test that fails if the code is removed is not accepted. One commit per gate that contains the whole gate (code, tests, evidence, thesis), README status row updated in it. History is in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md); do not append per-round narrative here.

Status: **all required gates accepted (M0–M9)**; submission artefact `v1.0-thesis`. P0-2 event injection (Round 31, `4386cac`). X2 (Round 41, merged `5b49a3e`); cleanup-X2 (`79374c5`); **D16** (Round 44, `99ef2b2`) — no measured repair-rate improvement; **D20** (Round 46, `a4c1d2a`) — classes classified, repeat gate wired, degeneracy not improved; **D21** (Round 48, `5e1d837`) — `rationale` advertised once, ambiguity moved not eliminated; **D25** (Round 49, `1bfdbb6`) — the instruments are now honest and they say **no run has ever changed the world**; **D23** (Round 51, `3ca01b5`) — accepted as an honestly reported **negative result**, **not merged** per the binding A15 void condition (`merge nothing`); full records in `archive/TASKS-HISTORY.md`. Optional post-submission extension: **X1**. **D27** (Round 52, merged `8610093`; cleanup-D27 Round 53, merged `ce06d95`) — benchmark/test runtime: shared async driver factory with notifications off, one-row bench 5.2 s (was 49.6 s), matrix+ablations re-stamp 8.8 min with 0 deterministic-column diffs; cleanup was docs-only and benchmark-neutral. **No active gate** — **D28** (ship the D23 agency capability) is queued in `BACKLOG.md` for promotion.

Gate: cleanup-D27 (merged)
Worktree: none — merged at `ce06d95` and removed
Branch: chore/d27
Contract root: main (this file and BACKLOG.md)
Evidence root: main (CLEANUP_ANSWERS.md, TECH_DEBT.md, AUDIT_REPORT.md; the chore worktree was removed after merge)
Lifecycle: merged
Merge commit: ce06d95
Closed: 2026-12-19 — cleanup-D27 accepted and merged; no active gate
Baseline: none — tooling-only gate; no provider arms and no behaviour/measurement change. The D23 agency branch `feature/d23-settleable-debt` is retained; D28 is queued in `BACKLOG.md`.

---

# D27 (active) — runtime: drive the benchmark and test harnesses without the Neo4j notification flood

The benchmark re-stamp and integration harness are slow in the sandboxed role environment for a
tooling reason, not because of the simulation or the model. With the mock `ScriptedInference`,
`graphrag seed=1 horizons=50` took **49.6 s**; with the notification flood suppressed the identical
command took **6.0 s**, and the full 30-row matrix + 40-row ablations re-stamp (sum `wall_s` 184.6 s +
352.5 s) completed in ~10 min instead of the projected ~1.8 h. This gate fixes that in the repo and
proves no measured number changed.

## Where this gate starts (measured during D23)

- `src/socius_engine/graph/connection.py:18` already creates its driver with
  `notifications_min_severity="OFF"`, but the benchmark/test paths build raw drivers without it:
  `src/socius_engine/cli/commands/bench.py:152`,
  `benchmarks/harness/scale.py:157`, `benchmarks/harness/ab_external.py:206`,
  `benchmarks/harness/evidence.py:140`, `benchmarks/harness/external_pilot.py:87`,
  `tests/conftest.py:39`, `tests/integration/test_d25_prompt_capture.py:127`.
- Every Neo4j statement produces a server notification that the driver serializes and logs via the
  `neo4j.notifications` logger (`neo4j/_async/work/result.py`); the D23 role environment printed
  ~16 000 lines / ~38 MB for 13 runs. The temporary D23 workaround
  (`/tmp/d23_fast_support/sitecustomize.py`, `notifications_min_severity="OFF"` + WARNING logging
  disabled) is not committed and must not be depended on.
- The earlier stamp on `main` (`920a48a`) was produced on a different environment; the comparison
  target is the deterministic column values of the tracked rows, not a single absolute timing.

## D27-T1. One shared async driver factory

Add one shared factory in `src/socius_engine/graph/connection.py` (exported via
`socius_engine.graph`) that opens the async Neo4j driver with `notifications_min_severity="OFF"`
(matching `Neo4jConnection`) and accepts the usual `auth`/config kwargs. Replace every raw
`AsyncGraphDatabase.driver(...)` call in the repo with the factory:

- `src/socius_engine/cli/commands/bench.py:152`
- `benchmarks/harness/scale.py:157`
- `benchmarks/harness/ab_external.py:206`
- `benchmarks/harness/evidence.py:140`
- `benchmarks/harness/external_pilot.py:87`
- `tests/conftest.py:39`
- `tests/integration/test_d25_prompt_capture.py:127`

After the change, `AsyncGraphDatabase.driver(` appears only inside the factory module (the
`Neo4jConnection` may delegate to it). Do not change any call's connection URL, auth or database
behaviour.

## D27-T2. Silence only the notification logger

Make the shared boundary keep `neo4j.notifications` at ERROR/off (for example via a small helper
called by the factory or module setup) without a global `logging.disable(...)` that hides unrelated
warnings/errors. Other loggers keep their normal levels.

## D27-T3. Re-stamp and prove the numbers are identical

Run the two benchmark commands at the final clean gate commit (record the exact commands):

```text
uv run --no-sync socius bench --scenarios demo --configs graphrag,vector,full \
    --seeds 1,2,3,4,5 --horizons 50,200 --out benchmarks/results
uv run --no-sync socius bench --scenarios demo --configs graphrag \
    --seeds 1,2,3,4,5 --horizons 50,200 \
    --ablations activation,batching,grammar --out benchmarks/results/ablations
```

Commit the regenerated `benchmarks/results/summary.{csv,json}` and
`benchmarks/results/ablations/summary.{csv,json}` (all rows same commit, `dirty=false`; gitignored
traces under `benchmarks/results/traces/**` are not committed). In the sandboxed role environment the
existing env-only connectivity shim for Neo4j is permitted, but it must not patch the driver or
logging (connectivity only).

Diff the deterministic columns against the pre-D27 tracked rows for the same config/seed/horizon:
`config`, `ablation`, `scenario`, `seed`, `ticks`, `active_turns`, `agent_ticks`, `activation_ratio`,
`calls_per_tick`, `context_tokens_mean`, `context_tokens_max`, `degraded`, `batched`,
`activation_selective`, `structured_mode`, `notes`, `consistency_ok`, `provider`, `model` must be
identical. Only `commit`, `wall_s` and `hardware` may differ. Record the diff evidence in
`AUDIT_ANSWERS.md`.

## D27-T4 (conditional only). Per-tick Neo4j session/query reduction

**Only if A4 or A5 fails with T1+T2 alone.** Then, and only then, reduce the per-tick round trips
(example: collapse the N+1 `activation_signals` reads into one query, or reuse a session for
retrieval/commit instead of session-per-query), with proof that behaviour is byte-identical
(deterministic trace digests/replay and deterministic benchmark columns unchanged). If T1+T2 meet A4
and A5, T4 is **not implemented** and is recorded as not needed.

## Acceptance (binding)

| # | Requirement | Evidence |
|---|---|---|
| A1 | Shared factory sets `notifications_min_severity="OFF"` | unit test with monkeypatched `AsyncGraphDatabase.driver` that fails if the flag is removed |
| A2 | Every driver site uses the factory | repo-shape test that fails if any raw `AsyncGraphDatabase.driver(` exists outside the factory module (`bench.py`, harnesses, `tests/conftest.py`, ...) |
| A3 | Notification logger silenced safely | unit test: `neo4j.notifications` is at ERROR/off; an unrelated logger at WARNING is unaffected (no global disable) |
| A4 | One-row speed measured | timed `socius bench --scenarios demo --configs graphrag --seeds 1 --horizons 50 --out <fresh dir>` in the gate role environment: ≤ 10 s, command + output recorded (pre-fix baseline 49.6 s; workaround 6.0 s) |
| A5 | Full re-stamp is fast **and** the numbers are unchanged | 30-row matrix + 40-row ablations complete in ≤ 15 min total; all rows same commit, `dirty=false`; deterministic columns identical per T3 with diff evidence; `summary.{csv,json}` and `ablations/summary.{csv,json}` committed |
| A6 | Integration suite green | integration tests pass (env-only connectivity shim allowed); wall time recorded, not thresholded |
| A7 | Mechanical gate | `make audit` 0 fail, ruff check+format, mypy strict, unit/contract/e2e + integration + concurrency green |
| A8 | Honest scope | no metric/definition/world/prompt/inference change; improvement is described as wall-time tooling only, with no behaviour or quality claim |

**BLOCKED, not FAIL, when:** the environment has no Docker/Neo4j and no env-only connectivity path
can be established to run the re-stamp or integration suite.

## Gate-scoped write allowance (binding)

The implementer may write only these generated paths in addition to normal `src/**`, `tests/**`,
`benchmarks/harness/**` work: `benchmarks/results/summary.csv`,
`benchmarks/results/summary.json`, `benchmarks/results/ablations/summary.csv`,
`benchmarks/results/ablations/summary.json`, and gitignored outputs under
`benchmarks/results/traces/**` (for the re-stamp). Nothing else under `benchmarks/results/**`,
`benchmarks/evidence/**` or `world/**`; no `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`,
`TECH_DEBT.md`, README status row or DOCX edits.

## Evidence format (binding for D27)

```text
claim
file:line
test name
command + output
```

Plus the exact timed commands with their environment, the before/after deterministic-column diff, and
the re-stamped benchmark files.

## Out of scope (explicit)

- No change to metrics, metric definitions, seeds, horizons, config definitions, world fixtures,
  prompts, inference/model/provider, or any gate verdict. No new provider calls or network.
- No parallelisation of benchmark runs, no testcontainers/container-lifecycle redesign, no change to
  `make audit`, CI workflows or `tools/**`.
- No per-tick session/query redesign unless the T4 condition above triggers.
- No change to D23's retained branch/evidence or to the queued D28 scope.
- No thesis/DOCX change.

## Definition of done

A1–A8 hold; the deterministic benchmark columns are unchanged; the matrix and ablations are re-stamped
at the gate commit; `make audit` 0 fail; the auditor's PASS is the only thing that closes D27.

## D27 acceptance and merge record (architect, Round 52)

**Auditor verdict.** `AUDIT_REPORT.md` Round 52, audited commit
`bfa48f82424f2197570c5e441f2278420cb2ed77`, `Verdict: PASS`, `Ready for merge: yes`, `Waiver: none`.
Branch tip at audit: `394c82f1386c72c290a2c6c268e4e626827bd8a0` (adds only `AUDIT_REPORT.md`).
All acceptance items A1–A8 verified independently; no remediation required.

**Human approval.** `approvals.mjs merge-approve` record `M-mxu9y1xb-e19a`, approved by **human**,
bound to `feature/d27-bench-runtime@394c82f1386c72c290a2c6c268e4e626827bd8a0`
("explicit human approval in chat"); `merge-gate.sh --require-human-approval` → `OK`.

**Merge record (no post-merge audit).** Merge commit `8610093` (`--no-ff` of
`feature/d27-bench-runtime` into `main`), pushed (`origin/main` `d1de5d3..8610093`).

```text
$ git rev-parse 8610093^{tree} 394c82f^{tree}
e7f21de6a1fe3a20ab688647d096f055b8ee7309  (merge tree == audited branch tree)
e7f21de6a1fe3a20ab688647d096f055b8ee7309
$ git diff --name-only bfa48f8..8610093
docs/engineering/AUDIT_REPORT.md        (audit artefacts only)
$ git ls-files benchmarks/results/external benchmarks/evidence   # tracked inventory, unchanged
(8 external arm summaries + ab-summary.json + pilot/aborted/pipeline JSON; 4 evidence files)
$ python3 tools/audit_repo.py
audit: 0 fail, 1 warn (DOCX mtime), 8 info
  bench summary.csv / ablations/summary.csv: stamped b15a2d4; only docs/artefacts changed since
```

**What shipped.** One shared async driver factory (`graph/connection.py`, exported via `graph`)
forcing `notifications_min_severity="OFF"`; all seven driver sites migrated (bench, 4 harnesses,
2 test fixtures); only the `neo4j.notifications` logger kept at ERROR; four pre-existing global
`logging.disable(WARNING)` lines removed; new `tests/unit/test_d27_driver_factory.py`. Independent
auditor timing: one-row bench **5.20 s** (vs 49.6 s baseline), matrix 199.7 s + ablations 328.1 s
= **8.80 min**, **0 deterministic-column diffs** across all 70 rows. T4 (session/query redesign)
was correctly not implemented. D23's branch `feature/d23-settleable-debt` (negative result, not
merged) is untouched; D28 is queued in `BACKLOG.md`.

## cleanup-D27 acceptance and merge record (architect, cleanup Round 53)

**Auditor verdict.** `AUDIT_REPORT.md` Round 53 (`Gate: cleanup-D27`), audited commit
`3fd5c13e283e83c740be8441d4d043543d8b5a67`, branch tip
`8d2208b20272f569ff136ef3ad5b22eec0ded2b7` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Benchmark: neutral — no re-stamp`, `Waiver: none`. No remediation required.

**Cleanup scope.** Documentation-only: `docs/engineering/TECH_DEBT.md` (recorded review decisions;
new **TD-017** as a `candidate` — pre-existing `simulation/scripted.py:121` event-tick unpack defect
and strict-mypy failure, not fixed in cleanup) and `docs/engineering/CLEANUP_ANSWERS.md` (`READY`).
No `src/`, `tests/`, `benchmarks/`, `world/`, thesis/DOCX or contract edits. Auditor checks: ruff
check+format clean; unit/contract/e2e 350 passed + 1 skipped; integration 46 passed; concurrency 6
passed; `audit_repo.py` 0 fail, 1 DOCX-mtime warn, 8 info; bench rows remain valid (stamped
`b15a2d4`, only docs/artefacts since).

**Human approval.** `approvals.mjs merge-approve` record `M-mxuajj6j-4df9`, approved by **human**,
bound to `cleanup-D27` / `chore/d27@8d2208b20272f569ff136ef3ad5b22eec0ded2b7`; `merge-gate.sh
--require-human-approval` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `ce06d95` (`--no-ff` of `chore/d27` into
`main`), pushed (`origin/main` `d6ea200..ce06d95`). NOTE: the branch did not contain the two
main-side housekeeping doc commits made after its last merge (`195019d`, `d6ea200`: TASKS/BACKLOG
only), so the merge tree differs from the branch tree by those docs; the merge-gate workflow delta
check accepted them as allowed workflow/doc tooling. Integrity checks:

```text
$ git diff --name-only 3fd5c13..ce06d95
docs/engineering/AUDIT_REPORT.md   (audit artefact)
docs/engineering/BACKLOG.md        (main-side housekeeping: TD-018/TD-019 renumber)
docs/engineering/TASKS.md          (main-side: cleanup gate naming + cleanup-audit lifecycle)
$ python3 tools/audit_repo.py
audit: 0 fail, 1 warn (DOCX mtime), 8 info
  bench summary.csv / ablations/summary.csv: stamped b15a2d4; only docs/artefacts changed since
```

**Post-merge cleanup.** `.worktrees/chore-d27` removed; branch `chore/d27` merged. D23's unmerged
branch/worktree (`feature/d23-settleable-debt`, `f7b2a19`) retained. D27 and cleanup-D27 are closed;
no active gate. **D28** (ship the D23 agency capability + handle parity) is queued in `BACKLOG.md`;
**TD-017** (pre-existing `ScriptedAdapter` event-tick unpack bug) needs an owning feature gate;
**TD-018**/**TD-019** (worktree `.venv` provisioning, `check-role-scope` false positive) are queued
tooling follow-ups.

## Gate history index

Full text (acceptance and merge records, D23, D25, D21, D20, D16, the X2/X1 gates, M9–M4) is in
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
| D23 settleable debt | Round 51 | accepted as **negative result; not merged** (A15 `merge nothing`: payment channel tested, arm settled nothing; repairs regressed) | archive |
| D27 benchmark/test runtime | Round 52 | accepted; merged `8610093` — one-row bench 5.2 s (was 49.6 s), re-stamp 8.8 min, 0 deterministic-column diffs | this file (archive on next gate) |
| cleanup-D27 | cleanup Round 53 | accepted; merged `ce06d95` — docs-only cleanup (TD-017 recorded as candidate), benchmark-neutral | this file (archive on next gate) |

Round numbers are not contiguous and the archive is not a substitute for `AUDIT_REPORT.md`; when they
disagree, the audit log wins.
