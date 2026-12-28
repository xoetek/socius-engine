# AUDIT_ANSWERS

Gate: D96
Round: D96-R2
Status: READY_FOR_AUDIT

Implementer handoff for **D96** (calendar, clock and day/night cycle — Living world roadmap #1),
worktree `.worktrees/d96-clock`, branch `feature/d96-clock`, contract root `main`
(`Gate: D96`, `Worktree: .worktrees/d96-clock`, `Branch: feature/d96-clock`,
`ImplementerWrite: benchmarks/results`), main/branch base `80ae9f7` (D96 promotion; cleanup-D95
merged `fb89e49`).

**Subagents used.** All dispatched with `agentScope="both"`, `confirmProjectAgents=false`
(trusted repo); no built-in `worker` or `tester` was used.
- D96-R1: `impl-docs` — updated only `docs/engineering/API.md` (D57 pointer, new D96 section,
  create_engine override paragraph, `TraceView`/`WorldStateSnapshot` bullet). The lead implementer
  wrote all `src/`, tests, `.env.example`, benchmark re-stamp and this evidence.
- D96-R2 (remediation): `impl-docs` — corrected the `is_night` default-20 example in
  `docs/engineering/API.md:331-334` only; `impl-graph` — added
  `tests/unit/test_d96_calendar.py::test_is_night_default_20_tick_day_mapping` (`:240`) only. The
  lead implementer ran the final gates and updated this evidence.

**Commits on the branch.**
- `08bc4f5` — `feat(D96): calendar, clock and day/night cycle with read-only clock view`
  (implementation, tests, `docs/engineering/API.md`, `.env.example`, manifest pair files).
  This is the **implementation commit** at which the mock benchmark summaries are stamped.
- `5161c20` — `bench(D96): mock re-stamp at 08bc4f5 (manifest neutral, value-identical apart from
  commit/wall_s)` (30 + 40 rows, `dirty=false`).
- This evidence commit — `docs/engineering/AUDIT_ANSWERS.md` only.

**Main sync / handoff state.** `main` is `80ae9f7`; `git -C .worktrees/d96-clock merge main`
returned `Already up to date.` before the final test run. No `TASKS.md`/`BACKLOG.md`/
`AUDIT_REPORT.md`/`TECH_DEBT.md` file was edited by the implementer.

## D96-R2 — remediation of the Round D96-R1 PARTIAL finding

The sole blocker was a false documentation claim in `docs/engineering/API.md:331-334` (it said
`ticks 5-19` are day at the default 20-tick day). Corrected to the actual mapping.

| Remediation item | Change | Evidence |
|---|---|---|
| 1. Correct `docs/engineering/API.md` default-20 `is_night` example | `docs/engineering/API.md:331-334` now states: at the default 20-tick day and `[21, 5)` window, tick offsets `0-4` (hours `0-4`) and `18-19` (hours `21-22`) are night, while ticks `5-17` (hours `6-20`) are day | `git diff main...HEAD -- docs/engineering/API.md`; `docs/engineering/API.md:331-334` |
| 2. Add test-backed default-20 `is_night` assertion (ticks 5 and 17 day, 18-19 night) | New test `tests/unit/test_d96_calendar.py::test_is_night_default_20_tick_day_mapping` (`:240`) asserts the full 20-tick mapping for default `ticks_per_day=20` with no custom window (`0-4` and `18-19` `True`; `5-17` `False`) and checks the mapping repeats on day 2 | `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit/test_d96_calendar.py -q -o addopts="" -p no:cacheprovider` → **`101 passed`** |
| 3. Refresh shifted `AUDIT_ANSWERS.md` line references | Updated the shifted `tests/unit/test_d96_calendar.py` refs in A1/A3 (`:240`, `:292`, `:315`, `:326`, `:338`, `:375`, `:380`, `:390`, `:423`, `:435`, `:503`) and the `is_night` row | this file, A1/A3 tables below |

No `src/` change, no prompt/manifest change, no benchmark re-stamp (summaries remain stamped at
`08bc4f5`; `make audit` reports only docs/artefacts changed since the stamp). `main` is unchanged
(`git merge main` → `Already up to date.`).

**Green gates after D96-R2:**

| Gate | Command | Output |
|---|---|---|
| targeted D96 tests | `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit/test_d96_calendar.py -q -o addopts="" -p no:cacheprovider` | `101 passed in 0.14s` |
| fast suite | `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` | `2306 passed, 1 skipped in 22.45s` |
| lint/format | `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY make lint` | `All checks passed!` / `347 files already formatted` |
| typecheck | `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY make typecheck` | `Success: no issues found in 116 source files` / `Success: no issues found in 2 source files` |
| audit | `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY make audit` | `audit: 0 fail, 0 warn, 12 info` (both bench rows: stamped `08bc4f52…`; only docs/artefacts changed) |

---

**Disclosures (contract vs. tree).**
- `.env.example` was edited (3 new env keys) although D96-D1's write list omitted it by name:
  D96-D2 explicitly requires the `.env.example` note and `tests/unit/test_d53_packaging.py:72-79`
  requires `.env.example` env keys to exactly match `Settings.model_fields`.
- D96-D2 allowed consolidating the env-decoder duplication: `settings.py` now has one
  `_decode_int_env`/`_IntEnvSource`/`_IntDotEnvSource` pair for `ticks_per_day`,
  `days_per_year`, `night_start_hour`, `night_end_hour` (TD-105 note for the cleaner; not edited
  here because `TECH_DEBT.md` is cleaner-owned).
- `hour_of_day` follows D96-D3's exact formula `(tick % tpd) * 24 // tpd`. At `tpd=20` a day has
  only 20 ticks, so flooring produces 20 of the 24 hours (`0..4, 6..10, 12..16, 18..22`); the full
  `0..23` range is reachable at `tpd=240` (verified in the table below). No formula was changed.
- `days_per_year` is validated divisible by 4 (D96-D2/D3), so a 365-day year is not a valid
  configuration; life-stage boundaries are tested as one day short of 16/55 full configured years
  (`ADULT_AGE_YEARS * days_per_year - 1`, etc.).

---

## A1 — calendar: constants, helpers, boundary tables, determinism, default-20 byte identity

| Claim | Evidence |
|---|---|
| Constants: `DAYS_PER_YEAR=20`, `MIN/MAX_DAYS_PER_YEAR=4/400`, `SEASONS=("wiosna","lato","jesien","zima")`, `NIGHT_START_HOUR=21`, `NIGHT_END_HOUR=5`, `HOLIDAYS={"boze_narodzenie": (0, 1)}`, `ADULT_AGE_YEARS=16`, `ELDER_AGE_YEARS=55` | `src/socius_engine/domain/day_clock.py:85-94`; test `tests/unit/test_d96_calendar.py::test_calendar_constants_match_gate_contract` (`:49`) and `tests/unit/test_d44_day_clock.py::test_d96_calendar_constants_leave_existing_default_clock_unchanged` (`:508`) |
| Validators: `validate_days_per_year` (int 4..400, divisible by 4, bool/non-int refused) and `validate_night_window` (ints 0..23, `start != end`) | `src/socius_engine/domain/day_clock.py:136` and `:164`; tests `test_validate_days_per_year_accepts_multiples_of_four` (`:62`), `test_validate_days_per_year_refuses_bad_values` (`:67`), `test_validate_night_window_accepts_distinct_hours` (`:76`), `test_validate_night_window_refuses_bad_values` (`:95`) |
| Derived helpers `year_for`/`day_of_year`/`season_for`/`hour_of_day`/`is_night`/`holiday_for`/`age_days`/`life_stage_for`, all pure from `tick` with explicit keyword config and no I/O/wall-clock/RNG | `src/socius_engine/domain/day_clock.py:189` (`year_for`), `:200` (`day_of_year`), `:211` (`season_for`), `:220` (`hour_of_day`), `:232` (`is_night`), `:247` (`holiday_for`), `:263` (`age_days`), `:273` (`life_stage_for`) |
| `ClockConfig` frozen+validated, `ClockView` frozen, `clock_for` derives all eight view fields from the helpers; `config=None` = defaults; deterministic | `src/socius_engine/domain/day_clock.py:288` (`ClockConfig`), `:303` (`ClockView`), `:316` (`clock_for`); tests `test_clock_config_validation_failures` (`:375`), `test_clock_config_and_clock_view_are_frozen` (`:380`), `test_clock_for_matches_individual_helpers_and_is_deterministic` (`:390`), `test_clock_for_none_uses_default_config` (`:423`) |
| Default-20 existing helpers are byte-identical (`day_for`/`phase_for`/`phase_window`/`day_end_tick`) and the rendered `DZIEN` line is unchanged (day + phase only) | `tests/unit/test_d44_day_clock.py::test_d96_calendar_constants_leave_existing_default_clock_unchanged` (`:508`, exercises the unchanged `_TABLE`); existing `test_d44_day_clock.py::test_day_phase_window_table`; `tests/unit/test_context_builder.py::test_dzien_line_is_second_header_at_day_phase_boundaries` (`:553`) and new `test_d96_day_header_stays_day_and_phase_only` (`:663`, tick 80 = year 2/spring still renders `DZIEN 5 | faza=rano` and no season/year token); `git diff main...HEAD -- src/socius_engine/domain/prompts_pl.py` → 0 lines |

**Boundary tables exercised by the tests** (`tests/unit/test_d96_calendar.py`; parametrisation in
`test_year_day_of_year_and_season_boundaries` `:105` covers `days_per_year ∈ {4,8,20,40}` ×
`ticks_per_day ∈ {4,8,20,240}`):

| field | boundary / example (default `ticks_per_day=20`, `days_per_year=20`) |
|---|---|
| `year_for` | tick 0 → 1; tick 399 → 1; tick 400 → 2; tick 400+3*400 → 5 (tested for every dpy/tpd pair) |
| `day_of_year` | tick 0 → 1; tick 19 → 1; tick 20 → 2; tick 399 → 20; tick 400 → 1; `1 <= doy <= days_per_year` |
| `season_for` | days 1-5 `wiosna`, 6-10 `lato`, 11-15 `jesien`, 16-20 `zima`; each season is exactly `days_per_year // 4` days (`test_seasons_are_four_equal_quarters` `:154`) |
| `hour_of_day` | formula `(tick % tpd) * 24 // tpd`: tpd 20 → `[0,1,2,3,4,6,7,8,9,10,12,13,14,15,16,18,19,20,21,22]`; tpd 4 → `[0,6,12,18]`; tpd 8 → `[0,3,6,9,12,15,18,21]`; tpd 240 covers every hour `0..23` (`test_hour_of_day_full_24_hour_cycle_at_240_ticks_per_day` `:183`, `test_hour_of_day_floor_mapping_at_20_4_and_8_ticks_per_day` `:189`) |
| `is_night` | default `[21, 5)`: hours 0-4 night, 20 day, 21-23 night (start inclusive, end exclusive, midnight wrap); at default 20 ticks/day, tick offsets 0-4 and 18-19 are night and 5-17 are day (`test_is_night_default_20_tick_day_mapping` `:240`); custom `[22,3)` and non-wrapping `[2,6)` tested at tpd=24; coarse tpd=4 maps 0→night, tick 1 (hour 6)→day (`test_is_night_default_window_boundaries_include_start_exclude_end` `:234`, `test_is_night_custom_windows_and_midnight_wrap` `:272`) |
| `holiday_for` | `"boze_narodzenie"` on last 2 days of year (`doy > days_per_year - 2`), `None` otherwise, repeated in year 2 (default ticks 360 and 380; dpy 4, 8, 20, 40 tested) (`test_holiday_for_is_the_last_two_days_of_the_year` `:292`) |
| `age_days` | `(tick - birth_tick) // tpd`: birth=0 tick 19 → 0, tick 20 → 1; `tpd=8`, 0→400 → 50; `birth_tick > tick` raises (`test_age_days_is_floor_division_by_ticks_per_day` `:315`, `test_age_and_stage_reject_invalid_and_future_inputs` `:338`) |
| `life_stage_for` | child `<16*year`, adult `16..54*year`, elder `>=55*year`: `16*dpy-1` child, `16*dpy` adult, `55*dpy-1` adult, `55*dpy` elder (dpy 20 and 400) (`test_life_stage_thresholds_child_adult_elder` `:326`) |

---

## A2 — config: Settings, env/.env, create_engine, CLI, session profile, rewind, fail-closed cases

| Claim | Evidence |
|---|---|
| `Settings` adds `days_per_year=20`, `night_start_hour=21`, `night_end_hour=5`, validated through the shared day_clock contracts; env/`.env` decoding for all four int clock fields uses one consolidated decoder | `src/socius_engine/config/settings.py:34-117` (decoder/sources), `:194-211` (fields, validator, night-window model validator); `.env.example:49-53`; tests `tests/unit/test_d57_clock_granularity.py::test_d96_settings_defaults_accepted_and_refused_values` (`:747`, values 4/8/12/20/40/400 accepted) and `test_d96_env_and_dotenv_decode_days_per_year_and_night_window` (`:781`, env + `.env.d96` file) |
| Fail-closed `days_per_year` refuses 0/3/5/401/-4/True/False/"20"/20.0/None (helper and `Settings`); night window refuses equal/bool/out-of-range/non-int endpoints (helper and `Settings`) | same tests `:747` and `:95` (`validate_night_window` cases `(5,5) (-1,5) (21,24) (True,5) ("21",5)`) |
| `create_engine(..., days_per_year=None, night_start_hour=None, night_end_hour=None)` resolves/validates before any wiring (before `_resolve_fixture` / adapters / roles), and wires settings or overrides into `TickEngine` and `SociusEngine.clock_config` | `src/socius_engine/api/engine.py:1489-1517` (params + validation), `:1652-1654` (TickEngine wiring), `:375-392` (properties); tests `tests/unit/test_d57_clock_granularity.py::test_d96_create_engine_refuses_invalid_calendar_before_wiring` (`:826`, open_role_connections forbidden) and `test_d96_create_engine_wires_calendar_override_or_settings` (`:854`) |
| CLI `socius run` exposes `--days-per-year`, `--night-start-hour`, `--night-end-hour`, validates before roles and passes resolved values to `TickEngine` | `src/socius_engine/cli/commands/run.py:88-105` (options), `:121-135` (validation), `:232-234` (wiring); test `tests/unit/test_d57_clock_granularity.py::test_d96_cli_run_exposes_and_validates_days_per_year` (`:916`) |
| Session profile pins `days_per_year`/`night_start_hour`/`night_end_hour` alongside `ticks_per_day`; `rewind` refuses a mismatched calendar before any reset | `src/socius_engine/api/engine.py:1135-1137` (profile snapshot) and `:1228-1240` (explicit pre-reset refusals); tests `tests/unit/test_d57_clock_granularity.py::test_d96_session_profile_pins_calendar_and_rewind_refuses_mismatch_before_reset` (`:1001`, spied `reset_world` never called) and existing `:714` (`ticks_per_day` unchanged) |

---

## A3 — clock view: TickReport, digest, WorldStateSnapshot, api exports, API.md ratchet

| Claim | Evidence |
|---|---|
| `TickReport` gains eight additive flat fields with legacy-safe defaults and the D96 digest-exclusion comment: `day=1`, `year=1`, `day_of_year=1`, `season="wiosna"`, `holiday=None`, `phase="rano"`, `hour_of_day=0`, `is_night=False` | `src/socius_engine/domain/decision.py:555-572` |
| All eight are excluded in `deterministic_digest()` via `True` entries | `src/socius_engine/domain/decision.py:658-666`; digest-mutation list extended in `tests/unit/test_d64_properties_domain.py::test_digest_ignores_wall_clock_trace_and_tick_observability` (`:815`, includes explicit `field in TickReport.model_fields` check so it is baseline-failing) |
| `TickEngine` validates the calendar before state construction and populates report fields from `clock_for(tick_id, self.clock_config)` (`phase`/`day` consistent with `phase_for`/`day_for`) | `src/socius_engine/orchestrator/tick_engine.py:140-157` (init/validation/config), `:702-717` (report population); test `tests/unit/test_d96_calendar.py::test_tick_report_and_world_state_snapshot_carry_read_only_clock_view` (`:435`, also mutates all eight fields and asserts unchanged `deterministic_digest()`) |
| `WorldStateSnapshot` carries the same eight fields; populated from `clock_for(last.tick_id, config)`, where `TraceView` uses explicit `clock_config` or derives `ClockConfig(ticks_per_day=last.ticks_per_day)` | `src/socius_engine/api/view.py:81-97` (fields), `:170-174` (`TraceView` param), `:318-335` (`world_state`); tests `tests/unit/test_d96_calendar.py::test_tick_report_and_world_state_snapshot_carry_read_only_clock_view` (`:435`, explicit config) and `test_world_state_snapshot_uses_the_reports_ticks_per_day_by_default` (`:503`) |
| Public API exports exactly the 13 new names: `clock_for`, `ClockConfig`, `ClockView`, `validate_days_per_year`, `validate_night_window`, `year_for`, `day_of_year`, `season_for`, `hour_of_day`, `is_night`, `holiday_for`, `age_days`, `life_stage_for` | `src/socius_engine/api/__init__.py:90-104` (imports), `:166-178` (`__all__`); ratchet test `tests/unit/test_d86a_docs_truth.py::test_d96_clock_names_are_pinned_and_documented` (`:90`) and existing `test_every_pinned_api_name_is_documented_in_api_md` (`:39`) |
| Every new pinned name is documented, plus the clock config/env/CLI/session/report/snapshot contract; D57 section points at D96; default-20 `is_night` example corrected in D96-R2 (`docs/engineering/API.md:331-334`) | `docs/engineering/API.md:287-367` (D57 addendum + D96 section), `:331-334` (corrected default-20 mapping), `:29-33` (create_engine overrides), `:450-456` (`WorldStateSnapshot`/`clock_config`) |

---

## A4 — manifest neutrality + mock re-stamp

**Manifest pair (base vs implementation), no prompt text changed.**

| Artifact | SHA-256 / result |
|---|---|
| `benchmarks/results/external/ab-d96-manifests/base.json` (main `80ae9f7`, identical src to D96 base `45ff62b`) | `0ade27eb06f828158c90a84b35fca9181b93a3afdc3aaf6d554eae04a95904ac` |
| `benchmarks/results/external/ab-d96-manifests/new.json` (implementation `08bc4f5`) | `0ade27eb06f828158c90a84b35fca9181b93a3afdc3aaf6d554eae04a95904ac` |
| `benchmarks/results/external/ab-d96-manifests/eligibility.json` | `verdict: "mock_restamp"`, `pair_required: false`, `changed_fields: []`, `changed_hashes: []`, `reasons: []`, `activation_count: 2`, `manifest_pair.hashes_equal: true`, manifest SHA-256 `2b5d78bd252f27b786c699a0693fe260a52238499c128eca556faf5c6839fc0e` on both sides (`ba18ce3f…`) |

Commands:
```bash
# base manifest generated from main worktree (read-only; output into this worktree)
cd /Users/marcinnisio/Repos/socius-engine && .venv/bin/python tools/prompt_manifest.py manifest --s2 \
  --out /Users/marcinnisio/Repos/socius-engine/.worktrees/d96-clock/benchmarks/results/external/ab-d96-manifests/base.json
cd /Users/marcinnisio/Repos/socius-engine/.worktrees/d96-clock
.venv/bin/python tools/prompt_manifest.py manifest --s2 --out benchmarks/results/external/ab-d96-manifests/new.json
.venv/bin/python tools/prompt_manifest.py eligibility \
  --base benchmarks/results/external/ab-d96-manifests/base.json \
  --new benchmarks/results/external/ab-d96-manifests/new.json --activation-count 2 \
  --out benchmarks/results/external/ab-d96-manifests/eligibility.json
```
No provider pair was run (`pair_required: false`; derive-only, manifest neutral).

**Mock re-stamp (stamp at the clean implementation commit `08bc4f5`).**

| Summary | Old stamp → new stamp | Rows | Dirty | Non-stamp / non-wall diffs |
|---|---|---|---|---|
| `benchmarks/results/summary.{csv,json}` | `60f97af37ed2e4366cac2cb7ea8d55dd16a6ff4d` → `08bc4f52b6e81cb4059f335029df3704c02c78df` | 30 | `false` → `false` | **`{}` (0)**; only `commit` and `wall_s` changed (30/30 wall cells refreshed) |
| `benchmarks/results/ablations/summary.{csv,json}` | `60f97af…` → `08bc4f5…` | 40 | `false` → `false` | **`{}` (0)**; only `commit` and `wall_s` changed (40/40 wall cells refreshed) |

The re-stamp was regenerated by the real mock benchmark CLI at `08bc4f5` in a fresh Neo4j
container (the worktree sandbox cannot reach testcontainers' random loopback port, so a
plumbing-only `/tmp` sitecustomize pointed `Neo4jContainer` at `bolt://localhost:7688`; no repo
file or benchmark argument changed). Commands used the Makefile arguments:
`--scenarios demo --configs graphrag,vector,full --seeds 1,2,3,4,5 --horizons 50,200 --out benchmarks/results`
and `--scenarios demo --configs graphrag --seeds 1,2,3,4,5 --horizons 50,200 --ablations activation,batching,grammar --out benchmarks/results/ablations`.
The ablation rows were produced in four clean groups (normal, activation, batching, grammar) and
combined in the original plan order; every row carries `commit=08bc4f5…`, `dirty=false`, and the
comparison above is against the pre-re-stamp `60f97af` rows. Traces were deleted before handoff.

---

## A5 — tests: new module, extensions, property invariants, baseline-fail proof

**New tests (baseline-failing).** Pre-gate tree (before any D96 `src/` edit), command:
```bash
cd /Users/marcinnisio/Repos/socius-engine/.worktrees/d96-clock
.venv/bin/python -m pytest tests/unit/test_d96_calendar.py ... -q -o addopts=""
```
- `tests/unit/test_d96_calendar.py` — **pre-gate collection ERROR**:
  `ImportError: cannot import name 'ClockConfig' from 'socius_engine.api'
  (src/socius_engine/api/__init__.py)`. All 21 test functions (and all parametrisations) in this
  new module are absent on base; the module cannot collect until D96 exists.
- Extensions run against the pre-gate tree (new tests failed; existing tests stayed green except
  the pre-existing `test_session_profile_carries_clock_and_rewind_refuses_clock_mismatch_before_reset`
  whose helper now passes the new `TickEngine` kwargs):
  - `tests/unit/test_d57_clock_granularity.py::test_d96_settings_defaults_accepted_and_refused_values` FAILED (`Settings.model_fields["days_per_year"]` absent)
  - `...::test_d96_env_and_dotenv_decode_days_per_year_and_night_window` FAILED (env fields ignored)
  - `...::test_d96_create_engine_refuses_invalid_calendar_before_wiring` FAILED (no validation / unexpected kwarg)
  - `...::test_d96_create_engine_wires_calendar_override_or_settings` FAILED (no engine properties)
  - `...::test_d96_cli_run_exposes_and_validates_days_per_year` FAILED (`--days-per-year` absent)
  - `...::test_d96_session_profile_pins_calendar_and_rewind_refuses_mismatch_before_reset` FAILED (no profile/new kwargs)
  - `tests/unit/test_d44_day_clock.py::test_d96_calendar_constants_leave_existing_default_clock_unchanged` FAILED (D96 constants missing)
  - `tests/unit/test_context_builder.py::test_d96_day_header_stays_day_and_phase_only` FAILED (`clock_for` missing)
  - `tests/unit/test_d64_properties_domain.py::test_calendar_year_day_of_year_and_season_invariants` FAILED (`year_for` missing)
  - `...::test_calendar_hour_and_night_are_total` FAILED (`hour_of_day` missing)
  - `...::test_digest_ignores_wall_clock_trace_and_tick_observability` FAILED (`AssertionError: day` — field absent from `TickReport.model_fields`)
  - `tests/unit/test_d86a_docs_truth.py::test_d96_clock_names_are_pinned_and_documented` FAILED (13 names absent from `api.__all__`/API.md)
  Pre-gate summary: `14 failed, 151 passed in 7.92s` (includes the existing-helper effect noted
  above).

**Property invariants added** in `tests/unit/test_d64_properties_domain.py`:
- `test_calendar_year_day_of_year_and_season_invariants` (`:435`) — INV-CLOCK-5:
  `year_for >= 1`, `1 <= day_of_year <= days_per_year`, `season_for ∈ SEASONS` in four equal
  quarters, `(year-1)*dpy + day_of_year == day_for`, and one-year rollover advances exactly one
  year with the same day-of-year/season (tpd valid 4..240, dpy valid 4..400).
- `test_calendar_hour_and_night_are_total` (`:465`) — INV-CLOCK-6: `hour_of_day` int 0..23,
  periodic within a day; `is_night` bool for default and custom midnight-wrapping windows.
- Existing `test_digest_ignores_wall_clock_trace_and_tick_observability` (`:815`) extended with
  all eight D96 fields.

**Full test evidence after implementation:**
- `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY make test-fast` → exit 0;
  explicit count run `... python -m pytest tests/unit tests/contract tests/e2e -q -o addopts=""` →
  **`2306 passed, 1 skipped in 22.45s`** (the named loopback-bind skip; re-run after D96-R2).
- Integration (separate external Neo4j on :7688, no concurrent run):
  `SOCIUS_TEST_NEO4J_URI=bolt://localhost:7688 env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY
  .venv/bin/python -m pytest tests/integration -q -o addopts=""` → **`229 passed in 34.45s`**.
- Concurrency (same fixture, run separately):
  `... pytest tests/concurrency -q -o addopts=""` → **`6 passed in 4.14s`**.

---

## A6 — green gates

| Gate | Exact command | Output |
|---|---|---|
| fast suite | `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY make test-fast` | exit 0 (dots; explicit count `2306 passed, 1 skipped in 22.45s` after D96-R2) |
| lint/format | `make lint` | `All checks passed!` / `347 files already formatted` |
| typecheck | `make typecheck` | `Success: no issues found in 116 source files` / `Success: no issues found in 2 source files` |
| prompt consistency | `make test-prompts` | `PASS  prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)` |
| audit | `make audit` | `audit: 0 fail, 0 warn, 12 info` (includes both bench info rows `stamped 08bc4f52…; only docs/artefacts changed since …`) |
| integration | see A5 | `229 passed in 34.45s` |
| concurrency | see A5 | `6 passed in 4.14s` |

(No docs/thesis link FAIL and no DOCX WARN appeared in this worktree's `make audit`; `make audit`
reported `0 fail, 0 warn`.)

---

## A7 — scope proof

- `git diff --name-status main...HEAD` (before this evidence commit) contains only:
  `.env.example` (D96-D2 requirement; disclosure above), `benchmarks/results/**`
  (`ImplementerWrite` + mock re-stamp + manifest pair), `docs/engineering/API.md`,
  `src/socius_engine/{api/__init__.py,api/engine.py,api/view.py,cli/commands/run.py,config/settings.py,domain/day_clock.py,domain/decision.py,orchestrator/tick_engine.py}`,
  and `tests/unit/{test_context_builder.py,test_d44_day_clock.py,test_d57_clock_granularity.py,test_d64_properties_domain.py,test_d86a_docs_truth.py,test_d96_calendar.py}`.
- `./automation/workflow/check-role-scope.sh implementer main` → `check-role-scope: OK (implementer, base=main)`.
  After the auditor's R1 report commit on the branch, the R2 delta check against the
  pre-remediation HEAD is `./automation/workflow/check-role-scope.sh implementer 2ab3cdf` →
  `check-role-scope: OK (implementer, base=2ab3cdf)` (against `main`, the only flagged path is the
  auditor-owned `docs/engineering/AUDIT_REPORT.md` from commit `2ab3cdf`).
- No prompt text/template change: `git diff main...HEAD -- src/socius_engine/domain/prompts_pl.py`
  → 0 lines; manifest hashes equal (A4).
- No edits to `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `TECH_DEBT.md`, `README.md`,
  `examples/**`, `world/**`, `scenarios/**`, `migrations/**`, `automation/**`, `tools/**`,
  `Makefile`, thesis/DOCX; no new dependency.
- Tree contains no traces or caches; benchmark summaries are stamped at `08bc4f5` with
  `dirty=false`.

---

## Open questions / notes for the auditor

1. **Hour range wording (D96-D6 vs D96-D3).** The formula fixed by D96-D3 cannot produce all 24
   hours at 20 ticks/day; this is documented in code/API and tested as above (`0..23` full at
   `tpd=240`, floor tables at 20/4/8). If the architect intended 20 ticks/day to cover all 24
   hours, the formula itself would need a decision; I did not change it.
2. **TD-105.** The env-decoder consolidation was performed as D96-D2 permits; `TECH_DEBT.md` is
   cleaner-owned and not updated here. Suggest the cleaner notes TD-105 as resolved/obsolete.
