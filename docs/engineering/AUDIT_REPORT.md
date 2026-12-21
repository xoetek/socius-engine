# AUDIT_REPORT

Gate: D70
Commit: e1998c2af897c49b1e67c1cb3740262afe7f9a6a
Verdict: FAIL
Ready for merge: no
Waiver: none

> Round 98 — independent feature audit of **D70** (provider-run efficiency: V1 prompt-diff
> classifier, V4 matrix workers, V5 summary fields, V6 eligibility rule, V3 pre-run procedure,
> riders R-a/R-b) on `feature/d70-provider-run-efficiency`. Contract read from `main`
> (`docs/engineering/TASKS.md`: `Gate: D70`, `Worktree: .worktrees/d70-provider-run-efficiency`,
> `Branch: feature/d70-provider-run-efficiency`, `Lifecycle: feature`), resolved with
> `automation/workflow/gate-root.sh --status`. All evidence was read and all commands were run in
> the recorded worktree, never from `main`'s older `AUDIT_REPORT.md`. Read-only audit: only this
> file was written and committed; no source, test, benchmark, tool, workflow or other evidence file
> was edited; nothing was merged or pushed.

---

## 1. Tree audited

| Field | Value |
|---|---|
| Worktree | `/Users/marcinnisio/Repos/socius-engine/.worktrees/d70-provider-run-efficiency` (matches `TASKS.md`) |
| Branch | `feature/d70-provider-run-efficiency` (matches `TASKS.md`) |
| Audited commit (branch HEAD before this report) | `e1998c2af897c49b1e67c1cb3740262afe7f9a6a` (`D70: provider-run efficiency (...)`) |
| Branch base / gate-open base | `161de51a55620aa68edb3306a1531899d40de2f7` |
| Current `main` | `d0dcf9887301ca3bfe844c97885492148d2d91eb` (contains `161de51` plus the gate-opening/bookkeeping commits) |
| Worktree state | **dirty** (`git status --porcelain` non-empty before and throughout the audit; see §2 B1) |
| Contract header | `Gate: D70`, `Lifecycle: feature`, `Worktree: .worktrees/d70-provider-run-efficiency`, `Branch: feature/d70-provider-run-efficiency` |
| Waiver | none recorded in `TASKS.md` for D70 |

```text
$ automation/workflow/gate-root.sh --status
Gate: D70
Lifecycle: feature
Branch: feature/d70-provider-run-efficiency
Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d70-provider-run-efficiency
HEAD: e1998c2
Contains main: yes
Clean: no
Contract: /Users/marcinnisio/Repos/socius-engine/docs/engineering/TASKS.md
Evidence: /Users/marcinnisio/Repos/socius-engine/.worktrees/d70-provider-run-efficiency

$ git status --porcelain=v1
 M benchmarks/results/ablations/summary.csv
 M benchmarks/results/ablations/summary.json
 M benchmarks/results/summary.csv
 M benchmarks/results/summary.json
 M docs/engineering/AUDIT_ANSWERS.md
?? benchmarks/results/external/ab-armB-d70-base/
?? benchmarks/results/external/ab-armB-d70/
?? benchmarks/results/external/ab-d70-manifests/

$ git diff --name-status main...HEAD
M	benchmarks/harness/ab_external.py
M	benchmarks/harness/metrics.py
M	docs/engineering/WORKFLOW.md
M	src/socius_engine/domain/decision.py
M	src/socius_engine/domain/errors.py
A	src/socius_engine/graph/cypher/write/G6_read_node_version.cypher
M	src/socius_engine/graph/writer.py
M	src/socius_engine/inference/capabilities.py
M	src/socius_engine/inference/client.py
M	src/socius_engine/orchestrator/gatekeeper.py
M	src/socius_engine/orchestrator/turn.py
A	tests/integration/test_d70_conflict_retry.py
M	tests/unit/test_ab_external.py
M	tests/unit/test_ab_metrics.py
A	tests/unit/test_d70_conflict_retry.py
A	tests/unit/test_prompt_manifest.py
A	tools/prompt_manifest.py
```

---

## 2. Blocking findings

### B1 — Worktree is dirty; D70 evidence, answers and mock re-stamp are not committed

`gate-root.sh --status` reports `Clean: no`. The implementation commit `e1998c2` contains only the
code/tests/`WORKFLOW.md` diff; it does **not** contain the D70 `AUDIT_ANSWERS.md`, the re-stamped
benchmark summaries, or any of the untracked external evidence/manifests.

- `git show HEAD:docs/engineering/AUDIT_ANSWERS.md` is the **old D49 handoff** (`Gate: D49`,
  `Round: D49-R1`), not D70. The D70 answers exist only as an uncommitted worktree modification.
- In that uncommitted file, **`A9 — No regression`**, **`A10 — Scope boundary`** and **`Recorded
  pair numbers`** are still placeholders (`Filled after ...`, `TBD after the treatment arm
  completes`). No regression commands or scope/companion-edit disclosure are committed.
- The mock re-stamp (`benchmarks/results/{summary,ablations/summary}.{csv,json}`) and all three
  external evidence directories are uncommitted/untracked. Their content is otherwise consistent
  (0 non-commit/wall/dirty CSV diffs, 30/30 and 40/40 rows), but it is not part of the audited
  branch.
- Because the committed tree still carries the old D49 stamp `adb4834` in both CSVs while 15
  `src/`/`tests/`/`benchmarks/harness` files changed in `adb4834..e1998c2`,
  `tools/audit_repo._benchmark_neutral("adb4834", "e1998c2")` is `False`: a clean checkout of
  `e1998c2` would fail `make audit` on both benchmark artefacts. The local `make audit` output below
  (`0 fail`) is produced only by the uncommitted working-tree re-stamp, so it is not evidence about
  the committed gate commit.
- `TASKS.md` requires “One commit per gate that contains the whole gate (code, tests, evidence)” and
  the D70 Definition of Done requires the recorded pair and mock re-stamp to be **committed**. This
  is not satisfied.

### B2 — The recorded provider pair is invalid (dirty treatment arm + provider outage)

`benchmarks/results/external/ab-armB-d70/summary.json` (untracked) directly contradicts the A8
claim that both arms have `dirty=false`:

| Field | Base `ab-armB-d70-base/summary.json` | Treatment `ab-armB-d70/summary.json` |
|---|---|---|
| `commit` | `161de51a55620aa68edb3306a1531899d40de2f7` (matches base) | `e1998c2af897c49b1e67c1cb3740262afe7f9a6a` (matches implementation) |
| `dirty` | `False` | **`True`** — required `dirty=false` |
| `reset_verified` | `True` | `True` |
| `ticks_completed / requested` | `80 / 80` | `80 / 80` |
| `degraded / turns` | `32 / 77` (`0.4156`) | **`152 / 174` (`0.8736`)** |
| `degraded_reasons` | `E_SCHEMA_TYPE 1`, `E_STALE_SNAPSHOT 26`, `E_TASK_REQUIREMENT_UNMET 5` | `InferenceClientError 149`, `E_SCHEMA_TYPE 1`, `E_TASK_REQUIREMENT_UNMET 2` |
| `transport_causes` | — | **`RetryableError: ConnectError` × 149** |
| V5 `usage` / `incomplete` / `degraded_rate` / `conflict_retry` | absent (old harness at base) | present: `calls=189 attempts=500 tokens=139547/34756/174303`, `incomplete=false`, `degraded_rate=0.8736`, `conflict_retry=1` |

149 of 174 treatment turns were transport failures (`InferenceClientError:
RetryableError: ConnectError` to `https://api.deepseek.com`), not a valid before→after
measurement. The contract's BLOCKED clause covers “the provider unreachable after the harness
retries”, but `AUDIT_ANSWERS.md` says `Status: READY_FOR_AUDIT`, records no BLOCKED status, and
supplies no exact command/trace excerpt/waiver. The mandated before→after
`E_STALE_SNAPSHOT`/degraded numbers are not filled in (`Recorded pair numbers` = TBD). Consequently
D70-T6's recorded-pair evidence and A8 are not satisfied.

### B3 — V4 429/5xx backoff cannot recover a transient failure once an arm has started writing

`_execute_arm` wraps the whole `runner` (`_run`) in `_retry_transient`
(`benchmarks/harness/ab_external.py:852`), but `_run` refuses to start when `trace.jsonl` already
exists (`:456-457`) and `TraceWriter(trace_path)` creates that file before the tick loop (`:547`;
`src/socius_engine/telemetry/tracing.py:27-31`). A 429/5xx during provider calls therefore fails
mid-run, leaving `trace.jsonl`; the arm-level retry calls `_run` again and immediately raises
`SystemExit("refusing to reuse run directory: ... trace.jsonl already exists")`. `_retry_transient`
catches only `Exception` (not `SystemExit`), and `_execute_arm` records the arm `failed`. The unit
tests only exercise `_retry_transient` and an injected `run_one`, never the real `_run` trace path,
so the required V4 backoff is not effective for the provider-run failure class it targets.

### B4 — V3 procedure deviation / missing architect base record

V3 (`docs/engineering/WORKFLOW.md:753-765`) says the **architect** pre-runs the base arm from the
branch-base commit on the host and records the base commit + base manifest in gate evidence. A8
states no architect pre-run existed in the worktree and the **implementer** instead ran the base
from `/private/tmp/d70-base`. The base summary itself is consistent (`161de51`, `dirty=false`,
`reset_verified=true`, 80/80), but the mandated architect pre-run/record is missing and no
serial-fallback reason was recorded.

---

## 3. Task-by-task evidence

| Task | Verdict | Evidence |
|---|---|---|
| D70-T1 V1 classifier/manifest/eligibility | PASS (code/tests) | `tools/prompt_manifest.py` covers S1/S2 prompts, both `_structured_hint` capability probes, action/S2 schemas, repair texts + mock repair notes, fixture SHA-256, budgets 1200/1600, ticks/mode and deterministic mock contexts; no network/no writes test; recorded manifest pair is byte/value-identical (`base.json == new.json ==` current-tool output; manifest content SHA `d0be97ac…`, file SHA `a373b9f4…`); unit suite `1051 passed`. |
| D70-T2 V4 matrix workers | **FAIL** | `--workers` 1..4, per-arm DB, deterministic sorted matrix assembly, failed/incomplete records and tests are present and pass, **but** real mid-run 429/5xx arm retry is broken by the existing-`trace.jsonl` guard (§2 B3). |
| D70-T3 V5 summary fields | PASS (code/tests) | `summary.json` shaping adds `usage`/`incomplete`/`incomplete_reason`/`degraded`/`turns`/`degraded_rate`/`degraded_reasons`/`conflict_retry`/`database`, keeps existing serial keys; `metrics_from_reports` adds `degraded_rate`/`conflict_retry`; treatment summary contains the V5 block; unit tests pass. |
| D70-T4 V6/V3 in WORKFLOW | PARTIAL | `WORKFLOW.md:714-768` has eligibility rule, evidence format, V3 procedure and cross-links; however the V3 architect pre-run obligation was not followed (§2 B4). |
| D70-T5 R-a/R-b | PASS (code/tests) | `turn.py:1175-1201` retries once on `REGENERATE` from fresh `prepare()`, restores repeat reference, records detail, caps at 1; `REJECT` not retried; `conflict_retry` digest-excluded (`decision.py:373-374`); `errors.py` / `writer.py` / `gatekeeper.py` carry guard/node/expected/actual and G6 actual read; unit 6 passed, real-Neo4j integration 3 passed (two-agent contention, exhausted retry, per-node CAS). |
| D70-T6 Evidence and regression | **FAIL** | Provider pair invalid (`dirty=True`, 149 `ConnectError` transport failures), pair numbers TBD, evidence/re-stamp/answers uncommitted, committed branch fails bench stamp; see §2 B1/B2/B4. |
| A1/A2 manifest + eligibility | PASS | Manifest fields/change-detection tests pass (`tests/unit/test_prompt_manifest.py`, included in 1051); eligibility recomputed `pair_required: true`, `reasons: ["no_prior_activation"]`, `changed_hashes: []`; zero activation reported as negative result. |
| A3/A4 V4/V5 implementation+tests | PARTIAL | Tests and shapes present; V4 real retry defect (§2 B3). |
| A5/A6 R-a/R-b | PASS | Unit + integration evidence verified independently below. |
| A7 V6/V3 docs | PARTIAL | Section present; V3 procedure not followed (§2 B4). |
| A8 evidence | **FAIL** | Manifest pair unchanged is verified; mock re-stamp is behaviorally neutral but uncommitted; provider pair invalid and numbers TBD (§2 B1/B2/B4). |
| A9 regression | **FAIL** | Section is uncommitted placeholder; independently run commands below pass code tests/lint/types, but the committed branch's `make audit` benchmark stamp would fail. |
| A10 scope boundary | **FAIL** | Section uncommitted placeholder; no committed changed-file/companion-edit disclosure. Committed diff touches only allowed areas plus companion edits (`errors.py`, `writer.py`, G6 cypher, `inference/client.py`, `capabilities.py`, `gatekeeper.py`), but the required disclosure is missing. No forbidden `TASKS.md`/`BACKLOG.md`/`README.md`/`docs/thesis/**`/DOCX/automation/Makefile/world edit. |

### Commands run in the recorded worktree

| Command | Output |
|---|---|
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `221 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/d70-audit-mypy .venv/bin/mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference` | `Success: no issues found in 50 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `1051 passed in 3.85s` (`rc=0`) |
| `.venv/bin/python -m pytest tests/unit/test_prompt_manifest.py tests/unit/test_d70_conflict_retry.py tests/unit/test_ab_external.py tests/unit/test_ab_metrics.py -q -p no:cacheprovider` | all targeted tests passed (`rc=0`) |
| Real-Neo4j integration (existing loopback Neo4j 5.26 container via environment-only `PYTHONPATH=/tmp/d70-shim`, tests unchanged) | `tests/integration/test_d70_conflict_retry.py`: `3 passed in 0.29s`; full `tests/integration`: `152 passed in 14.90s` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY PYTHONPATH=/tmp/d70-shim .venv/bin/python -m pytest tests/concurrency -o addopts="" -q -p no:cacheprovider` | `6 passed in 5.13s` (`rc=0`) |
| `make audit` (dirty worktree, uncommitted re-stamp present) | `audit: 0 fail, 1 warn, 6 info` (`rc=0`); WARN is the documented TD-010 DOCX checkout-mtime artefact. **Not valid for committed `e1998c2`**: committed CSVs are stamped `adb4834`, `_benchmark_neutral(adb4834, e1998c2) = False`, 15 changed `src`/`tests`/`benchmarks/harness` files. |
| `git diff --check` | `rc=2` — uncommitted re-stamped CSVs have trailing-whitespace/CRLF warnings on inserted lines (untracked/committed state issue, not a source diff). |
| `.venv/bin/python tools/prompt_manifest.py manifest --s2 --fixture world/demo_v1.json` vs recorded `new.json` | equal (`manifest equals recorded new: True`); base/new file SHA-256 both `a373b9f429626cff757989fdf7330197bb8416f7548749b2875b4a99040c425d` |
| `prompt_manifest.py eligibility --base base.json --new new.json --activation-count 0` | `pair_required: true`, `reasons: ["no_prior_activation"]`, `changed_hashes: []` |

---

## Verdict

FAIL

## Blockers

1. **Dirty worktree / uncommitted evidence and re-stamp:** `gate-root.sh --status` says
   `Clean: no`; D70 `AUDIT_ANSWERS.md` (A9/A10/pair numbers placeholders), benchmark re-stamp and
   all external evidence are uncommitted/untracked; the committed `e1998c2` tree is the old D49
   answers plus a stale benchmark stamp that would fail `make audit`.
2. **Invalid recorded provider pair:** treatment `summary.json` has `dirty=True` (required
   `dirty=false`), 149/174 turns failed with `InferenceClientError: RetryableError: ConnectError`
   (`degraded=152/174 = 0.8736` vs base `32/77 = 0.4156`), and the required before→after numbers are
   `TBD`. Provider-unreachable evidence must be handled per the BLOCKED clause or re-run cleanly.
3. **V4 arm-level backoff is ineffective after trace creation:** `_run` refuses an existing
   `trace.jsonl` (`ab_external.py:456-457`) created before the tick loop (`:547`), so a mid-run
   429/5xx retry always fails with `SystemExit`; no test exercises the real `_run` retry path.
4. **V3 architect base pre-run missing:** base arm was run by the implementer, not pre-run/recorded
   by the architect as required; no fallback reason recorded.

## Required remediation for this gate

1. Fix V4 transient backoff so a 429/5xx during a matrix arm is actually retried without failing on
   a pre-existing trace (e.g. retry at the inference-call boundary, or clean/resume the arm's
   partial output on retry); add a test that exercises the real trace/run path, not only an
   injected `run_one`.
2. Re-run the required recorded provider pair with a reachable provider, clean commit
   `dirty=false`, `reset_verified=true`, 80 ticks, seed 42, `deepseek-flash`, `--s2
   --capture-rejections`, base `161de51` vs implementation commit; record the before→after
   `E_STALE_SNAPSHOT`/degraded and V5 fields in `AUDIT_ANSWERS.md` with the single-seed caveat. If
   the provider remains unreachable, set `Status: BLOCKED` with the exact command, trace excerpt and
   commit per the BLOCKED clause rather than presenting the failed run as a READY pair. Record the
   V3 base pre-run/architect record (or the serial-fallback reason).
3. Complete and commit `AUDIT_ANSWERS.md` A8/A9/A10 (including the companion-edit disclosure:
   `domain/errors.py`, `graph/writer.py`, `graph/cypher/write/G6_read_node_version.cypher`,
   `inference/capabilities.py`, `inference/client.py`, `orchestrator/gatekeeper.py`) and commit the
   mock re-stamp plus `benchmarks/results/external/ab-armB-d70-base/summary.json`,
   `ab-armB-d70/summary.json` and `ab-d70-manifests/{base,new,eligibility}.json` in the evidence
   commit so the worktree is clean and `make audit` passes on the committed branch. Do not merge
   until the auditor re-audits.
