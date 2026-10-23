# AUDIT_REPORT

Gate: X2 — narrator wired, repair measured, 80-tick A/B (X2-T5 close-out)
Commit: a232e0c6f08424cc39fe2f0854fee14e4808f52a
Verdict: PARTIAL
Ready for merge: no

> Round 37 (auditor) — independent verification of `AUDIT_ANSWERS.md` Round 36 and the Round-35
> remediation. This supersedes Round 35. The audit was read-only: no `src/**`, `tests/**`,
> `benchmarks/**`, `world/**`, `scripts/**`, `Makefile`, DOCX, `TASKS.md`, `BACKLOG.md` or source
> test was edited. `AUDIT_REPORT.md` is the only file written. README was deliberately **not**
> updated because the gate did not pass.
>
> **Tree audited.** Recorded worktree `.worktrees/x2-s2-contract`, branch
> `feature/x2-s2-contract`, HEAD `a232e0c6f08424cc39fe2f0854fee14e4808f52a`; `main`
> (`7e3c029df025e29a6794fa83f86704e152241878`) is an ancestor and the worktree is clean.
> `TASKS.md` has the `Worktree:` / `Branch:` header and contains X2-T5, so the gate is auditable.
>
> The mechanical gate is green and the Round-35 blockers are substantially fixed: the
> `E_STALE_SNAPSHOT` count is now in the tracked metrics, `scale.json` is regenerated, the thesis
> sentence is corrected, and the post-fix diagnostic trace reaches the required
> `rejected_attempts[].error_detail` path. The remaining issue is evidence consistency: the
> recomputed A metrics no longer match the A/B table, and the table mixes two different error
> denominators. The A/B sample also remains the recorded `c0cf5d8` run (checksum-restamped), not a
> run of the final tree; the final-tree rerun aborted and is recorded separately.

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
| `uv run pytest tests/unit tests/contract tests/e2e -o addopts="" -q` | `250 passed in 2.15s` |
| `uv run pytest tests/integration -o addopts="" -q` | `45 passed in 13.48s` |
| `uv run pytest tests/concurrency -o addopts="" -q` | `6 passed in 22.96s` |
| `uv run socius replay …/ab-armA/demo-42/trace.jsonl --verify-checksums` | `replay ok 80 ticks (13 degraded), verified` |
| `uv run socius replay …/ab-armB-final/trace.jsonl --verify-checksums` | `replay ok 80 ticks (0 degraded), verified` |
| `uv run socius replay …/ab-armB-s2-final/trace.jsonl --verify-checksums` | `replay ok 80 ticks (5 degraded), verified` |
| `uv run socius replay …/benchmarks/evidence/postfix-rationale/trace.jsonl --verify-checksums` | `replay ok 1 tick, verified` |
| `uv run socius replay …/benchmarks/evidence/run-{1,2,3}/trace.jsonl --verify-checksums` | all `replay ok 50 ticks, verified` |
| `git status --short` | clean |
| `git merge-base --is-ancestor main HEAD` | rc=0 |

`make audit` without the `UV_CACHE_DIR` override fails in this sandbox with `Could not acquire
lock … .runtime/cache`; that is an environment permission error, not a repository finding. The
audit script and all `uv` commands above pass.

---

## 2. Evidence by task

| Task | Verdict | Evidence |
|---|---|---|
| **T1** S2 live | **PASS** | Per-role factory, `socius run` wiring and non-blocking `maybe_spawn`; B+S2 trace `system2_calls=8 skipped=72 committed=8 rejected=0 errors=0`; `system2_last_committed` at tick 70. |
| **T2.1–T2.4** repair fixes | **PASS** | Identity (`turn.py:83-99`), complete hint, `startable`/`BEGIN_TASK` rule, `ZDARZ t=… actor->target`, legend and `LOKALIZACJA` line. The named tests pass and fail under the mutations in §4 of the Round-35 report; no regression in this round. |
| **T2b** diagnostics | **PASS** | Nested `agents[].rejected_attempts` exclusion in `deterministic_digest`; `test_nested_rejected_attempts_do_not_change_the_digest`; `TraceWriter` round-trip; `socius bench` wiring. |
| **T2c / T2d** | **PASS** | S2 contract refusal tests; truncation retry, budget boundary, payload-source and one-rejection-per-attempt tests pass. |
| **T3** 80-tick A/B | **PARTIAL** | A/B core reproduces: A 38 turns, 16 degraded, 17 repairs (44.7 %), 0 closed; B 22 turns, 0 degraded, 5 repairs (22.7 %), 1 closed; B beats A; no `E_SCHEMA_TYPE` UUID error. The required `E_STALE_SNAPSHOT` count is now present: B+S2 `stale_snapshot=3`, ticks 12/31/71. **But the recomputed A metric block and the thesis table disagree** (see §3). The A/B sample is also the recorded `c0cf5d8` run, checksum-restamped, not a final-tree run (see T5.5). |
| **T4** housekeeping | **PASS** | `summary.csv`/`ablations/summary.csv` stamped `95c1cbb…`, `dirty=False`, no `src/tests/bench` change after the stamp; `scale.json` regenerated at `95c1cbb` with the values quoted in ch. 4/5; evidence 3×50 replay-verified; audit 0/0; DOCX newer than its sources and contains `250,8`, `E_STALE_SNAPSHOT`, `ticki 12, 31 i 71`, `4,18` and no `259,1`. There is still no literal single close-out commit (see T5.6). |
| **T5.1** accepted S2 proposal | **PASS** | `TickReport.system2_last_committed` excluded from the digest; producer and trace-copy tests; producer redaction test; cadence-skip test. The producer/redaction tests fail if the copy or `redact()` is removed. |
| **T5.2** required T2 tests | **PASS** | All named tests exist and fail under the relevant mutations; location line is budgeted and does not evict events at 1 200 tokens. |
| **T5.3** round-trip / bench | **PASS** | `TraceWriter` round-trip with `rejected_attempts`, `system2_last_rejection` and `system2_last_committed`; `socius bench` wiring; historical `E_COMMIT_REJECTED` reported as unrecoverable without guessing. |
| **T5.4** truncation/source | **PASS** | `finish_reason="length"` retry with a larger budget, `E_TRUNCATED`, 1 200-char boundary, raw/normalised `payload_source`, and one rejection per provider attempt are covered. |
| **T5.5** A/B provenance | **PARTIAL** | Full 40-char commits, `dirty`, commands, ticks, `reset_verified`, trace paths and metrics are present for A, B and B+S2. The residual field is now reachable at `agents[].rejected_attempts[].error_detail` through the tracked post-fix trace (`benchmarks/evidence/postfix-rationale/trace.jsonl`, `"Field required [rationale]"`, replay-verified). **Residual caveats:** arm A's command is reconstructed, not captured; the B/B+S2 `recorded_digest` values were checksum-restamped rather than produced by the final tree; and a fresh final-tree B run aborted at 40 ticks with 80/80 degraded turns (`benchmarks/results/external/aborted-attempts.json`). The abort is transparently recorded and not reported as an arm, but it means the A/B sample is not from the final tree. |
| **T5.6** thesis / README / artefacts | **PARTIAL** | Thesis §5.7 now reports the measured 3 `E_STALE_SNAPSHOT` turns and the corrected scale numbers; DOCX rebuilt; scale/evidence/matrix regenerated. **Remaining:** the thesis A/B table does not match the recomputed tracked A metrics (see §3); the table mixes `metrics.errors` and `metrics.turn_errors` definitions; README still has no X2 row and the stale M5 row (`README.md:37`) — correctly deferred on a non-passing gate; no single close-out commit. |

---

## 3. Hard finding: the A/B table and the tracked A metric block disagree

The new shared extractor (`bench/metrics.py:43`) counts `actions` only for non-degraded turns. When
`--assemble` recomputed the historical arm summaries from their traces, the A block changed from the
old 20-WAIT figure to 4 WAIT:

`benchmarks/results/external/ab-summary.json` → `A_baseline.metrics.actions`:

```json
{"BEGIN_TASK": 1, "SPEAK_TO": 17, "WAIT": 4}
```

The thesis table still says (`docs/thesis/ch5.md:102`):

```text
| Akcje | 17 SPEAK, 20 WAIT, 1 BEGIN | 14 SPEAK, 5 WAIT, 2 BEGIN, 1 COMPLETE |
```

The 20 WAIT figure counts all 38 A turns (including the 16 degraded turns); the tracked metric block
counts only the 22 non-degraded turns. Both are derivable from the trace, but they are not the same
metric and the thesis cites the tracked summary as the artefact. The B row is identical under both
definitions because B has 0 degraded turns, so the table gives no clue which denominator it uses.

The error rows have the same ambiguity. The recomputed A block has
`metrics.errors = {}` (the old trace has no `rejected_attempts`), while the thesis reports
`E_UNKNOWN_ACTION 17` and `E_TASK_ILLEGAL_TRANSITION 12`; those numbers exist only in
`A_baseline.metrics.turn_errors`. Conversely, the B row reports `E_UNKNOWN_ACTION 0`, but the B
trace’s `turn_errors` contains **3** `E_UNKNOWN_ACTION` entries (the downstream validation error after
`E_JSON_PARSE`); only `metrics.errors` is 0. The table therefore mixes `metrics.errors` for B with
`metrics.turn_errors` for A, without saying so.

This is a gate evidence breach: the thesis numbers cannot be reproduced from the cited tracked
metric block under one definition. The code and the `E_STALE_SNAPSHOT` fix are sound; the metric
definition and the table need to be reconciled.

Reproduction (read-only):

```text
$ python3 - <<'PY'
import json, collections, pathlib
rows=[json.loads(l) for l in pathlib.Path(
  'benchmarks/results/external/ab-armA/demo-42/trace.jsonl').read_text().splitlines()]
turns=[a for r in rows for a in r.get('agents',[]) if a.get('action_type')!='ROUTINE']
print('all', collections.Counter(a.get('action_type') for a in turns))
print('nondeg', collections.Counter(a.get('action_type') for a in turns if not a.get('degraded')))
PY
all Counter({'WAIT': 20, 'SPEAK_TO': 17, 'BEGIN_TASK': 1})
nondeg Counter({'SPEAK_TO': 17, 'WAIT': 4, 'BEGIN_TASK': 1})
```

---

## 4. Mutation check for the new metric extractor

Run against a `/tmp` copy of `bench/`; the repository was not edited.

| Removed/changed behaviour | Result |
|---|---|
| `degraded_reasons` / `turn_errors` / `stale_snapshot` extraction in `bench/metrics.py` | `test_degraded_turn_reasons_and_stale_snapshot_are_counted` **failed** |

The metrics from the two historical B traces also reproduce exactly from those traces
(`metrics_from_reports(_reports_from_trace(...)) == summary.metrics` for both), including
`stale_snapshot=3` for B+S2. The new test is real.

---

## 5. Blockers

1. **A/B evidence consistency (T3/T5.6).** The tracked `A_baseline.metrics.actions` is
   `WAIT=4`, while the thesis table says `20 WAIT`; `A_baseline.metrics.errors` is empty, while the
   table uses `turn_errors` counts; the B row says `E_UNKNOWN_ACTION 0`, while the B
   `turn_errors` is 3. The table and the artefact must use one explicit definition.
2. **Provenance remains partial (T5.5).** The A/B/B+S2 traces are the recorded `c0cf5d8` sample with
   checksum-only restamping; the final-tree rerun aborted (`aborted-attempts.json`, 40 ticks,
   80/80 degraded) and is not an arm. Arm A's command is reconstructed. This is disclosed, but it
   is not a final-tree measurement and the thesis does not discuss the aborted attempt.
3. **Process:** no literal single close-out commit (the work is spread over `2e9a546`, `95c1cbb`,
   `6f1e5eb`, `3b60860`, `a232e0c` plus merges), and README still lacks the X2 row / has the stale
   M5 row. The README is auditor-owned and must be updated only after a passing gate.

---

## 6. Required remediation for this gate (bounded)

1. **Reconcile the A/B table with the tracked metric block.** Either count actions/errors over all
   turns in `metrics_from_reports` (restoring `WAIT=20` for A) or update the thesis table to the
   non-degraded definition (`WAIT=4`) and state it. Apply the same definition to A and B; for the
   error rows, either use `turn_errors` consistently (A 17/12, B 3 `E_UNKNOWN_ACTION`) or label the
   table as rejection-only and provide the turn-error table separately. Re-assemble the summaries
   from the traces after the change.
2. **Record the provenance decision explicitly.** State in the thesis/`AUDIT_ANSWERS` that the A/B
   sample is the recorded `c0cf5d8` run, checksum-restamped, and that the final-tree B rerun aborted
   at 40 ticks/80 degraded turns with the reason in `aborted-attempts.json`; or obtain an architect
   waiver for a fresh post-fix arm. Do not re-sample arm A.
3. **Finish the README on a passing gate:** add the X2 row with the final 44.7 % → 22.7 % A/B,
   single-seed/not <10 %, S2 outside the A/B, D15 contention and the aborted final-tree rerun; fix
   the stale M5 row (`README.md:37`). Also make the single close-out commit, or record the architect’s
   acceptance of the multi-commit history.
4. Re-run the full gate after 1–3: `make audit` 0/0, lint/format, mypy strict, unit/contract/e2e,
   integration, concurrency, and replay verification for every cited trace; refresh the artefact
   stamps. Do not merge before the re-audit.

---

## 7. Scope check

- No parked feature was implemented. The S2 commit path remains `reflect`; `TRUTH_FACT` is still
  refused; no task creation or world effects; D15/D16 remain parked. The new `bench/metrics.py`,
  `bench/postfix_trace.py` and `aborted-attempts.json` are evidence/reporting artefacts for the
  existing X2-T5 requirements, not new roadmap scope.
- No `src/**`, `tests/**`, `benchmarks/**`, `world/**`, `scripts/**`, `Makefile`, DOCX,
  `TASKS.md` or `BACKLOG.md` was edited by this audit. The mutation copy lived under `/tmp`.
