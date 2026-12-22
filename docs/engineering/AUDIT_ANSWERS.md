# AUDIT_ANSWERS

Gate: D57
Round: D57-R1
Status: READY_FOR_AUDIT

Worktree: `.worktrees/d57-clock-granularity`
Branch: `feature/d57-clock-granularity`
Implementation commit: `d59f8f5409e4a78afb89aba19694fad4d6677309` (`D57: configurable day clock (ticks_per_day) across domain, engine, API/CLI, metrics`)
Main merged before final runs: `6368269d5d3348357206d6a5489468672aa23dbb`; `git merge main` -> `Already up to date.`
Mock re-stamp commit: `d59f8f5409e4a78afb89aba19694fad4d6677309` (`dirty=False` on all 30 + 40 rows)
Evidence/results commit: the branch tip containing this file, the marker manifest pair, the re-stamped mock summaries and `docs/engineering/API.md`

Subagents used (all `agentScope="both"`, `confirmProjectAgents=false`, sequential in this worktree): `impl-graph` (`domain/day_clock.py`, `domain/decision.py`), `impl-inference` (`config/settings.py`), `impl-orchestrator` (`orchestrator/{context_builder,tick_engine,synthesizer}.py`, `api/engine.py`, `cli/commands/run.py`), `impl-bench` (`benchmarks/harness/metrics.py`). The lead wrote the D57 tests, the API doc note, ran all suites/lint/mypy/audit and the benchmark re-stamp. No built-in `worker` or `tester` was used.

Environment notes:
- Integration/concurrency used the environment-only `/private/tmp/d70-shim` (`PYTHONPATH`) pointing at `bolt://127.0.0.1:7688` (auth `neo4j`/`testpass`) and the shared D43 Neo4j container; the database was reset once before the suite because the preceding `socius bench` re-stamp had left events in that shared DB.
- Mock re-stamp used `PYTHONPATH=/private/tmp/d70-shim NEO4J_DATABASE=neo4j` (environment override only; no `.env` edit) against that container.
- The worktree `UV_CACHE_DIR` was seeded from the bundled read-only `.runtime/cache` so `uv build --offline` (D53 packaging integration test) could find the cached `hatchling`.

---

## A1 — `ticks_per_day` config + single validation + fail-closed entry points

**Claim.** One integer setting `Settings.ticks_per_day = 20` is env-configurable (`TICKS_PER_DAY`); `create_engine(ticks_per_day=None)` inherits settings and `socius run --ticks-per-day` overrides it. The single validator `domain.day_clock.validate_ticks_per_day` accepts `4, 8, 12, 20, 40, 80, 240` and refuses bools, non-ints, out-of-range values and non-multiples of 4 (`0, -4, 3, 5, 21, 241, True, False, "20", 20.0, None`) with a clear `ticks_per_day` error. `create_engine` validates before opening role connections; the CLI validates before fixture/roles/ticks; `TickEngine`/`ContextBuilder`/`MemorySynthesizer` call the same helper in their constructors. `.env.example` documents `TICKS_PER_DAY=20` (necessary sync companion required by the existing `test_env_example_completeness_matches_settings`; see A8).

**Where.** Shared validator + constants: `src/socius_engine/domain/day_clock.py:75-93` (`MIN`/`MAX` at `:52-53`). Settings field/validator: `src/socius_engine/config/settings.py:168-174`; env/`.env` int decoding sources and precedence: `settings.py:26-101,177-201`; `TICKS_PER_DAY=20`: `.env.example:34-35`. `create_engine` signature/resolution before wiring: `src/socius_engine/api/engine.py:750-779`; wiring to components: `engine.py:855-897`. CLI option/default and fail-closed check: `src/socius_engine/cli/commands/run.py:70-90`; wiring: `run.py:132-169`. Constructor fail-closed: `src/socius_engine/orchestrator/tick_engine.py:237-243`, `src/socius_engine/orchestrator/context_builder.py:115-128`, `src/socius_engine/orchestrator/synthesizer.py:156-170`.

**Tests.** `tests/unit/test_d57_clock_granularity.py:291` (`test_clock_constants_keep_defaults_and_derived_phase_length`), `:300` (`test_ticks_per_day_accepted_values`), `:309` (`test_ticks_per_day_refused_values_are_fail_closed`), `:316` (`test_ticks_per_day_env_is_configurable_and_invalid_env_is_refused`), `:328` (`test_create_engine_refuses_invalid_clock_before_wiring`), `:346` (`test_create_engine_wires_clock_override_or_settings_into_components`), `:381` (`test_cli_run_exposes_and_validates_ticks_per_day`). The invalid `create_engine`/CLI tests monkeypatch `open_role_connections` to raise if called, proving fail-closed before any wiring or tick.

**Command + output.** In the final unit/contract/e2e run (A6): `1312 passed`; the 46 D57 unit cases are green. The CLI test asserts `--ticks-per-day` appears in `socius run --help`, invalid `5` exits non-zero with `ticks_per_day` in output and never opens roles, and `--ticks-per-day 8` reaches `TickEngine(ticks_per_day=8)`.

---

## A2 — Derived clock parameterised (`domain/day_clock.py`)

**Claim.** `day_for`, `phase_for`, `phase_window`, `day_end_tick` and `plan_daily_task` take keyword-only `ticks_per_day` (default `TICKS_PER_DAY = 20`, preserving every pinned default table). `PHASE_LENGTH` is derived as `TICKS_PER_DAY // len(PHASES)` (still 5); for a configured clock the phase length is `ticks_per_day // 4`, the bounded index never raises `IndexError`, and the four phases fill the day exactly for `{4, 12, 20, 40}` (and all valid values). `plan_daily_task` keys stay `daily:<day>:<agent>:<slot>` with the configured day and `due_tick` = configured day end (`day * tpd - 1`).

**Where.** Constants/derivation: `src/socius_engine/domain/day_clock.py:52-56`. `validate_ticks_per_day`: `:75-93`. `day_for`: `:96-103`; `phase_for` (derived length, bounded): `:106-119`; `phase_window`: `:121-135`; `day_end_tick`: `:137-146`; `plan_daily_task` due tick: `:247-309` (`due_tick=day_end_tick(...)` at `:306`).

**Tests.** `tests/unit/test_d57_clock_granularity.py:423` (`test_derived_clock_is_parameterised_and_phases_fill_the_day` for `4,12,20,40`: day 1 at tick 0/`tpd-1`, day 2 at `tpd`, contiguous phase windows of length `tpd//4` covering the day, last tick in `noc` without raising), `:450` (`test_day_end_tick_rejects_bad_day_and_clock`), `:460` (`test_plan_daily_task_uses_configured_day_and_due_tick`), `:475` (`test_default_tables_are_unchanged`). Existing pinned `tests/unit/test_d44_day_clock.py` (`test_constants_match_gate_contract`, `test_day_phase_window_table`, `test_plan...` due tick `:217`) stayed green unchanged.

**Command + output.** Final unit/contract/e2e run: `1312 passed in 5.24s`. `tests/unit/test_d44_day_clock.py` unchanged and green.

---

## A3 — One clock wired through every consumer

**Claim.**
- `ContextBuilder` renders `DZIEN {day} | faza={phase}` with the configured clock (both S1 and S2 share the builder instances constructed with the same resolved clock in `create_engine` and `socius run`); default line is byte-identical.
- `TickEngine` day-boundary planner fires only at `tick % ticks_per_day == 0`, passes the configured day/clock to `plan_daily_task`, and emits the clock on every `TickReport`.
- `MemorySynthesizer` S2 `TASK_CREATION` horizon accepts `tick + ticks_per_day` and rejects `tick + ticks_per_day + 1`; its non-json-schema contract hint renders the configured bound from a sentinel template while the module `S2_CONTRACT_HINT` remains the byte-identical default-20 string (monkeypatchable, verified by the manifest-pair test).
- Ambient cadence is derived as `max(1, ticks_per_day // 4)` with the existing fixed offset 2 (default 20 -> 5/offset 2 unchanged; e.g. 40 -> 10/offset 2, 12 -> 3/offset 2).
- `society_from_reports`/`task_throughput_per_world_day` divides by the run's `TickReport.ticks_per_day` (default 20 when absent/empty reports).
- Real-Neo4j integration at `ticks_per_day = 8` and `40`: non-boundary ticks plan nothing; the `tick = ticks_per_day` boundary creates day-2 planner tasks (`daily:2:<agent>:0`) with `due_tick = 2*tpd - 1`.

**Where.** `ContextBuilder` clock + render: `src/socius_engine/orchestrator/context_builder.py:115-128,159-165`. Planner boundary/day/due: `src/socius_engine/orchestrator/tick_engine.py:418,1416-1450`; ambient cadence: `tick_engine.py:1150-1162`; report clock: `tick_engine.py:648-652`. S2 hint renderer: `src/socius_engine/orchestrator/synthesizer.py:51-76`; synthesizer clock/default builder: `:153-170`; hint selection: `:483-492`; horizon validator: `:571-588,632-666`; call site `:330-337`. Clock wiring in API: `src/socius_engine/api/engine.py:777-779,855-897`; CLI: `src/socius_engine/cli/commands/run.py:86-90,132-169`. Society metric day length: `benchmarks/harness/metrics.py:2003-2007,2057-2067,2111-2116`.

**Tests.** `tests/unit/test_d57_clock_granularity.py:494` (`test_context_builder_renders_configured_day_and_phase` for `4,8,12,20,40`), `:512` (`test_planner_fires_only_on_configured_day_boundaries` for `4,8,12,20,40`: boundary at `tick=tpd` plans day 2 keys/due ticks; ticks `1`, `tpd-1`, `tpd+1` never call the planner), `:562` (`test_ambient_cadence_is_derived_from_ticks_per_day`: default 20 fires at 7 not 5; 40 fires at 12 not 7; 12 fires at 5 not 3), `:594` (`test_s2_contract_hint_renders_configured_horizon_and_default_stays_identical`: exact default-20 literal, 8 -> `1..8`, 40 -> `1..40`), `:630` (`test_s2_due_tick_horizon_uses_configured_day_length`: 8/40 inclusive bound + default 20 boundary), `:660` (`test_society_throughput_divides_by_the_reports_clock` for 8/40). Integration: `tests/integration/test_d57_clock_granularity.py:82` (`test_non_boundary_ticks_do_not_plan_under_non_default_clock`), `:105` (`test_boundary_tick_plans_day_two_keys_and_configured_due_tick`), both parametrized `8, 40` against real Neo4j.

**Command + output.** Final unit/contract/e2e: `1312 passed in 5.24s`. Final integration+concurrency on the shimmed Neo4j: `183 passed in 25.48s` (177 integration including the 4 D57 cases + 6 concurrency). Default-20 byte-identity: existing `tests/unit/test_context_builder.py:536-547` DZIEN table, `tests/unit/test_d44_tick.py` boundary planner tests, `tests/unit/test_d47_narrator_plans.py`, `tests/unit/test_d56_society_metrics.py` all pass unchanged; manifest pair is identical (A5).

---

## A4 — `TickReport.ticks_per_day` digest-excluded; session carries the clock; rewind refuses mismatch before reset

**Claim.** `TickReport` gains additive `ticks_per_day: int = 20`; it is explicitly listed in `deterministic_digest()`'s exclusion set (observability). The session `profile` snapshot carries `ticks_per_day`; `SociusEngine.rewind` compares the saved profile clock to the engine clock in the pre-reset validation and raises typed `SessionError` naming `ticks_per_day` before any fixture/seed/profile/digest check that could reach `reset_world`. Negative test: a bundle saved at 20 rewound by an engine at 8 is refused with `SessionError` and the monkeypatched `reset_world` spy records zero calls.

**Where.** Field: `src/socius_engine/domain/decision.py:341-343`; digest exclusion: `decision.py:408-411`. Profile snapshot field: `src/socius_engine/api/engine.py:443-455` (`ticks_per_day` at `:454`); rewind pre-reset refusal: `engine.py:531-539`; engine property delegating to the single `TickEngine` clock: `engine.py:308-311`.

**Tests.** `tests/unit/test_d57_clock_granularity.py:685` (`test_tick_report_ticks_per_day_is_additive_and_digest_excluded`: default 20 == 8 == 40 digest, while changing a covered field still moves it), `:697` (`test_session_profile_carries_clock_and_rewind_refuses_clock_mismatch_before_reset`: saved manifest has `profile.ticks_per_day == 20`; engine at 8 refused; `reset_calls == []`).

**Command + output.** Included in the `1312 passed` unit/contract/e2e run (A6); both D57 tests green.

---

## A5 — Default-preserving evidence: manifest pair identical -> `mock_restamp`, re-stamp diff

**Claim.** No prompt text, structured hint, action/S2 schema, repair text, fixture, budget or dispatch changed. The V1 manifest is byte-identical between base `main` (`6368269` source; source unchanged since `7a22c83`) and implementation tree `d59f8f5`: `hashes_equal: true`, `changed_hashes: []`, `changed_fields: []`, `digest_changed: false`, `dispatch_changed: false`, `pair_required: false`, `verdict: "mock_restamp"`. `activation_count` is `2` — the two prior recorded D56 provider arms whose manifest is this same canonical manifest (`71c0f40a…`); zero activation is not claimed and no provider run was made for D57 (default prompt unchanged).

Manifest pair (tracked): `benchmarks/results/external/ab-d57-manifests/base.json` and `new.json`, both SHA-256 `4cac7b21e525c33e6b9266d4ef64735b85c34997850fc6b495910cae4da72222` (identical; canonical manifest hash `71c0f40a246eae8506becf74122d3e061531e6a9ce2cbe6d1a3f91f6c11fc39a`), `eligibility.json` SHA-256 `baafc88402ccbd779224220bc2c7cb41259f5fe3ebcbcbb2708a7f4cdf681980` (`eligibility.json:1-16`; canonical hash identical to the committed D56 pair).

**Mock re-stamp.** Regenerated at clean commit `d59f8f5` (`dirty=False` on every row): `benchmarks/results/summary.csv` 30/30 rows, `benchmarks/results/ablations/summary.csv` 40/40 rows. Honest diff vs the D56-stamped summaries (`HEAD:benchmarks/results/...` at `d59f8f5`, exact column comparison):
- main summary: columns equal; among existing columns only `commit` (30/30) and `wall_s` (30/30) changed; no other column moved;
- ablations summary: columns equal; only `commit` (40/40) and `wall_s` (40/40) changed; no other column moved;
- all rows carry `commit=d59f8f5409e4a78afb89aba19694fad4d6677309`, `dirty=False`.

**Commands + output.**
```
$ git archive main | tar -x -C /tmp/d57-base
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY PYTHONPATH=/tmp/d57-base/src .venv/bin/python \
    /tmp/d57-base/tools/prompt_manifest.py manifest --s2 \
    --out benchmarks/results/external/ab-d57-manifests/base.json
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python tools/prompt_manifest.py manifest --s2 \
    --out benchmarks/results/external/ab-d57-manifests/new.json
MANIFEST_IDENTICAL
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python tools/prompt_manifest.py eligibility \
    --base benchmarks/results/external/ab-d57-manifests/base.json \
    --new benchmarks/results/external/ab-d57-manifests/new.json --activation-count 2 \
    --out benchmarks/results/external/ab-d57-manifests/eligibility.json
# -> "verdict": "mock_restamp", "pair_required": false, "reasons": [], "hashes_equal": true
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY PYTHONPATH=/private/tmp/d70-shim NEO4J_DATABASE=neo4j \
    uv run socius bench --scenarios demo --configs graphrag,vector,full --seeds 1,2,3,4,5 \
    --horizons 50,200 --out benchmarks/results
bench complete 30 runs → benchmarks/results/summary.csv
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY PYTHONPATH=/private/tmp/d70-shim NEO4J_DATABASE=neo4j \
    uv run socius bench --scenarios demo --configs graphrag --seeds 1,2,3,4,5 \
    --horizons 50,200 --ablations activation,batching,grammar --out benchmarks/results/ablations
bench complete 40 runs → benchmarks/results/ablations/summary.csv
$ # column diff check vs d59f8f5 summaries:
benchmarks/results/summary.csv 30 {'commit': 30, 'wall_s': 30} {'d59f8f5409e4a78afb89aba19694fad4d6677309'} {'False'}
benchmarks/results/ablations/summary.csv 40 {'commit': 40, 'wall_s': 40} {'d59f8f5409e4a78afb89aba19694fad4d6677309'} {'False'}
```

---

## A6 — No-regression suite output + pins

**Claim.** On the final tree (source at `d59f8f5`, `main` merged -> `Already up to date.`): `ruff check .` clean; `ruff format --check .` 262 files formatted; `mypy --strict src/socius_engine` clean (93 source files); unit/contract/e2e **1312 passed** (1266 pre-existing + 46 D57); integration **177 passed** (173 pre-existing + 4 D57 on real Neo4j); concurrency **6 passed**; `make audit` `0 fail, 1 warn, 7 info` (the single WARN is the documented TD-010 DOCX checkout-mtime artefact; no docs/thesis link FAILs); `check-role-scope.sh implementer main` OK. All named pins stayed green unchanged: `tests/unit/test_d44_day_clock.py:30-60,64-97,217`, `tests/unit/test_d44_tick.py:322,396-397,417,459`, `tests/unit/test_context_builder.py:536-547`, `tests/integration/test_d44_planner.py:89,166,210,291,308,405-406`, `tests/unit/test_d47_narrator_plans.py:198-214`, `tests/unit/test_d44_storage.py:59,153,190`, `tests/unit/test_d56_society_metrics.py:36,252-258,328-347,380-385`, and the pinned digests in `tests/unit/test_d54_recorded_ingress.py`.

**Commands + output.**
```
$ UV_CACHE_DIR=$PWD/.venv/.cache/uv uv run ruff check .
All checks passed!
$ UV_CACHE_DIR=$PWD/.venv/.cache/uv uv run ruff format --check .
262 files already formatted
$ MYPY_CACHE_DIR=$PWD/.venv/.cache/mypy UV_CACHE_DIR=$PWD/.venv/.cache/uv uv run mypy --strict src/socius_engine
Success: no issues found in 93 source files
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY UV_CACHE_DIR=$PWD/.venv/.cache/uv \
    uv run pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider
1312 passed in 5.24s
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY PYTHONPATH=/private/tmp/d70-shim UV_CACHE_DIR=$PWD/.venv/.cache/uv \
    uv run pytest tests/integration tests/concurrency -q -o addopts="" -p no:cacheprovider
183 passed in 25.48s
$ make audit
audit: 0 fail, 1 warn, 7 info
WARN thesis             DOCX is older than its sources; rebuild it docs/thesis/praca inzynierska Marcin Nisio.docx
$ automation/workflow/check-role-scope.sh implementer main
check-role-scope: OK (implementer, base=main)
```

---

## A7 — Honest reading

**What is claimed.**
- `ticks_per_day` is a single validated configuration setting (default 20), settable by env, `Settings`, `create_engine` and `socius run --ticks-per-day`, fail-closed before wiring/ticks.
- The day/phase clock remains derived from the tick id, one source of truth, with phase length derived from `ticks_per_day` (no `IndexError` at >20, no silent phase collapse at <20 for any valid value).
- Every numeric consumer follows the configured clock: `DZIEN` render (S1/S2), planner boundary/day/keys/due tick, S2 horizon + contract hint, ambient cadence, society throughput; `TickReport` and the session profile carry the clock; `rewind` refuses a mismatched-clock bundle before any reset.
- Default 20 is byte-preserving: prompt manifest identical, mock summaries differ only in `commit`/`wall_s`, pinned digests unchanged.
- Replay-safety: the clock is in the session profile and a mismatch is refused before reset; the digest excludes the observability field, while day-boundary/planner facts still move the digest when the clock changes.

**What is NOT claimed.**
- No provider pair was run: the default prompt surface is unchanged, and the V6 eligibility verdict is `mock_restamp` (activation evidence is the two prior recorded D56 arms under the identical canonical manifest; no new activation is claimed).
- No non-default (`ticks_per_day != 20`) recorded provider run was made; non-default behaviour is proven by deterministic unit/integration tests, not by a provider sample.
- No claim that a finer tick improves simulation quality, agent behaviour or cost.
- Disclosed manifest weakness: the V1 manifest runs 1 tick by default, so a non-default `ticks_per_day` that changes the rendered `DZIEN` text only at a different tick would not be seen by a 1-tick manifest (`tools/prompt_manifest.py` deliberately does not add the clock to `CONFIG_FIELDS`, because adding it would move the manifest at the default 20; this weakness is disclosed here, not fixed in D57).
- `task_due` activation threshold (3 ticks) stays fixed (not day-relative), per the gate decision.
- No per-region clocks, sub-tick profile, new phases, weeks/months, fixture calendar block, or default change.

---

## A8 — Scope boundary

**Claim.** `automation/workflow/check-role-scope.sh implementer main` -> `check-role-scope: OK (implementer, base=main)`. Changed paths are the declared `ImplementerWrite` areas: `src/socius_engine/{domain,config,orchestrator,api,cli}/**`, `benchmarks/harness/metrics.py`, `benchmarks/results/**` (D57 manifest pair/eligibility and re-stamped mock summaries), `tests/**`, `docs/engineering/{API.md,AUDIT_ANSWERS.md}`. Necessary companion outside the literal header subpaths: `.env.example` gained `TICKS_PER_DAY=20` because the existing `tests/unit/test_d53_packaging.py::test_env_example_completeness_matches_settings` requires `.env.example` keys to equal `Settings.model_fields` (checked by `check-role-scope.sh`, which allows it; no secret or contract file touched). No edits to `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `TECH_DEBT.md`, `README.md`, `docs/thesis/**`, the DOCX, `world/**`, `automation/**`, `tools/**` (including `tools/prompt_manifest.py`), or `Makefile`. No D58+ scope (no multi-client/wire protocol, human participant, geometry, UI, second provider, sub-tick profile). Historical provider arm/summary was not re-run or edited. Probe traces are gitignored and not committed.

---

## A9 — Digest / back-compat

**Claim.** `TickReport.ticks_per_day: int = 20` is additive (`domain/decision.py:343`) and explicitly digest-excluded (`decision.py:410`, observability like `stage_ms`/`tick_duration_ms`). Because it is excluded, all pinned D54/D55/D56 digests remain byte-identical at default 20 (proven by the unchanged pinned-digest tests in the 1312-test run, and by `test_tick_report_ticks_per_day_is_additive_and_digest_excluded` showing 20/8/40 digests equal while a covered field still moves the digest). At a non-default clock the digest still moves through report facts: planner task keys/due ticks, `DZIEN`-driven decisions and other day-derived outputs. Existing trace records without the field deserialize at the default 20; the D55/D54 replay and session tests stayed green. The new field is observability, not replay state; the rewind clock guard lives in `profile.ticks_per_day` (pre-reset validation), not in the digest.

---

## A10 — Tech-debt observations (not fixed in this gate)

1. **Ambient offset vs small cadences** — with the fixed `AMBIENT_OFFSET = 2`, a derived cadence of 1 (`ticks_per_day = 4`) or 2 (`ticks_per_day = 8`) makes `tick % cadence != 2` always true, so no ambient beat fires at those clock lengths. This follows the gate's recorded rule (`max(1, ticks_per_day // 4)` with the existing offset); a future gate may decide whether the offset should be `min(2, cadence - 1)` or day-relative.
2. **Settings env decoding subclasses `pydantic-settings` sources** — `config/settings.py:26-101` currently forwards private `_init_state` to preserve per-call `_env_file` overrides while decoding only env/`.env` text for `ticks_per_day`; a future `pydantic-settings` upgrade may require revisiting this private hook (programmatic `"20"` must stay refused while env `TICKS_PER_DAY=20` works).
3. **Threading style** — the clock is threaded as a keyword-only `ticks_per_day` parameter rather than a `Clock` object; one source of truth is preserved at wiring (`SociusEngine.ticks_per_day` delegates to `TickEngine.ticks_per_day`), but a future central `Clock` value object could reduce parameter duplication across constructors.
4. **1-tick manifest blindness** — disclosed in A7: non-default `ticks_per_day` can change rendered `DZIEN` text only at ticks beyond the manifest's default 1-tick mock run; a later prompt-manifest gate could parameterise the mock tick for non-default clocks without moving the default manifest.
5. **Bench CSV line endings** — the existing `socius bench` writer emits CRLF rows; `git diff --check` flags regenerated rows as trailing whitespace (pre-existing artefact behaviour, not changed here to keep the re-stamp diff to `commit`/`wall_s`).
