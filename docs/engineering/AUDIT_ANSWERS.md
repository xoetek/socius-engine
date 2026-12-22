# AUDIT_ANSWERS

Gate: D60
Round: D60-R1
Status: READY_FOR_AUDIT

Worktree: `.worktrees/d60-world-geometry`
Branch: `feature/d60-world-geometry`
Implementation commit: `509417e7c26f2f34ce3c53c1e8aa8d37b91e3fef` (`D60: adapter-owned world geometry contract, capability and reference adapter`)
Mock re-stamp commit: `83abb8b1644b6c27a2f16d2960b4fc41e172ee87` (`D60: mock re-stamp (manifest pair identical -> mock_restamp)`)
Main merged before final runs: `502419423a36fc9ed4032c825b0345429a03514f` (`git merge main` -> `Already up to date.`; branch contains `main`)
Branch base: `751a751` (D60 baseline in `TASKS.md`; local `main` advanced one `.vscode` default-worktree commit to `5024194` before implementation; tree prompt surface unchanged)
Evidence commit: the branch tip containing this file

Subagents used (all `agentScope="both"`, `confirmProjectAgents=false`, same worktree, sequential — no parallel writers):
- `impl-simulation` — `src/socius_engine/simulation/{adapter.py,coordinates.py,__init__.py}` (capability field, reference coordinate adapter, exports). Lead reviewed the diff; no out-of-domain edits.
- `impl-docs` — `docs/engineering/API.md` D60 contract section only. Lead reviewed the diff.

Environment notes:
- `uv run` in the role sandbox cannot write the shared `.runtime/cache` lock (`Operation not permitted`); direct commands used the worktree `.venv` (`uv run` created it at worktree creation). `make audit` used the Makefile's writable per-worktree cache fallback. No dependency or lockfile change.
- Integration/concurrency and the mock re-stamp used the environment-only `/private/tmp/d70-shim` (`PYTHONPATH`) pointing at the host loopback Neo4j on `bolt://127.0.0.1:7688` (`neo4j`/`testpass`); no repo file depends on the shim. The shared loopback DB was reset once with `reset_world` before the final integration/concurrency run because the mock benchmark leaves the last scenario graph behind (the first attempt failed one unrelated consistency test on that leftover graph; after reset: `199 passed`). No source/test/benchmark change was made for it.
- `make audit` on this worktree reports the documented DOCX-mtime `WARN` (checkout artefact); the same `tools/audit_repo.py` run on `main` reports `0 fail, 0 warn, 9 info`. No thesis link FAIL is present.

---

## A1 — Adapter contract, default-off capability and conformance

**Claim.** `AdapterCapabilities` gains exactly one additive frozen field `supports_coordinates: bool = False`, placed after `protocol_version` (`src/socius_engine/simulation/adapter.py:86-96`). Existing defaults and fields are unchanged; `ScriptedAdapter`, `NullAdapter` and `AdapterSkeleton` remain default `False`, while the reference demonstration adapter opts in `True` (`src/socius_engine/simulation/coordinates.py:69-77`). The conformance kit asserts the flag in a new `coordinates` check (`src/socius_engine/testing/conformance.py:231-266,379-384` in the runner): `False` stays valid with no extra requirement; `True` requires callable `location_coordinates(location_key)` and `location_key_for_position(position)`, returns `None` for an unknown key, and requires every `Location` in the adapter's `WorldSnapshot` to have a finite 3-float coordinate that maps back to the same key. No coordinate field was added to `WorldCommand`, `Observation`, `WorldSnapshot` or any core type. The full contract is documented in `docs/engineering/API.md:505-579`.

**Where.** `src/socius_engine/simulation/adapter.py:86-96`; `src/socius_engine/testing/conformance.py:215-266,379-384`; `src/socius_engine/simulation/coordinates.py:69-77`; `docs/engineering/API.md:550-570`.

**Tests.** `tests/unit/test_d60_world_geometry.py:67` (`test_supports_coordinates_defaults_false_and_capabilities_stay_frozen`), `:89` (`test_conformance_passes_default_and_coordinate_adapters` for `NullAdapter`, `ScriptedAdapter`, `AdapterSkeleton`, `CoordinateReferenceAdapter`), `:101` (`test_conformance_rejects_coordinate_capability_without_contract`), `:117` (`test_conformance_rejects_coordinate_adapter_with_invalid_mapping`). Existing adapter contract/testing-kit pins stay green in the full suite (`tests/contract/test_adapter_contract.py`, `tests/unit/test_d54_testing_kit.py`).

## A2 — Reference coordinate adapter and core-purity proofs

**Claim.** `CoordinateReferenceAdapter(ScriptedAdapter)` (`src/socius_engine/simulation/coordinates.py:69-154`) owns a `Location.key ⇄ (x,y,z)` map (`location_coordinates`, `location_key_for_position`), tracks per-agent positions privately (`agent_position`), seeds positions from initial locations on `_initialize` (`:122-128`), and handles `MOVE` against its own points with optional host-supplied `target_position` (`:130-154`). Unknown payload keys are ignored; coordinates never enter `Observation.meta`, `WorldSnapshot` agents/locations/edges/checksum or any report (only the adapter's private `_positions`/`_coordinates` fields hold them). The exported symbols are in `src/socius_engine/simulation/__init__.py:29,58-59`.

Core purity is proven by an engine-level parity run: the same deterministic 3-tick `MOVE_TO`/transit/arrival flow through the graph with `ScriptedAdapter` and with `CoordinateReferenceAdapter` produces **identical prompts** (`inference.calls`), **identical `deterministic_digest()` and `recorded_digest`** for every tick, identical commands, and identical graph state; departure/in-transit/arrival timing is unchanged; coordinates do not appear in `TickReport`, the trace JSONL, or any graph node/relationship property key/value. `WorldFixture` remains `extra="forbid"` and rejects coordinate/position fields; `MoveTo` and `AgentDecision` model schemas contain no geometry field.

**Where.** `src/socius_engine/simulation/coordinates.py:69-154`; `src/socius_engine/simulation/__init__.py:29,58-59`; `docs/engineering/API.md:507-527,566-570`.

**Tests.** `tests/unit/test_d60_world_geometry.py:152` (`test_reference_adapter_maps_locations_bidirectionally_and_privately`), `:176` (`test_reference_adapter_move_handles_target_position_and_ignores_unknown_keys`), `:240` (`test_reference_adapter_missing_coordinates_never_block_move_by_key`), `:263` (`test_reference_adapter_rejects_malformed_constructor_coordinates`), `:278` (`test_world_fixture_stays_extra_forbid_and_has_no_coordinate_fields`), `:301` (`test_move_to_and_agent_decision_schemas_have_no_geometry_fields`). `tests/integration/test_d60_world_geometry.py:241` (`test_coordinate_adapter_prompt_and_digest_parity_with_scripted_adapter`) asserts prompt/digest/command/graph parity, route/arrival/in-transit behaviour, and absence of coordinates from reports/trace/graph.

## A3 — Host-supplied optional `target_position` payload key and graph refusal

**Claim.** The host seam is the existing `MOVE` `WorldCommand` (`target_id = l:<location>`); a host may enrich `WorldCommand.payload` with `target_position` only when it supplies one (`docs/engineering/API.md:529-537`). The reference adapter reads only that optional key, validates it as 3 finite non-bool floats, stores it privately, and falls back to the mapped location point for absent/malformed values (`src/socius_engine/simulation/coordinates.py:136-149`); unknown payload keys are simply ignored. It is inert to validation and digest: `WorldCommand` is not digested, `TickReport.digests` `DispatchCommand.action` (`docs/engineering/API.md:533-534`), and an engine run with a host executor injecting `target_position` + an unknown key produced identical prompts, identical deterministic digests, identical command ids/actions/idempotency keys and identical graph state as the normal run, while the adapter's private position became the host point (`(77.0, 88.0, 99.0)`) and none of those tokens entered trace/report/graph. A `MOVE_TO` to a mapped location with no `CONNECTS` route is still refused as `E_LOCATION_UNREACHABLE` by the normal validator (coordinates cannot bypass the graph).

**Where.** `src/socius_engine/simulation/coordinates.py:130-154`; `docs/engineering/API.md:529-548`.

**Tests.** `tests/integration/test_d60_world_geometry.py:105-115` (host executor seam), `:293` (`test_host_supplied_target_position_payload_is_tolerated_and_digest_inert`); `tests/unit/test_d60_world_geometry.py:176` (optional/malformed/unknown payload handling), `:309` (`test_unreachable_move_to_is_still_refused_when_coordinates_exist`).

## A4 — D6 answers recorded (pathing, reconciliation, missing coordinates, units, LOS, schema)

**Claim.** The D6 open questions are answered in the contract (`docs/engineering/API.md:505-579`):
- **Pathing ownership:** the graph owns topology and time (`CONNECTS`, `find_route`, `travel_ticks`, arrival ticks, in-transit isolation, `E_LOCATION_UNREACHABLE`); the adapter owns points in space; a coordinate never satisfies or bypasses a route check (`API.md:521-527`).
- **Reconciliation rule:** `Location.key` is authoritative; coordinates are adapter-private ephemera, never persisted, rendered or digested, never a second source of truth; if geometry disagrees with the route graph, the graph wins and the adapter handles it (`API.md:512-527`).
- **Missing-coordinate behaviour:** mapping methods return `None` for unknown/unmapped keys/points; a coordinate is never required for movement or validation — `Location.key` still works with no coordinate (`API.md:539-548`; tested by `test_reference_adapter_missing_coordinates_never_block_move_by_key`).
- **Units/precision:** three finite floating-point components `(x, y, z)` in adapter-defined units; no core unit/precision policy; equality, rounding and nearest matching are the adapter's choice (`API.md:539-543`).
- **Line-of-sight parked:** no LOS/geometric perception in D60; `get_observations()` has no engine consumer today; an adapter perception path/LOS would use `Observation.meta`/`visible_agents` and is parked (`API.md:572-576`).
- **Model-schema variant parked:** no coordinate field on `MoveTo`/`AgentDecision`; a future model-emitted `target_position` would move the action schema/prompt and need a recorded provider pair; historical traces are untouched (`API.md:517-519,536-537,578-579`).

**Where.** `docs/engineering/API.md:505-579`.

**Tests.** Same unit/integration tests as A1–A3, plus `test_move_to_and_agent_decision_schemas_have_no_geometry_fields` and `test_world_fixture_stays_extra_forbid_and_has_no_coordinate_fields`.

## A5 — Default-preserving manifest pair, eligibility and mock re-stamp

**Claim.** No prompt text, `AgentDecision` schema, structured hint, repair text, fixture, budget or mode changed. The V1 prompt manifest (`--s2`) is byte-identical between branch base and implementation: both files SHA-256 `4cac7b21e525c33e6b9266d4ef64735b85c34997850fc6b495910cae4da72222`; canonical manifest hash `71c0f40a246eae8506becf74122d3e061531e6a9ce2cbe6d1a3f91f6c11fc39a`; `eligibility.json` SHA-256 `baafc88402ccbd779224220bc2c7cb41259f5fe3ebcbcbb2708a7f4cdf681980` has `changed_hashes: []`, `changed_fields: []`, `pair_required: false`, `verdict: "mock_restamp"` with recorded `activation_count: 2`. No provider pair is claimed or needed. The base manifest was generated before code changes at branch base/main `5024194` (tree prompt surface identical to `751a751`).

Mock summaries were re-stamped at the clean implementation commit `509417e` in `83abb8b`: 30 rows (`benchmarks/results/summary.{csv,json}`) and 40 rows (`benchmarks/results/ablations/summary.{csv,json}`), every row `dirty=False` and commit `509417e7c26f2f34ce3c53c1e8aa8d37b91e3fef`. A parser diff against the previous stamp shows every moved field across CSV and JSON rows is exactly `['commit', 'wall_s']`; no metric value moved.

**Where.** `benchmarks/results/external/ab-d60-manifests/{base,new,eligibility}.json`; `benchmarks/results/summary.{csv,json}`; `benchmarks/results/ablations/summary.{csv,json}`.

**Commands + output.**
```text
$ .venv/bin/python tools/prompt_manifest.py manifest --s2 --out benchmarks/results/external/ab-d60-manifests/base.json
$ .venv/bin/python tools/prompt_manifest.py manifest --s2 --out benchmarks/results/external/ab-d60-manifests/new.json
$ .venv/bin/python tools/prompt_manifest.py eligibility --base .../base.json --new .../new.json --activation-count 2 --out .../eligibility.json
# cmp base.json new.json -> identical
# eligibility: verdict "mock_restamp"; hashes_equal true; changed_hashes []; pair_required false
4cac7b21... base.json   (sha256sum; same for new.json)
baafc884... eligibility.json

# at clean implementation commit 509417e (environment-only Neo4j shim):
$ PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/socius bench --scenarios demo --configs graphrag,vector,full --seeds 1,2,3,4,5 --horizons 50,200 --out benchmarks/results
bench complete 30 runs → benchmarks/results/summary.csv
$ PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/socius bench --scenarios demo --configs graphrag --seeds 1,2,3,4,5 --horizons 50,200 --ablations activation,batching,grammar --out benchmarks/results/ablations
bench complete 40 runs → benchmarks/results/ablations/summary.csv
# parser diff: summary.csv 30 rows moved ['commit','wall_s']; ablations/summary.csv 40 rows moved ['commit','wall_s'];
# summary.json 30 rows moved ['commit','wall_s']; ablations/summary.json 40 rows moved ['commit','wall_s'];
# all commits 509417e..., all dirty False
```

## A6 — No-regression suites, lint, strict mypy and `make audit`

**Claim.** Final runs after merging `main` and after the re-stamp are green. The existing movement/API/adapter/testing/digest pins named in `TASKS.md` are all part of the full unit/contract/e2e and integration/concurrency runs and pass, including the frozen D54 digest (`tests/unit/test_d54_recorded_ingress.py`), prompt-manifest pins, D49 movement, D53 adapter loading, D54 testing kit, D58/D59, scripted adapter, determinism and ontology/envelope pins.

**Commands + output.**
```text
$ .venv/bin/ruff check . && .venv/bin/ruff format --check . && MYPY_CACHE_DIR=/tmp/d60-mypy-final .venv/bin/mypy --strict src/socius_engine
All checks passed!
272 files already formatted
Success: no issues found in 97 source files

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider
1348 passed in 11.75s

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit/test_d60_world_geometry.py -q -o addopts="" -p no:cacheprovider
14 passed in 0.16s

$ PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/integration/test_d60_world_geometry.py -q -o addopts="" -p no:cacheprovider
2 passed in 2.61s

$ PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/integration tests/concurrency -q -o addopts="" -p no:cacheprovider
199 passed in 77.03s (0:01:17)

$ make audit
audit: 0 fail, 1 warn, 9 info
WARN thesis             DOCX is older than its sources; rebuild it docs/thesis/praca inzynierska Marcin Nisio.docx
INFO bench              stamped 509417e7c26f2f34ce3c53c1e8aa8d37b91e3fef; only docs/artefacts changed since benchmarks/results/summary.csv
INFO bench              stamped 509417e7c26f2f34ce3c53c1e8aa8d37b91e3fef; only docs/artefacts changed since benchmarks/results/ablations/summary.csv
# main checkout: audit: 0 fail, 0 warn, 9 info — confirms the WARN is checkout-mtime-only
```

## A7 — Honest reading (what D60 is and is not)

**Claim.** D60 adds an **optional, adapter-owned geometry contract**: one default-off `supports_coordinates` capability flag + conformance check, a documented `Location.key ⇄ (x,y,z)` mapping contract, one deterministic reference adapter with private positions and `MOVE` handling (including optional host-supplied `target_position` in `WorldCommand.payload`), and tests proving the core is coordinate-free (identical prompts and digests with/without the coordinate adapter; no coordinate in `TickReport`, trace, graph or fixture).

**What it is not / disclosure.** There is **no core geometry**: no coordinate in `domain/**`, `graph/cypher/**`, prompts, validators, `TickReport` or `deterministic_digest()`. There is **no model-emitted `target_position`** and no `MoveTo`/`AgentDecision` schema change (a schema field would move the manifest and the digest; parked pending a provider pair). There is **no line-of-sight or geometric perception**, no geometric validation, physics engine, rendering, mesh/collision, no perception wiring and `get_observations()` remains unconsumed by the engine (parked). Route/travel-time/in-transit/arrival semantics are unchanged; checked-in historical traces are untouched. Coordinates in a `WorldFixture` are still rejected (`extra="forbid"`).

## A8 — Scope boundary

**Claim.** Work stayed inside the declared `ImplementerWrite` paths and D60 scope: `src/socius_engine/simulation/**`, `src/socius_engine/testing/conformance.py`, `docs/engineering/API.md`, new D60 unit/integration tests, `benchmarks/results/external/ab-d60-manifests/**`, and re-stamped mock summaries under `benchmarks/results/**`. No `domain/`, `graph/**`, orchestrator, config, inference, CLI, `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, README row, `world/**`, thesis/DOCX, automation, tools or Makefile change; no new dependency (`pyproject.toml`/`uv.lock` unchanged); no D61+ item implemented.

**Commands + output.**
```text
$ bash automation/workflow/check-role-scope.sh implementer main
check-role-scope: OK (implementer, base=main)

$ git diff --name-status main...HEAD
M benchmarks/results/ablations/summary.csv
M benchmarks/results/ablations/summary.json
A benchmarks/results/external/ab-d60-manifests/base.json
A benchmarks/results/external/ab-d60-manifests/eligibility.json
A benchmarks/results/external/ab-d60-manifests/new.json
M benchmarks/results/summary.csv
M benchmarks/results/summary.json
M docs/engineering/API.md
M src/socius_engine/simulation/__init__.py
M src/socius_engine/simulation/adapter.py
A src/socius_engine/simulation/coordinates.py
M src/socius_engine/testing/conformance.py
A tests/integration/test_d60_world_geometry.py
A tests/unit/test_d60_world_geometry.py
```
Note: generated benchmark CSVs carry the repo's pre-existing CRLF line endings from `socius bench` (the baseline rows are also CRLF), so whole-diff `git diff --check` flags CR on added CSV rows; source/docs/tests have no whitespace issues (`git diff --check main...HEAD -- ':!benchmarks/results/summary.csv' ':!benchmarks/results/ablations/summary.csv'` -> rc=0).

## A9 — Digest/back-compat

**Claim.** Default behaviour is byte-identical: no prompt/schema/fixture/budget change (manifest pair identical), no `domain/`/graph/validator/orchestrator change, and no coordinate enters `TickReport`. Existing digest pins stay green (`tests/unit/test_d54_recorded_ingress.py` frozen digest, `tests/e2e/test_determinism.py`, prompt-manifest and replay pins). The only moved benchmark fields are `commit` and `wall_s` (the re-stamp); no metric value or digest moved. What moved in the tree: additive `AdapterCapabilities.supports_coordinates` default `False`, additive `simulation/coordinates.py` + exports, additive conformance `coordinates` check, API docs, tests, manifest files and benchmark stamps.

## A10 — Tech-debt observations (not fixed in-gate)

- **Existing `ScriptedAdapter` `MOVE` prefix mismatch:** `ScriptedAdapter._apply_commands` matches `command.target_id` directly against location keys (`src/socius_engine/simulation/scripted.py:212-224`), while `ActionExecutor` emits `target_id = l:<location>` for `MOVE`. D60 left `ScriptedAdapter` unchanged (to keep its existing pins/behaviour) and had the reference coordinate adapter tolerate both `l:<key>` and bare keys (`simulation/coordinates.py:34-38,136-142`). Candidate for a future cleanup/contract test.
- **Coordinate contract is duck-typed:** `supports_coordinates=True` methods are verified by the conformance kit `getattr` checks rather than a typed `Protocol`/mixin; a typed optional protocol could replace the string names later.
- **Parked, unchanged scope:** model-emitted `target_position` (needs schema/prompt + provider pair), line-of-sight/geometric perception and `get_observations()` engine consumption are not wired (already recorded as parked in the contract).
- **Historical traces:** checked-in traces that already fail `socius replay` were deliberately not touched (D60-D6).
