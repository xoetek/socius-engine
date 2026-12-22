# AUDIT_REPORT

Gate: cleanup-D70
Commit: 2e7966e96fc0321e74a7d99b71a2f49da90a53d1
Verdict: PASS
Ready for merge: yes
Waiver: none
Benchmark: neutral — cleanup-D70 (no re-stamp)

> Round 100 — independent cleanup audit of **cleanup-D70** (post-merge cleanup of D70,
> provider-run efficiency) on `chore/d70`. Contract read from `main`
> (`docs/engineering/TASKS.md`: `Gate: D70`, `Worktree: .worktrees/chore-d70`,
> `Branch: chore/d70`, `Lifecycle: cleanup`), resolved with
> `automation/workflow/gate-root.sh --status`. All evidence was read and all commands were run in
> the recorded worktree, never from `main`'s older `AUDIT_REPORT.md`. Read-only audit: only this
> file was written and committed; no `src/**`, `tests/**`, `benchmarks/**`, `world/**`,
> `automation/**`, `tools/**`, `Makefile`, DOCX, `docs/thesis/**`, `README.md`, `TASKS.md`,
> `BACKLOG.md`, `TECH_DEBT.md` or `CLEANUP_ANSWERS.md` was edited; nothing was merged or pushed.

---

## 1. Tree audited

| Field | Value |
|---|---|
| Worktree | `/Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d70` (matches `TASKS.md`) |
| Branch | `chore/d70` (matches `TASKS.md`) |
| Audited commit (branch HEAD before this report) | `2e7966e96fc0321e74a7d99b71a2f49da90a53d1` (`chore(D70): record cleanup commit SHA in CLEANUP_ANSWERS`) |
| Cleanup content commit | `6fb353c55d8eea91ff13e561f14ddd79276535f7` (`chore(D70): cleanup review — mark TD-009 done, refresh D70 line refs, record TD-064/TD-065 candidates`) |
| Current `main` | `e4ba654ac4aa00499e76feed5d1abd2755b798c5` (`gate: D70 merge record (450f920, Round 99 PASS); open cleanup-D70 (chore/d70)`; contains D70 merge `450f920`) |
| Worktree state | clean (`git status --porcelain` empty) before and after all audit commands |
| Contract header | `Gate: D70`, `Lifecycle: cleanup`, `Worktree: .worktrees/chore-d70`, `Branch: chore/d70` |
| Waiver | none recorded in `TASKS.md` for cleanup-D70 |
| Benchmark | neutral — cleanup-D70 (no re-stamp; docs-only diff, both bench rows `INFO ... only docs/artefacts changed since`) |

```text
$ automation/workflow/gate-root.sh --status
Gate: D70
Lifecycle: cleanup
Branch: chore/d70
Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d70
HEAD: 2e7966e
Contains main: yes
Clean: yes
Contract: /Users/marcinnisio/Repos/socius-engine/docs/engineering/TASKS.md
Evidence: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d70 (write AUDIT_ANSWERS/AUDIT_REPORT/CLEANUP_ANSWERS/TECH_DEBT here)

$ git -C .worktrees/chore-d70 merge-base --is-ancestor main HEAD
rc=0

$ git -C .worktrees/chore-d70 diff --name-status main...HEAD
M	docs/engineering/CLEANUP_ANSWERS.md
M	docs/engineering/TECH_DEBT.md

$ git -C .worktrees/chore-d70 diff --name-only main...HEAD -- . ':!docs'
(empty)
```

---

## 2. Cleanup scope vs. the approved TD register

### 2.1 Map of every changed file/claim to an approved TD item

| Change | Where | Maps to approved TD item | Verdict |
|---|---|---|---|
| Mark **TD-009** `done` (TraceWriter now closed in `finally` beside driver/models) | `docs/engineering/TECH_DEBT.md` | Verified pre-D70 (`450f920^1`) closed `trace.close()` only on the happy path before `finally:`; merged D70 (`450f920`) initialises `trace: TraceWriter \| None = None` before the `try` (`benchmarks/harness/ab_external.py:508`) and closes it in `finally` (`:596-597`); exercised by `tests/unit/test_ab_external.py:966::test_matrix_retry_recovers_from_real_run_mid_run_429`; no source edit | PASS |
| Add **TD-064** (`DEFAULT_CONTEXT_BUDGET = 1200` duplicates production `S1_BUDGET`; `candidate`) | `docs/engineering/TECH_DEBT.md` | New register entry; verified `tools/prompt_manifest.py:60` `DEFAULT_CONTEXT_BUDGET = 1200`, used at `:449,591`; production `S1_BUDGET = 1200` at `src/socius_engine/orchestrator/context_builder.py:23`, used at `:93-98`; no source edit (test ref note in §4) | PASS |
| Add **TD-065** (`_UsageMeter` explicit pass-through `probe`/`warmup`/`resolve_model_id`/`close`; `candidate`) | `docs/engineering/TECH_DEBT.md` | New register entry; verified class at `benchmarks/harness/ab_external.py:206`, `__getattr__` forwarding `:231-232`, pass-throughs `:249-265`, `probe` reached via the wrapped client capability probe (`src/socius_engine/inference/client.py:250`), while `warmup`/`resolve_model_id`/`close` are only exercised by `tests/unit/test_ab_external.py:1600-1608`; `_run` calls probe/resolve/close on the unwrapped client (`:462,464,469-470,601,603`); no source edit | PASS |
| Refresh D70-shifted line refs for **TD-003** (`ab_external.py:1414` `_assemble`, constants `:104-105`), **TD-004** (`_restamp_trace`), **TD-007** (`ab_external.py:50` `from metrics import`), **TD-011** (`turn.py:632-655,1075-1102`), **TD-035** (`turn.py:570`, `:567-577`), **TD-040** (`writer.py:340-368`), **TD-047** (`writer.py:663`, tuple `:641-672`, `travel_ticks` `:667`, `path` `:668`, `arrival_tick` `:669`, `arrive_event_key` `:670`, `from_key` `:671`), **TD-052** (`writer.py:398-424`), **TD-061** (`writer.py:668-671`, `_arrive_params` `:557`), **TD-062** (`writer.py:634`, `:627-638`) | `docs/engineering/TECH_DEBT.md` | Existing TD rows, line-reference refresh only; every cited line re-checked in the worktree with `nl -ba`/`rg`: `writer.py:340-368` (`_change_relation_params`), `:398-424` (`_ambient_beat_params`), `:627-638` (`_params`, `"source"` default `:634`), `:641-672` (optional bindings tuple, `task_id` `:663`), `:557` (`_arrive_params`); `turn.py:567-577` (`obs:` key `:570`), `:632-655` (`_repeated_dialogue`), `:1075-1102` (call/record block); `ab_external.py:50,104-105,1414`. Statuses/decisions otherwise unchanged | PASS |
| Append cleanup-D70 deterministic review record | `docs/engineering/TECH_DEBT.md` (tail) | Register narrative for this cleanup; no code claim | PASS |
| Replace the stale cleanup-D49 handoff with the cleanup-D70 review, decisions table, READY evidence, remaining candidates and handoff | `docs/engineering/CLEANUP_ANSWERS.md` (whole file) | Cleanup evidence file for this gate; re-checked its reported commands/outputs below | PASS |

TD-id set delta between `main` and the branch: only **TD-064** and **TD-065** added; no TD removed or
renamed; the only status change is TD-009 `candidate` → `done`. Changed rows are exactly TD-003,
TD-004, TD-007, TD-009, TD-011, TD-035, TD-040, TD-047, TD-052, TD-061, TD-062 (all mapped) plus the
two new candidates. No cleanup deletion, refactor or behavioural change was applied; no approval
question was needed (`node automation/workflow/approvals.mjs pending --gate cleanup-D70 --json` → `[]`).

### 2.2 Behaviour/API/schema/dependency/generated-artefact check

- Diff `main...HEAD` is limited to `docs/engineering/TECH_DEBT.md` and
  `docs/engineering/CLEANUP_ANSWERS.md`; `git diff --name-only main...HEAD -- . ':!docs'` is empty.
  No `src/**`, `tests/**`, `benchmarks/**`, `world/**`, `automation/**`, `tools/**`, `Makefile`,
  Cypher, schema, public API, dependency (`pyproject.toml`/`uv.lock`), generated artefact,
  `docs/thesis/**`, DOCX or `README.md` changed. The Python/test/benchmark tree is byte-identical to
  `main`.
- Benchmark-neutral: `make audit` reports both bench rows as
  `INFO ... stamped 4e9d3e9133ac12932b5c187eec3c4090687190af; only docs/artefacts changed since`; no
  waiver or re-stamp is needed.
- Scope stayed inside the cleanup gate: no parked D50–D52/D53–D60/D61–D70 work implemented;
  `TASKS.md`, `BACKLOG.md`, `AUDIT_ANSWERS.md` and `README.md` were not edited by the cleaner
  (`check-role-scope.sh cleaner` → `OK (cleaner, base=main)`).

---

## 3. Commands run in the recorded worktree

| Command | Output |
|---|---|
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `221 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/d70-audit-mypy .venv/bin/mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference` | `Success: no issues found in 50 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `1055 passed in 3.82s` (`rc=0`) |
| `make audit` (worktree) | `audit: 0 fail, 1 warn, 8 info` (`rc=0`); WARN is the documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO ... only docs/artefacts changed since` |
| `git diff --check main...HEAD` | clean (`rc=0`) |
| `git status --porcelain` | empty (clean worktree) |
| `automation/workflow/gate-root.sh --status` | `Gate: D70`, `Lifecycle: cleanup`, `Branch: chore/d70`, `Contains main: yes`, `Clean: yes` |
| `git merge-base --is-ancestor main HEAD` | `rc=0` |
| `node automation/workflow/approvals.mjs pending --gate cleanup-D70 --json` | `[]` (no pending approvals) |
| `bash automation/workflow/check-role-scope.sh cleaner` | `check-role-scope: OK (cleaner, base=main)` (`rc=0`) |

Environment notes: `make audit` from the `main` root fails in the audit sandbox on the `uv` cache
(`failed to create directory .venv/.cache/uv: Operation not permitted`), so the worktree audit was
the verified run; the WARN is the documented TD-010 checkout-mtime limitation (matching the recorded
cleanup-D49/D48/D47 worktree audits). Integration/concurrency were not re-run because no Python,
test, Cypher or benchmark file changed: the merged D70 feature audit (Round 99) ran the identical
source tree green against real Neo4j (`152 passed` integration, `6 passed` concurrency) and CI
remains the verifier. `vulture`/`deptry`/`pip-audit` are not installed in `.venv`; `ruff`, `mypy`,
`rg` and source reading were used instead.

---

## 4. Non-blocking observations (no gate action required)

- TD-064 cites `tests/unit/test_prompt_manifest.py:110-116` for the `max_context_tokens == 1200` pin;
  the assertion is actually at `:106` (lines `:110-116` are the `mode`/fixture assertions and the
  next test def). The substance of TD-064 (the duplicated `1200` default) is verified and unaffected;
  can be corrected at the next register refresh.
- TD-065's location range `ab_external.py:249-269` spans the four pass-through methods (`:249-265`)
  plus the start of `snapshot` (`:267-269`). Cosmetic range precision only; the four methods and
  their use are verified.
- The `1 warn` in the worktree `make audit` output is the documented TD-010 DOCX checkout-mtime
  artefact (fresh-checkout mtime order), not a repo finding.

---

## Verdict

PASS

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| Worktree/branch resolution and cleanliness | PASS | `gate-root.sh --status`: `Gate: D70`, `Lifecycle: cleanup`, branch `chore/d70`, recorded worktree, `Clean: yes`, `Contains main: yes`; `git status --porcelain` empty |
| Worktree contains current `main` | PASS | `git merge-base --is-ancestor main HEAD` `rc=0`; main `e4ba654`, branch base `e4ba654`, HEAD `2e7966e` |
| Docs-only diff / no behavioural, API, schema, dependency, generated-artefact, thesis or DOCX change | PASS | `git diff --name-status main...HEAD` = only `CLEANUP_ANSWERS.md`, `TECH_DEBT.md`; non-docs diff empty; bench rows `only docs/artefacts changed since` |
| Every changed file/symbol maps to an approved TD entry | PASS | §2.1: TD-009 `done` verified against `ab_external.py:508,596-597` and `test_ab_external.py:966`; TD-064 verified `tools/prompt_manifest.py:60,449,591` vs `context_builder.py:23,93-98`; TD-065 verified `ab_external.py:206,231-232,249-265` + `test_ab_external.py:1600-1608`; refreshed rows TD-003/004/007/011/035/040/047/052/061/062 re-checked line-for-line; TD-id set delta only TD-064/TD-065 |
| No cleanup deletion/refactor or behaviour smuggled in | PASS | `git diff --name-only main...HEAD -- . ':!docs'` empty; cleaner recorded candidates instead of editing source; TD statuses unchanged except TD-009 `done` (resolved by merged D70) |
| Lint / format / types | PASS | `ruff check .` clean; `ruff format --check .` `221 files already formatted`; strict `mypy` `50 source files` clean |
| Unit/contract/e2e | PASS | `1055 passed in 3.82s` |
| Audit gate | PASS | worktree `make audit` `0 fail, 1 warn, 8 info`; WARN = documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO ... only docs/artefacts changed since` |
| Benchmark neutrality / waiver | PASS | `Benchmark: neutral — cleanup-D70 (no re-stamp)`; `Waiver: none`; both bench rows INFO |
| Scope stayed inside cleanup gate / no parked work | PASS | Diff only two docs files; `check-role-scope.sh cleaner` `OK`; no D50+ work, `TASKS.md`/`BACKLOG.md`/`README.md`/`AUDIT_ANSWERS.md` untouched |
| Cleaner evidence file accuracy | PASS | `CLEANUP_ANSWERS.md` status fields match the tree (`6fb353c` content commit, `2e7966e` SHA record, base `e4ba654`, `Verdict: READY`, `Benchmark: neutral — no re-stamp`, `Waiver: none`); reproduced its command outputs (`1055 passed`, `221 files`, `50 source files`, `0 fail, 1 warn, 8 info`) |

## Blockers

None.

## Required remediation for this gate

None. cleanup-D70 is ready for merge (`Ready for merge: yes`); merging/pushing remains the
architect's action under the recorded owner delegation. The §4 notes are documentation-only and can
be folded into a later register refresh.

---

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
