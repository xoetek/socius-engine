# AUDIT_REPORT

Gate: X2 — post-merge re-check of `main` (accepted Round 41)
Commit: a407eb796f96a5fe10c86b3585921c37a9aaf687
Verdict: PASS
Ready for merge: yes (already merged at `5b49a3e`; no action required)

> Round 42 (auditor) — independent post-merge re-check of `main`. This supersedes the branch-side
> Round 41 report for the current tree. Read-only audit: no `src/**`, `tests/**`, `benchmarks/**`,
> `world/**`, `scripts/**`, `Makefile`, DOCX, `TASKS.md` or `BACKLOG.md` was edited. Only
> `docs/engineering/AUDIT_REPORT.md` was written. Nothing was merged or pushed.
>
> **Tree audited.** Main repository `/Users/marcinnisio/Repos/socius-engine`, branch `main`, HEAD
> `a407eb796f96a5fe10c86b3585921c37a9aaf687`. `main` is clean and includes the feature branch tip
> `513ca8a` via the merge `5b49a3e`; `git merge-base --is-ancestor 513ca8a HEAD` is true. The
> post-merge delta is documentation/workflow only: `TASKS.md`, `WORKFLOW.md`, `scripts/merge-gate.sh`,
> `scripts/preflight.sh`, plus the auditor-owned README/report; there is no `src/`, `tests/` or
> `bench/` delta from the audited X2 tree.

---

## 1. Commands run (exact)

Run from `/Users/marcinnisio/Repos/socius-engine`. The worktree `.runtime/cache` and root caches are
read-only in this sandbox, so cache paths were redirected to `/tmp`; the repository content was not
modified.

| Command | Output |
|---|---|
| `make UV_CACHE_DIR=/tmp/pi-uv-cache2 audit` | `audit: 0 fail, 0 warn, 8 info` |
| `RUFF_CACHE_DIR=/tmp/pi-ruff-cache make UV_CACHE_DIR=/tmp/pi-uv-cache2 lint` | `All checks passed!` / `140 files already formatted` |
| `MYPY_CACHE_DIR=/tmp/pi-mypy-cache make UV_CACHE_DIR=/tmp/pi-uv-cache2 typecheck` | `Success: no issues found in 47 source files` |
| `uv run pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `250 passed in 2.64s` |
| `uv run pytest tests/integration -o addopts="" -q -p no:cacheprovider` | `45 passed in 13.67s` |
| `uv run pytest tests/concurrency -o addopts="" -q -p no:cacheprovider` | `6 passed in 22.50s` |
| `uv run socius replay benchmarks/evidence/postfix-rationale/trace.jsonl --verify-checksums` | `replay ok 1 tick, verified` |
| `uv run socius replay benchmarks/evidence/run-{1,2,3}/trace.jsonl --verify-checksums` | all `replay ok 50 ticks, verified` |
| `git status --short` | clean |
| `git merge-base --is-ancestor 513ca8a HEAD` | rc=0 |
| `git diff --stat 5b49a3e..HEAD` | only `docs/engineering/TASKS.md` |

`make lint`/`make typecheck` without the cache overrides fail in this sandbox with `Operation not
permitted` writing `.ruff_cache`/mypy cache; that is an environment permission error, not a
repository finding. The equivalent commands above pass.

**Trace availability caveat.** The A/B raw traces are gitignored by policy and are not part of
`main`; B/B+S2 trace files are absent, and the local, ignored A trace under
`benchmarks/results/external/ab-armA` is a stale copy whose digest does not verify. Replay verification
of the A/B raw traces was performed on the audited feature worktree at `015f882`/`513ca8a` (Round 41).
The tracked artefact for the A/B numbers is `benchmarks/results/external/ab-summary.json`, which is in
`main` and is consistent with the thesis/README. The tracked postfix and 50-tick evidence traces
replay-verify on `main`. This is a raw-evidence availability caveat, not a code or summary failure.

---

## 2. Evidence by task (post-merge)

| Task | Verdict | Evidence |
|---|---|---|
| **T1** S2 live | **PASS** | `inference/factory.py`, `socius run` wiring, non-blocking `maybe_spawn`; B+S2 counters `8 calls / 72 skipped / 8 committed / 0 rejected`; accepted proposal in the trace (`system2_last_committed`). |
| **T2.1–T2.4** repair fixes | **PASS** | Server-owned identity, complete `json_object` hint, task `startable` rule, actor→target event lines, legend and location line; named tests in `test_x2_closeout.py`/`test_context_builder.py` pass and fail under the recorded mutations. |
| **T2b** diagnostics | **PASS** | Nested `rejected_attempts` excluded from `deterministic_digest`; `TraceWriter` round-trip; `socius bench` wiring; redaction/bounds tests. |
| **T2c / T2d** | **PASS** | S2 contract refusal for `ACTION_PROPOSAL`/`TRUTH_FACT`; `finish_reason="length"` retry, `E_TRUNCATED`, 1 200-char boundary, raw/normalised `payload_source`, one rejection per failed response. |
| **T3** 80-tick A/B | **PASS** | Tracked `ab-summary.json`: A 38 turns / 16 degraded / 17 repairs (44.7 %), 0 closed; B 22 / 0 / 5 (22.7 %), 1 closed; B beats A. B+S2 `stale_snapshot=3` (ticks 12/31/71, D15 contention) reported in `degraded_reasons`/`turn_errors`. Arm B is the recorded `c0cf5d8` sample under the architect’s `TASKS.md` Round-39 waiver; final-tree rerun is `aborted-attempts.json`, not an arm. |
| **T4** housekeeping | **PASS** | `summary.csv`/`ablations/summary.csv` stamped `8172211…`, `dirty=False`; `scale.json` at `8172211` matches thesis ch. 4/5; evidence 3×50 replay-verified; DOCX rebuilt with corrected values; audit 0/0. |
| **T5.1** accepted S2 proposal | **PASS** | `system2_last_committed` producer/copy/digest exclusion/redaction/cadence tests; removing copy or `redact()` fails the named tests. |
| **T5.2** required T2 tests | **PASS** | All named tests exist and fail under mutation; location line does not evict events at 1 200 tokens. |
| **T5.3** round-trip / bench | **PASS** | `TraceWriter` round-trip; bench wiring; historical `E_COMMIT_REJECTED` reported as unrecoverable without guessing. |
| **T5.4** truncation/source | **PASS** | Truncation retry, `E_TRUNCATED`, dialogue boundary, payload source and dedup covered. |
| **T5.5** provenance | **PASS** | `ab-summary.json` carries full 40-char commits, `dirty`, commands, ticks, `reset_verified`, metrics and trace paths; the post-fix diagnostic is tracked at `benchmarks/evidence/postfix-rationale/trace.jsonl` with `error_detail="Field required [rationale]"`. The final-tree rerun is named aborted, not an arm. Round-39 waiver recorded in `TASKS.md`. |
| **T5.6** thesis / README / artefacts | **PASS** | Thesis table matches `ab-summary.json` (`A: 17 SPEAK/20 WAIT/1 BEGIN`; B `14/5/2/1`; `turn_errors` A `E_UNKNOWN_ACTION=17`, B `=3`; `E_JSON_PARSE` rejection-only); provenance paragraph names the two `src/` changes and `git diff c0cf5d8..HEAD -- src/`; DOCX carries the corrected numbers; README X2/M5 rows are present. |

---

## 3. Merge and waiver record

- `main` contains the accepted feature tip `513ca8a` via `5b49a3e`; the branch X2 audit (Round 41,
  `015f882` + README/report) is the basis. The one-off merge-gate exception is recorded in
  `TASKS.md` and is not repeated for this post-merge check.
- Post-merge `main` has no source/test/bench change; only documentation/workflow and the
  `TASKS.md` acceptance record.
- The architect’s Round-39 waiver remains valid: `git diff c0cf5d8..HEAD -- src/` touches only
  `domain/decision.py` (digest exclusion) and `orchestrator/turn.py` (`error_detail` pointer); no
  prompt, acceptance, activation, ordering or commit-path change. The A/B sample is therefore the
  recorded sample from a behaviourally identical tree, not a fresh final-tree run.

---

## 4. Blockers

None. `main` contains the accepted X2 implementation, tests, tracked summaries/evidence, thesis,
DOCX and README status rows. The only residual is the intentionally untracked A/B raw traces, which
are not part of `main`; the tracked `ab-summary.json` is the A/B artefact and is consistent with the
thesis/README. The ignored stale A trace is local only and does not enter the tree.

---

## 5. Required remediation for this gate

None for X2. Optional hygiene for the next operator: remove or refresh the ignored local
`benchmarks/results/external/ab-armA` trace so a manual `socius replay` on a developer machine does
not use the stale copy; the tracked postfix/50-tick evidence already replays on `main`. Fresh A/B
runs, the transport-failure `cause` and the dropped-key counter remain D16 acceptance items, not X2
remediation.

---

## 6. Scope check

- No parked feature was implemented on `main` by this check. D15/D16/D18/D19 remain parked.
- No source, tests, benchmarks, world, scripts, Makefile, DOCX, `TASKS.md` or `BACKLOG.md` was edited
  by this audit; only `docs/engineering/AUDIT_REPORT.md` was written. Nothing was merged or pushed.
