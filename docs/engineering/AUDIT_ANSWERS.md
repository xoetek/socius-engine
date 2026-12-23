# AUDIT_ANSWERS

Gate: D89
Round: D89-R1
Status: READY_FOR_AUDIT

Implementer gate: **D89** (indefinite runs, demo-only — `examples/`/tests/docs-only, no `src/`
change). Branch: `feature/d89-indefinite` (worktree `.worktrees/d89-indefinite`). Contract: `main`
(`docs/engineering/TASKS.md`, opened at `958d4c2`; `main` advanced only `TASKS.md` by `dd89f33`
during the gate). The worktree `TASKS.md` is `main`'s exact blob (zero diff vs `main`) and
`git merge main` fast-forwarded the branch to `dd89f33`; `git merge-base --is-ancestor main HEAD`
rc=0. (`git status --porcelain` is clean at the committed tree.)

Gate feature firing counts (recorded sample; zero is a negative result):

- **D89 unit tests: 7 passed / 0 skipped** in `tests/unit/test_d89_indefinite.py`
  (no DB, no network, no LLM). **D87+D88+D89 combined: 40 passed, 1 skipped** (the 1 skip is the
  named environment loopback-bind skip at `tests/unit/test_d87_demo_bridge.py:727`).
  Full fast suite (provider keys unset): **1990 passed, 1 skipped** (`+7` D89 tests from 1983).
- **Guards fired in the recorded sample**: wall guard 1 (`stopped_reason: "max_wall_minutes"`),
  token guard 1 (`"max_tokens"`, injected counter 200+200 = 400 == threshold 400), max-ticks 1
  (`"ticks"`), user `stop` 1 (`"user_stop"`), no guards set ran until user stop (no premature
  stop), counting inference counted prompt+completion (10+5 + 7 = 22).
- **Day rollover fired**: DB-free `TickEngine(repository=None)` loop ran **60 ticks** at
  `ticks_per_day=20`, days 1/2/3 (`tick 0/20/40`), per-tick `tick_decisions` /
  `tick_degraded_reports` / `tick_player_turns` each grew to 60, trace rows 60, digests identical
  across two independent runs.
- **Soak fired**: **420 ticks** completed at `scenarios/scale-20.json` (mock), crossing world days
  1→21 (`world_day=21` at health end), `stopped_reason: "ticks"`, trace 7,546,520 bytes.
- **Provider arms: 0** (negative result per D89-D1 — examples/tests/docs-only, no provider pair,
  no `src/` change; prompt manifest sha256 unchanged at
  `d2c2f51f003586aa8562b10b12d521b1f09155ba70f69302608761695ae5a7e3`).

Subagents used: **none**. No routing-table domain agent covers `examples/` (demo bridge), the
D89 test module, or `docs/guides/RUN_GUIDE.md` §12; the change is small and cross-cutting, so the
lead implemented and verified it directly. `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`,
`AUDIT_REPORT.md`, `README.md`, `src/`, `benchmarks/`, `world/`, `migrations/`, `scenarios/`,
`Makefile`, dependencies and the DOCX were not edited.

---

## A1. Bridge guards + `stopped_reason` (D89-D2)

`examples/bridge/server.py`:

- CLI options: `--max-wall-minutes` (float, default `0.0`) at `:1668-1673`; `--max-tokens`
  (int, default `0`) at `:1674-1683`; `--ticks` help now says `0 = run until stopped or a guard
  fires` (`:1662-1666`). Negative values fail fast in `_run_live_async` (`:1877-1880`).
- Bridge state: constructor accepts/validates `max_wall_minutes`, `max_tokens`,
  `token_counter` (`:1018-1035`); initial `_stopped_reason` is `None` live / `"replay"` replay
  (`:1055`). `stopped_reason()` (`:1091-1093`) and `_mark_stopped(reason)` (`:1095-1101`, first
  reason wins, same stop flag + event wake) are the typed stop path.
- Guard logic in `run_stepping_loop` (`:1763-1863`): wall limit measured from the first
  `engine.step()` (`first_step_started`, `:1813`, `:1848-1849`) and checked before a tick / during
  a paused wait / after a tick (`:1807-1812`, `:1824-1829`, `:1848-1852`); token limit checked
  before/after a tick against `bridge.token_counter.total` (`:1814-1816`, `:1853-1855`); both
  stop with `_mark_stopped("max_wall_minutes" | "max_tokens")`; reaching `max_ticks` now uses the
  same stop path with `"ticks"` (`:1856-1858`). Because `_stopped` is set, `_run_live_async` takes
  the unchanged D88 stopped branch (`:1953-1960`) and keeps the HTTP server up serving the trace.
- User `stop` still records `"user_stop"` (`:1357-1361`) and preserves an earlier guard reason
  (`if self._stopped_reason is None`). `is_stopped` / `save` / refuse-post-stop D88 semantics are
  unchanged.
- S1 token counting without touching `src/`: `_TokenCounter` (`:122-139`), `_reported_tokens`
  (`:141-152`: prompt+completion, `total_tokens` fallback only when both absent), and
  `_CountingInference` (`:155-175`: forwards `generate`, adds reported usage, forwards async
  `close`). `_run_live_async` builds the proxy around `build_inference(settings, role="s1")` and
  passes it via `create_engine(inference=...)` (`:1904-1918`); `--mock` keeps `inference=None`
  (mock reports no usage, counter stays 0). **Scope disclosure**: System 2 creates its own client
  inside `create_engine`, so its usage is excluded; `/api/health` reports
  `tokens_counted_scope: "s1"` (`TOKENS_COUNTED_SCOPE` `:82`, health `:1177`) and `RUN_GUIDE.md`
  repeats the caveat (`:259-266`, `:282`, `:390`). A clean S1+S2 count is not achievable without
  a `src/` change (out of D89 scope).

Tests: `test_wall_guard_stops_with_max_wall_minutes`
(`tests/unit/test_d89_indefinite.py:102`), `test_token_guard_stops_at_threshold_and_counter_matches_injected_usage`
(`:125`), `test_counting_inference_records_prompt_plus_completion_usage` (`:149`),
`test_no_guards_run_until_user_stop_reports_user_stop` (`:179`),
`test_max_ticks_stops_via_stop_path_with_ticks_reason` (`:216`).

## A2. `health` observability fields (D89-D3)

`DemoBridge.health` (`examples/bridge/server.py:1156-1181`) keeps every D88 field
(`ok, mode, tick, session_id, running, paused, stopped, ticks_completed, ticks_requested`) and
adds:

| Field | Source (`examples/bridge/server.py`) |
|---|---|
| `uptime_s` | `time.monotonic() - _started_monotonic` (set in `DemoBridge.__init__`, `:1036`), rounded 3 decimals (`:1169`) |
| `world_day` | engine 1-based day numbering: `tick // ticks_per_day + 1` when `tick >= 0`, `0` for empty trace (`:1157-1158`, `:1171`); `ticks_per_day` from the attached engine else `settings.ticks_per_day` (`:1116-1121`) |
| `trace_bytes` | `trace_path.stat().st_size`, `0` if absent (`_trace_bytes`, `:1123-1128`; health `:1172`) |
| `rss_mb` | `_process_rss_mb()` (`:85-119`): `/proc/self/statm` on Linux, stdlib `resource` fallback (`ru_maxrss` bytes on macOS, KiB elsewhere), `None` when unavailable; health `:1173` |
| `tokens` | `_token_counter.total` (`:1174`) — reported S1 tokens |
| `stopped_reason` | `None` live until stopped; `"user_stop"`/`"max_wall_minutes"`/`"max_tokens"`/`"ticks"`; `"replay"` in replay mode (choice documented in `RUN_GUIDE.md:267-268`) (`:1175`) |
| `max_wall_minutes`, `max_tokens` | configured guard values (`:1176-1177`) |
| `tokens_counted_scope` | `"s1"` (`:82`, `:1178`) |

Tests: `test_health_has_new_observability_fields_with_sane_types`
(`tests/unit/test_d89_indefinite.py:250`, replay trace ticks 0/39 → `world_day: 2`,
`trace_bytes == file size`, `stopped_reason: "replay"`, sane types/`rss_mb` nullable);
`tests/unit/test_d87_demo_bridge.py::test_health_reports_replay_mode_and_tick` (`:361`),
`::test_empty_replay_trace_reports_start_cursor` (`:912`), and
`::test_cli_defaults_deadline_120000_and_localhost_contract` (`:707`) updated additively for the
new fields; `tests/unit/test_d88_playback.py::test_live_control_pause_step_resume_stop_and_health_fields`
(`:897`) updated additively and still asserts D88 control/replay/stopped behaviour.

## A3. Soak measurement + linear-growth disclosure (D89-D4)

Bounded mock soak: in-process bridge loop (same `seed_world` + `create_engine` + `DemoBridge` +
`run_stepping_loop`) so the sandbox's loopback-bind denial is bypassed without changing code;
isolated Neo4j container `socius-d89-neo4j` (`neo4j:5.26-community`, forwarded to the allowed
loopback port 7688, database `neo4j`), `scenarios/scale-20.json`, seed 42, `--mock`, `--ticks 420`,
`tick_pause=0`, `--max-wall-minutes 20`, `--max-tokens 0`, zero provider calls.

```text
command: NEO4J_URI=bolt://localhost:7688 NEO4J_USER=neo4j NEO4J_PASSWORD=<isolated> \
         NEO4J_DATABASE=neo4j env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY \
         .venv/bin/python /tmp/d89_soak_inproc.py
result (excerpt from JSON output):
  completed=420  wall_s=102.102  stopped_reason="ticks"  tick=419
  health_before: rss_mb=78.73 trace_bytes=0 world_day=0 tick=-1 tokens=0
  health_after:  rss_mb=114.73 trace_bytes=7546520 world_day=21 tick=419 tokens=0
  trace_rows=420  ticks_per_day=20  world_days=[1..21]
  max_active=8  ticks_at_active_cap_8=410  active_histogram={"0":10,"8":410}
  routine_total=5120  max_routine_per_tick=20  degraded_ticks=410
  society_tasks={"open":45,"total":45,...}  society_speech_utterances=22
  society_trust={"edges":19,"density":0.05,"mean_degree":0.95}  world_agents=20
```

| Metric | Start | End / value |
|---|---|---|
| Ticks completed | 0 | **420** (`tick 0..419`, `stopped_reason: "ticks"`) |
| Wall time | — | **102.1 s** (0.24 s/tick, mock, pause 0) |
| Process RSS (`/api/health.rss_mb`) | **78.73 MiB** | **114.73 MiB** (+36.0 MiB ≈ 0.086 MiB/tick) |
| Trace bytes | **0** | **7,546,520 bytes** (≈17.97 KiB/tick) |
| World days (`ticks_per_day=20`) | day 1 | **day 21** (days 1..21, 20 rollovers) |
| Tasks at end | — | **45 open / 45 total** (fixture + planner 2-open/agent cap) |
| Activation | — | max active **8**, **410/420** ticks at cap 8, **10** ticks at 0 active, routine total **5120**, max routine **20/tick** |
| Degraded ticks | — | **410/420** (`E_REF_UNKNOWN_NODE`: mock `SPEAK_TO` targets `a:agent_0000`, unresolved on `scale-20`; ticks 0–9 had no active turns; pre-existing mock/scale interaction, not a D89 code path) |
| Tokens | 0 | 0 (mock reports no usage; S1-only scope) |

**What grows linearly (measured, not fixed here):** engine in-memory per-tick state —
`SociusEngine._reports` (`src/socius_engine/api/engine.py:328,1077`), `TickEngine.tick_decisions`
/ `tick_degraded_reports` / `tick_player_turns` (`src/socius_engine/orchestrator/tick_engine.py:172-175,574-576`)
— kept from tick 0 for `save_session`/`rewind`, and the append-only trace with no rotation; tasks
accumulate up to the planner's 2-open-per-agent cap but their history grows. At the measured rates
(≈0.086 MiB/tick, ≈18 KiB/tick) a default one-tick-per-second demo adds roughly 300 MiB RSS and
~65 MB trace per hour; practical demo ceiling is hours (watch `rss_mb` / `trace_bytes`) and
unattended runs should set `--max-wall-minutes` / `--max-tokens`. Disclosed in `RUN_GUIDE.md:285-296`
and `Known limits` `:389-390`.

DB-free rollover/counter test: `test_db_free_tickengine_loop_crosses_days_with_counter_growth_and_stable_digests`
(`tests/unit/test_d89_indefinite.py:287`) — 60 ticks, `TickEngine(repository=None)`, `NullAdapter`,
`ticks_per_day=20`; asserts days 1/2/3, per-tick dict growth to 60, trace rows 60 and identical
`deterministic_digest()` across two runs.

## A4. Unit test names + outputs (D89-D4)

`tests/unit/test_d89_indefinite.py` (7 tests, no DB/network/LLM):

1. `test_wall_guard_stops_with_max_wall_minutes` (`:102`)
2. `test_token_guard_stops_at_threshold_and_counter_matches_injected_usage` (`:125`)
3. `test_counting_inference_records_prompt_plus_completion_usage` (`:149`)
4. `test_no_guards_run_until_user_stop_reports_user_stop` (`:179`)
5. `test_max_ticks_stops_via_stop_path_with_ticks_reason` (`:216`)
6. `test_health_has_new_observability_fields_with_sane_types` (`:250`)
7. `test_db_free_tickengine_loop_crosses_days_with_counter_growth_and_stable_digests` (`:287`)

```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/unit/test_d89_indefinite.py tests/unit/test_d87_demo_bridge.py \
    tests/unit/test_d88_playback.py -o addopts="" -q -rs
40 passed, 1 skipped in 1.00s
SKIPPED [1] tests/unit/test_d87_demo_bridge.py:727: environment-limited: loopback bind denied by sandbox ([Errno 1] Operation not permitted)

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/unit tests/contract tests/e2e -o addopts="" -q -rs
1990 passed, 1 skipped in 9.87s
```

`make test-fast` with the exported provider keys still fails only at the pre-existing
`tests/unit/test_provider_keys.py::test_settings_defaults_to_no_key` (same environment artefact as
D88; keys unset run above is green).

## A5. `RUN_GUIDE.md` §12 (D89-D5)

`docs/guides/RUN_GUIDE.md`:

- Live-mode paragraph updated: `--ticks 0` default runs until stopped/a guard (`:238-240`).
- New `### Run until you stop (indefinite mode)` (`:243-296`): `--ticks 0` default; the two guards
  and their semantics (`:247-268`), including the wall guard measured from first step covering
  S1+S2 (`:255-258`) and the **S1-only token caveat** (`:259-266`, `:282`), `ticks`/`user_stop`
  and replay `stopped_reason: "replay"` (`:267-268`); the `GET /api/health` field list and sources
  (`:270-283`); the soak measurement table numbers and linear-growth/practical-ceiling paragraph
  (`:285-296`).
- Bridge contract JSON updated with the new health fields (`:367-370`); Known limits adds the
  indefinite-run retention/token-scope note (`:389-390`).

## A6. Scope proof (D89-D1/D7)

`git diff --name-only main...HEAD` after commit: **6 files** —
`docs/engineering/AUDIT_ANSWERS.md` (this evidence), `docs/guides/RUN_GUIDE.md`,
`examples/bridge/server.py`, `tests/unit/test_d87_demo_bridge.py`,
`tests/unit/test_d88_playback.py`, `tests/unit/test_d89_indefinite.py` (new).

Forbidden-path diff vs `main` is empty for `src`, `benchmarks`, `world`, `migrations`,
`scenarios`, `Makefile`, `pyproject.toml`, `uv.lock`, `tools`, `automation`, `.pi`,
`docs/engineering/TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `TECH_DEBT.md`, `README.md`,
`docs/thesis`; `git diff --check` rc=0; no external URLs in the bridge/HTML (D87/D88 tests still
assert that); zero provider arms. Prompt manifest unchanged:
`sha256(d89-manifest.json) = d2c2f51f003586aa8562b10b12d521b1f09155ba70f69302608761695ae5a7e3`
(same as D88 audit). 0 qualifying paths (`src/`, `benchmarks/`, `world/`, `migrations/`,
`scenarios/` untouched) → cleanup-skip eligible per D84-D1. `bash automation/workflow/check-role-scope.sh implementer main`
→ `check-role-scope: OK (implementer, base=main)` (pre-commit; the only diff beyond main is the
six allowed files).

## A7. Green gates

```text
$ make lint
All checks passed!
327 files already formatted

$ make typecheck
Success: no issues found in 115 source files
Success: no issues found in 2 source files

$ make test-prompts
PASS  prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)

$ make audit
audit: 0 fail, 0 warn, 12 info

$ bash automation/workflow/preflight.sh   # pre-commit run; rc=0
preflight: 0 fail, 2 warn
  WARN feature worktree has uncommitted changes       (expected pre-commit; clean after commit)
  WARN 19 headless sandbox network denial(s) recorded in .runtime/sandbox-denials.jsonl  (pre-existing)
```

Fast suite with provider keys unset: `1990 passed, 1 skipped in 9.87s` (rc=0). Integration and
concurrency suites were not re-run: no `src/`, schema, migration, fixture or benchmark file changed
and this gate's scope is examples/tests/docs-only.

## A8. Candidates for the architect’s housekeeping fold (D89-D6)

1. **S1-only token accounting** — `examples/bridge/server.py:155-175,1904-1918`: the demo token
   guard counts S1 reported usage through `create_engine(inference=...)`; System 2 builds its own
   client inside `create_engine` and is excluded (`tokens_counted_scope: "s1"`). A clean S1+S2 count
   needs a `system2`/inference-factory seam in `src/` (future code gate if wanted).
2. **Engine in-memory retention + trace rotation** — measured linear growth (soak: +36 MiB RSS /
   +7.55 MB trace over 420 ticks; per-tick state in `SociusEngine._reports` and
   `TickEngine.tick_decisions`/`tick_degraded_reports`/`tick_player_turns`). A retention/spill or
   trace-rotation policy is a separate `src/` gate (explicitly out of D89).
3. **Mock `SPEAK_TO` target on `scale-20`** — the soak recorded `E_REF_UNKNOWN_NODE` on 410/420
   degraded ticks from `AgentMockInference` targeting `a:agent_0000` on `scenarios/scale-20.json`
   (ticks 0–9 had no active turns). Pre-existing mock/scale-fixture interaction, not a D89 code
   path; candidate for a demo/mock fixture alignment cleanup if the mock soak is reused as evidence.
4. **`--ticks N` now takes the stop path (server stays up serving the trace)** — D89-D2 lists
   `"ticks"` in the typed `stopped_reason`; documented in `RUN_GUIDE.md:267-268`; a deliberate
   additive change from D88's normal-exit-on-N semantics.
