# AUDIT_REPORT

Gate: X2 — narrator wired, repair measured, 80-tick A/B (X2-T5 close-out)
Commit: 0de6037ef89ea3fb544c46e48b1138de256d8b12
Verdict: PARTIAL
Ready for merge: no

> Round 39 (auditor) — independent verification of `AUDIT_ANSWERS.md` Round 38 and the Round-37
> remediation. This supersedes Round 37. Read-only audit: no `src/**`, `tests/**`, `benchmarks/**`,
> `world/**`, `scripts/**`, `Makefile`, DOCX, `TASKS.md`, `BACKLOG.md` or source test was edited.
> `AUDIT_REPORT.md` is the only file written. README was deliberately **not** updated because the
> gate did not pass.
>
> **Tree audited.** Worktree `.worktrees/x2-s2-contract`, branch `feature/x2-s2-contract`, HEAD
> `0de6037ef89ea3fb544c46e48b1138de256d8b12`; `main`
> (`7e3c029df025e29a6794fa83f86704e152241878`) is an ancestor and the worktree is clean. `TASKS.md`
> has the `Worktree:`/`Branch:` header and contains X2-T5, so the gate is auditable.
>
> The Round-37 metric mismatch is fixed: the A/B table now matches the tracked `metrics` block
> (`A: WAIT=20`, B `E_UNKNOWN_ACTION=3` in `turn_errors`), the `E_STALE_SNAPSHOT` count is tracked
> (B+S2 `stale_snapshot=3`), `scale.json` is regenerated at `8172211` and matches ch. 4/5, and the
> post-fix `rationale` trace reaches the required `rejected_attempts[].error_detail` path. The
> remaining blocker is contract/provenance, not the metric calculation: the A/B is still the
> recorded `c0cf5d8` sample with checksum-only restamping; the final-tree B rerun aborted after 40
> ticks with 80/80 degraded turns, and the task contract says arm B is the close-out tree. No
> architect waiver is recorded in `TASKS.md`, and the process/README items remain open.

---

## 1. Commands run (exact)

Run in `.worktrees/x2-s2-contract` with `UV_CACHE_DIR=/tmp/pi-uv-cache2` (the worktree
`.runtime/cache` is read-only in this sandbox). Docker via the host relay
(`DOCKER_HOST=tcp://localhost:2375`, `TESTCONTAINERS_HOST_OVERRIDE=localhost`).

| Command | Output |
|---|---|
| `make UV_CACHE_DIR=/tmp/pi-uv-cache2 audit` | `audit: 0 fail, 0 warn, 8 info` |
| `make UV_CACHE_DIR=/tmp/pi-uv-cache2 lint` | `All checks passed!` / `140 files already formatted` |
| `make UV_CACHE_DIR=/tmp/pi-uv-cache2 typecheck` | `Success: no issues found in 47 source files` |
| `uv run pytest tests/unit tests/contract tests/e2e -o addopts="" -q` | `250 passed in 2.17s` |
| `uv run pytest tests/integration -o addopts="" -q` | `45 passed in 13.46s` |
| `uv run pytest tests/concurrency -o addopts="" -q` | `6 passed in 27.03s` |
| `uv run socius replay …/ab-armA/demo-42/trace.jsonl --verify-checksums` | `replay ok 80 ticks (13 degraded), verified` |
| `uv run socius replay …/ab-armB-final/trace.jsonl --verify-checksums` | `replay ok 80 ticks (0 degraded), verified` |
| `uv run socius replay …/ab-armB-s2-final/trace.jsonl --verify-checksums` | `replay ok 80 ticks (5 degraded), verified` |
| `uv run socius replay …/benchmarks/evidence/postfix-rationale/trace.jsonl --verify-checksums` | `replay ok 1 tick, verified` |
| `uv run socius replay …/benchmarks/evidence/run-{1,2,3}/trace.jsonl --verify-checksums` | all `replay ok 50 ticks, verified` |
| `git status --short` | clean |
| `git merge-base --is-ancestor main HEAD` | rc=0 |
| `git diff 8172211..HEAD -- src tests bench` | empty (stamp is still valid) |

`make audit` without the `UV_CACHE_DIR` override fails in this sandbox with `Could not acquire
lock … .runtime/cache`; that is an environment permission error, not a repository finding. The
audit script and all `uv` commands above pass.

---

## 2. Evidence by task

| Task | Verdict | Evidence |
|---|---|---|
| **T1** S2 live | **PASS** | Per-role factory, `socius run` wiring, non-blocking `maybe_spawn`; B+S2 trace `system2_calls=8 skipped=72 committed=8 rejected=0 errors=0`; `system2_last_committed` present. |
| **T2.1–T2.4** repair fixes | **PASS** | Identity, complete hint, task-start rule, `ZDARZ t=… actor->target`, legend and `LOKALIZACJA`; tests pass and the previously verified mutations still fail as required. |
| **T2b** diagnostics | **PASS** | Nested `rejected_attempts` digest exclusion; trace round-trip; `socius bench` wiring. |
| **T2c / T2d** | **PASS** | S2 contract refusals; truncation retry, budget boundary, payload source and one-rejection-per-attempt tests pass. |
| **T3** 80-tick A/B | **PARTIAL** | A 38 turns / 16 degraded / 17 repairs (44.7 %), 0 closed; B 22 / 0 / 5 (22.7 %), 1 closed; B beats A. `E_STALE_SNAPSHOT` is reported: B+S2 `stale_snapshot=3` (ticks 12/31/71). **But B is the recorded `c0cf5d8` sample, checksum-restamped, not a run of the close-out tree;** the final-tree rerun is the aborted 40-tick/80-degraded attempt in `aborted-attempts.json`. |
| **T4** housekeeping | **PASS** | `summary.csv`/`ablations/summary.csv` stamped `8172211…`, `dirty=False`, no `src/tests/bench` change after the stamp; `scale.json` regenerated at `8172211` and matches ch. 4/5 (`50: 0.20/0.25`, `200: 0.65/0.83`, `1000: 2.96/4.21`); evidence 3×50 replay-verified; DOCX contains the corrected numbers and no stale values. |
| **T5.1** accepted S2 proposal | **PASS** | `system2_last_committed` producer/copy/digest exclusion/redaction/cadence tests pass; removing the copy or `redact()` fails the named tests. |
| **T5.2** required T2 tests | **PASS** | All named tests exist and fail under the relevant mutations; location line is budgeted and does not evict events at 1 200 tokens. |
| **T5.3** round-trip / bench | **PASS** | `TraceWriter` round-trip with `rejected_attempts`, `system2_last_rejection`, `system2_last_committed`; bench wiring; historical `E_COMMIT_REJECTED` reported as unrecoverable without guessing. |
| **T5.4** truncation/source | **PASS** | `finish_reason="length"` retry, `E_TRUNCATED`, 1 200-char boundary, raw/normalised `payload_source`, dedup. |
| **T5.5** A/B provenance | **PARTIAL** | Full 40-char commit, `dirty`, command, ticks, `reset_verified`, trace path and metrics for A/B/B+S2. The residual field is reachable via the tracked post-fix trace: `"Field required [rationale]"`, replay-verified. **Remaining:** the A/B sample is `c0cf5d8` with checksum-only restamping; the final-tree B rerun aborted (40 ticks, 80/80 degraded) and is not an arm; arm A’s command is reconstructed. The thesis now states this, but the contract names the close-out tree as arm B and no architect waiver is recorded. |
| **T5.6** thesis / README / artefacts | **PARTIAL** | The A/B table now matches the tracked `metrics` exactly: `A: 17 SPEAK/20 WAIT/1 BEGIN`, `B: 14/5/2/1`; `turn_errors` rows include A `E_UNKNOWN_ACTION=17`, B `=3`; `E_JSON_PARSE` is labelled rejection-only; scale and provenance paragraphs are corrected; DOCX rebuilt. **Remaining:** README still has no X2 row and the stale M5 row (`README.md:37`), and there is no literal single close-out commit (the work is split over `8172211` and `0de6037`). README is auditor-owned and is deferred until a PASS. |

---

## 3. What is fixed from Round 37

- `bench/metrics.py:69` now counts actions over every turn, including degraded `WAIT`s. The tracked
  A block is back to `BEGIN_TASK=1, SPEAK_TO=17, WAIT=20`; the thesis table matches.
- The extractor exposes both `errors` (rejection-only) and `turn_errors` (per-turn
  `AgentTurnReport.errors`). The table labels each row explicitly; B’s three downstream
  `E_UNKNOWN_ACTION` entries are no longer reported as 0.
- `benchmarks/results/external/ab-summary.json` and `ab-armB-s2-final/summary.json` now carry
  `stale_snapshot=3` and `degraded_reasons={"E_CYPHER_LEAK": 2, "E_STALE_SNAPSHOT": 3}`; the thesis
  reports the three ticks and calls them parked D15 contention.
- `benchmarks/scale.json` is stamped `8172211…`, `dirty=false`, and the thesis ch. 4/5 values
  (`0.20/0.65/2.96`, `0.25/0.83/4.21`, `252.7/49.9/14.8`) match it. The DOCX contains the new
  values and not the old `250,8`/`259,1`/`2,94`/`4,18`.
- The post-fix trace `benchmarks/evidence/postfix-rationale/trace.jsonl` is tracked and replay
  verified; its `rejected_attempts[0]` has
  `error_code=E_SCHEMA_MISSING_FIELD`, `error_detail="Field required [rationale]"`,
  `payload_source="normalised"`.

The new metric test is real: removing the `degraded_reasons`/`stale_snapshot` extraction makes
`test_degraded_turn_reasons_and_stale_snapshot_are_counted` fail; the action-denominator assertion
also guards the Round-37 regression.

---

## 4. Blockers

1. **Arm B is not the close-out tree (T3/T5.5).** The tracked A/B is the recorded `c0cf5d8` run;
   only `recorded_digest` was recomputed after the digest fix. The final-tree B attempt
   (`benchmarks/results/external/aborted-attempts.json`) is 40 ticks with 80/80 degraded turns and
   is explicitly not an arm. The thesis now discloses this honestly, but T3 says “arm B = the
   close-out tree” and T5.5 requires the B re-run. There is no recorded architect waiver in
   `TASKS.md`/`BACKLOG.md`, and the auditor cannot grant one.
2. **Process / README remain open (T5.6).** There is no literal single close-out commit containing
   code, tests, evidence and thesis (currently `8172211` + `0de6037`); README has no X2 row and the
   stale M5 row (`README.md:37`) is still present. The README is auditor-owned and is only updated
   after a PASS; the `TASKS.md` gate status still says `audit-failed` (architect-owned).

---

## 5. Required remediation for this gate (bounded)

1. **Resolve the final-tree A/B requirement.** Either obtain and record an explicit architect waiver
   in `TASKS.md` for using the recorded `c0cf5d8` sample with checksum-only restamping (with the
   aborted final-tree attempt named), or run a fresh final-tree B/B+S2 arm from a fresh graph and
   replace the sample. Do not resample arm A. The thesis provenance paragraph is already accurate;
   it must match whichever decision is taken.
2. **Finish the process on that decision:** make the close-out commit (or record the architect’s
   acceptance of the split history), then on a PASS add the README X2 row with 44.7 % → 22.7 %,
   single seed / not <10 %, S2 outside the A/B, D15 contention and the aborted final-tree rerun; fix
   the stale M5 row (`README.md:37`). The auditor owns that README update.
3. Re-run `make audit` 0/0, lint/format, mypy strict, unit/contract/e2e, integration, concurrency
   and all replay checks after the decision; refresh the artefact stamps if any code/test/artifact
   changes. Do not merge before the re-audit.

---

## 6. Scope check

- No parked feature was implemented. The S2 commit path remains `reflect`; `TRUTH_FACT` is still
  refused; no task creation or world effects; D15/D16 remain parked. `bench/metrics.py`,
  `bench/postfix_trace.py` and `aborted-attempts.json` are evidence/reporting artefacts for existing
  X2-T5 requirements, not new roadmap scope.
- No `src/**`, `tests/**`, `benchmarks/**`, `world/**`, `scripts/**`, `Makefile`, DOCX, `TASKS.md`
  or `BACKLOG.md` was edited by this audit. The mutation copy lived under `/tmp`.
