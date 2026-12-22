# AUDIT_ANSWERS

Gate: D54
Round: D54-R2
Status: READY_FOR_AUDIT

Worktree: `.worktrees/d54-recorded-ingress`
Branch: `feature/d54-recorded-ingress`
Implementation commits: `10367e142d0439fda3846ce592e473ed7724248b` (`D54: recorded external ingress, typed adapter failures, tick budget and testing kit`) and `8c4f407ffa7fd8bab9a2e0c5d53bf028b574ac86` (`D54: ingest bounded/redacted external summary so live and replay payloads match`, remediation of Round 110 FAIL)
Branch base / `main` before final runs: `f1a0815607666d7ff0af28e7d66788db844eed9f`; `git merge main` -> `Already up to date.`
Evidence/results commit: the branch tip containing this file, the re-stamped mock summaries and the D54 manifest pair

**Round 110 FAIL remediation (D54-R2).** Auditor finding: `TickEngine._external_row` queued the raw summary in the live path (`tick_engine.py:648` returned `{"summary": summary}`) while recording/replaying the bounded/redacted excerpt, so the queued observation payload differed on replay whenever the summary was longer than `MAX_EXCERPT_CHARS` or redacted, diverging `deterministic_digest()`. Fixed at `src/socius_engine/orchestrator/tick_engine.py:648` (`return record, dict(payload)`), so live OBSERVE ingestion and `recorded_external=` replay feed `EventQueue` the same `ExternalEventRecord.payload`. New regression test `tests/unit/test_d54_recorded_ingress.py:754` covers long and credential-shaped summaries (payload + digest equality, adapter drain not called). No other finding was open.

Subagents used (routing table, `agentScope="both"`, `confirmProjectAgents=false`):
- **impl-graph** — `domain/decision.py` + `domain/__init__.py` (`ExternalEventRecord`, `AdapterFailure`, `AdapterCallPhase`, `TickReport` D54 fields and digest exclusions).
- **impl-orchestrator** — `orchestrator/tick_engine.py`, `api/engine.py`, `api/__init__.py` (deterministic recorded ingress, typed adapter failures, `deadline_ms`, `on_tick_end`, `recorded_external` replay, API pass-through/export); **re-dispatched for D54-R2** to fix `_external_row` live/replay payload equivalence in `orchestrator/tick_engine.py` and add the long/redacted replay regression test in `tests/unit/test_d54_recorded_ingress.py`.
- **impl-simulation** — `src/socius_engine/testing/**` (conformance runner, `AdapterSkeleton`, `QUICKSTART_SNIPPET`) and the D54 section of `docs/engineering/API.md`.
- **impl-bench** — `benchmarks/harness/metrics.py` (`external_events`, `external_events_skipped`, `adapter_failures` by phase).
The lead wrote the D54 unit/contract tests, extended the adapter contract parametrisation to the skeleton, generated the manifest pair/eligibility, re-stamped the mock summaries at `10367e1` and again at remediation commit `8c4f407`, ran all suites/lint/mypy/audit and wrote this evidence file. No built-in `worker` or `tester` was used.

Environment notes:
- Worktree `.venv` (CPython 3.11.17). Integration/concurrency used the environment-only `/private/tmp/d70-shim` pointing at `bolt://127.0.0.1:7688`; the two suites were run **sequentially** (they share the shimmed Neo4j database; parallel execution makes them reset/deadlock each other).
- Worktree `make audit` reports the documented TD-010 DOCX checkout-mtime `WARN`; the same read-only `tools/audit_repo.py` on `main` reports `0 fail, 0 warn, 9 info` (checkout artefact only).

---

## A1 — Recorded ingress fields + deterministic id/occurred_at tests

**Claim.** Every adapter-emitted external event accepted at OBSERVE is now recorded on `TickReport.external_events` as an `ExternalEventRecord`: ordinal (source sequence index, including skipped rows), deterministic `event_id`, deterministic `occurred_at`, actor/targets/location, and the ingested payload summary bounded by the existing `MAX_EXCERPT_CHARS` excerpt limit (redacted, with raw `payload_sha256`/`payload_bytes`/`truncated`). The `ObservationEvent` ingested into `EventQueue` uses the same deterministic id and timestamp (the `uuid4()` and `datetime.now(UTC)` in the drain are gone); `occurred_at = EXTERNAL_EVENT_EPOCH + timedelta(seconds=tick_id)` (`2026-01-01T00:00:00Z` epoch, no wall clock). `event_id = UUID(deterministic_uuid(session_id, str(tick_id), str(ordinal), canonical_payload))` where canonical payload is sorted JSON of `{actor_id, location_id, summary, target_ids}`. Malformed/non-mapping rows skip individually and increment `report.external_events_skipped` without aborting the tick. The same adapter output produces identical ids/timestamps across fresh engines; a changed summary produces a different id while other rows keep theirs; the trace JSONL carries `external_events` as evidence.

**Where.** `src/socius_engine/domain/decision.py:304-319` (`ExternalEventRecord`), `:354` (`TickReport.external_events`), `src/socius_engine/orchestrator/tick_engine.py:100-107` (`EXTERNAL_EVENT_EPOCH`, `_tick_occurred_at`), `:110-118` (`_external_payload`), `:558-655` (`_ingest_external_rows` / `_external_row`), `:480` (report field). Tests: `tests/unit/test_d54_recorded_ingress.py::test_recorded_ingress_ids_and_occurred_at_are_deterministic`, `::test_recorded_ingress_payload_summary_is_bounded_and_redacted`, `::test_malformed_external_rows_skip_individually_and_are_counted`.

**Command + output.**
```
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit/test_d54_recorded_ingress.py tests/unit/test_d54_testing_kit.py -q -o addopts="" -p no:cacheprovider
28 passed in 0.33s
```
The deterministic test asserts equal record tuples across two fresh engines, exact recomputation of both event ids from `(session, tick, ordinal, canonical payload)`, `occurred_at == 2026-01-01T00:00:03Z`, UUID version 4, changed-payload id difference, and trace JSON equality; the excerpt test asserts length <= `MAX_EXCERPT_CHARS`, redaction of a `Bearer` token, and raw digest/byte/truncation fields; the malformed-row test asserts ordinals `[0, 2]` and `external_events_skipped == 2`.

---

## A2 — Digest rule (exclusions, digest-neutrality test, no existing-digest change)

**Claim.** `external_events`, `external_events_skipped` and `adapter_failures` are top-level excluded in `TickReport.deterministic_digest()` (diagnostics class, like `system2_*`/`arrival_errors`); no other exclusion or deterministic field changed. Altering only those three fields leaves the digest identical, while a real deterministic field (`degraded`) still moves it. A pre-D54 baseline digest for the standard NullAdapter tick (`session_id="run:42"`, seed 42, agents `kael/barris/marta`, tick 0, planner disabled) is pinned and unchanged at `503b6fdce56f89fd5b32e409b4d70b9f461bb012f05c5d2b5d3e41b78271e6e3`.

**Where.** `src/socius_engine/domain/decision.py:384-459` (`deterministic_digest` exclusion block at `:445-452`). Tests: `tests/unit/test_d54_recorded_ingress.py::test_external_ingress_and_adapter_failures_are_digest_excluded`, `::test_existing_tick_digest_is_unchanged`.

**Command + output.** Covered by the targeted `28 passed` run above (both tests execute in `test_d54_recorded_ingress.py`). The baseline hash was captured from `main` `f1a0815` before editing and asserted verbatim after D54.

---

## A3 — Typed `adapter_failures` per adapter call + drain skip accounting + metrics

**Claim.** Adapter failures are typed, bounded `AdapterFailure` records (`phase`, `error_type`, `reason`, `timeout`) in `TickReport.adapter_failures`; the tick never aborts and graceful fallbacks remain. The silent OBSERVE `except Exception: external = ()` is replaced: a drain exception records `phase="drain_external_events"` with class name and redacted/bounded reason (400 chars), no external events, and `degraded` unchanged. Every adapter call made by the tick is guarded: `drain_external_events`, `apply_actions` (failure keeps `dispatch_failures = len(world_commands)` and `degraded` semantics), `on_tick_end` (now actually invoked after dispatch with `committed=world_commands`, failure recorded only), and `get_world_snapshot` in the planner fixture refs (failure records `phase="get_world_snapshot"`, fallback locations `[]`). `get_observations` remains in the typed phase literal; TickEngine has no call site for it today and no new adapter call was invented. Malformed drain rows are counted in `external_events_skipped` (and the metrics block). `benchmarks/harness/metrics.py::metrics_from_reports` adds `adapter_failures` (sorted histogram by phase), `external_events` (total recorded entries) and `external_events_skipped`.

**Where.** `src/socius_engine/domain/decision.py:322-330` (`AdapterFailure`), `:357` (`TickReport.adapter_failures`); `src/socius_engine/orchestrator/tick_engine.py:531-556` (`_adapter_call`), `:306-322` (drain), `:435-456` (apply_actions + on_tick_end), `:1285-1315` (`get_world_snapshot`), `:480-482` (report fields); `benchmarks/harness/metrics.py:2245-2258`. Tests: `tests/unit/test_d54_recorded_ingress.py::test_drain_exception_is_recorded_typed_not_swallowed`, `::test_apply_actions_failure_is_typed_and_keeps_dispatch_failures`, `::test_on_tick_end_failure_is_recorded_and_tick_continues`, `::test_on_tick_end_is_called_for_clean_ticks`, `::test_get_world_snapshot_failure_is_recorded`, `::test_metrics_count_external_events_and_adapter_failures_by_phase`; existing `tests/integration/test_turn_pipeline.py::test_adapter_failure_degrades_tick_not_crash` remains green.

**Command + output.** Targeted `28 passed` above; full integration `169 passed` in A9. The metrics test asserts `external_events == 2`, `external_events_skipped == 1`, `adapter_failures == {"apply_actions": 2, "drain_external_events": 1}`; the failure tests assert typed phase/error class, bounded/redacted reason, unchanged `degraded` for non-dispatch failures, `dispatch_failures == 1` + `degraded is True` for dispatch failure, `on_tick_end` invoked for clean ticks and recorded when raising, and snapshot failure recorded while the tick completes.

---

## A4 — `deadline_ms` enforcement + hanging-adapter tests + validation

**Claim.** `run_tick(..., deadline_ms: int = 5000)` validates that `deadline_ms` is a positive non-bool int (`ValueError` otherwise) and bounds every adapter await by the tick's remaining wall-clock budget via `asyncio.wait_for`. Exhausted budget or an `asyncio.TimeoutError` records `AdapterFailure(phase=..., error_type="TimeoutError", reason="timeout", timeout=True)` and the tick continues without that call's effect. A hanging drain, `apply_actions`, `on_tick_end` or `get_world_snapshot` each returns within the bound with a typed timeout entry and a completing `COMMIT` tick; a non-hanging adapter is unaffected. `deadline_ms` never enters replay state or the digest; the timeout is recorded in the report/trace evidence.

**Where.** `src/socius_engine/orchestrator/tick_engine.py:275-288` (signature + validation + deadline), `:531-556` (`_adapter_call` with remaining budget, `asyncio.wait_for`, timeout entry), `:306-312`, `:438-456`, `:1295-1303`. Tests: `tests/unit/test_d54_recorded_ingress.py::test_deadline_ms_rejects_non_positive_values` (param `0, -1, True`), `::test_hanging_drain_returns_within_bound_and_records_timeout`, `::test_hanging_apply_actions_returns_within_bound_and_records_timeout`, `::test_hanging_on_tick_end_returns_within_bound_and_records_timeout`, `::test_hanging_snapshot_returns_within_bound_and_records_timeout`, `::test_non_hanging_adapter_is_unaffected_by_budget`.

**Command + output.** Covered by `28 passed` in A1. Every hanging test sleeps 5 s with `deadline_ms=50` and asserts elapsed `< 1500 ms`, `report.status == "COMMIT"`, and a `timeout=True`/`reason == "timeout"` record for the relevant phase; the draining timeout test also asserts all later no-budget calls are recorded as timeouts and `degraded is False`, while the hanging apply test asserts `dispatch_failures == 1`/`degraded is True`.

---

## A5 — Replay with recorded ingress (adapter not called; same digest)

**Claim.** `run_tick(..., recorded_external=...)` (and `SociusEngine.run_tick`) re-ingests recorded ingress **without calling** `adapter.drain_external_events`; `recorded_external=()` suppresses the drain and yields no events. It accepts `ExternalEventRecord` instances or trace mappings, preserves event ids/timestamps/ordinal/payload, and a replay tick with recorded ingress + recorded decisions reproduces the live tick's `deterministic_digest()` for all accepted rows, including summaries longer than `MAX_EXCERPT_CHARS` and credential-shaped redacted summaries. Both live ingestion and replay now queue the same bounded/redacted `ExternalEventRecord.payload` (`{"summary": excerpt}`): the live path returns `dict(payload)` at `tick_engine.py:648` (was the raw unbounded `{"summary": summary}`, the Round 110 FAIL cause), and replay returns `dict(record.payload)`; the event id still hashes the canonical raw `{actor_id, location_id, summary, target_ids}` fields. The trace JSONL of the replay still contains `external_events`. A replay adapter that raises on drain is proven never called (`drain_calls == 0`); the runner's report digest depends on the ingested event ids and observed payloads, so matching digests also prove the re-ingested ids/payloads match.

**Where.** `src/socius_engine/orchestrator/tick_engine.py:275-282` (parameter), `:305-322` (skip drain when provided), `:558-648` (ingest/replay rows + live queued payload fix at `:648`); `src/socius_engine/api/engine.py:250-269` (API pass-through); `src/socius_engine/api/__init__.py:54,58,118-119` (re-export `AdapterFailure`, `ExternalEventRecord`). Tests: `tests/unit/test_d54_recorded_ingress.py::test_replay_with_recorded_ingress_skips_adapter_and_reproduces_digest`, `::test_replay_with_long_and_redacted_ingress_reproduces_payload_and_digest` (`:754`), `::test_malformed_external_rows_skip_individually_and_are_counted`.

**Command + output.** `44 passed` in the targeted run in A6 below. The short-summary test runs a live engine with two external rows and recorded decisions, then a replay engine with `_ForbiddenDrainAdapter` (raises + counts) using the report's records, asserts `drain_calls == 0`, record equality, equal digests, equal observed event ids/payloads, replay trace `external_events` length 2, mapping-form (trace JSON) replay equality, and `recorded_external=()` yielding `()`. The remediation test (`:754`) uses one summary of `MAX_EXCERPT_CHARS + 36` chars and one `Bearer supersecrettoken123456 ...` summary; it asserts `drain_calls == 0`, live/replay `external_events` equality, equal `deterministic_digest()`, equal observed payload lists, live observed payloads equal to `[dict(record.payload) ...]`, excerpt length `<= MAX_EXCERPT_CHARS`, secret absent and `Bearer [REDACTED]` present. Before the `:648` fix the new test fails on the live-vs-replay payload comparison; after the fix it passes.

---

## A6 — P3-slice conformance kit + skeleton + quickstart test

**Claim.** New package `socius_engine.testing` exports `run_adapter_conformance` (async runner wrapping the contract-suite checks: pre-init guards, double init, stale tick, ordered `apply_actions` ids, idempotent replay, plus protocol/capabilities/version handshake), `ConformanceReport`/`ConformanceFailure`/`AdapterConformanceError`, `AdapterSkeleton` (minimal conforming adapter with canned external events), and `QUICKSTART_SNIPPET` (compile-checked example using `deadline_ms`, `external_events`, `adapter_failures` and `recorded_external`). A conforming adapter (`AdapterSkeleton`, `NullAdapter`, `ScriptedAdapter`) passes; a broken adapter fails with stable check names and `raise_for_status()` raises `AdapterConformanceError`; the skeleton also joins the existing contract-suite parametrisation. `docs/engineering/API.md` documents the kit and D54 fields.

**Where.** `src/socius_engine/testing/conformance.py:43-305` (`AdapterConformanceError`, `ConformanceReport`, `run_adapter_conformance` at `:229`), `src/socius_engine/testing/skeleton.py:25-65` (`AdapterSkeleton`), `src/socius_engine/testing/quickstart.py:12+` (`QUICKSTART_SNIPPET`), `src/socius_engine/testing/__init__.py:1-27`, `docs/engineering/API.md:81-105`. Tests: `tests/unit/test_d54_testing_kit.py::test_testing_package_pins_documented_exports`, `::test_quickstart_snippet_compiles_and_mentions_d54_failure_semantics`, `::test_conformance_runner_passes_conforming_adapters`, `::test_conformance_runner_reports_broken_adapter_failures`, `::test_skeleton_reports_external_events_under_tick_budget`, `::test_conformance_runner_handles_supplied_instance`; `tests/contract/test_adapter_contract.py` now also runs its 5 checks against `AdapterSkeleton`.

**Command + output.**
```
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit/test_d54_recorded_ingress.py tests/unit/test_d54_testing_kit.py tests/contract/test_adapter_contract.py tests/unit/test_tick_engine.py tests/unit/test_d36_tick.py tests/unit/test_d44_tick.py -q -o addopts="" -p no:cacheprovider
70 passed in 0.33s
```
(Contract suite is now 15 cases: 5 checks × 3 adapters; `test_conformance_runner_reports_broken_adapter_failures` asserts failed checks `ordered_ids`/`idempotent_replay` and `AdapterConformanceError.failures == report.failures`.)

---

## A7 — Manifest pair + eligibility (`mock_restamp`) + mock re-stamp

**Claim.** The V1 prompt-affecting manifest is byte-identical before and after D54 (`hashes_equal: true`, `changed_hashes: []`, `changed_fields: []`, `digest_changed: false`, `dispatch_changed: false`) because no prompt/schema/world/dispatch/digest semantics changed (the new report fields are excluded diagnostics and no prompt text or decision schema moved). Recorded under `benchmarks/results/external/ab-d54-manifests/{base,new,eligibility}.json`; base and new file SHA-256 are both `4cac7b21e525c33e6b9266d4ef64735b85c34997850fc6b495910cae4da72222` (canonical manifest hash `71c0f40a246eae8506becf74122d3e061531e6a9ce2cbe6d1a3f91f6c11fc39a`); `eligibility.json` SHA-256 `19f1ada3279187eed8e161d7a27178c3f7ff2d7750cf46eea424791424faf8d7` records `verdict: "mock_restamp"`, `pair_required: false`, `reasons: []`, `activation_count: 1`. No provider pair was run or needed. Mock summaries were regenerated at clean implementation commit `10367e142d0439fda3846ce592e473ed7724248b` (`dirty=False` for all rows): 30/30 main rows and 40/40 ablation rows; compared with the D53 summaries, only `commit` (all rows) and `wall_s` changed — active turns, context tokens, degraded counts, `consistency_ok`, structured mode and all other columns are identical.

**D54-R2 re-stamp.** The remediation commit `8c4f407` changed `src/`, so the mock summaries were regenerated at that clean commit (`dirty=False`, all rows stamped `8c4f407ffa7fd8bab9a2e0c5d53bf028b574ac86`) and the manifest was regenerated from the new commit: byte-identical to `base.json`/`new.json` (`SHA-256 4cac7b21e525c33e6b9266d4ef64735b85c34997850fc6b495910cae4da72222`), so the recorded eligibility remains `mock_restamp` with no provider pair. Row comparison vs the previous D54 summaries shows only `commit` (30/30 and 40/40) and `wall_s` changed.

**Artefacts / commands.**
```
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python tools/prompt_manifest.py manifest --s2 --out benchmarks/results/external/ab-d54-manifests/new.json
$ .venv/bin/python tools/prompt_manifest.py eligibility --base benchmarks/results/external/ab-d54-manifests/base.json --new benchmarks/results/external/ab-d54-manifests/new.json --activation-count 1 --out benchmarks/results/external/ab-d54-manifests/eligibility.json
# -> "verdict": "mock_restamp", "pair_required": false, "reasons": [], hashes_equal: true
$ PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY UV_CACHE_DIR=$PWD/.venv/.cache/uv .venv/bin/socius bench --scenarios demo --configs graphrag,vector,full --seeds 1,2,3,4,5 --horizons 50,200 --out benchmarks/results
bench complete 30 runs → benchmarks/results/summary.csv
$ PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY UV_CACHE_DIR=$PWD/.venv/.cache/uv .venv/bin/socius bench --scenarios demo --configs graphrag --seeds 1,2,3,4,5 --horizons 50,200 --ablations activation,batching,grammar --out benchmarks/results/ablations
bench complete 40 runs → benchmarks/results/ablations/summary.csv
```
Row audit at the first round: `summary.csv` 30 rows, commits `{10367e1...}`, dirty `{False}`, changed columns vs `HEAD` `{'commit': 30, 'wall_s': 30}`; `ablations/summary.csv` 40 rows, commits `{10367e1...}`, dirty `{False}`, changed columns `{'commit': 40, 'wall_s': 40}`. At D54-R2 the same two bench commands were rerun at clean commit `8c4f407`: 30 + 40 rows, commits `{8c4f407...}`, dirty `{False}`, changed columns vs the previous D54 summaries `{'commit': N, 'wall_s': N}`; manifest regeneration command `tools/prompt_manifest.py manifest --s2 --out /tmp/d54-r2-manifest.json` diffed clean against `base.json` (`MANIFEST_IDENTICAL`).

---

## A8 — Honest reading (what this gate does/does not prove; limitations)

**Claim.** D54 proves deterministically that (a) adapter-emitted external ingress is recorded with deterministic ids/timestamps and replayed without calling the adapter, (b) the digest rule is pinned and existing digests are unchanged, (c) every adapter call made by the tick is deadline-bounded and failures are typed/recorded/counted without aborting the tick, (d) the previously-uncalled `on_tick_end` now runs after dispatch under the budget, and (e) `socius_engine.testing` certifies conforming adapters and rejects broken ones. D54-R2 additionally proves that the live tick and its `recorded_external=` replay queue identical bounded/redacted payloads and reproduce the same digest for long and redacted ingress (the Round 110 A5 gap). Limits disclosed: `get_observations` still has **no call site** in `TickEngine` (only the phase literal/helper supports it; no new adapter call was invented), so its failure path is not exercised by the tick; the timeout tests use a 50 ms budget and assert the wall bound `< 1.5 s` (scheduler-tolerant, not a latency distribution); `on_tick_end` now executes for the first time and is covered by unit tests plus the full integration suite; no provider/model behaviour, prompt, schema, world fixture or dispatch semantics changed (manifest identical, mock re-stamp only); the queued/recorded payload summary is a bounded redacted excerpt (max 8192 chars) while the event id hashes the full canonical fields, so two long summaries sharing the same excerpt prefix still have distinct ids; integration/concurrency share the shimmed Neo4j database and must run sequentially.

**Where.** A1–A7 above; `src/socius_engine/orchestrator/tick_engine.py:100-118,275-322,435-482,531-655,1285-1315`.

---

## A9 — No regression (lint/format/mypy, unit/contract/e2e, integration/concurrency, `make audit` 0 fail)

**Claim.** On the final D54-R2 tree (`main` merged -> `Already up to date.`): `ruff check .` clean; `ruff format --check .` `247 files already formatted`; `mypy --strict src/socius_engine` `Success: no issues found in 91 source files`; unit/contract/e2e **1206 passed** (one new regression test); real-Neo4j integration **169 passed**; concurrency **6 passed**; `make audit` `0 fail, 1 warn, 9 info` after the final evidence commit (the single WARN is the documented TD-010 DOCX checkout-mtime artefact; the same read-only script on `main` reports `0 fail, 0 warn, 9 info`). Mock summaries are stamped `8c4f407` with `dirty=False`. `check-role-scope.sh implementer d67a308` (the remediation delta after the auditor's Round 110 commit) -> `OK`; against `main`, the only flagged path is the auditor-owned `docs/engineering/AUDIT_REPORT.md` from the Round 110 audit commit (`d67a308`), which the implementer did not edit.

**Commands + output.**
```
$ .venv/bin/ruff check .
All checks passed!
$ .venv/bin/ruff format --check .
247 files already formatted
$ MYPY_CACHE_DIR=/tmp/d54-mypy .venv/bin/mypy --strict src/socius_engine
Success: no issues found in 91 source files
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider
1206 passed in 4.47s
$ PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/integration -q -o addopts="" -p no:cacheprovider
169 passed in 19.94s
$ PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/concurrency -q -o addopts="" -p no:cacheprovider
6 passed in 4.60s
$ .venv/bin/python -m pytest tests/unit/test_d54_recorded_ingress.py tests/unit/test_d54_testing_kit.py tests/contract/test_adapter_contract.py -q -o addopts="" -p no:cacheprovider
44 passed in 0.31s
$ UV_CACHE_DIR=$PWD/.venv/.cache/uv make audit
audit: 0 fail, 1 warn, 9 info
WARN thesis             DOCX is older than its sources; rebuild it docs/thesis/praca inzynierska Marcin Nisio.docx
$ (cd <main checkout> && <worktree>/.venv/bin/python tools/audit_repo.py)
audit: 0 fail, 0 warn, 9 info
$ bash automation/workflow/check-role-scope.sh implementer d67a308
check-role-scope: OK (implementer, base=d67a308)
$ bash automation/workflow/check-role-scope.sh implementer main
check-role-scope: implementer has out-of-scope changes since main:
  docs/engineering/AUDIT_REPORT.md
# (only the auditor's own Round 110 commit d67a308; not edited by the implementer)
```

---

## A10 — Scope boundary

**Claim.** Changed paths are the declared `ImplementerWrite` areas plus necessary companions, all within `src/socius_engine/{orchestrator,domain,api,testing}`, `benchmarks/harness/metrics.py`, `benchmarks/results/**`, `tests/**`, `docs/engineering/API.md` and `docs/engineering/AUDIT_ANSWERS.md`: `src/socius_engine/domain/{decision,__init__}.py`, `src/socius_engine/orchestrator/tick_engine.py`, `src/socius_engine/api/{engine,__init__}.py`, new `src/socius_engine/testing/{__init__,conformance,skeleton,quickstart}.py`, `benchmarks/harness/metrics.py`, `benchmarks/results/external/ab-d54-manifests/{base,new,eligibility}.json`, re-stamped `benchmarks/results/{summary.csv,summary.json,ablations/summary.csv,ablations/summary.json}`, new `tests/unit/test_d54_recorded_ingress.py` and `tests/unit/test_d54_testing_kit.py`, updated `tests/contract/test_adapter_contract.py`, `docs/engineering/API.md`, and this file. No edit to `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `TECH_DEBT.md`, `README.md`, `docs/thesis/**` or the DOCX; no prompt/schema/world change; no D55+ feature (no interactive profile/latency probe/save-rewind, no scale mode, no clock change, no multi-client/participant/geometry, no D64 round-trip schema test, no wire/transport protocol).

**Where.** `git diff --name-status main...HEAD` (implementation commits `10367e1` and `8c4f407`, the auditor's Round 110 report commit `d67a308`, plus this evidence/results commit) and the files listed above. D54-R2 changed only `src/socius_engine/orchestrator/tick_engine.py` (`:648`) and `tests/unit/test_d54_recorded_ingress.py` (new test at `:754`), besides the regenerated mock summaries and this evidence file.

---

## Open questions / residual limitations

- `get_observations` is declared in `AdapterCallPhase`/the budget helper but `TickEngine` has no call site for it; this is recorded in A8 rather than introducing a new adapter call outside D54's scope.
- Unrelated to D54: the two `docs/thesis` link `FAIL`s mentioned in the role prompt do not appear in this worktree (`make audit` is `0 fail`); only the documented DOCX mtime WARN remains.
