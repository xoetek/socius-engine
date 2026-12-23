# AUDIT_ANSWERS

Gate: D64
Round: D64-R1
Status: READY_FOR_AUDIT

Worktree: `.worktrees/d64-testing-depth`
Branch: `feature/d64-testing-depth`
Contract base: `main` `d75fc3d` (TASKS.md Baseline); `main` HEAD at merge time `71e0f556b76abac85012597a55e71495368cb48b`
Merge check before final runs: `git merge main` → `Already up to date.`; branch contains `main`
Implementation + evidence commit: the branch tip containing this file (one commit for the whole D64 gate)
Benchmark: neutral — no `src/` change; manifest pair identical to D63 → `mock_restamp` (no re-stamp, no provider pair)

Subagents used (all `agentScope="both"`, `confirmProjectAgents=false`, sequential in this worktree — no parallel writers; no built-in `worker`/`tester` was dispatched):
- `impl-graph` — `tests/unit/test_d64_properties_domain.py`, `tests/unit/test_d64_schema_roundtrip.py`
- `impl-orchestrator` — `tests/unit/test_d64_properties_orchestrator.py`, `tests/unit/test_d64_gatekeeper_model.py`, `tests/integration/test_d64_gatekeeper_model_integration.py`, `tests/integration/test_d64_golden_trace.py`, `tests/fixtures/d64/golden_trace_demo.json` (and the D64-OBS relay/test fixes)
- `impl-inference` — `tests/unit/test_d64_client_cassettes.py` and the 14 cassettes under `tests/fixtures/d64/cassettes/`
- `impl-tooling` — `Makefile` (`coverage-ratchet`), `tests/coverage_baseline.json`, `tests/coverage_ratchet.py`, `tests/unit/test_d64_coverage_ratchet.py`
- Lead implementer — integration reruns, manifest identity check, final suites/lint/mypy/audit, this evidence file

Environment notes:
- Unit/lint/mypy/audit used `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY` (the developer environment has `LLM_API_KEY` set; `tests/unit/test_provider_keys.py` isolates from `.env` but not the process env) and the worktree-local `UV_CACHE_DIR="$PWD/.venv/.cache/uv"`.
- Integration/concurrency were run from the parent session with the environment-only `/private/tmp/d70-shim` (`PYTHONPATH`) pointing at the host loopback Neo4j on `bolt://127.0.0.1:7688` (`neo4j`/`testpass`), and `UV_CACHE_DIR=/Users/marcinnisio/Repos/socius-engine/.runtime/cache` for the offline packaging test's shared cache. No repo file depends on either environment setting.

---

## A1 — Property tests for the pure domain and orchestrator helpers (D64-D1 / T1)

**Claim.** Hypothesis properties (already a dev dependency at `pyproject.toml:34-35` and `:49-50`; no dependency change) cover all six named targets with explicitly named invariants, derandomized/bounded settings (`derandomize=True, database=None, deadline=None, max_examples=30–100`), no network, no I/O, fast.

**Invariants and tests (`tests/unit/test_d64_properties_domain.py`, `tests/unit/test_d64_properties_orchestrator.py`).**

| Target | Source | Invariant + test |
|---|---|---|
| `domain/settlement.py` | `settlement.py:70,84,103` | INV-SETTLE-1 total/clamp conservation `test_d64_properties_domain.py:100`; INV-SETTLE-2 negative rejection `:117`; INV-PAY-1 lowest-key/order-independent payment `:136`; INV-GIVE-1 unambiguous/order-independent recipient `:181` |
| `domain/character.py` | `character.py:38,71` | INV-CHAR-1 bounded/rounded/deterministic mood/energy and delta consistency `test_d64_properties_domain.py:225`; INV-CHAR-2 needs bounded + exact delegation to `character_tick` `:272` |
| `domain/day_clock.py` | `day_clock.py:81,102,112,253` | INV-CLOCK-1 total valid `ticks_per_day`, in-window `phase_window` `test_d64_properties_domain.py:326`; INV-CLOCK-2 monotonic day/phase ordinal `:348`; INV-CLOCK-3 inclusive `day_end_tick` adjacency `:358`; INV-CLOCK-4a/b/c invalid tick/day/ticks_per_day rejection `:391,401,414`; INV-PLAN-1 deterministic/well-formed `plan_daily_task` `:436`; INV-PLAN-2 existing-key/`PLANNER_MAX_OPEN` yields `None` `:487` |
| `TickReport.deterministic_digest()` | `domain/decision.py:604` | INV-DIGEST-1 wall-clock/trace/tick observability invariance `test_d64_properties_domain.py:756`; INV-DIGEST-2 system2/arrival/ingress/player/adapter invariance `:790`; INV-DIGEST-3 every `TurnDiagnostics` field excluded `:838`; INV-DIGEST-4 status/report sensitivity `:862`; INV-DIGEST-5 agent covered-field sensitivity `:903`; INV-DIGEST-6 routine-record sensitivity `:931`; INV-DIGEST-7 command sensitivity (except `issued_at`) `:979` |
| `orchestrator/activation.py` | `activation.py:94` | INV-ACT-1 deterministic/order-invariant (distinct agent keys) `test_d64_properties_orchestrator.py:167`; INV-ACT-2 partition/budget/state/stats `:199`; INV-ACT-3 transit/asleep/cooldown/anti-starvation `:248`; INV-ACT-4 forced-first/score/key capped order `:299`; INV-ACT-5 fail-closed plan `:347` |
| `normalise_action_envelope` | `turn_envelope.py:217` | INV-ENV-1 idempotent/key-closed/input-unmutated `test_d64_properties_orchestrator.py:494`; INV-ENV-2 value-preserving hoist/alias semantics `:546`; INV-ENV-3 tone coercion/counter `:647`; INV-ENV-4 alias conflicts unresolved `:687`; INV-ENV-5 non-string action key dropped `:754` |

**Finding found by INV-ACT-1's duplicate-input case:** D64-OBS-1 (see A9); kept as a strict xfail at `tests/unit/test_d64_properties_orchestrator.py:773-785`, no `src/` change.

**Commands/output (final runs).**
```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY UV_CACHE_DIR="$PWD/.venv/.cache/uv" \
  uv run --no-sync pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider -rx
1702 passed, 1 xfailed in 8.46s
# xfailed = tests/unit/test_d64_properties_orchestrator.py::test_activation_duplicate_agent_keys_are_deduplicated (D64-OBS-1)

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY UV_CACHE_DIR="$PWD/.venv/.cache/uv" \
  uv run --no-sync pytest tests/unit/test_d64_properties_domain.py tests/unit/test_d64_properties_orchestrator.py \
  tests/unit/test_d64_schema_roundtrip.py tests/unit/test_d64_client_cassettes.py \
  tests/unit/test_d64_gatekeeper_model.py tests/unit/test_d64_coverage_ratchet.py \
  -q -o addopts="" -p no:cacheprovider --count=3
183 passed, 3 xfailed in 4.33s
```

## A2 — Cassette / record-replay tests for `InferenceClient` (D64-D2 / T2)

**Claim.** 14 committed JSON cassettes under `tests/fixtures/d64/cassettes/` drive the real `InferenceClient` through `httpx.MockTransport` only; the loader rejects non-loopback `base_url` (`tests/unit/test_d64_client_cassettes.py:211` region), requests are matched against recorded method/path/body subsets (`json`/`json_exact`/`json_absent`) in order, and any mismatch/unexpected/unconsumed exchange fails teardown. Clocks/sleeps are deterministic injected seams; no real sleep, no network.

**Covered protocol paths (`tests/unit/test_d64_client_cassettes.py`).**
- Real SSE streaming parse: multiple deltas, tail-only `usage` frame, `finish_reason="length"`, `[DONE]` → `test_sse_stream_parses_deltas_tail_usage_length_and_done` `:493`.
- Retries: 503 then success with recorded backoff `test_retry_503_then_success_records_backoff_sleep` `:524`; shared overall deadline `test_retries_share_one_overall_deadline` `:540`; recorded transport errors retried `test_recorded_transport_errors_are_retried` `:568`.
- Empty response: retry then success `test_empty_response_is_retried_then_succeeds` `:591`; exhausted named cause `test_empty_response_exhausted_surfaces_named_cause` `:608`.
- Negotiation `json_schema → json_object → none` (and grammar): `:631,:645,:657,:669` (request payload `response_format` exact/absent assertions).
- Canary probes: llama.cpp all three modes `:683`; openai-compatible partial + no grammar canary `:708`.
- `resolve_model_id`: match order across calls `:734`; unavailable/malformed returns `None` without raising `:751`.
- Strict replay negative tests: malformed cassettes `:789`; mismatch/unconsumed/excess requests `:815`.

**Commands/output.**
```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY UV_CACHE_DIR="$PWD/.venv/.cache/uv" \
  uv run --no-sync pytest tests/unit/test_d64_client_cassettes.py -q -o addopts="" -p no:cacheprovider --count=3
48 passed in 0.10s
```
(Also included in the 1702-pass full unit/contract/e2e run above; the 16 cassette tests ×3 = 48.)

## A3 — Per-module coverage ratchet (D64-D3 / T3)

**Claim.** Baseline measured on the pre-gate tree with `--cov-branch` over `tests/unit tests/contract tests/e2e` and recorded verbatim in `tests/coverage_baseline.json:11-17`:

| Module | Recorded baseline |
|---|---:|
| `src/socius_engine/graph/budget.py` | 100.0 |
| `src/socius_engine/graph/serializer.py` | 72.68518518518519 |
| `src/socius_engine/graph/writer.py` | 53.23741007194245 |
| `src/socius_engine/orchestrator/gatekeeper.py` | 84.7560975609756 |
| `src/socius_engine/orchestrator/validators.py` | 85.4251012145749 |

The checker (`tests/coverage_ratchet.py:168`, comparison `:21,38,90,126`) fails when any module is missing or below its baseline; it is wired as `Makefile:41-54` (`coverage-ratchet`, also `.PHONY` at `Makefile:14`) and does not alter `test`, `lint`, `typecheck` or `audit`. Unit tests for the checker and Makefile wiring: `tests/unit/test_d64_coverage_ratchet.py:81,94,107,118,148`.

**Commands/output (real run and demonstrated drop).**
```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY UV_CACHE_DIR="$PWD/.venv/.cache/uv" make coverage-ratchet
coverage ratchet (D64-D3) — baseline: tests/coverage_baseline.json
src/socius_engine/graph/budget.py                 100.0                100.0  PASS
src/socius_engine/graph/serializer.py    72.68518518518519     72.68518518518519  PASS
src/socius_engine/graph/writer.py        53.23741007194245     53.23741007194245  PASS
src/socius_engine/orchestrator/gatekeeper.py  84.7560975609756               87.5  PASS
src/socius_engine/orchestrator/validators.py 85.4251012145749      85.4251012145749  PASS
PASS: all 5 modules at or above recorded baseline

# drop demonstration: temp baseline copy with writer baseline raised to 99.0
$ python tests/coverage_ratchet.py --coverage-json .venv/.cache/coverage/coverage.json --baseline /tmp/d64-baseline-raised.json
src/socius_engine/graph/writer.py                      99.0     53.23741007194245  FAIL
FAIL: 1 module(s) dropped below recorded baseline: src/socius_engine/graph/writer.py
drop_demo_exit_code=1
```
The new model tests raised `orchestrator/gatekeeper.py` actual coverage to 87.5; the baseline remains the recorded pre-gate value (no invented higher target).

## A4 — Golden trace fixture + round-trip schema tests (D64-D4 / T4)

**Claim (golden fixture).** `tests/fixtures/d64/golden_trace_demo.json` pins the 11 per-tick recorded digests for both serial (`batch-size 1`) and batched (`batch-size 16`) demo mock CLI runs (seed 42, agents kael/barris/marta). `tests/integration/test_d64_golden_trace.py:189` asserts both runs reproduce their committed golden digest lists, all ticks are `COMMIT`, and decision rows + command rows (excluding `issued_at`) are identical serial vs batched (extending D37 parity).

**Recorded negative finding (D64-OBS-2, per D64-D6).** The two paths are identical on ticks 0–9 but differ at tick 10: serial `c9f1e6a171bfcad97b3a33b308c6ce3f8ea68af6ef8550eab11a525647073a82` vs batched `e8f65dbbb6a8a11fada26996e3b97a972f21a177d1943bf3c956ab27923bc51b` because `TickReport.batch_ids` (`domain/decision.py:588`) is digest-covered and empty on the serial path but `["b10-1"]` on the batched path (`tick_engine.py:446,522`). The literal serial-vs-batched digest-identity assertion is a strict xfail citing D64-OBS-2 at `tests/integration/test_d64_golden_trace.py:231-248`; no `src/` fix was made in this test-only gate (fixing it needs a digest-contract decision/re-stamp).

**Claim (round-trip).** `tests/unit/test_d64_schema_roundtrip.py` proves `model_validate(model_dump())` and JSON round-trip for `TickReport` with populated `AgentTurnReport`/`TurnDiagnostics` (`:228`), `AgentTurnReport` flat diagnostics/compat surface (`:269`), and `AgentDecision` with `SPEAK_TO`/memory proposals (`:322`); flat serialization has no nested `diagnostics` key and preserves `deterministic_digest()`.

**Commands/output.**
```text
$ PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY \
  UV_CACHE_DIR=/Users/marcinnisio/Repos/socius-engine/.runtime/cache \
  .venv/bin/python -m pytest tests/integration tests/concurrency -q -o addopts="" -p no:cacheprovider -rx
214 passed, 1 xfailed in 31.49s
# xfailed = test_golden_trace_serial_and_batched_digests_are_identical (D64-OBS-2)

$ # new D64 integration tests repeated twice (fresh reset before each)
2 passed, 1 xfailed in 1.27s
2 passed, 1 xfailed in 0.90s
```

## A5 — Model-based gatekeeper conflict test (D64-D5 / T4)

**Claim (unit model).** `tests/unit/test_d64_gatekeeper_model.py:292` defines a Hypothesis `RuleBasedStateMachine` (`GatekeeperConflictModel`) driving the real `TransactionGatekeeper` against an in-memory `FakeWriter` seam that models the real `Writer` guard order and atomicity: replay → G3/G4 graph-version → lease → per-node CAS with in-turn prior bumps. Rules generate valid commits (1 and 2 actions), G3/G4 stale graph versions, stale node CAS, external/wrong-owner leases, and replays with deliberately stale context/lease. Invariants: INV-GK-1 no lost writes/audit identity; INV-GK-2 node versions equal applied actions with exact bump history; INV-GK-3 known guards only. Focused tests cover all four guard tuples and `describe()` (`:808`), one REGENERATE retry with fresh ctx (`:906`), retry cap/raised tuple (`:956`), REJECT non-retry (`:1064`), and in-turn prior bump (`:1010`). `GatekeeperConflictModel` uses a private `asyncio.new_event_loop()` and closes it in `teardown` (`:322`) so repeated runs do not leak loops.

**Claim (real integration).** `tests/integration/test_d64_gatekeeper_model_integration.py:103` runs a deterministic sequence against the real `Writer`/`TransactionGatekeeper` on seeded Neo4j asserting the structured `(guard, node, expected, actual[, holder])` tuples for G3, G4, lease (with holder), node_cas, replay (`replayed=True`, unchanged graph_version even from stale ctx), rollback on conflicts, and final no-lost-writes (graph_version delta == 4 non-replayed commits, kael +3 / barris +1 applied idles, audit contains exactly the four `d64:` turn ids).

**Commands/output.** Unit model/cassette repeat and full integration runs listed in A7; the integration repeat output is:
```text
$ # tests/integration/test_d64_gatekeeper_model_integration.py + test_d64_golden_trace.py
2 passed, 1 xfailed in 1.27s   (repeat 1)
2 passed, 1 xfailed in 0.90s   (repeat 2)
```

## A6 — Behaviour-neutral: no production change, manifest identical, findings recorded (D64-D6 / T5)

**Claim.** No production, prompt, fixture, world or dependency file changed: `git diff --name-only main -- src world pyproject.toml uv.lock benchmarks/results` is empty (0 files). The only tracked edit is `Makefile` (new `coverage-ratchet` target) plus new test/fixture files under `tests/` and this evidence file. No new dependency was added (`hypothesis` and `pytest-cov` already at `pyproject.toml:34-35,49-50`).

**Manifest identity.** `python tools/prompt_manifest.py manifest --s2 --out /tmp/d64-manifest-s2.json` is byte-identical to `benchmarks/results/external/ab-d63-manifests/new.json` (sha256 `d2281d675ed23a31de81e041e6d42cece3ea1dacd043f4b9568a11e40399c130`, JSON equality `True`): manifest pair identical → `mock_restamp`, no re-stamp and no provider pair. `make audit` confirms both benchmark rows remain stamped at `33ddb0fa1200a33d3c92e3137dfbf3b0da257a50` with only docs/artefacts changed.

**Findings route (D64-D6).** Two real discrepancies were found by the new tests and are recorded in A9 rather than silently fixed: D64-OBS-1 (in `ActivationScheduler.activate`) and D64-OBS-2 (in the `TickReport` digest for `batch_ids`), each kept as a documented strict `xfail` citing its observation id.

## A7 — No-regression suites, lint, mypy, audit, flakiness repeat, pins (D64-T5 / T5)

**Claim.** All suites/lint/mypy/audit are green from the worktree; no digest pin changed (the pinned tests stay green unchanged).

```text
# unit + contract + e2e (no external services)
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY UV_CACHE_DIR="$PWD/.venv/.cache/uv" \
  uv run --no-sync pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider -rx
1702 passed, 1 xfailed in 8.46s

# full integration + concurrency (seeded Neo4j via environment shim)
$ PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY \
  UV_CACHE_DIR=/Users/marcinnisio/Repos/socius-engine/.runtime/cache \
  .venv/bin/python -m pytest tests/integration tests/concurrency -q -o addopts="" -p no:cacheprovider -rx
214 passed, 1 xfailed in 31.49s

# D64 unit files ×3 (flakiness repeat)
$ pytest <six D64 unit files> -q -o addopts="" -p no:cacheprovider --count=3
183 passed, 3 xfailed in 4.33s

# new D64 integration files repeated twice
2 passed, 1 xfailed in 1.27s
2 passed, 1 xfailed in 0.90s

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY UV_CACHE_DIR="$PWD/.venv/.cache/uv" make lint
All checks passed!
316 files already formatted

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY UV_CACHE_DIR="$PWD/.venv/.cache/uv" make typecheck
Success: no issues found in 115 source files
Success: no issues found in 2 source files

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY UV_CACHE_DIR="$PWD/.venv/.cache/uv" make audit
audit: 0 fail, 0 warn, 9 info
```
`make audit` emitted no `docs/thesis` FAIL and no DOCX WARN in this worktree (0 fail / 0 warn); the benchmark rows are the expected neutral `only docs/artefacts changed since ...` info lines. Pinned digest tests (`test_d54_recorded_ingress`, `test_d57_clock_granularity`, `test_d62_tick_truth`, `tests/e2e/test_determinism.py`) are included green in the unit/contract/e2e run.

## A8 — Scope boundary (D64-T5 / T5)

**Claim.** All changes stay strictly inside `ImplementerWrite: tests, benchmarks/results, docs/engineering, Makefile, pyproject.toml`: `tests/**` (new tests/fixtures/tooling), `Makefile` (additive target), `docs/engineering/AUDIT_ANSWERS.md`. No `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `TECH_DEBT.md`, README, `src/`, `world/`, benchmark artefacts, DOCX/thesis, `tools/`, CI or new-dependency change. No D68/D69/D67 scope.

```text
$ automation/workflow/check-role-scope.sh implementer
check-role-scope: OK (implementer, base=main)
scope_exit=0
$ git diff --check
diff_check_exit=0
```

## A9 — Tech-debt observations (not fixed in-gate)

Because the implementer role must not edit `BACKLOG.md` or `TECH_DEBT.md`, these are recorded here for the architect/cleaner to register; both have strict-xfail tests citing the observation ids.

- **D64-OBS-1 — `ActivationScheduler.activate` does not deduplicate duplicate agent keys.** `src/socius_engine/orchestrator/activation.py:113` iterates `for agent in sorted(agents)` without deduplication, and `stats["total"]`/`state` (built from `sorted(agents)` at `:161`) accordingly disagree with duplicate inputs. Minimal case: `ActivationScheduler(cognitive_budget=4).activate(["a", "a"], None, [ObservationEvent(... actor_id="a")], 0, {"a": AgentSignals()})` → `active == ("a", "a")` / `stats["total"] == 2`, whereas `["a"]` → `("a",)` / total 1. A fix would likely deduplicate with `sorted(set(agents))` and use the deduplicated count; it is a `src/` behaviour change outside this test-only gate. Strict xfail: `tests/unit/test_d64_properties_orchestrator.py:773-785` (`test_activation_duplicate_agent_keys_are_deduplicated`).
- **D64-OBS-2 — serial vs batched `TickReport.deterministic_digest()` divergence via covered `batch_ids`.** `TickReport.batch_ids` (`src/socius_engine/domain/decision.py:588`) is not in the digest exclude set (`deterministic_digest()` `:604` region); the batched path appends deterministic batch ids (`src/socius_engine/orchestrator/tick_engine.py:446`) and replay reconstructs one (`:522`), while the serial (`batch-size 1`) path leaves it empty. The demo golden run is identical on ticks 0–9 and differs only at tick 10 (`c9f1e6…` serial vs `e8f65d…` batched), despite identical decisions, commands and graph state. Fixing it requires deciding whether `batch_ids` is replay state or observability and re-stamping the digest contract; not done in D64. Strict xfail: `tests/integration/test_d64_golden_trace.py:231-248` (`test_golden_trace_serial_and_batched_digests_are_identical`), with both golden digest lists pinned by the passing test at `:189`.
- **Note (not a defect, observed while modelling D62/D70 diagnostics):** `G6_read_node_version` runs inside the refused transaction after the action template's increment-then-verify `SET`, so a `node_cas` refusal's diagnostic `actual` may be the in-transaction incremented version rather than the pre-commit version; the committed state still rolls back (asserted in `tests/integration/test_d64_gatekeeper_model_integration.py:215-235` and consistent with D62's precedent). No action taken in this gate.

## Open questions

None.
