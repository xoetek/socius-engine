# AUDIT_REPORT

Gate: X2 — narrator wired, repair measured, 80-tick A/B (X2-T5 close-out)
Commit: 015f88263b018a3ecbb496dcce0dc326e91e1121
Verdict: PASS
Ready for merge: yes

> Round 41 (auditor) — independent re-audit after the architect’s Round-39 waiver and the Round-40
> thesis/answer commit. This supersedes Round 39. Read-only audit of source/tests/benchmarks/DOCX;
> the only repository write in this round is the auditor-owned README status row and this report. No
> source, tests, benchmarks, world, scripts, Makefile, DOCX, `TASKS.md` or `BACKLOG.md` was edited and
> nothing was merged or pushed.
>
> **Tree audited.** Worktree `.worktrees/x2-s2-contract`, branch `feature/x2-s2-contract`, HEAD
> `015f88263b018a3ecbb496dcce0dc326e91e1121`; `main` is an ancestor and the worktree was clean before
> this round’s README/report edits. `TASKS.md` has the `Worktree:`/`Branch:` header and contains X2-T5.
>
> The Round-39 final-tree blocker is resolved by the architect’s recorded waiver (`TASKS.md`, Round 39
> reconciliation): arm B is the recorded `c0cf5d8` sample from a tree behaviourally identical to the
> close-out tree; the final-tree rerun is recorded as aborted and is not reproduced. The waiver is
> valid because `git diff c0cf5d8..HEAD -- src/` touches only `domain/decision.py` (digest exclusion)
> and `orchestrator/turn.py` (`error_detail` pointer), with no prompt/acceptance/activation/order/commit
> changes. The split history is explicitly accepted by the waiver. The thesis provenance paragraph and
> DOCX now carry the required wording. With the README X2 row added, the gate is complete.

---

## 1. Commands run (exact)

Run in `.worktrees/x2-s2-contract` with `UV_CACHE_DIR=/tmp/pi-uv-cache2` (the worktree `.runtime/cache`
is read-only in this sandbox). Docker via the host relay
(`DOCKER_HOST=tcp://localhost:2375`, `TESTCONTAINERS_HOST_OVERRIDE=localhost`).

| Command | Output |
|---|---|
| `make UV_CACHE_DIR=/tmp/pi-uv-cache2 audit` | `audit: 0 fail, 0 warn, 8 info` |
| `make UV_CACHE_DIR=/tmp/pi-uv-cache2 lint` | `All checks passed!` / `140 files already formatted` |
| `make UV_CACHE_DIR=/tmp/pi-uv-cache2 typecheck` | `Success: no issues found in 47 source files` |
| `uv run pytest tests/unit tests/contract tests/e2e -o addopts="" -q` | `250 passed in 2.13s` |
| `uv run pytest tests/integration -o addopts="" -q` | `45 passed in 13.50s` |
| `uv run pytest tests/concurrency -o addopts="" -q` | `6 passed in 29.92s` |
| `uv run socius replay …/ab-armA/demo-42/trace.jsonl --verify-checksums` | `replay ok 80 ticks (13 degraded), verified` |
| `uv run socius replay …/ab-armB-final/trace.jsonl --verify-checksums` | `replay ok 80 ticks (0 degraded), verified` |
| `uv run socius replay …/ab-armB-s2-final/trace.jsonl --verify-checksums` | `replay ok 80 ticks (5 degraded), verified` |
| `uv run socius replay …/benchmarks/evidence/postfix-rationale/trace.jsonl --verify-checksums` | `replay ok 1 tick, verified` |
| `uv run socius replay …/benchmarks/evidence/run-{1,2,3}/trace.jsonl --verify-checksums` | all `replay ok 50 ticks, verified` |
| `git diff --stat c0cf5d8..HEAD -- src` | only `domain/decision.py` and `orchestrator/turn.py` |
| `git diff --stat 8172211..HEAD -- src tests bench` | empty (artefact stamp valid) |
| `git merge-base --is-ancestor main HEAD` | rc=0 |
| `git status --short` | clean before the README/report edits |

`make audit` without the `UV_CACHE_DIR` override fails in this sandbox with `Could not acquire lock …
.runtime/cache`; that is an environment permission error, not a repository finding.

---

## 2. Evidence by task

| Task | Verdict | Evidence |
|---|---|---|
| **T1** S2 live | **PASS** | Per-role factory, `socius run` wiring, non-blocking `maybe_spawn`; B+S2 trace `system2_calls=8 skipped=72 committed=8 rejected=0 errors=0`; `system2_last_committed` at tick 70. |
| **T2.1–T2.4** repair fixes | **PASS** | Identity (`turn.py:83-99`), complete hint, `startable`/`BEGIN_TASK` rule, `ZDARZ t=… actor->target`, legend and `LOKALIZACJA`; named tests pass and fail under the previously verified mutations. |
| **T2b** diagnostics | **PASS** | Nested `agents[].rejected_attempts` digest exclusion; `test_nested_rejected_attempts_do_not_change_the_digest`; trace round-trip; `socius bench` wiring. |
| **T2c / T2d** | **PASS** | S2 contract refusals; `finish_reason="length"` retry, `E_TRUNCATED`, budget boundary, payload-source and one-rejection-per-attempt tests pass. |
| **T3** 80-tick A/B | **PASS** | A 38 turns / 16 degraded / 17 repairs (44.7 %), 0 closed; B 22 / 0 / 5 (22.7 %), 1 closed; B beats A. `E_STALE_SNAPSHOT` reported: B+S2 `stale_snapshot=3` (ticks 12/31/71), `degraded_reasons={"E_CYPHER_LEAK":2,"E_STALE_SNAPSHOT":3}`. Arm-B sample/restamp accepted by the architect’s Round-39 waiver; final-tree rerun aborted and recorded. |
| **T4** housekeeping | **PASS** | `summary.csv`/`ablations/summary.csv` stamped `8172211…`, `dirty=False`; no `src/tests/bench` change after the stamp; `scale.json` at `8172211` matches ch. 4/5 (`0.20/0.65/2.96`, `0.25/0.83/4.21`, `252.7/49.9/14.8`); evidence 3×50 replay-verified; DOCX rebuilt with the corrected values. |
| **T5.1** accepted S2 proposal | **PASS** | `system2_last_committed` producer/copy/digest exclusion/redaction/cadence tests; removing the copy or `redact()` fails the named tests. |
| **T5.2** required T2 tests | **PASS** | All named tests exist and fail under the relevant mutations; location line is budgeted and does not evict events at 1 200 tokens. |
| **T5.3** round-trip / bench | **PASS** | `TraceWriter` round-trip with `rejected_attempts`, `system2_last_rejection`, `system2_last_committed`; bench wiring; historical `E_COMMIT_REJECTED` reported as unrecoverable without guessing. |
| **T5.4** truncation/source | **PASS** | `finish_reason="length"` retry, `E_TRUNCATED`, 1 200-char boundary, raw/normalised `payload_source`, dedup. |
| **T5.5** A/B provenance | **PASS** | Full 40-char commits, `dirty`, commands, ticks, `reset_verified`, trace paths and metrics for A/B/B+S2. Residual field reachable via tracked `benchmarks/evidence/postfix-rationale/trace.jsonl` (`"Field required [rationale]"`, replay-verified). Final-tree rerun is `aborted-attempts.json` (40 ticks, 80/80 degraded), named as aborted, not an arm. Waiver accepted in `TASKS.md`. |
| **T5.6** thesis / README / artefacts | **PASS** | A/B table matches `ab-summary.json`: A `17 SPEAK/20 WAIT/1 BEGIN`, B `14/5/2/1`; `turn_errors` rows A `E_UNKNOWN_ACTION=17`, B `=3`; `E_JSON_PARSE` labelled rejection-only. Provenance paragraph names the two `src/` changes and `git diff c0cf5d8..HEAD -- src/`; DOCX rebuilt with `252,7`, `E_STALE_SNAPSHOT`, ticks 12/31/71, `4,21`, and the waiver wording. Auditor added the README X2 row and corrected the stale M5 row. |

---

## 3. Waiver and provenance check

The architect’s Round-39 reconciliation (`docs/engineering/TASKS.md:15-48`) is the binding resolution
of the “arm B = close-out tree” clause:

- `git diff --stat c0cf5d8..HEAD -- src` → `domain/decision.py` (26 lines changed; digest exclusion
  mapping only) and `orchestrator/turn.py` (7 lines; `error_detail` JSON-pointer only). No prompt,
  acceptance, activation, ordering or commit-path change.
- B is therefore the recorded 80-tick sample from a behaviourally identical tree, with checksum-only
  `recorded_digest` restamping. The thesis says exactly that and does not describe B as a run of the
  close-out tree.
- The fresh final-tree B attempt is recorded in `benchmarks/results/external/aborted-attempts.json`
  (40 ticks, 80/80 degraded, 223 attempts) and is explicitly not an arm. The waiver moves a fresh
  pinned-model B/B+S2 run, the transport `cause`, and a dropped-key counter to D16.
- The split history (`8172211`, `0de6037`, earlier T5 commits) is explicitly accepted by the waiver;
  no history rewrite or single squash is required.

These are documented limitations, not gate failures, under the architect-owned contract.

---

## 4. Blockers

None. The code, tests, evidence, thesis, DOCX and README status row are consistent with the active
X2 contract and the architect’s waiver.

Residual, explicitly waived/D16 items: the A/B is the recorded `c0cf5d8` sample rather than a fresh
final-tree run; the final-tree rerun aborted due to provider JSON-envelope drift; a fresh run on a
pinned model, the transport-failure `cause`, and a dropped-unknown-key counter belong to D16.

---

## 5. Required remediation for this gate

None for X2. The architect may update the `TASKS.md` status from `audit-partial` to accepted and then
request approval to merge. The auditor has updated the README X2/M5 status rows and this report; no
source or test remediation is required.

---

## 6. Scope check

- No parked feature was implemented. The S2 commit path remains `reflect`; `TRUTH_FACT` is still
  refused; no task creation or world effects; D15/D16 remain parked. The evidence/reporting additions
  (`bench/metrics.py`, `bench/postfix_trace.py`, `aborted-attempts.json`) support existing X2-T5
  requirements.
- No `src/**`, `tests/**`, `benchmarks/**`, `world/**`, `scripts/**`, `Makefile`, DOCX, `TASKS.md`
  or `BACKLOG.md` was edited by this audit. The only writes are `docs/engineering/AUDIT_REPORT.md`
  and the auditor-owned README status rows.
