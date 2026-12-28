# AUDIT_REPORT

Gate: D96
Commit: 9f6c86dc751c1503601c38b26c3715e8787fbc59
Verdict: PARTIAL
Ready for merge: no
Waiver: none
Round: D96-R1 — independent audit of feature/d96-clock (calendar, clock and day/night cycle)

> Contract read from `main` (`docs/engineering/TASKS.md`: `Gate: D96`,
> `Worktree: .worktrees/d96-clock`, `Branch: feature/d96-clock`, `Lifecycle: implementing`,
> `ImplementerWrite: benchmarks/results`, no waiver), resolved with
> `automation/workflow/gate-root.sh --status` → `Gate: D96`, `Branch: feature/d96-clock`,
> worktree `/Users/marcinnisio/Repos/socius-engine/.worktrees/d96-clock`, `HEAD: 9f6c86d`,
> `Contains main: yes` (`80ae9f7`), `Clean: yes`. Audited the branch diff
> `git diff main...HEAD` (`08bc4f5` implementation, `5161c20` mock re-stamp, `9f6c86d` evidence)
> and ran all gates from the worktree. Read-only audit: only this report was written and committed
> on `feature/d96-clock`; no `src/`, `tests/`, `benchmarks/`, `docs/engineering/API.md`,
> `AUDIT_ANSWERS.md`, contract or artefact file was edited; nothing was merged or pushed.

---

## Verdict
**PARTIAL**

The D96 implementation is functionally complete and well-tested: calendar/night/age helpers,
validated settings/env/CLI/factory/session/rewind plumbing, digest-excluded `TickReport` and
`WorldStateSnapshot` clock fields, public API exports, manifest-neutral pair, value-identical mock
re-stamp, and all test/lint/typecheck/audit gates are green. One gate-introduced documentation
claim in `docs/engineering/API.md` is factually wrong about the default 20-tick `is_night`
mapping (it says ticks 5–19 are day; ticks 18–19 derive hours 21–22 and are night under the default
`[21, 5)` window). That is the sole reason this round is PARTIAL rather than PASS.

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| Gate preconditions / worktree | **PASS** | `automation/workflow/gate-root.sh --status` → `Gate: D96`, `Lifecycle: implementing`, `Branch: feature/d96-clock`, worktree `.worktrees/d96-clock`, `HEAD: 9f6c86d`, `Contains main: yes`, `Clean: yes`. `git rev-parse HEAD main` = `9f6c86dc751c1503601c38b26c3715e8787fbc59` / `80ae9f7643b2749fac0f6637e9951a8a6c8b54e6`; `git status --porcelain` empty before this report commit. No waiver header. |
| D96-T1 / A1 — calendar helpers (constants, validators, boundaries, determinism, default-20 unchanged) | **PASS** | `src/socius_engine/domain/day_clock.py:85-94` constants; validators `:136`, `:164`; helpers `year_for:189`, `day_of_year:200`, `season_for:211`, `hour_of_day:220`, `is_night:232`, `holiday_for:247`, `age_days:263`, `life_stage_for:273`; `ClockConfig:288`, `ClockView:303`, `clock_for:316`. Tests: new `tests/unit/test_d96_calendar.py::test_year_day_of_year_and_season_boundaries` (dpy 4/8/20/40 × tpd 4/8/20/240), `::test_seasons_are_four_equal_quarters`, `::test_hour_of_day_floor_mapping_at_20_4_and_8_ticks_per_day`, `::test_hour_of_day_full_24_hour_cycle_at_240_ticks_per_day`, `::test_is_night_default_window_boundaries_include_start_exclude_end`, `::test_is_night_custom_windows_and_midnight_wrap`, `::test_holiday_for_is_the_last_two_days_of_the_year`, `::test_age_days_is_floor_division_by_ticks_per_day`, `::test_life_stage_thresholds_child_adult_elder`, `::test_clock_config_validation_failures`, `::test_clock_config_and_clock_view_are_frozen`, `::test_clock_for_matches_individual_helpers_and_is_deterministic`; existing defaults unchanged `tests/unit/test_d44_day_clock.py::test_d96_calendar_constants_leave_existing_default_clock_unchanged`; `tests/unit/test_context_builder.py::test_d96_day_header_stays_day_and_phase_only`. Verified actual default-20 mapping by direct run: `[(0,0,True) … (4,4,True), (5,6,False) … (17,20,False), (18,21,True), (19,22,True)]`. |
| D96-T2 / A2 — config: Settings/env/create_engine/CLI/session/rewind | **PASS** | `src/socius_engine/config/settings.py:35` (`_INT_ENV_FIELDS`), `:194-211` (three fields, days validator, night-window before-validator); `.env.example:38-42`; `src/socius_engine/api/engine.py:1505-1517` (validate overrides before fixture/wiring), `:1135-1137` (profile pin), `:1228-1240` (rewind mismatch before reset), `:1652-1654` (TickEngine wiring); `src/socius_engine/cli/commands/run.py:90-135`, `:232-234`. Tests in `tests/unit/test_d57_clock_granularity.py::test_d96_settings_defaults_accepted_and_refused_values`, `::test_d96_env_and_dotenv_decode_days_per_year_and_night_window`, `::test_d96_create_engine_refuses_invalid_calendar_before_wiring`, `::test_d96_create_engine_wires_calendar_override_or_settings`, `::test_d96_cli_run_exposes_and_validates_days_per_year`, `::test_d96_session_profile_pins_calendar_and_rewind_refuses_mismatch_before_reset` all pass. Independently checked env edge cases (`NIGHT_START_HOUR=5`, `NIGHT_END_HOUR=21`, `Settings(night_start_hour=5)`) all raise `ValidationError`. |
| D96-T3 / A3 — clock view, digest exclusion, API exports, API.md ratchet | **PARTIAL** | Implementation PASS: `TickReport` eight additive fields `src/socius_engine/domain/decision.py:556-572`, digest exclusions `:658-666`; population in `src/socius_engine/orchestrator/tick_engine.py:140-157`, `:702-717`; `WorldStateSnapshot` fields `src/socius_engine/api/view.py:88-95`, `world_state` derivation `:317-335`; 13 exports `src/socius_engine/api/__init__.py:90-104`, `:166-178`; ratchet test `tests/unit/test_d86a_docs_truth.py::test_d96_clock_names_are_pinned_and_documented` passes; digest mutation list extended in `tests/unit/test_d64_properties_domain.py::test_digest_ignores_wall_clock_trace_and_tick_observability` and report/snapshot test `tests/unit/test_d96_calendar.py::test_tick_report_and_world_state_snapshot_carry_read_only_clock_view` passes. **Documentation defect:** `docs/engineering/API.md:332-334` states at default 20 ticks/day `[21,5)` that "ticks 0-4 of each day are night and ticks 5-19 are day"; actual `is_night` at `ticks_per_day=20` is night for ticks 0–4 (hours 0–4) and 18–19 (hours 21–22), day for ticks 5–17. The new pinned names are all present (ratchet passes), but this behaviour claim is false. |
| D96-T4 / A4 — manifest neutrality + mock re-stamp | **PASS** | Independent regeneration from the worktree (`tools/prompt_manifest.py manifest --s2`) yields SHA-256 `0ade27eb06f828158c90a84b35fca9181b93a3afdc3aaf6d554eae04a95904ac`, byte-identical to both `benchmarks/results/external/ab-d96-manifests/base.json` and `new.json`; `eligibility.json` reports `verdict: "mock_restamp"`, `pair_required: false`, `changed_fields: []`, `changed_hashes: []`, hashes equal. Compared `main` vs `HEAD` benchmark summaries: 30/30 and 40/40 rows changed only `commit` (`60f97af…` → `08bc4f5…`) and `wall_s`; `dirty=false` both; zero non-stamp/value movement. `make audit` confirms both summaries `stamped 08bc4f52b6e81cb4059f335029df3704c02c78df; only docs/artefacts changed since …`. `git diff main...HEAD -- src/socius_engine/domain/prompts_pl.py` = 0 lines. |
| D96-T5 / A5 — baseline-failing tests + property invariants | **PASS** | `tests/unit/test_d96_calendar.py` (new 499-line module) imports D96-only `ClockConfig`/`ClockView`/helpers from `socius_engine.api`, so it cannot collect on pre-gate main; the extension tests assert D96-only settings fields, `--days-per-year`, `create_engine` kwargs, profile keys, API exports and `field in TickReport.model_fields` (`test_d64_properties_domain.py`), so they fail on pre-gate code. Property invariants `test_calendar_year_day_of_year_and_season_invariants` and `test_calendar_hour_and_night_are_total` present and passing (`derandomize=True`, 80 examples). Baseline-fail claim independently consistent with the diff (tests reference absent base symbols/fields). |
| D96-T6 / A6 — green gates | **PASS** | From the worktree, clean env (`env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY`): `make audit` → `audit: 0 fail, 0 warn, 12 info` (includes both bench info rows above; no DOCX WARN); `make lint` → `All checks passed!` / `347 files already formatted`; `make test-prompts` → `PASS prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)`; `MYPY_CACHE_DIR=/tmp/d96-audit-mypy make typecheck` → `Success: no issues found in 116 source files` / `Success: no issues found in 2 source files`; `.venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` → `2305 passed, 1 skipped in 22.16s`; with `SOCIUS_TEST_NEO4J_URI=bolt://localhost:7688` `pytest tests/integration -q -o addopts=""` → `229 passed in 46.92s` and `pytest tests/concurrency -q -o addopts=""` → `6 passed in 4.94s`. (First integration attempt hit a stale benchmark graph left in the reused external Neo4j container before the fixture's cleanup ran — `ambient:37` C04 violation in `test_clean_graph_has_no_violations`; rerun on the same tree/container after cleanup passed 229/229 and is unrelated to D96.) |
| D96-T7 / A7 — scope proof | **PASS** | `git diff --name-status main...HEAD` = 23 code/test/docs/benchmark paths plus `.env.example` and `AUDIT_ANSWERS.md`; all within D96-D1/D2 (`.env.example` is required by D96-D2 and `test_d53_packaging`; disclosed). `./automation/workflow/check-role-scope.sh implementer main` → `check-role-scope: OK (implementer, base=main)`; `git diff --check` clean; no reads/edits in `examples/**`, `world/**`, `scenarios/**`, `migrations/**`, `automation/**`, `tools/**`, `Makefile`, `README.md`, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, prompts or thesis/DOCX; no new dependency. No parked/out-of-scope work implemented. |

### Non-blocking observations

- **D96-D6 wording vs D96-D3 formula.** D96-D6 mentions an `hour_of_day` "full 0..23 range at 20
  ticks/day", but D96-D3 fixes `(tick % tpd) * 24 // tpd`, which at `tpd=20` yields 20 distinct
  floored hours (`0..4, 6..10, 12..16, 18..22`); all 24 hours are reachable at `tpd=240`. The
  implementer followed the explicit D96-D3 formula, documented the flooring, and tested it; the
  reading in the report treats D96-D3 as controlling. If the architect intended 20 ticks/day to
  cover all 24 hours, that requires a separate contract decision, not a D96 remediation.
- **`TraceView.world_state()` with a custom calendar.** `TraceView` accepts an explicit
  `clock_config`; without it the snapshot derives `ClockConfig(ticks_per_day=last.ticks_per_day)`
  (default `days_per_year=20`, night `21→5`). This matches D96-D4's "pass the clock config through
  cleanly" and the documented API, and the explicit-config test covers parity; hosts reading a
  custom-calendar trace must pass `clock_config` to `TraceView` for snapshot parity with
  `TickReport`.

## Blockers

1. **`docs/engineering/API.md:332-334` misstates the default-20 `is_night` mapping.** Under
   `ticks_per_day=20`, `night_start_hour=21`, `night_end_hour=5`, `hour_of_day` yields hours
   `[0,1,2,3,4,6,…,20,21,22]` for tick offsets `0..19`, so ticks `0–4` and `18–19` are night and
   ticks `5–17` are day; the doc says ticks `5–19` are day.

## Required remediation for this gate

1. Correct `docs/engineering/API.md` lines 331-334 (`is_night` default-20 example) to state the
   actual mapping: with `[21, 5)` at 20 ticks/day, ticks 0–4 (hours 0–4) and 18–19 (hours 21–22)
   are night, ticks 5–17 are day.
2. Add or extend a default-20-tick `is_night` assertion in `tests/unit/test_d96_calendar.py`
   proving ticks 5 and 17 are day and ticks 18–19 are night (so the corrected documentation is
   test-backed), and update the `AUDIT_ANSWERS.md` evidence line references if they shift.
3. Re-request audit with the corrected evidence; no `src/` change is required for this finding.
