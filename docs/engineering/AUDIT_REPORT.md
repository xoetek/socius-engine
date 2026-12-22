# AUDIT_REPORT

Gate: D70
Commit: fefbb823230d32d534a7fe3dbc80822fd1275f5b
Verdict: PASS
Ready for merge: yes
Waiver: none

> Round 99 — independent feature audit of **D70** (provider-run efficiency: V1 prompt-diff
> classifier/manifest/eligibility, V4 matrix workers, V5 summary fields, V6 eligibility rule, V3
> base pre-run procedure, riders R-a/R-b) on `feature/d70-provider-run-efficiency`. Contract read
> from `main` (`docs/engineering/TASKS.md`: `Gate: D70`,
> `Worktree: .worktrees/d70-provider-run-efficiency`, `Branch:
> feature/d70-provider-run-efficiency`, `Lifecycle: feature`), resolved with
> `automation/workflow/gate-root.sh --status`. All evidence was read and every command was run in
> the recorded worktree, never from `main`'s older report. Read-only audit: only this file was
> written and committed; no source, test, benchmark, tool, workflow or other evidence file was
> edited; nothing was merged or pushed.

---

## 1. Tree audited

| Field | Value |
|---|---|
| Worktree | `/Users/marcinnisio/Repos/socius-engine/.worktrees/d70-provider-run-efficiency` (matches `TASKS.md`) |
| Branch | `feature/d70-provider-run-efficiency` (matches `TASKS.md`) |
| Audited commit (branch HEAD before this report) | `fefbb823230d32d534a7fe3dbc80822fd1275f5b` (`D70 evidence: clean provider pair, mock re-stamp, manifests, D70-R2 answers`) |
| Implementation code commit | `4e9d3e9133ac12932b5c187eec3c4090687190af` (B3 remediation on `e1998c2`; no source/tests/harness change between it and `fefbb82`) |
| Branch base / gate-open base | `161de51a55620aa68edb3306a1531899d40de2f7` |
| Current `main` | `d0dcf9887301ca3bfe844c97885492148d2d91eb` (`main` is an ancestor of the audited branch) |
| Worktree state | **clean** (`git status --porcelain` empty) |
| Contract header | `Gate: D70`, `Lifecycle: feature`, `Worktree: .worktrees/d70-provider-run-efficiency`, `Branch: feature/d70-provider-run-efficiency` |
| Waiver | none recorded in `TASKS.md` for D70 |

```text
$ automation/workflow/gate-root.sh --status
Gate: D70
Lifecycle: feature
Branch: feature/d70-provider-run-efficiency
Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d70-provider-run-efficiency
HEAD: fefbb82
Contains main: yes
Clean: yes
Contract: /Users/marcinnisio/Repos/socius-engine/docs/engineering/TASKS.md
Evidence: /Users/marcinnisio/Repos/socius-engine/.worktrees/d70-provider-run-efficiency
```

Changed files vs `main...HEAD` stay inside the gate scope: `tools/prompt_manifest.py`,
`benchmarks/harness/{ab_external,metrics}.py`, benchmark re-stamp + external evidence,
`docs/engineering/{WORKFLOW,AUDIT_ANSWERS,AUDIT_REPORT}.md`, disclosed companion edits
(`domain/errors.py`, `graph/writer.py`, `graph/cypher/write/G6_read_node_version.cypher`,
`inference/{capabilities,client}.py`, `orchestrator/gatekeeper.py`), `orchestrator/turn.py`,
`domain/decision.py`, and tests. No `TASKS.md`, `BACKLOG.md`, `README.md`, `docs/thesis/**`, DOCX,
`world/`, `automation/` or `Makefile` edit.

---

## 2. Verification of Round 98 blockers

| Round 98 blocker | Status | Evidence |
|---|---|---|
| B1 — dirty worktree / uncommitted evidence and stale bench stamp | **Resolved** | `gate-root.sh --status` reports `Clean: yes`; `fefbb82` commits `AUDIT_ANSWERS.md`, the mock re-stamp and all three external evidence directories; `git diff --check` (excluding the repo's CRLF CSV artefacts) is clean; clean-tree `make audit` reports `0 fail, 1 warn, 8 info` (`rc=0`), with `INFO bench stamped 4e9d3e91…; only docs/artefacts changed since…` on both CSVs. `AUDIT_ANSWERS.md` A9/A10/pair numbers are filled in and committed. |
| B2 — invalid provider pair (dirty treatment + provider outage) | **Resolved** | Both committed summaries are clean and complete: base `161de51…`, `dirty=False`, `reset_verified=True`, 80/80 ticks, model resolved `DeepSeek-V4.1-Flash`; treatment `4e9d3e9…`, `dirty=False`, `reset_verified=True`, 80/80 ticks, model resolved `DeepSeek-V4.1-Flash`, `transport_failures=0`, `incomplete=False`. Before→after: `E_STALE_SNAPSHOT` 20→6, degraded `33/77 (0.4286)`→`14/64 (0.2188)`, `conflict_retry` 8; single-seed/single-provider observability caveat stated. |
| B3 — V4 arm-level 429/5xx retry failed on existing `trace.jsonl` | **Resolved** | `_execute_arm` snapshots pre-existing per-arm artefacts and `_retry_transient(before_retry=…)` removes only files created by the failed attempt before retrying; `_run` closes trace/driver in `finally`; the guard for pre-existing traces is preserved. Real-path test `test_matrix_retry_recovers_from_real_run_mid_run_429` drives the real default `_run` through `run_matrix`, gets a mid-run 429 at tick 1, retries, and leaves only attempt-2 trace records and a real `summary.json`. All targeted tests pass (62 passed). |
| B4 — V3 architect base record / fallback reason missing | **Resolved as recorded fallback** | `AUDIT_ANSWERS.md` header/A7/A8 record the V3 serial-pair fallback reason (no architect pre-run artefact existed; base did not drift), the base commit `161de51`, the separate branch-base checkout `/private/tmp/d70-base`, and the base manifest hash `d0be97ac…`. The base manifest was independently reproduced from `/private/tmp/d70-base` (HEAD `161de51…`) and matches `base.json` byte-for-byte. |

---

## 3. Task-by-task evidence

| Task | Verdict | Evidence |
|---|---|---|
| D70-T1 V1 classifier, manifest, eligibility | **PASS** | `tools/prompt_manifest.py` hashes S1 `SYSTEM_PROMPT`, both capability-conditional `_structured_hint` probes, `AgentDecision` validation schema, S2 `S2_SYSTEM_PROMPT` + `_contract_hint` + `System2Proposal` schema, repair texts + mock repair notes, fixture SHA-256, budgets 1200/1600, ticks/mode and deterministic scripted mock contexts; no network/no repo mutation test is pinned (`test_build_manifest_blocks_sockets_and_writes_no_files`). Independent re-run in the worktree matches `new.json` (`a373b9f4…`, `MANIFEST_MATCHES_NEW`); independent base re-run from `/private/tmp/d70-base` matches `base.json` (same SHA); `base.json == new.json` (`d0be97ac…`, `hashes_equal: true`, `changed_hashes: []`), proving no prompt/schema hash moved. Eligibility re-run returns `pair_required: true`, `reasons: ["no_prior_activation"]`, `changed_hashes: []` (zero activation reported as negative result). Change-detection tests (prompt, repeat hint, structured hint, S2 prompt, S2 contract hint, repair instruction, schema-only, neutral refactor, rule cases) pass. |
| D70-T2 V4 bounded matrix workers | **PASS** | `ab_external.py`: `--workers` validated 1..4 (`--workers 5` → parser error, rc=2); `--matrix` validates arm specs and derives a unique per-arm `NEO4J_DATABASE` (`arm_database`, serial mode unchanged, `--database` override); concurrency bounded by semaphore; transient 429/5xx detection walks the exception chain and retries with capped deterministic exponential backoff; partial failed-attempt artefacts cleaned before retry while pre-existing outputs still trigger the reuse guard; failed/incomplete arms recorded in arm-sorted `matrix-summary.json` and assembled deterministically. Tests: retry/backoff, error classification, non-retryable re-raise, real `_run` mid-run 429 recovery, partial cleanup keeping pre-existing, non-retryable no-clean, pre-existing trace refusal, serial==parallel assembled bytes, incomplete/failed never dropped, concurrency bound — all pass. |
| D70-T3 V5 summary fields | **PASS** | Arm `summary.json` keeps all existing serial keys and adds `usage` (`calls`, `attempts`, provider-reported `prompt_tokens`/`completion_tokens`/`total_tokens` or `null`, `tokens_reported`, `wall_s`), `incomplete`, `incomplete_reason`, `degraded`, `turns`, `degraded_rate`, `degraded_reasons`, `conflict_retry`, `database`. `metrics_from_reports` adds `degraded_rate` and defensive `conflict_retry`. Provider token fields are parsed only when reported (no estimates). Treatment summary carries the full V5 block (`calls=97, attempts=109, prompt_tokens=403928, completion_tokens=113835, total_tokens=517763, tokens_reported=true`, `incomplete=false`, `degraded_rate=0.2188`, `conflict_retry=8`, `database="neo4j"`). Summary-shaping and metrics tests pass. |
| D70-T4 V6 + V3 in `WORKFLOW.md` | **PASS** | `docs/engineering/WORKFLOW.md:714-768` contains the V1 manifest invocation, full V6 eligibility rule (manifest moved / no prior activation / measurement gate / digest-or-dispatch changed; otherwise mock re-stamp with manifest pair), gate evidence-format entry (manifest pair hashes, eligibility verdict, activation count with zero = negative result, V5 fields when a pair is mandatory, single-seed caveat) and V3 base pre-run procedure with separate checkout/database and serial-fallback reason, with cross-links to `TASKS.md` D70 and `BACKLOG.md`. |
| D70-T5 R-a + R-b | **PASS** | `turn.py` retries once only when `exc.policy is ConflictPolicy.REGENERATE` and `conflict_retry == 0`: restores the pre-turn speech reference, re-`prepare()`s from a fresh snapshot replaying observations, appends the conflict repair note, and caps the retry at one. `REJECT`-policy refusals (incl. `E_TASK_REQUIREMENT_UNMET`) are never retried. `conflict_retry` is digest-excluded in `AgentTurnReport`/`TickReport` (no-conflict digest unchanged). R-b: `Conflict`/`TurnRejected` carry `guard`/`node`/`expected`/`actual`/`holder`; `writer.py` fills G3/G4, lease, task/delivery guards and per-node CAS (with `G6_read_node_version.cypher`); `gatekeeper.py` carries them; `turn.py::_conflict_detail` records `guard=… node=… expected=… actual=… [holder=…]` (rejection telemetry already digest-excluded). Unit `tests/unit/test_d70_conflict_retry.py` 6 passed (fresh-snapshot retry, R-b detail, cap/one-degrade, REJECT not retried, digest neutrality, speech reference); real-Neo4j integration `tests/integration/test_d70_conflict_retry.py` included in 152 passed (two-agent contention → one commit, retry exhausted degrades once, per-node CAS detail). |
| D70-T6 Evidence and regression | **PASS** | Manifest pair unchanged (above); mock re-stamp committed at `4e9d3e9` with all 30 + 40 CSV rows stamped `4e9d3e9…`, `dirty=False`, and **0 non-commit/wall/dirty diffs vs `main`** on both CSVs (behaviourally neutral, consistent with the identical manifest); recorded provider pair committed clean (`dirty=false`, `reset_verified=true`, 80/80, seed 42, `--s2 --capture-rejections`, base `161de51` vs treatment `4e9d3e9`) with before→after `E_STALE_SNAPSHOT` 20→6 and degraded `33/77→14/64`, single-seed caveat stated; clean-tree `make audit` 0 fail; lint/format/`mypy --strict`/unit-contract-e2e/integration/concurrency all green. |
| A1/A2 manifest + eligibility | **PASS** | Independently reproduced base and current manifests and eligibility output (see D70-T1); 17 manifest/eligibility tests included in the passing unit run. |
| A3/A4 V4/V5 implementation + tests | **PASS** | B3 fixed and real-path tested; V5 fields verified in code, tests and committed treatment summary (see D70-T2/T3). |
| A5/A6 R-a/R-b | **PASS** | Unit 6 passed; real-Neo4j integration 3 passed inside full 152-passed run; digest neutrality test-pinned. |
| A7 V6/V3 docs | **PASS** | Section present with required rule/evidence/procedure; V3 fallback (no architect pre-run artefact, base not drifted, separate checkout at `161de51`) recorded in header/A7/A8 and base manifest independently reproduced. |
| A8 evidence | **PASS** | Manifest pair equal (`a373b9f4…` both, content `d0be97ac…`), eligibility `pair_required` due to `no_prior_activation`; mock re-stamp behaviourally neutral and committed; clean provider pair committed with V5 fields and honest before→after numbers. |
| A9 regression | **PASS** | All commands in §4 pass on the clean audited tree. |
| A10 scope boundary | **PASS** | Committed diff contains only allowed areas plus disclosed companion edits; no forbidden file (`TASKS.md`, `BACKLOG.md`, `README.md`, `docs/thesis/**`, DOCX, `world/`, `automation/`, `Makefile`) changed; no prompt/schema change (manifest pair equal); no world behaviour; no digest-contract change; no parked item implemented. |

### Commands run in the recorded worktree (clean tree)

| Command | Output |
|---|---|
| `make audit` | `audit: 0 fail, 1 warn, 8 info` (`rc=0`); WARN is the documented TD-010 DOCX checkout-mtime artefact; both benchmarks `stamped 4e9d3e91…; only docs/artefacts changed since…` |
| `.venv/bin/ruff check . && .venv/bin/ruff format --check .` | `All checks passed!` / `221 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/d70-audit2-mypy .venv/bin/mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference` | `Success: no issues found in 50 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `1055 passed in 3.95s` (`rc=0`) |
| `.venv/bin/python -m pytest tests/unit/test_prompt_manifest.py tests/unit/test_d70_conflict_retry.py tests/unit/test_ab_external.py tests/unit/test_ab_metrics.py -o addopts="" -q -p no:cacheprovider` | `62 passed in 0.62s` (`rc=0`) |
| Real-Neo4j integration via environment-only `PYTHONPATH=/tmp/d70-shim` (tests unchanged, standard `seeded` fixture): `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY PYTHONPATH=/tmp/d70-shim .venv/bin/python -m pytest tests/integration -o addopts="" -q -p no:cacheprovider` | `152 passed in 14.94s` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY PYTHONPATH=/tmp/d70-shim .venv/bin/python -m pytest tests/concurrency -o addopts="" -q -p no:cacheprovider` | `6 passed in 4.52s` (`rc=0`) |
| `PYTHONPATH=src .venv/bin/python tools/prompt_manifest.py manifest --s2 --fixture world/demo_v1.json --out /tmp/d70-audit-manifest.json` vs committed `new.json` | byte-identical (`a373b9f4…`) |
| Base re-run: `PYTHONPATH=/private/tmp/d70-base/src … tools/prompt_manifest.py manifest --s2 --fixture /private/tmp/d70-base/world/demo_v1.json` vs committed `base.json` | byte-identical (`a373b9f4…`) |
| `PYTHONPATH=src .venv/bin/python tools/prompt_manifest.py eligibility --base …/base.json --new …/new.json --activation-count 0` | `pair_required: true`, `reasons: ["no_prior_activation"]`, `changed_hashes: []`, `hashes_equal: true` |
| `PYTHONPATH=src .venv/bin/python benchmarks/harness/ab_external.py --workers 5` | parser error `--workers must be between 1 and 4 (got 5)`, `rc=2` |
| CSV comparison of committed summaries vs `main` (excluding `commit`/`wall_s`/`dirty`/`timestamp`/`run_id`) | 30/30 and 40/40 rows identical; stamps all `4e9d3e91…`, `dirty=False` |

---

## Verdict

PASS

## Blockers

None.

## Required remediation for this gate

None. The D70 gate (V1/V4/V5/V6 + V3 procedure + riders R-a/R-b) is complete, test-pinned,
evidence-backed and in scope; ready for the architect to request human merge approval.
