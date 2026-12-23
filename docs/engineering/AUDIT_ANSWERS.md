# AUDIT_ANSWERS

Gate: D63
Round: D63-R1
Status: READY_FOR_AUDIT

Worktree: `.worktrees/d63-contract-split`
Branch: `feature/d63-contract-split`
Implementation commit: `33ddb0fa1200a33d3c92e3137dfbf3b0da257a50` (`D63: split turn/tick modules, TurnDiagnostics sub-model, Polish prompts module, static gates`)
Mock re-stamp commit: `f6726d1e3a76d33f11a6ab0d824f095daaee52b9` (`D63: mock re-stamp at implementation commit 33ddb0f (manifest pair identical -> mock_restamp)`)
Branch base: `main` `d21a89e0a7479d0beb6b94554410f79077a80def`; `git merge main` before the final test runs -> `Already up to date.`; branch contains `main`
Evidence commit: the branch tip containing this file

Subagents used (all `agentScope="both"`, `confirmProjectAgents=false`, sequential in this worktree — no parallel writers):
- `impl-tooling` — D63-D5 static gates only: `pyproject.toml`, `Makefile`, `tests/conftest.py`, `tests/helpers.py` (new), `tests/unit/test_d63_static_gates.py` (new)
- Lead implementer (this session) — module split (`orchestrator/turn*`, `orchestrator/tick_*`, `prompt_assembly`), `TurnDiagnostics` (`domain/diagnostics.py`, `domain/decision.py`), `domain/prompts_pl.py` + all call-site externalisation, comment sweep, `tests/unit/test_d63_contract_split.py`, manifest pair, mock re-stamp, final suites and this evidence. No built-in `worker`/`tester` was dispatched.

Environment notes:
- Unit/lint/mypy/audit used `UV_CACHE_DIR="$PWD/.venv/.cache/uv"` (the shared `.runtime/cache` is read-only in the role sandbox).
- Integration/concurrency and the mock re-stamp used the environment-only `/private/tmp/d70-shim` (`PYTHONPATH`) pointing at the host loopback Neo4j on `bolt://127.0.0.1:7688` (`neo4j`/`testpass`), because testcontainers' random mapped port is blocked by the loopback allowlist; no repo file depends on the shim. The shared loopback DB was reset with `socius db init --seed 42 --reset` after the mock benchmark and before the final integration/concurrency run.

---

## A1 — module split with facades and `TickEngine` surface preserved (D63-D1 / T1)

**Claim.** `orchestrator/turn.py` (1,846 -> 1,034 lines) and `orchestrator/tick_engine.py` (2,205 -> 707 lines) are split into cohesive modules; `socius_engine.orchestrator.turn` remains the import surface, `AgentTurnReport` construction through `TurnRunner` is unchanged, and `TickEngine` keeps its name, attributes and full method surface.

**Module map and responsibility.**
- `src/socius_engine/orchestrator/turn_envelope.py:1-350` — pure decision-envelope normalisation (`normalise_decision_payload`:159, `normalise_action_envelope`:217, `action_field_names`:319, `normalise_dialogue`:329, `_is_repeat`:341, `coerce_action_shape`:350, alias/shape tables).
- `src/socius_engine/orchestrator/prompt_assembly.py:30,40,50` — message assembly (`build_turn_messages`), repeat-repair text assembly (`repeat_repair_prompt`), conflict-retry message rebuild (`conflict_retry_messages`).
- `src/socius_engine/orchestrator/turn_repair.py:38,53,64,81,91,96` — validation/transport repair diagnostics (`transport_cause_text`, `_is_empty_response`, `_parse_failure_detail`, `_conflict_detail`, `_conflict_repair_note`, `_repair_instruction`).
- `src/socius_engine/orchestrator/turn_models.py:1-55` — `PreparedTurn`, `TurnResult`, `PlayerValidation` dataclasses.
- `src/socius_engine/orchestrator/turn_player.py:35` — `TurnPlayerMixin` for human-participant validation (`validate_player_action`, `validate_player_dialogue`), mixed into `TurnRunner` at `turn.py:120`.
- `src/socius_engine/orchestrator/turn_constants.py:1-26` — turn attempt/repair/repeat constants.
- `src/socius_engine/orchestrator/tick_constants.py:1-44` — engine-initiated namespaces/lease owners, `EXTERNAL_EVENT_EPOCH`, open task statuses.
- `src/socius_engine/orchestrator/tick_helpers.py:34-125` — module-level ingress/ambient/failure helpers (`_tick_occurred_at`, `_external_payload`, `_adapter_failure`, `_timeout_failure`, `_coerce_ambient_beat_list`, `_fixture_ambient_beats`, `_default_ambient_beats`, `_normalise_target_ids`).
- `src/socius_engine/orchestrator/tick_base.py:1-84` — typing-only shared attribute/method surface for the mixins.
- `src/socius_engine/orchestrator/tick_lifecycle.py:12` — `_note_conflict`, `_system2_runs_on_tick`, `reset_for_replay`, `_commit_system2_barrier`.
- `src/socius_engine/orchestrator/tick_ingress.py:32` — `_adapter_call`, `_ingest_external_rows`, `_external_row`.
- `src/socius_engine/orchestrator/tick_arrivals.py:23` — `_arrival_pass`, `_due_arrivals`, `_move_gatekeeper`.
- `src/socius_engine/orchestrator/tick_player.py:37` — forced wake-up, player dialogue commit and possession-action turn.
- `src/socius_engine/orchestrator/tick_turns.py:29` — `_turn`, `_ingest_speech_stimuli`, `_routine_records`, `_signals`, `_graph_version`.
- `src/socius_engine/orchestrator/tick_world.py:46` — `_ambient_beat`, `_character_updates`, `_daily_plans`, `_daily_fixture_refs`, `_planner_task_rows`.
- `src/socius_engine/orchestrator/tick_prompts.py:10` — arrival summary renderer from the shared prompt templates.
- `src/socius_engine/orchestrator/turn.py:93,120` — facade `__all__` re-exports and `TurnRunner(TurnPlayerMixin)` core; `src/socius_engine/orchestrator/tick_engine.py:70,90` — facade `__all__`, `TickEngine(...)` inheriting the phase mixins and retaining `run`/`run_tick`/`__init__`.

**Preserved surface.** `turn.__all__` (`turn.py:93`) keeps `TurnRunner`, `PreparedTurn`, `TurnResult`, `PlayerValidation`, normalisers, prompt constants, attempt constants and the private patchable names (`_REPEAT_WINDOW_TICKS`, `_REPEAT_REPAIR_HINT`, `_repair_instruction`); `tick_engine.__all__` (`tick_engine.py:70`) keeps all namespace/lease constants, `EXTERNAL_EVENT_EPOCH`, `_DEMO_FIXTURE_PATH` and `TickEngine`. Tests + commands:
- `tests/unit/test_d63_contract_split.py:143` `test_turn_and_tick_engine_are_split_into_cohesive_modules`
- `tests/unit/test_d63_contract_split.py:191` `test_facade_reexports_and_method_surfaces_stay_intact`

```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY uv run --no-sync pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider
1641 passed in 7.26s
$ PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/integration tests/concurrency -q -o addopts="" -p no:cacheprovider
212 passed in 29.68s
```

## A2 — `TurnDiagnostics` sub-model, flat shape, digest exclusion by construction (D63-D2 / T2)

**Claim.** The 18 hand-listed diagnostics fields on `AgentTurnReport` now live in one `TurnDiagnostics` pydantic sub-model (`src/socius_engine/domain/diagnostics.py:118-156`) attached as the single `diagnostics` field (`src/socius_engine/domain/decision.py:175`). `deterministic_digest()` excludes the sub-model through the single nested field name `{"agents": {"__all__": {"diagnostics"}}}` (`decision.py:629`, no hand-maintained list of diagnostic names), so a new diagnostics field is excluded automatically. The compatibility layer accepts the legacy flat constructor kwargs (`decision.py:177`, before-validator `:181-205`), preserves flat read access through properties (`:232-333`) and `model_copy(update=...)` (`:219-230`), and flattens serialization back to the top-level keys (`:207-218`) — so `model_dump()`/`model_dump_json()` keep the exact flat report shape and `metrics.py`/trace readers read unchanged.

**Tests + commands.**
- `tests/unit/test_d63_contract_split.py:263` `test_diagnostics_submodel_gathers_all_fields_and_serializes_flat` — all 18 fields, flat `model_dump`/`model_dump_json` (no `diagnostics` key), round-trip and flat `model_copy`.
- `tests/unit/test_d63_contract_split.py:323` `test_diagnostics_are_digest_excluded_by_construction` — all 18 fields mutated leave the digest identical; a non-diagnostic change moves it; the digest source names only `diagnostics` and no individual diagnostic field.
- `tests/unit/test_d63_contract_split.py:361` `test_new_diagnostics_field_is_excluded_without_touching_the_digest` — an added `ExtendedDiagnostics.new_probe` field is serialized flat and leaves the digest identical without changing `deterministic_digest()`.
- Byte-identical digest pins stay green unchanged: `tests/unit/test_d54_recorded_ingress.py` (hard-coded digest pin), `tests/unit/test_d57_clock_granularity.py`, `tests/unit/test_d62_tick_truth.py`, `tests/e2e/test_determinism.py` — all in the `1641 passed` run.
- Existing `metrics.py` consumers stay green: `tests/unit/test_ab_metrics.py`, `tests/unit/test_d25_measurement.py`, `tests/unit/test_d23_measurement.py`, `tests/unit/test_rejection_diagnostics.py`, `tests/unit/test_d71_measurement_truth.py`.

**Serialized shape decision.** Flat, preserving the existing `model_dump()`/trace key shape (`decision.py:207-218`), not nested; no consumer schema change and no digest pin change.

## A3 — Polish prompt/domain strings module with byte-identical output (D63-D4 / T3)

**Claim.** All Polish prompt/domain strings and narrative templates are externalised to `src/socius_engine/domain/prompts_pl.py` (S1 system prompt/clause/structured hint/repair texts: `prompts_pl.py:15-96`; S2 prompt/contract template: `:99-147`; context legends/labels/templates: `:150-221`; predicate/question/day-phase/routine vocabulary and diacritic lookup tables: `:224-294`; gatekeeper/writer/engine summary templates and mock/bench strings: `:296-341`). Call sites import the constants; module globals that tests patch are still local to their facade/synthesizer (`turn.py:115-116`, `synthesizer.py:43-51`).

**Byte identity.** Rendered prompts are unchanged: `system_prompt_sha256`, `repeat_repair_hint_sha256`, `s2_system_prompt_sha256`, `s2_contract_hint_sha256`, `structured_hint_sha256.*`, `mock_context_sha256.*` are all identical to the branch-base manifest (`benchmarks/results/external/ab-d63-manifests/base.json` = `new.json`, sha256 `d2281d67…`); direct hash pins are asserted in `tests/unit/test_d63_contract_split.py:384` and the manifest tests stay green. All rendered event summary strings stay byte-identical (`tests/unit/test_d73_identity_naming.py:240-344` stays green; the source-scanner was updated to inspect `EVENT_SUMMARY_TEMPLATES` in the new module plus remaining summary literals, `:375-401`). Fixture data (`worldgen.py`, `scripted.py`, `scripted_inference.py`) and `world/demo_v1.json` were not changed (`git diff --name-only main...HEAD -- world src/socius_engine/simulation/...` is empty); fixture bytes stay identical (`fixture_sha256` unchanged).

**Tests + commands.**
- `tests/unit/test_d63_contract_split.py:384` `test_prompt_constants_live_in_prompts_module_with_identical_bytes` — constant identity, vocabulary identity and the five prompt hashes above.
- `tests/unit/test_d63_contract_split.py:431` `test_polish_string_literals_live_only_in_prompts_module_and_fixture_data` — AST scan of non-docstring string literals with Polish characters across `src/socius_engine`: only `domain/prompts_pl.py` plus the explicitly allowed fixture generators and the static Cypher literal in `graph/seed.py` remain.
- `tests/unit/test_prompt_manifest.py`, `tests/unit/test_context_builder.py`, `tests/unit/test_d38_render.py`, `tests/unit/test_d73_identity_naming.py`, `tests/unit/test_synthesizer.py`, `tests/unit/test_d41_decision_contract.py`, `tests/unit/test_envelope_normalisation.py`, `tests/unit/test_d55_*`, `tests/unit/test_d56_*`, `tests/unit/test_d74_question_followthrough.py`, `tests/unit/test_d76_s2_contract.py` — all in `1641 passed`.

## A4 — "why" comment sweep + bare-ticket guard (D63-D3 / T3)

**Claim.** Every comment in the touched modules that was only a ticket reference (or ticket-label-only) now states a reason; the guard rejects ticket-only comments in the touched module list. Count before/after for the 37 touched/new source modules (using `tests/helpers.py:is_ticket_only_comment`): **before 0, after 0**. Five label-only comments in the newly touched `domain/__init__.py` (`# conditions (D51 I5)`, `# intent resolution (D52)`, `# routine (D56)`, `# questions (D74-D1)`, `# settlement predicate (D23-T2)`) were additionally rewritten to state their reason (condition DSL, intent resolution, off-stage routine records, shared question predicate, debt settlement predicate). The repo-wide 286 ticket-coded lines were not mass-rewritten (contract says no repo-wide sweep required).

**Guard.** `tests/unit/test_d63_contract_split.py:453` `test_touched_modules_have_no_ticket_only_comments` (uses `tests/helpers.py:iter_python_comments` / `is_ticket_only_comment`, itself unit-tested at `tests/unit/test_d63_static_gates.py:95-128`). Source modules checked: all 37 `TOUCHED_MODULES` listed at `tests/unit/test_d63_contract_split.py:61-100`.

## A5 — two light static gates (D63-D5 / T4)

**Claim (a) — mypy on key test helpers.** `Makefile:46` runs the unchanged strict src command `mypy --strict src/socius_engine` and then strict `mypy --strict --follow-imports=silent tests/conftest.py tests/helpers.py`; `tests/conftest.py` is annotated (`:42,48`) and `tests/helpers.py` is the new shared typed helper module (the repo had no other shared test-helper modules besides `conftest.py`; this is disclosed). No existing `[tool.mypy]` setting was loosened: `pyproject.toml:109-112` still has `strict = true` and `exclude = ["tests/"]` (explicit helper paths bypass the exclude for the second command only). Tests: `tests/unit/test_d63_static_gates.py:76` `test_makefile_typecheck_runs_strict_src_and_test_helpers`; `:90` helper tests.

**Claim (b) — ratcheted complexity ceiling.** Ruff `C901` is enabled with all existing rule families retained (`pyproject.toml:98`); `[tool.ruff.lint.mccabe] max-complexity = 75` (`pyproject.toml:102-105`) records the measured baseline: max 75 (`orchestrator/tick_engine.py TickEngine.run_tick`), next highest 36 (`orchestrator/turn.py TurnRunner.run_prepared`). No per-file ignores. Enforcement runs through existing `make lint`/CI lint (`ruff check .`). Measured lower-ceiling evidence from `impl-tooling`: `max-complexity=74` fails with `tick_engine.py:186:15: C901 run_tick is too complex (75 > 74)`; `max-complexity=35` also flags `turn.py:478 run_prepared 36 > 35`. Tests: `tests/unit/test_d63_static_gates.py:39,45,55`.

```text
$ UV_CACHE_DIR="$PWD/.venv/.cache/uv" make typecheck
Success: no issues found in 115 source files
Success: no issues found in 2 source files

$ UV_CACHE_DIR="$PWD/.venv/.cache/uv" make lint
All checks passed!
307 files already formatted
```

## A6 — manifest pair identical -> `mock_restamp` + re-stamp diff (D63-D6 / T5)

**Claim.** The `--s2` V1 (`MANIFEST_VERSION = 2`) manifest is byte-identical before/after; eligibility is `mock_restamp` (`pair_required: false`, `changed_hashes: []`, `changed_fields: []`, `reasons: []`), no provider pair was run. Mock summaries were re-stamped at implementation commit `33ddb0f` with `dirty=False`; parse-level diff against the previous stamp moved only `commit` and `wall_s` (30 rows `summary.json` + 40 rows `ablations/summary.json`; nested/society rows changed: 0).

**Artifacts.**
- `benchmarks/results/external/ab-d63-manifests/base.json` sha256 `d2281d675ed23a31de81e041e6d42cece3ea1dacd043f4b9568a11e40399c130`
- `benchmarks/results/external/ab-d63-manifests/new.json` sha256 `d2281d675ed23a31de81e041e6d42cece3ea1dacd043f4b9568a11e40399c130` (identical)
- `benchmarks/results/external/ab-d63-manifests/eligibility.json` sha256 `df9d24105aba42f61bf04c743fa15394ea3d173e585e1557cc9c6ac48fba697f`; canonical manifest pair hash `c346fe6af531899a5f2ad734d970af4b63283d095d6c6365f7a84acac20a0cb0`; `activation_count: 2` (unchanged prompt surface's prior recorded activation basis, same as D61/D62/D71/D72), verdict `mock_restamp`.
- Re-stamp commit `f6726d1`; all 30 + 40 rows have `commit=33ddb0fa1200a33d3c92e3137dfbf3b0da257a50`, `dirty=False`.

**Activation evidence.** D63 has no prompt/behaviour feature and no provider sample; the recorded sample is the mock re-stamp. D63's own feature activation count in a recorded provider sample is **0 (not applicable — behaviour-neutral refactor with identical manifest and digests; no provider pair)**. Deterministic feature exercise is present in the suites: `TurnDiagnostics` is attached to every `AgentTurnReport` (e.g. the three diagnostics tests plus every turn test), and the new split/prompt/comment tests fire on every run (1641 unit/contract/e2e + 212 integration/concurrency).

```text
$ uv run --no-sync python tools/prompt_manifest.py manifest --s2 --out benchmarks/results/external/ab-d63-manifests/new.json
$ cmp base.json new.json && echo PAIR_IDENTICAL
PAIR_IDENTICAL
$ uv run --no-sync python tools/prompt_manifest.py eligibility --base .../base.json --new .../new.json --activation-count 2 --out .../eligibility.json
# verdict "mock_restamp"; hashes_equal true; changed_hashes []; pair_required false
$ PYTHONPATH=/private/tmp/d70-shim .venv/bin/socius bench --scenarios demo --configs graphrag,vector,full --seeds 1,2,3,4,5 --horizons 50,200 --out benchmarks/results
bench complete 30 runs → benchmarks/results/summary.csv
$ PYTHONPATH=/private/tmp/d70-shim .venv/bin/socius bench --scenarios demo --configs graphrag --seeds 1,2,3,4,5 --horizons 50,200 --ablations activation,batching,grammar --out benchmarks/results/ablations
bench complete 40 runs → benchmarks/results/ablations/summary.csv
# parse diff old -> new: summary.csv/json moved ['commit','wall_s'], nested_changed 0; ablations summary.csv/json moved ['commit','wall_s'], nested_changed 0
```

## A7 — no-regression suites / lint / mypy / audit + pins (D63-T5)

**Commands + outputs at clean re-stamp commit `f6726d1`, after `git merge main` -> `Already up to date`.**

```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY uv run --no-sync pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider
1641 passed in 7.26s

$ PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/integration tests/concurrency -q -o addopts="" -p no:cacheprovider
212 passed in 29.68s

$ make lint
All checks passed!
307 files already formatted

$ make typecheck
Success: no issues found in 115 source files
Success: no issues found in 2 source files

$ make audit
audit: 0 fail, 0 warn, 9 info
INFO bench              stamped 33ddb0fa1200a33d3c92e3137dfbf3b0da257a50; only docs/artefacts changed since benchmarks/results/summary.csv
INFO bench              stamped 33ddb0fa1200a33d3c92e3137dfbf3b0da257a50; only docs/artefacts changed since benchmarks/results/ablations/summary.csv
```

**Pins checked/kept green:** digest pins (`tests/unit/test_d54_recorded_ingress.py`, `tests/unit/test_d57_clock_granularity.py`, `tests/unit/test_d62_tick_truth.py`, `tests/e2e/test_determinism.py`), prompt/manifest pins (`tests/unit/test_prompt_manifest.py`), `tests/unit/test_context_builder.py`, `tests/unit/test_d38_render.py`, `tests/unit/test_d73_identity_naming.py`, `tests/unit/test_synthesizer.py`, `tests/unit/test_d41_decision_contract.py`, `tests/unit/test_envelope_normalisation.py`, `tests/unit/test_d55_*`, `tests/unit/test_d56_*`, static Cypher parity (`tests/unit/test_queries.py`, `tests/unit/test_d37_graph_units.py`); no prompt or digest pin moved.

## A8 — honest reading (what moved; what deliberately did not)

**Became true.** `turn.py` and `tick_engine.py` are split behind unchanged facades and method surfaces; `AgentTurnReport` diagnostics are one `TurnDiagnostics` sub-model excluded from `deterministic_digest()` as a single field, with flat serialization/constructor/`model_copy` compatibility and an added-field exclusion proof; Polish prompts/domain strings/templates live in `domain/prompts_pl.py` and render byte-identically; touched modules contain no bare ticket-only comments; ruff C901 has a recorded ratcheted ceiling (75) and `make typecheck` runs strict mypy on `tests/conftest.py` + `tests/helpers.py` alongside the unchanged strict src run.

**Deliberately did not change.** Behaviour, prompts, digest bytes, public API, serialized trace shape, schema, thresholds, metrics, fixture data (`worldgen.py`, `scripted*.py`, `world/demo_v1.json`), and dependencies. `run_tick` still has complexity 75 and `TurnRunner` still holds the loop (the gate asked for cohesive extraction, not a behavioural rewrite); compatibility `AgentTurnReport.__init__(**data: Any)` keeps legacy flat kwargs legal at the cost of weaker static constructor checking (tests/helpers typecheck is additive, not a weakening of src strict). The source-scanner in `tests/unit/test_d73_identity_naming.py` was updated to follow the summary templates to `prompts_pl.py` (same forbidden regex and ≥8 checked templates).

## A9 — scope boundary (D63-T5)

**Claim.** All changes are inside the D63 `ImplementerWrite` paths (`src/socius_engine`, `tests`, `benchmarks/results`, `docs/engineering`, `pyproject.toml`, `Makefile`) and the active gate; no `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `TECH_DEBT.md`, `README.md`, `world/**`, `tools/**`, thesis/DOCX, workflow scripts or dependency changes; no D64+ work; no new dependency. `git diff --name-only main...HEAD` lists 51 files before this evidence file: source/test/config changes, the 3 `ab-d63-manifests` artifacts, and the 4 re-stamped mock summary files. Benchmark artefacts touched are only the allowed manifests and mock re-stamp.

```text
$ bash automation/workflow/check-role-scope.sh implementer main
check-role-scope: OK (implementer, base=main)
```

## A10 — tech-debt observations (not fixed in-gate)

1. `TickEngine.run_tick` remains at McCabe complexity 75 (the ceiling is therefore set at 75, with next 36); a future gate could reduce it by extracting the batch/serial dispatch and player assembly blocks, then lower the ratchet.
2. `context_builder.py` still builds its prompt line formats and ASCII Polish labels (`AGENT`, `ZDARZ`, `MIEJSCE`, …) inline; only Polish-character strings and the named prompt/domain vocabulary/templates were externalised here. Moving every line-format template would be a larger follow-up.
3. `graph/seed.py` keeps the static Cypher literal `MA_DŁUG` (inline-Cypher allow-list); it is a query template, not rendered prompt/summary text, and was deliberately left untouched.
4. `tests/helpers.py` + `tests/conftest.py` are the only strictly type-checked test helpers because the repo has no other shared `tests/` helper modules; `tools/prompt_manifest.py` and `tools/audit_repo.py` are test-loaded standalone scripts outside this gate's write scope and remain untyped under mypy.
5. `AgentTurnReport`'s compatibility `__init__(**data: Any)` preserves flat legacy construction but weakens mypy's required-field checking for direct report constructors; a future gate could migrate call sites to nested `diagnostics=TurnDiagnostics(...)` and drop the untyped kwargs path.
