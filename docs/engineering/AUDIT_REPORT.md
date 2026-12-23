# AUDIT_REPORT

Gate: D88
Commit: ff8643fc7d0bf4508dc39c766fcbe03b2a20603c
Verdict: FAIL
Ready for merge: no
Waiver: none
Benchmark: neutral — no re-stamp (examples/docs/tests-only; manifest unchanged, zero provider arms)

> Round 177 — independent feature audit of **D88** (demo playback controls + legibility pass,
> `examples/`-only). Contract read from `main` (`docs/engineering/TASKS.md`: `Gate: D88`,
> `Worktree: .worktrees/d88-playback`, `Branch: feature/d88-playback`,
> `Lifecycle: implementing`, `ImplementerWrite: —`, no `Waiver:` header), resolved with
> `automation/workflow/gate-root.sh --status --require-clean --require-main` → `Gate: D88`,
> `Lifecycle: implementing`, `Branch: feature/d88-playback`, `Worktree:
> /Users/marcinnisio/Repos/socius-engine/.worktrees/d88-playback`, `HEAD: ff8643f`,
> `Contains main: yes`, `Clean: yes` (rc=0). All evidence was read and all commands were run
> from this worktree, not from `main`'s older `AUDIT_REPORT.md`. Feature evidence is
> `docs/engineering/AUDIT_ANSWERS.md` (`Gate: D88`, `Round: D88-R1`, `Status: READY_FOR_AUDIT`).
> Read-only audit: only this report was written and committed on `feature/d88-playback`; no
> source, test, benchmark, world, automation, tool, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`,
> `CLEANUP_ANSWERS.md`, `README.md`, DOCX or thesis file was edited; nothing was merged or pushed.

---

## Verdict
FAIL

Most of D88 is implemented and green in the worktree: live pause/resume/step/stop state machine
and health fields, `feed?tick`, fixture-derived world-at-tick approximation, transport bars and
scrub in both views, town legibility (3-bubble cap, conversation panel, rooms/labels/zoom/transit),
society hover/labels, tests, docs, scope boundary, lint/typecheck/audit/tests. However the
**graph-at-tick** path — the default when Neo4j is reachable, including live and graph-backed
replay — does **not** satisfy D88-D3/D5 in two testable ways:

1. **`/api/society?tick=N` in graph-at-tick mode returns current/final task counts for every N**
   (`examples/bridge/server.py:552`, `:610-616`, `:945`, `:988`). `_graph_snapshot_at` runs
   `_TASKS_QUERY` (`:124-128`), which has no tick predicate and ignores the trace; the
   fixture-derived path does derive counts from `BEGIN_TASK`/`COMPLETE_TASK` rows up to N
   (`:271-326`, `:442`). D88-D3 requires `/api/society?tick=N` to use tasks as above/as of N, and
   A2 claims “as-of task counts”; `RUN_GUIDE.md:277-278` promises “task counts as of N”.
2. **Graph-at-tick transit is not temporal** (`examples/bridge/server.py:106-109`, `:567-581`).
   It reads the current agent node fields `moving_from`/`moving_to`/`arrival_tick`/`travel_ticks`
   without a departure lower bound or history. Those fields are written by `T18_move.cypher:13-15`
   and cleared by `T19_arrive.cypher:18`. For an agent that has already arrived, a historical tick
   inside the journey returns `location_key: null, transit: null` (agent drops to unplaced strip)
   instead of in-transit with progress; conversely a currently moving agent queried before its
   departure tick is marked in transit. D88-D5 requires in-transit agents shown on the route with
   progress when the world-at-tick source can place them (graph-at-tick or fixture-derived).

Both defects are in the normal graph-reachable path and are invisible to the current graph test
because `test_world_at_tick_graph_source_label_is_graph_at_tick`
(`tests/unit/test_d88_playback.py:497`) monkey-patches `_graph_snapshot_at` instead of exercising
it. The gate is therefore not ready for merge.

## Tree audited

| Field | Value |
|---|---|
| Worktree | `/Users/marcinnisio/Repos/socius-engine/.worktrees/d88-playback` (matches `TASKS.md`) |
| Branch | `feature/d88-playback` |
| HEAD (audited) | `ff8643fc7d0bf4508dc39c766fcbe03b2a20603c` (`feat(D88): demo playback controls + legibility pass …`) |
| `main` | `3776991f0a0536010e2a63561d02c893326bf528` (`Contains main: yes`; `git merge-base --is-ancestor main HEAD` rc=0; branch merged `main` at `3776991`) |
| Worktree status | clean at audit start and after all checks (`git status --porcelain` empty) |
| Branch diff vs `main` | 7 files, +4,471/−889: `docs/engineering/AUDIT_ANSWERS.md`, `docs/guides/RUN_GUIDE.md`, `examples/bridge/server.py`, `examples/society/index.html`, `examples/town2d/index.html`, `tests/unit/test_d87_demo_bridge.py`, `tests/unit/test_d88_playback.py` |
| Forbidden-path diff | `src/**`, `benchmarks/**`, `world/**`, `migrations/**`, `scenarios/**`, `Makefile`, `pyproject.toml`, `uv.lock`, `docs/thesis/**`, `README.md`, `docs/engineering/TASKS.md`, `docs/engineering/BACKLOG.md`, `docs/engineering/TECH_DEBT.md` → empty |
| Scope guard | `bash automation/workflow/check-role-scope.sh implementer main` → `check-role-scope: OK (implementer, base=main)` (rc=0); `git diff --check` clean (rc=0) |
| Waiver | none |

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| Contract / worktree resolution | PASS | `automation/workflow/gate-root.sh --status --require-clean --require-main` → `Gate: D88`, `Lifecycle: implementing`, `Branch: feature/d88-playback`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d88-playback`, `HEAD: ff8643f`, `Contains main: yes`, `Clean: yes` (rc=0). Contract read from `main`; evidence read from the worktree. |
| A1 / D88-D2 live control surface | PASS | `examples/bridge/server.py`: loop-owned state fields/`begin_loop`/`_control_event`/`control_state`/`is_stopped` (`:750-825`), health keeps D87 fields and adds `{running, paused, stopped, ticks_completed, ticks_requested}` (`:852-863`), `POST /api/control` validation/replay refusal (`:1042-1099`, handler `:1234-1281`), `_apply_control` (`:1009-1040`) signals the asyncio loop via `run_coroutine_threadsafe`/`_run_on_loop` and `stop` keeps the server up (`:1553-1585`). Tests `test_live_control_pause_step_resume_stop_and_health_fields`, `test_pause_takes_effect_after_in_flight_tick_completes`, `test_control_in_replay_returns_409_replay_mode` pass (see A5). |
| A2 / D88-D3 feed?tick + fixture-derived world/society | PASS (fixture/replay subset) | `GET /api/feed?tick=N` exact row / 404 `tick_not_found` / 400 invalid / 400 with `after` (`examples/bridge/server.py:1169-1207`, `feed_at :869-876`). Fixture fallback `_fixture_snapshot_at_tick` (`:381-443`) replays `MOVE_TO` with `travel_ticks` (in transit at t+1, destination from t+2), labels `world_source: "fixture-derived"`, `world_approximation: true` with trust disclosure (`:654-677`); `_task_counts_from_feed` (`:271-326`) slices `BEGIN_TASK`/`COMPLETE_TASK`; `society(tick)` slices activation/speech/S2 (`:944-985`). Tests `test_feed_tick_returns_exact_row_and_rejects_bad_or_conflicting_query`, `test_world_at_tick_fixture_fallback_move_transit_and_arrival`, `test_society_at_tick_slices_trust_activation_speech_s2_and_tasks` pass. Graph-at-tick defects below. |
| A2 / D88-D3 graph-at-tick tasks as of N | **FAIL** | `_graph_snapshot_at` runs `_TASKS_QUERY` (`examples/bridge/server.py:552`; query `:124-128` has no `$tick`), builds current task counts (`:610-616`), and `society(tick)` returns `dict(snapshot["tasks"])` (`:945`, `:988`). Independent in-memory fake-driver reproduction (no DB/network) with trace `BEGIN_TASK task_0000` at tick 1 and `COMPLETE_TASK SUCCESS` at tick 2, and graph tasks `{open:4, done:1}`: `society(0)`, `society(1)`, `society(2)` all returned `{'open': 4, 'in_progress': 0, 'blocked': 0, 'done': 1, 'failed': 0, 'cancelled': 0, 'total': 5}` with `world_source: graph-at-tick`, `world_approximation: false`; task queries were all `MATCH (t:Entity:Task)` with `{}` parameters. Expected as-of counts: tick 0 open 5 / done 0; tick 1 open 4 / in_progress 1; tick 2 open 4 / done 1 (matches fixture-derived test and `RUN_GUIDE.md:277-278` “uses the task counts as of N”). Existing graph test stubs `_graph_snapshot_at` at `tests/unit/test_d88_playback.py:497`, hiding this. |
| A2 / D88-D5 graph-at-tick transit | **FAIL** | `_AGENTS_AT_TICK_QUERY` returns current agent fields `a.moving_from`, `a.moving_to`, `a.arrival_tick`, `a.travel_ticks` (`examples/bridge/server.py:106-109`), and `_graph_snapshot_at` derives transit from them with only `tick < arrival` (`:567-581`), no departure lower bound and no history. Graph writes set these fields on move (`src/socius_engine/graph/cypher/write/T18_move.cypher:13-15`) and clear them on arrival (`T19_arrive.cypher:18`). Independent in-memory fake-driver reproduction for an already-arrived agent whose historical `LOCATED_IN` is absent at tick 3 (departed 2, arrived 4) returned `world(3)["agents"][0] = {key: agent_0000, location_key: null, transit: null}` with `world_source: graph-at-tick`, `world_approximation: false`; expected transit progress 0.5 on the route. Town then places the agent in the unplaced strip (`examples/town2d/index.html:1520-1545`), not on the route. A currently-in-transit agent queried for a tick before its departure also gets a `transit` object with progress clamped to 0. Existing graph test stubs the method (`:497`), so no test exercises real transit-at-tick. |
| A3 / D88-D5 town legibility | PASS | `examples/town2d/index.html`: `MAX_MAP_BUBBLES = 3` (`:494`), `mapBubbleEntries` caps at 3 (`:1235-1271`), fixed top bubble lane outside clipped plot with per-line ≤40/≤3 lines/ellipsis (`:1587-1628`, `:1927-2005`); conversation panel with thoughts style (`.conv-entry.thought :288`), filters (`:450-454`), auto-scroll/pause-on-hover/unread, click select (`:1286-1356`, `:2433-2510`); rooms + agent grid (`:1412-1568`), `AGENT_SIZE = 16` (`:497`), collision-avoiding short labels (`:1630-1728`), selected ring/dimming (`:1797-1915`); zoom/pan/fit + wheel (`:2210-2258`); transit drawn on route with progress (`:1461-1477`, `:1808-1845`); thoughts excluded from map bubbles (`:1240-1271`). |
| A3 / D88-D6 society legibility | PASS | `examples/society/index.html`: same transport/as-of bar and scrub logic (`:289-323`, `:622-880`); trust graph hover highlight/neighbor dim with stronger incident edges (`:1009-1160`, `:1480-1525`); short labels with collision-avoidance placement (`:434-443`, `:952-1007`, `:1139-1160`); tooltip full node info (`:1166-1188`). |
| A4 / D88-D4 transport + scrub both views | PASS | Both pages contain `#transportBar`, `#modeBadge` (LIVE/PAUSED/STOPPED/REPLAY), `#asOfTick`, live `data-control` pause/resume/step/stop, replay controls First/Prev/tick input+slider/Next/Last/play-pause and 0.5×/1×/2×/4× speeds (`examples/town2d/index.html:402-431`, `examples/society/index.html:289-317`). Live POST `/api/control` (`town2d :1124-1170`, `society :840-880`); scrub requests `/api/feed?tick=`, `/api/world?tick=`, `/api/society?tick=` and never steps engine (`town2d :1042-1080`, `society :751-785`); Stop enters scrub after waiting for `running:false` (`town2d :994-1040`, `society :702-748`). |
| A5 / D88-D7 tests | PASS | `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit/test_d87_demo_bridge.py tests/unit/test_d88_playback.py -q -o addopts="" -p no:cacheprovider -rs` → `30 passed, 1 skipped in 0.84s` (skip = named environment loopback-bind denial `tests/unit/test_d87_demo_bridge.py:705`). New module has 9 tests including `test_feed_tick_returns_exact_row_and_rejects_bad_or_conflicting_query`, `test_world_at_tick_fixture_fallback_move_transit_and_arrival`, `test_society_at_tick_slices_trust_activation_speech_s2_and_tasks`, `test_world_at_tick_graph_source_label_is_graph_at_tick`, `test_live_control_pause_step_resume_stop_and_health_fields`, `test_pause_takes_effect_after_in_flight_tick_completes`, `test_control_in_replay_returns_409_replay_mode`, `test_html_transport_markers_legibility_markers_and_no_external_urls`, `test_html_inline_scripts_pass_node_check`. Full fast suite: `1980 passed, 1 skipped in 9.34s`. Test gap: graph snapshot test stubs `_graph_snapshot_at` (`:497`), so neither graph task slicing nor graph transit-at-tick is tested. |
| A6 / D88-D1 scope proof | PASS | `git diff --name-only main...HEAD` = the 7 allowed files above; forbidden-path diff count 0; `docs/engineering/TECH_DEBT.md` untouched; no dependency/lockfile change; no `http://`/`https://`/`cdn` in either page; manifest `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python tools/prompt_manifest.py manifest --s2 --out /tmp/d88-audit-manifest.json` → sha256 `d2c2f51f003586aa8562b10b12d521b1f09155ba70f69302608761695ae5a7e3` unchanged; zero provider arms; owner screenshot not in diff/worktree; 0 qualifying paths so cleanup-D88 is skip-eligible per D84-D1. |
| A7 / green gates | PASS | `make audit` → `audit: 0 fail, 0 warn, 12 info` (rc=0; `dead-ref 1552 …`, `gate-status … 121 closed gates`); `make lint` → `All checks passed!`, `326 files already formatted`; `make typecheck` → `Success: no issues found in 115 source files` and `Success: no issues found in 2 source files`; `make test-prompts` → `PASS prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)`; `bash automation/workflow/preflight.sh` → `preflight: 0 fail, 1 warn` (pre-existing headless sandbox network-denial warning). Integration/concurrency not run: diff is examples/docs/tests-only with no `src/`, graph, migration or fixture change (D87 pattern). |
| A8 / D88-D8 docs + candidates | PASS | `docs/guides/RUN_GUIDE.md` §12 adds playback controls, as-of semantics, fixture-derived approximation/`world_approximation`, Stop-scrub, replay mode and updated JSON contract (`:243-340`). `AUDIT_ANSWERS.md` A8 lists four TD candidates + D88-a parked (not implemented). Note: `RUN_GUIDE.md:277-278` “task counts as of N” is contradicted by the graph-at-tick blocker above; the doc statement is correct as contract, the backend must match it. |

## Blockers

1. **Graph-at-tick `/api/society?tick=N` tasks are not as-of N** — `examples/bridge/server.py:552`
   (`_TASKS_QUERY`, `:124-128`), `:610-616`, `:945`, `:988`. For every historical `N`, the response
   returns the current graph task counts; feed-derived counts are only used in fixture fallback
   (`:442`). Independent reproduction returned final `{open:4, done:1}` at ticks 0, 1 and 2. This
   violates D88-D3 (“`/api/society?tick=N` … tasks as above”), the definition of done, and
   A2/RUN_GUIDE's “task counts as of N” claim.

2. **Graph-at-tick in-transit state is not temporal** — `examples/bridge/server.py:106-109`,
   `:567-581`. Transit is derived from current agent-node movement fields that `T18_move` sets and
   `T19_arrive` clears, with no departure lower bound. Independent reproduction for an
   already-arrived agent at a historical mid-journey tick returned `location_key: null`,
   `transit: null` under `world_source: "graph-at-tick"` instead of the agent on the route with
   progress; a currently moving agent queried before departure is wrongly shown in transit. This
   violates D88-D5 (“In-transit agents shown on the route with progress when the world-at-tick
   source can place them (graph-at-tick or fixture-derived), rather than teleporting”).

3. **Test gap hides both defects** — `tests/unit/test_d88_playback.py:450-508` replaces
   `_graph_snapshot_at` with a monkey-patched snapshot and never exercises the real graph-at-tick
   queries or multi-tick graph task/transit behaviour.

## Required remediation for this gate

1. Make graph-at-tick task counts genuinely as-of `N` in `/api/society?tick=N`: derive them from
   the trace's `BEGIN_TASK`/`COMPLETE_TASK` rows up to `N` (`_task_counts_from_feed`, as the
   contract describes under “tasks as above”), or otherwise query a genuinely temporal task
   history; do not return current `_TASKS_QUERY` counts for historical ticks.
2. Make graph-at-tick transit as-of `N`: reconstruct historical journeys (e.g., from movement
   events / departure-arrival tick ranges) or otherwise ensure `transit` is present only when
   `departure_tick <= N < arrival_tick` and absent before departure/after arrival; do not use
   current `moving_*` fields without temporal bounds.
3. Add tests that exercise the real graph-at-tick path (fake driver or equivalent, no DB) across
   multiple ticks: (a) task counts change from open → in_progress → done at ticks 0/1/2 in
   `society?tick=N`, (b) an agent in transit at a historical tick (including after the graph
   currently shows it arrived) is reported on the route with correct progress, and not reported
   in transit before departure. Keep the existing fixture-derived and D87 tests green.
4. Re-run `make test-fast`, `make audit`, `make lint`, `make typecheck`, `make test-prompts`,
   `preflight.sh`, then request a fresh audit round.

Only `docs/engineering/AUDIT_REPORT.md` was written and committed on `feature/d88-playback`; no
source, test, benchmark, world, automation, tool, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`,
`AUDIT_ANSWERS.md`, `README.md`, DOCX or thesis file was edited by the auditor, and nothing was
merged or pushed.
