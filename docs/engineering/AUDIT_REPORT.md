# AUDIT_REPORT

Gate: D81
Commit: 0d31f69fe05817833f9186bceb0c7fa48d327795
Verdict: PASS
Ready for merge: yes
Waiver: none
Benchmark: mock re-stamp at 13b0c4abd0455bc5db944a2edf4d78cd40a43301 (V6 `mock_restamp`: manifest pair identical, `pair_required: false`; mock summaries re-stamped, all non-stamp fields identical)

> Round 168 — independent feature audit of **D81** (determinism truth: TD-198 activation
> duplicate-key dedupe, TD-199 `batch_ids` out of `deterministic_digest()`, TD-200 D64 test
> leftovers, both D64 strict xfails un-xfailed). Contract read from `main`
> (`docs/engineering/TASKS.md`: `Gate: D81`, `Worktree: .worktrees/d81-determinism`,
> `Branch: feature/d81-determinism`, `Lifecycle: feature`, `Baseline: main a30d967`; header
> amended on `main` at `093eeb0` to declare `benchmarks/results`, no `Waiver:` header),
> resolved with `automation/workflow/gate-root.sh --status --require-clean --require-main` →
> `Gate: D81`, `Lifecycle: feature`, `Branch: feature/d81-determinism`, `Worktree:
> /Users/marcinnisio/Repos/socius-engine/.worktrees/d81-determinism`, `HEAD: 0d31f69`,
> `Contains main: yes`, `Clean: yes`. All evidence was read and all commands were run from this
> worktree, not from `main`'s older `AUDIT_REPORT.md`. Read-only audit: only this report was
> written and committed on `feature/d81-determinism`; no source, test, benchmark, world,
> automation, tool, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, `AUDIT_ANSWERS.md`, `README.md`,
> DOCX or thesis file was edited; nothing was merged or pushed.
>
> `docs/engineering/AUDIT_ANSWERS.md` is at `Gate: D81`, `Round: D81-R2`,
> `Status: READY_FOR_AUDIT`, recording implementation commit `e0b6c08` (kept unchanged from
> blocked D81-R1 per the architect triage), mock re-stamp + V6 manifest commit `7c2287e`, and
> evidence commit `0d31f69` (branch tip). The D81-R1 `BLOCKED` handoff was an architect contract
> error (missing `benchmarks/results` in `ImplementerWrite:`), fixed on `main` at `093eeb0`; the
> re-run did not use a waiver and changed nothing beyond the D81 fix scope plus the declared
> benchmark re-stamp / manifest files.

---

## Verdict
PASS

Both D64 strict xfails are genuinely closed. `ActivationScheduler.activate`,
`fail_closed_plan` and `_default_plan` now apply a documented sorted-then-unique
(`sorted(set(agents))`) dedupe, so duplicate input keys produce one entry in
`active`/`deferred`/`state`/`reasons` and one count in `stats.total` /
`stats.ratio_ppm`. `TickReport.batch_ids` is added to the `deterministic_digest()`
exclude set beside the other observability fields, so the serial (`--batch-size 1`)
and batched (`--batch-size 16`) golden traces are digest-identical on all 11 ticks
including tick 10 (where batched records `["b10-1"]` and serial `[]`). Every pinned
digest moved exactly once and is disclosed (old -> new table below); the only literal
digest pins in the tree are the D64 golden fixture and the D54 ingress pin, both
updated. TD-200 leftovers are removed (`SESSION = "d64"` deleted from the unit
gatekeeper test; no `xfail`, `D64-OBS` or stale `SESSION` remains; the integration
module's used `SESSION` stays). Prompt manifest is unchanged and byte-identical to
the tool's regenerated output (`mock_restamp`, no provider arm — zero arms recorded
as the gate's explicit zero result, not a caveat). `make audit` is `0 fail, 0 warn,
12 info`; lint/format, strict mypy, unit/contract/e2e (1766 passed, 0 xfailed),
integration (209 passed), concurrency (6 passed), coverage ratchet, prompt
consistency, workflow tests, `gate_status --check` and role-scope guard are all
green. No blockers. One non-blocking prose candidate is already recorded: the replay
fallback comment at `src/socius_engine/orchestrator/tick_engine.py:521` still says
"the digest covers `batch_ids`"; it has no code/digest effect and was intentionally
left outside the triaged implementation commit.

## Tree audited

| Field | Value |
|---|---|
| Worktree | `/Users/marcinnisio/Repos/socius-engine/.worktrees/d81-determinism` (matches `TASKS.md`) |
| Branch | `feature/d81-determinism` |
| HEAD (audited) | `0d31f69fe05817833f9186bceb0c7fa48d327795` (`D81: record AUDIT_ANSWERS D81-R2 READY_FOR_AUDIT`) |
| Implementation commit | `e0b6c085c2d0cb4a18cfa37e38d37dd822991cb2` (`D81-T1/T2/T3: activation dedupe, batch_ids out of digest, un-xfail D64 tests`) |
| Re-stamp / manifest commit | `7c2287e` (`D81: re-stamp mock benchmark summaries and commit V6 manifest pair (mock_restamp)`) |
| Benchmark stamp commit | `13b0c4abd0455bc5db944a2edf4d78cd40a43301` (`Merge branch 'main' into feature/d81-determinism (conductor sync)`; ancestor of HEAD) |
| Base (`main`) | `093eeb0a7b0734584de4d8844bca2d2a38bed89c` (`Contains main: yes`; baseline `a30d967` is an ancestor) |
| Worktree status | clean at audit start (`git status --porcelain` empty) |
| Branch diff vs `main` | 16 files: 2 `src/`, 5 test modules, 1 fixture, 4 benchmark summaries, 3 V6 manifest files, `AUDIT_ANSWERS.md` |
| Forbidden / sensitive-path diff | `prompts`, `pyproject.toml`, `uv.lock`, `world`, `scenarios`, `docs/thesis`, `docs/*.docx`, `tools/`, `automation/`, `Makefile`, `TASKS.md`, `BACKLOG.md`, `README.md` → empty |
| Waiver | none |
| Benchmark | mock re-stamp at `13b0c4a…`; V6 `mock_restamp` (`pair_required: false`); no provider run (zero arms) |

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| Contract / worktree resolution | PASS | `bash automation/workflow/gate-root.sh --status --require-clean --require-main` → `Gate: D81`, `Lifecycle: feature`, `Branch: feature/d81-determinism`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d81-determinism`, `HEAD: 0d31f69`, `Contains main: yes`, `Clean: yes` (`rc=0`). `bash automation/workflow/check-role-scope.sh implementer main` → `check-role-scope: OK (implementer, base=main)`. |
| D81-T1 / A1 — TD-198 activation dedupe | PASS | `src/socius_engine/orchestrator/activation.py:15-18` documented sorted-then-unique contract; `:113-115` `ordered = sorted(set(agents))` in `activate`; `:167-181` state/stats over `ordered`; `:194-206` dedupe in `fail_closed_plan`; `:219-240` dedupe in `_default_plan`. Un-xfailed strict regression `test_activation_duplicate_agent_keys_are_deduplicated` (`tests/unit/test_d64_properties_orchestrator.py:772-815`) asserts `active == ("a",)`, `deferred == ()`, one-entry state/reasons, `stats.total == 1`, plus duplicate-key default and fail-closed plans; the removed dedupe would fail it (`("a", "a")`, total 2). Independent direct check returned `active= ('a',) total= 1 state= ['a'] reasons= ['a']`, `default active= ('a', 'b') total= 2`, `failclosed deferred= ('a', 'b') total= 2`. Full unit/contract/e2e suite green including all activation property tests. |
| D81-T2 / A2 — TD-199 `batch_ids` digest exclude | PASS | `src/socius_engine/domain/decision.py:588` field retained for observability/replay; `:655-656` `"batch_ids": True` added to `deterministic_digest()` exclude beside `stage_ms`/`conflicts`/`commit_tx_id`. Property exclusion regression `tests/unit/test_d64_properties_domain.py:756-792` mutates `batch_ids` and asserts the digest is unchanged; removing the exclusion would fail it. Golden-trace un-xfail `tests/integration/test_d64_golden_trace.py:231-242` asserts `serial_digests == batched_digests` and tick-10 `batch_ids` `["b10-1"]` batched vs `[]` serial; module docstring `:6-8` and INV-GOLDEN-1 `:190-211` updated. Independent `rg -n "batch_ids" src tests tools benchmarks/harness`: only tick-engine recording/replay override, API replay override, CLI view display, scale observability counter, and tests — no remaining digest/replay dependency on `batch_ids`; the stale prose comment at `tick_engine.py:521` is recorded candidate A7 #1 (non-blocking). |
| D81-T2 / A3 — pinned-digest move table (old -> new) | PASS | Fixture diff and `main` comparison verified: old golden ticks 0–9 serial==batched and tick-10 serial `c9f1e6a1…` != batched `e8f65dbb…`; new fixture is serial==batched on all 11 ticks. D54 pin changed `21fdb41d…` -> `103dc460…` (`tests/unit/test_d54_recorded_ingress.py:381-385`, old value confirmed on `main`). All values match the implementer's table: ticks 0–9 `d77fa718→ae861a21`, `d5ccc886→279406b6`, `a04d37e8→2a683cf4`, `8ad013ce→420fba7c`, `86e12b3b→fecc9354`, `628c4163→1dd16e8a`, `92e57f65→1fe90b75`, `68e49185→81a575ec`, `d9dc51c3→6d4d5c4b`, `dcb9c4c2→561bcccb`; tick 10 both `c9f1e6a1`/`e8f65dbb` -> `f66463bd`; D54 `21fdb41d` -> `103dc460`. `rg` found no other literal `deterministic_digest` pins; all relational pins in D43/D54/D56/D57/D62/replay-view and the full suites stay green. Reason: `batch_ids` is batch-scheduling observability, not replay state (same digest-contract correction class as D62's `conflicts`/`commit_tx_id` disclosure). |
| D81-T3 / A4 — TD-200 leftovers + D64 sweep | PASS | `tests/unit/test_d64_gatekeeper_model.py` `SESSION = "d64"` deleted; zero `SESSION` occurrences remain there. Both strict xfail markers/reasons removed; `rg -n 'xfail' tests` returns nothing. Nine-file D64 sweep independently repeated: `xfail=0`, `D64-OBS=0` in all nine Python files; `SESSION` appears only in `tests/integration/test_d64_gatekeeper_model_integration.py` (4 used references at `:31,36,95,349`). No other D64 leftovers found. |
| D81-T3 / A5 — V6 manifest classification + re-stamp | PASS | `benchmarks/results/external/ab-d81-manifests/{base,new}.json` are byte-identical, both sha256 `d2c2f51f…`; `base.json` is byte-identical to `ab-d80-manifests/new.json`. Independent regeneration with `.venv/bin/python tools/prompt_manifest.py manifest --s2 --out /tmp/d81-audit-new.json` produced bytes identical to committed `new.json` (`generated == committed bytes: True`), canonical pair sha256 `24544d88…`, behaviour sha256 `268b0d62…` unchanged. Independent `tools/prompt_manifest.py eligibility --base … --new … --activation-count 2` output equals committed `eligibility.json`: `changed_hashes: []`, `changed_fields: []`, `manifest_pair.hashes_equal: true`, `pair_required: false`, `verdict: "mock_restamp"`. All four mock summaries (30 + 40 rows) are stamped `13b0c4a…`, `dirty=False`; row-by-row diff vs `main` shows only `commit` and `wall_s` changed (`non-stamp diffs: 0`). No provider arm ran (zero recorded as the gate's explicit zero result). |
| D81-T4 / A6 — behaviour-neutral + suites/lint/typecheck/audit | PASS | From worktree: `make audit` → `audit: 0 fail, 0 warn, 12 info` (`rc=0`), both bench rows `stamped 13b0c4a…; only docs/artefacts changed since`. `.venv/bin/ruff check .` → `All checks passed!`; `.venv/bin/ruff format --check .` → `320 files already formatted`. `mypy --strict src/socius_engine` → `Success: no issues found in 115 source files`; `mypy --strict --follow-imports=silent tests/conftest.py tests/helpers.py` → `Success: no issues found in 2 source files`. `pytest tests/unit tests/contract tests/e2e -q -o addopts=""` → `1766 passed in 8.43s` (0 xfailed). `pytest tests/integration -q` (local allowlisted Neo4j 5.26 on `bolt://localhost:7688` via temporary `/tmp` testcontainers stand-in, no repo change) → `209 passed in 29.89s`. `pytest tests/concurrency -q` → `6 passed in 4.79s`. `make coverage-ratchet` → `PASS: all 5 modules at or above recorded baseline`. `node automation/tests/test-prompt-consistency.mjs` → PASS (13/13/13). `bash automation/tests/test-workflow.sh` → `All workflow script tests passed.` `.venv/bin/python tools/gate_status.py --check` → `gate-status: README block matches 112 closed gates`. |
| D81-T4 / A7 — scope boundary + candidates | PASS | `git diff --name-status main...HEAD` matches exactly the declared scope: `src/socius_engine/domain/decision.py`, `src/socius_engine/orchestrator/activation.py`; `tests/unit/test_d64_properties_orchestrator.py`, `test_d64_properties_domain.py`, `test_d64_gatekeeper_model.py`, `test_d54_recorded_ingress.py`, `tests/integration/test_d64_golden_trace.py`, `tests/fixtures/d64/golden_trace_demo.json`; four benchmark summaries; `benchmarks/results/external/ab-d81-manifests/{base,new,eligibility}.json`; `docs/engineering/AUDIT_ANSWERS.md`. No prompt/schema/dependency/world/thesis/DOCX change. Recorded candidates (tick-engine stale comment, property strategy not generating duplicate keys, no other D64 leftovers) are appropriately left as candidates, not silent scope creep; no D82–D84 or other parked work started. |

## Blockers

None.

## Required remediation for this gate

None. D81 is ready for the architect to request merge approval. Only
`docs/engineering/AUDIT_REPORT.md` was written and committed on `feature/d81-determinism`;
`README.md`, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, `AUDIT_ANSWERS.md` and all source/test/
benchmark files were not edited by the auditor. The recorded digest move is the two-line
contract correction in `TickReport.deterministic_digest()` (`batch_ids` removed from the canonical
JSON) and must be carried into the merge record as D81-D5 requires.
