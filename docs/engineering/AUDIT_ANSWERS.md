# AUDIT_ANSWERS

Gate: D62
Round: D62-R1
Status: READY_FOR_AUDIT

Worktree: `.worktrees/d62-tick-truth`
Branch: `feature/d62-tick-truth`
Implementation commit: `66cf7ae1fafa5dfeaceca14638468b25eca357d6` (`D62: tick plumbing truth, conflict diagnostics, E_CONTEXT_STALE live, T7 ownership`)
Mock re-stamp commit: `cc1b5a69ea325a16d04b98322ea45b480be2c1bb` (`D62: mock re-stamp at implementation commit (manifest pair identical -> mock_restamp)`)
Branch base: `main` `c966d775b3fda0a2c195b03d0b98e138e6d7250d`; `git merge main` before the final test runs -> `Already up to date.`; branch contains `main`
Evidence commit: the branch tip containing this file

Subagents used (all `agentScope="both"`, `confirmProjectAgents=false`, sequential in this worktree — no parallel writers):
- `impl-graph` — `src/socius_engine/graph/writer.py`, `graph/cypher/write/{T7_item_claim,T20_transfer_gold,G7_read_lease}.cypher`, `tests/integration/test_d62_writer_truth.py`
- `impl-orchestrator` — `src/socius_engine/domain/{decision,diagnostics,errors}.py`, `src/socius_engine/orchestrator/{turn,tick_engine,synthesizer}.py`, `tests/unit/test_d62_tick_truth.py`, `tests/unit/test_d54_recorded_ingress.py` digest pin
- Lead implementer (this session) reviewed the diff, fixed one missing `)` in a test Cypher query in `tests/integration/test_d62_writer_truth.py`, added structured-field assertions to `tests/integration/test_d70_conflict_retry.py:108-112,155-158`, ran the integration/concurrency suites in the parent session, generated the manifest pair, re-stamped the mock summaries and wrote this evidence. No built-in `worker`/`tester` was dispatched.

Environment notes:
- Unit/lint/mypy used `source automation/runtime/use-runtime.sh; export UV_CACHE_DIR="$PWD/.venv/.cache/uv"` (shared `.runtime/cache` is read-only in the role sandbox).
- Integration/concurrency and the mock re-stamp used the environment-only `/private/tmp/d70-shim` (`PYTHONPATH`) pointing at the host loopback Neo4j on `bolt://127.0.0.1:7688` (`neo4j`/`testpass`); no repo file depends on the shim. The shared loopback DB was reset once after the mock benchmark and before the final integration/concurrency run.
- Integration was run with `.venv/bin/python -m pytest` so `test_d53_packaging` could copy the read-only shared uv cache (it contains `hatchling`) instead of a local `.venv` cache that lacks the build backend. `make audit` reports `0 fail, 0 warn, 9 info`; no waiver requested.

---

## A1 — `stage_ms` / `conflicts` / `commit_tx_id` are real and digest-excluded (D62-D1 / T1)

**Claim.** Every `COMMIT` `TickReport` now carries real per-stage wall milliseconds, real guard-keyed conflict counts and a non-`None` deterministic tick commit identity.

**Where.**
- `src/socius_engine/domain/decision.py:441-447,486-491,516-520` — field documentation and digest exclusions (`stage_ms`, `conflicts`, `commit_tx_id` excluded beside each other).
- `src/socius_engine/orchestrator/tick_engine.py:399-411` — five disclosed stages: `observe` (S2 barrier, arrival pass, adapter drain/ingest/freeze, player input + dialogue commits), `activate` (signals/plan/forced/turn order/`graph_version_before`), `turns` (day planner, player-action turns, batch/serial S1 turns, stimulus ingest), `commit` (character updates, ambient beat, `writer.seal_tick`), `dispatch` (adapter `apply_actions`, `on_tick_end`, `graph_version_after`); marks at `:507,530,753,765,800`.
- `src/socius_engine/orchestrator/tick_engine.py:317-320,382-383,424-433,740-746,815` — `self._tick_conflicts` reset per tick; guard counts from turn `RejectedAttempt.guard` diagnostics, engine-initiated catches and the S2 barrier delta; sorted dict written to `TickReport.conflicts`.
- `src/socius_engine/orchestrator/tick_engine.py:829-834` — `commit_tx_id=f"{self.session_id}:tick:{tick_id}:commit"`.

**Meaning disclosed.** `commit_tx_id` is the deterministic identity of the tick's commit group/barrier (`<session_id>:tick:<tick_id>:commit`), not a driver-assigned Neo4j transaction id (Neo4j does not expose one through this API). It is present on every `COMMIT` tick and identical across replay.

**Tests + commands.**
- `tests/unit/test_d62_tick_truth.py:250` `test_clean_tick_reports_all_stage_ms_conflicts_and_commit_tx_id` — exact 5 stage keys, non-negative ints, `conflicts == {}`, `commit_tx_id == "d62:1:tick:3:commit"`, identical across two engines.
- `tests/unit/test_d62_tick_truth.py:273` `test_replay_tick_digest_equals_live_tick_digest` — live vs replay digest and `commit_tx_id` equal.
- `tests/unit/test_d62_tick_truth.py:295` `test_stage_ms_conflicts_and_commit_tx_id_are_digest_excluded` — reports differing only in these three fields share `deterministic_digest()`; a covered change differs.

```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY uv run --no-sync pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider
1612 passed
```

**Digest pin moved once (disclosed).** Adding `conflicts` and `commit_tx_id` to the exclude set removes those keys from the canonical JSON, so every default digest changes once. The only hard-coded pin was updated with rationale at `tests/unit/test_d54_recorded_ingress.py:379-382` (`d3098247…` -> `21fdb41df7ef4e6addf7a8ddca9058e6da0ee2442e1f654dcbc261a7842739c1`). The contract's D62-D7 phrase "the two new excluded fields change no digest" is inaccurate for that reason; the behaviour follows the explicit D62-D1 instruction and all comparative replay/determinism tests stay green.

## A2 — conflict/refusal tuple (guard, node, expected, actual) end to end, per guard kind (D62-D2 / T2)

**Claim.** Writer `Conflict` now supplies `guard`/`node`/`expected`/`actual` (and holder where applicable) for every guard kind; `TurnRejected` carries them; `RejectedAttempt` records them structurally beside the D70 R-b `error_detail` string; engine/S2 refusal paths no longer drop the tuple; `TickReport.conflicts` aggregates agree with the structured diagnostics.

**Where.**
- `src/socius_engine/domain/diagnostics.py:108-112` — `RejectedAttempt.guard/node/expected/actual/holder` (digest-excluded with `rejected_attempts`).
- `src/socius_engine/domain/errors.py:189-200` — `TurnRejected.describe()` is the single D70 R-b detail formatter.
- `src/socius_engine/orchestrator/turn.py:489-498,918-941,1187-1197,1705-1714` — `_conflict_detail` delegates to `describe()`; `_record_rejection(conflict=exc)` fills the structured fields in both gatekeeper catch paths; REGENERATE retry preserves prior structured records.
- `src/socius_engine/orchestrator/tick_engine.py:1022,1173-1203,1535-1537,1809-1811,1976-1978,2094-2096` — engine-initiated catches keep the detail and count the guard; player-action rejection report carries a structured `RejectedAttempt`.
- `src/socius_engine/orchestrator/synthesizer.py:193-195,238,445-453,477-501` — S2 guard conflicts keep structured detail and per-guard counts merged as a per-tick delta by `TickEngine` (`tick_engine.py:424-433`).
- `src/socius_engine/graph/writer.py:179-186` (`G3`/`G4`, `node=graph_version`, expected/actual gv), `:199-213` (`lease`, now reads `G7_read_lease` for the real holder: `expected=lease_owner`, `actual=current_holder`, `holder=current_holder`), `:276-282` (`task_settled_guard`, `expected=settled`, `actual=unsettled`), `:294-300` (`condition_*`, `expected=met`, `actual=unmet`), `:315-333` (`node_cas`, `expected`/`actual` node versions), `:342-371` (item/gold `colocation` and `gold_balance`).
- `src/socius_engine/graph/cypher/write/G7_read_lease.cypher:1-3` — static in-tx lease read; `T20_transfer_gold.cypher:39` returns `from.gold AS gold` for `gold_balance` actual.

**Tests + commands.**
- Per guard kind against real Neo4j: `tests/integration/test_d62_writer_truth.py:306` (G3/G4), `:349` (lease), `:375` (node_cas), `:404` (task_settled_guard), `:434` (parameterized all four `condition_at/item_at/item_owned/debt_amount`), `:458` (item colocation), `:508` (gold colocation + balance); Gatekeeper wrapping to `TurnRejected` at `:580` (G3) and `:598` (node_cas).
- Turn-report structured carry + retry: `tests/unit/test_d62_tick_truth.py:497` parameterized all guard kinds, `:536` `test_turn_rejection_carries_structured_conflict_for_each_guard`, `:574` `test_regenerate_retry_keeps_first_conflict_with_structured_fields`; real TurnRunner report assertions added at `tests/integration/test_d70_conflict_retry.py:108-112,155-158`.
- Aggregation agrees with diagnostics: `tests/unit/test_d62_tick_truth.py:319` (`test_report_rejection_guards_roll_up_into_tick_conflicts`), `:382` (`test_engine_initiated_conflict_is_counted_once_with_report_conflicts`), `:470` (`test_s2_conflict_counts_merge_as_per_tick_delta`).

```text
$ PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/integration/test_d62_writer_truth.py -q -o addopts="" -p no:cacheprovider
13 passed
$ PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/integration tests/concurrency -q -o addopts="" -p no:cacheprovider
212 passed
```

## A3 — `E_CONTEXT_STALE` is live (D62-D3 / T3)

**Claim.** The semantic validator's stale-graph guard is now exercised by product call sites: the snapshot's graph version is carried on `PreparedTurn` and threaded into `SemanticValidator.validate` for S1 and both player validation paths, so a mismatched expected version yields `E_CONTEXT_STALE` and a matching one passes.

**Where.** `src/socius_engine/orchestrator/turn.py:557` (`PreparedTurn.expected_graph_version`), `:684` (set from `ctx.graph_version` in `prepare`), `:1583-1587` (S1 `run_prepared` passes it), `:814` (`validate_player_action`), `:901` (`validate_player_dialogue`); existing check at `src/socius_engine/orchestrator/validators.py:786-794`.

**Tests + commands.**
- `tests/unit/test_d62_tick_truth.py:613` `test_semantic_validator_refuses_stale_context_version` (mismatch -> `E_CONTEXT_STALE`, match -> ok).
- `tests/unit/test_d62_tick_truth.py:647` `test_turn_runner_refuses_stale_prepared_snapshot_with_context_stale` (product `TurnRunner` path via `replace(prepared, expected_graph_version=ctx.graph_version+1)` degrades with `E_CONTEXT_STALE`).
- `tests/unit/test_d62_tick_truth.py:668` `test_player_validation_passes_matching_expected_graph_version`.
- Full unit/contract/e2e suite: `1612 passed` (see A1).

## A4 — T7 ownership consistency + seed comparison (D62-D4 / T4)

**Claim.** Every successful `T7_item_claim` now sets `owner_key`, `owner_id = $agent_key` and `visibility = 'OWNER'` for placed and unplaced items alike, matching `T10_transfer_item` and the seed. `T18_drop_item` continues to clear all three to `NULL`/`PUBLIC`.

**Where.** `src/socius_engine/graph/cypher/write/T7_item_claim.cypher:23-30` (unconditional `owner_key`, `owner_id`, `visibility='OWNER'`; placed-item `LOCATED_IN` close unchanged); comparison sites `T10_transfer_item.cypher:18` and `graph/seed.py:168-178` (`owner_key`/`owner_id` = owner, `visibility = OWNER` if owned else `PUBLIC`).

**Test + command.** `tests/integration/test_d62_writer_truth.py:223` `test_d4_claim_sets_owner_identity_for_placed_and_unplaced_items`: seeded `i_noz` has `owner_key=owner_id=barris, visibility=OWNER`; after drop + `TAKE` by kael all three are `kael`/`kael`/`OWNER`; a created unplaced `i_loose` claimed via `Writer` becomes `marta`/`marta`/`OWNER`; `C07`, `C08`, `C12` return `[]`.

```text
$ PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/integration/test_d62_writer_truth.py -q -o addopts="" -p no:cacheprovider
13 passed
```

## A5 — single `utterance` alias path + D48-E11 verification (D62-D5/D6 / T4)

**Claim.** The duplicate flat-shape `utterance` fallback was removed from `_coerce_action_shape`; the action-level `_DIALOGUE_ALIAS_KEYS` path is now the single `utterance` path. `intent` handling is unchanged in both the flat SPEAK shape and the D52 `INTENT` action. D48-E11's missing-`INTERACT_WITH`-verb -> `E_SCHEMA_MISSING_FIELD` behaviour was verified as already pinned; no new production change or duplicate test was needed.

**Where.** `src/socius_engine/orchestrator/turn.py:1039-1042` (flat SPEAK keeps `dialogue` and `intent`, drops `utterance`); alias list unchanged at `:118,300`; E11 code unchanged at `turn.py:1045-1049` and `validators.py:486-500`; `SUPPORTED_INTERACT_VERBS = {"TAKE","GIVE","USE","DROP"}` at `validators.py:160`.

**Tests + commands.**
- `tests/unit/test_d62_tick_truth.py:716` `test_action_level_utterance_alias_still_parses_as_speak_to_dialogue` (`aliased_key_histogram == {"action.utterance->dialogue": 1}`).
- `tests/unit/test_d62_tick_truth.py:741` `test_flat_provider_speak_to_keeps_intent_fallback_but_drops_utterance_path` (flat `intent` still becomes dialogue; duplicate flat `utterance` fallback is gone).
- Existing alias matrix `tests/unit/test_d41_decision_contract.py:189-206` stays green; V6 pin `tests/unit/test_prompt_fixes.py:191-203` (`intent` flat coercion) stays green.
- D48-E11 verification: `tests/unit/test_d48_world_effects.py:176` `test_missing_or_empty_verb_is_never_invented_and_rejected_as_missing_field` and `:235` `test_missing_verb_payload_degrades_without_performing_use` stay green in the `1612 passed` suite; no gap found.

## A6 — manifest pair identical -> `mock_restamp` + re-stamp diff (D62-D7 / T5)

**Claim.** No prompt text, schema, structured hint, repair text, fixture, budget or mode changed. The V1 (`MANIFEST_VERSION = 2`) `--s2` manifest pair is byte-identical; eligibility is `mock_restamp` with `pair_required: false`, no provider pair run. Mock summaries were re-stamped at the clean implementation commit `66cf7ae` with `dirty=false`; the parse-level diff against the previous stamp moved only `commit` and `wall_s` (30 rows `summary.json` + 40 rows `ablations/summary.json`), and no `society` block row changed.

**Artifacts.**
- `benchmarks/results/external/ab-d62-manifests/base.json` sha256 `d2281d675ed23a31de81e041e6d42cece3ea1dacd043f4b9568a11e40399c130`
- `benchmarks/results/external/ab-d62-manifests/new.json` sha256 `d2281d675ed23a31de81e041e6d42cece3ea1dacd043f4b9568a11e40399c130` (identical)
- `benchmarks/results/external/ab-d62-manifests/eligibility.json` sha256 `df9d24105aba42f61bf04c743fa15394ea3d173e585e1557cc9c6ac48fba697f`; canonical manifest pair hash `c346fe6af531899a5f2ad734d970af4b63283d095d6c6365f7a84acac20a0cb0`; `activation_count: 2` (the unchanged prompt surface's prior recorded activation count, same basis as D61/D71/D72), `changed_hashes: []`, `changed_fields: []`, `reasons: []`, `verdict: "mock_restamp"`.
- Re-stamp commit `cc1b5a6`; all 30 + 40 summary rows `commit=66cf7ae1fafa5dfeaceca14638468b25eca357d6`, `dirty=False`.

**Activation evidence.** V6 eligibility uses `activation_count: 2` for the unchanged prompt surface. D62's own feature activation in a recorded provider sample is **0 (negative / not applicable)** — no provider sample was run because the manifest pair is identical. In the deterministic suites, `stage_ms`/`conflicts`/`commit_tx_id` fire on every `COMMIT` tick (`tests/unit/test_d62_tick_truth.py:250`), and each guard/tuple fires in the per-kind tests in A2.

```text
$ uv run --no-sync python tools/prompt_manifest.py manifest --s2 --out benchmarks/results/external/ab-d62-manifests/new.json
$ cmp base.json new.json && echo IDENTICAL
IDENTICAL
$ uv run --no-sync python tools/prompt_manifest.py eligibility --base .../base.json --new .../new.json --activation-count 2 --out .../eligibility.json
# verdict "mock_restamp"; hashes_equal true; changed_hashes []; pair_required false

$ PYTHONPATH=/private/tmp/d70-shim .venv/bin/socius bench --scenarios demo --configs graphrag,vector,full --seeds 1,2,3,4,5 --horizons 50,200 --out benchmarks/results
bench complete 30 runs → benchmarks/results/summary.csv
$ PYTHONPATH=/private/tmp/d70-shim .venv/bin/socius bench --scenarios demo --configs graphrag --seeds 1,2,3,4,5 --horizons 50,200 --ablations activation,batching,grammar --out benchmarks/results/ablations
bench complete 40 runs → benchmarks/results/ablations/summary.csv
# parse diff old -> new: moved top-level fields ['commit','wall_s'] in both files; society nested changed rows: 0
```

## A7 — no-regression suites / lint / mypy / audit + pins (D62-T5)

**Commands + outputs (all at clean re-stamp commit `cc1b5a6`, after `git merge main` -> Already up to date).**

```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY uv run --no-sync pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider
1612 passed in 7.09s

$ PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/integration tests/concurrency -q -o addopts="" -p no:cacheprovider
212 passed in 31.39s

$ make lint
All checks passed!
287 files already formatted

$ make typecheck
Success: no issues found in 98 source files

$ make audit
audit: 0 fail, 0 warn, 9 info
INFO bench              stamped 66cf7ae1fafa5dfeaceca14638468b25eca357d6; only docs/artefacts changed since benchmarks/results/summary.csv
INFO bench              stamped 66cf7ae1fafa5dfeaceca14638468b25eca357d6; only docs/artefacts changed since benchmarks/results/ablations/summary.csv
```

**Pins checked/kept green:** `tests/unit/test_d54_recorded_ingress.py` (digest pin updated once with rationale), `tests/unit/test_d48_world_effects.py` (TAKE/GIVE/E11), `tests/unit/test_d70_conflict_retry.py` + `tests/integration/test_d70_conflict_retry.py` (guard/expected/actual carry-through plus new structured fields), `tests/unit/test_validators.py`, `tests/unit/test_d41_decision_contract.py`, `tests/e2e/test_determinism.py`, `tests/integration/test_consistency_check.py` (C-series/ownership in new D4 test), `tests/unit/test_d37_graph_units.py`, `tests/unit/test_queries.py` (static Cypher parity, including new `G7_read_lease` in `WRITE_QUERIES`). No prompt-manifest hash moved.

## A8 — honest reading (what became true; what stays out)

**Became true.** `TickReport.stage_ms`, `.conflicts` and `.commit_tx_id` are real on `COMMIT` ticks and digest-excluded; conflict/rejection diagnostics carry a structured `(guard, node, expected, actual[, holder])` tuple alongside the D70 detail string for every guard kind (G3/G4, lease, node_cas, task_settled_guard, condition_*, plus colocation/gold_balance), and engine/S2/player refusal paths stop dropping it; `E_CONTEXT_STALE` is reachable on product validation calls; T7 item ownership agrees with T10 and the seed for placed and unplaced claims; the duplicate flat `utterance` path is gone while the action-level alias path and `intent` fallback remain. No prompt/schema/hint/dispatch change occurred (manifest pair identical).

**Stays out (per contract).** `on_tick_end` and adapter tick budget remain in D54's already-merged behaviour; D63's module split / structured-diagnostics-by-construction refactor; D64 property/cassette/coverage depth; new metrics, thresholds, prompt edits, new Cypher beyond what D1-D4 needed (only the static `G7_read_lease` read and one extra `T20` return column were added), and any D63+ scope. Historical recorded traces were not rewritten; the digest pin move is caused solely by the required exclude-set change and is disclosed in A1.

## A9 — scope boundary (D62-T5)

**Claim.** All changes stay inside the D62 `ImplementerWrite` paths and the active gate; no `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `TECH_DEBT.md`, `README.md`, `world/**`, thesis/DOCX, workflow/tool/Makefile/dependency change occurred; no D63+ work, no new dependency, no benchmark artefact outside the allowed manifests/re-stamp.

```text
$ git diff --name-only main...HEAD
benchmarks/results/ablations/summary.csv
benchmarks/results/ablations/summary.json
benchmarks/results/external/ab-d62-manifests/base.json
benchmarks/results/external/ab-d62-manifests/eligibility.json
benchmarks/results/external/ab-d62-manifests/new.json
benchmarks/results/summary.csv
benchmarks/results/summary.json
src/socius_engine/domain/decision.py
src/socius_engine/domain/diagnostics.py
src/socius_engine/domain/errors.py
src/socius_engine/graph/cypher/write/G7_read_lease.cypher
src/socius_engine/graph/cypher/write/T20_transfer_gold.cypher
src/socius_engine/graph/cypher/write/T7_item_claim.cypher
src/socius_engine/graph/writer.py
src/socius_engine/orchestrator/synthesizer.py
src/socius_engine/orchestrator/tick_engine.py
src/socius_engine/orchestrator/turn.py
tests/integration/test_d62_writer_truth.py
tests/integration/test_d70_conflict_retry.py
tests/unit/test_d54_recorded_ingress.py
tests/unit/test_d62_tick_truth.py

$ bash automation/workflow/check-role-scope.sh implementer main
check-role-scope: OK (implementer, base=main)
```

## A10 — tech-debt observations (not fixed in-gate)

1. `commit_tx_id` is a deterministic tick commit-group/barrier identity, not a database-assigned Neo4j transaction id (none is exposed by the driver path). If a future consumer needs a true per-transaction id, it needs an explicit DB-side token/ledger — out of D62 scope.
2. `conflicts` counts commit-path guard refusals (writer `Conflict` -> `TurnRejected` -> structured `RejectedAttempt`, engine/S2 caught conflicts). Semantic precheck refusals that never reach commit (e.g. `COMPLETE_TASK` unmet condition before the commit-time backstop) remain repairable rejection diagnostics without a guard and are not counted in `conflicts`; the commit-time backstop is counted. A future unified conflict/refusal taxonomy belongs to D63's diagnostics consolidation.
3. `RejectedAttempt.expected`/`actual` are bounded to `int | str | None`; a future guard that reports floats or structured values would need the type widened (deliberately minimal here).
4. `G7_read_lease` adds one in-tx read only on the lease-failure path; extending `L1_guard_lease` itself to return the blocking holder would avoid the extra template but would change the write guard's semantics, so it was left separate.
5. `stage_ms` boundaries place the S2 barrier/arrival/player-dialogue commits in `observe` and the day planner/player actions in `turns` (documented in `tick_engine.py:391-398`); finer per-phase timing can ride the D63 telemetry compression.
6. The D62-D7 sentence "the two new excluded fields change no digest" is not literally true: removing `conflicts`/`commit_tx_id` from `model_dump()` changes the canonical JSON digest once. The pin was updated with rationale (`tests/unit/test_d54_recorded_ingress.py:379-382`); no other recorded digest pin was affected.
