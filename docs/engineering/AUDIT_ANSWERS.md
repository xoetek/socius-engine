# AUDIT_ANSWERS

Gate: D88
Round: D88-R2
Status: READY_FOR_AUDIT

Implementer gate: D88 (demo playback controls + legibility pass — `examples/`-only, no `src/`
change). Branch: `feature/d88-playback` (worktree `.worktrees/d88-playback`). Contract: `main`
(`TASKS.md`, baseline `79d2414`). Current `main` (`3776991`) is an ancestor of the branch tip; the
branch was merged with `git merge main` → `Already up to date.` before the final test run. The role
sandbox denyWrites `docs/engineering/BACKLOG.md`, so the worktree copy is index-marked
`skip-worktree` and carries `main`'s exact BACKLOG blob (zero diff vs `main`:
`git diff --name-only main...HEAD -- docs/engineering/BACKLOG.md` is empty); `git status
--porcelain` is clean at the committed tree and `main` is an ancestor of `HEAD`.

Gate feature firing counts (recorded sample; zero is a negative result):

- **D88 unit tests: 12 passed / 0 skipped** in `tests/unit/test_d88_playback.py` (`node --check`
  ran on both extracted scripts, rc=0). **D87 bridge regression: 21 passed / 1 named environment
  skip** (unchanged count; loopback bind denied by the role sandbox), **33 passed, 1 skipped**
  combined. Full fast suite: **1983 passed, 1 skipped** (was 1980, +3 graph-at-tick tests).
- **Live control state machine fired** in the fake-engine live-loop tests: `pause` 1, `step` 1,
  `resume` 1, `stop` 1; `step` while running → 409 `not_paused`; invalid actions → 400
  `bad_action`; control in replay → 409 `replay_mode`; post-stop `/api/say` and `/api/act` → 409
  `stopped`.
- **Scrub/world-at-tick fired**: `/api/feed?tick=N` exact rows for ticks 0/1/2, 404
  `tick_not_found`, 400 for invalid/conflicting queries; fixture-derived world at ticks 0/1/2;
  **graph-at-tick** (real `_graph_snapshot_at` over an in-memory fake Neo4j driver, no DB/network)
  fired for tasks at ticks 0/1/2 (`open 5 → open 4 / in_progress 1 → open 4 / done 1`, no
  `_TASKS_QUERY` on tick queries) and for temporal transit at ticks 0/1/2/3/4/5 (history gap
  `2..4` and current journey `4..6`, trace `MOVE_TO` fallback `2..4`).
- **Provider arms: 0** (negative result per D88-D1 — `examples/`/tests/docs-only, no provider pair,
  no `src/` change; manifest hash unchanged at
  `d2c2f51f003586aa8562b10b12d521b1f09155ba70f69302608761695ae5a7e3`).

Subagents used:
- **D88-R1:** `impl-tooling` (`agentScope="both"`, `confirmProjectAgents=false`; authored
  `examples/town2d/index.html`, `examples/society/index.html`).
- **D88-R2:** `impl-tooling` (`agentScope="both"`, `confirmProjectAgents=false`; scoped purely to
  `examples/bridge/server.py`: graph-at-tick as-of tasks + temporal transit). The lead reviewed the
  diff, authored `tests/unit/test_d88_playback.py` (fake driver + 3 new/rewritten graph-at-tick
  tests), updated `docs/guides/RUN_GUIDE.md` §12 and this file, and ran all commands.

## D88-R2 remediation (Round 177 FAIL → fixed)

Audit blockers and the exact fixes (all in `examples/bridge/server.py`, tests in
`tests/unit/test_d88_playback.py`, no `src/`/docs-contract change):

1. **Blocker 1 — graph-at-tick `/api/society?tick=N` tasks were current, not as-of N.**
   - `_graph_snapshot_at` (`examples/bridge/server.py:673-780`) no longer runs `_TASKS_QUERY`
     (`:132-136`) and no longer builds task counts; `_TASKS_QUERY` remains only in the non-tick
     `_graph_snapshot` (`:606-671`) path.
   - `get_at` (`:811-843`) now sets `snapshot["tasks"] = _task_counts_from_feed(self._fixture,
     reports, tick)` (`:826`) for **both** `graph-at-tick` and `fixture-derived`; the helper
     (`:279-330`) replays `BEGIN_TASK`/`COMPLETE_TASK` rows up to N.
   - Test: `test_graph_at_tick_society_tasks_are_as_of_tick`
     (`tests/unit/test_d88_playback.py:624`) drives the real queries over `_FakeGraphDriver`
     (`:351`) with current graph tasks `{open: 4, done: 1}` and a trace with `BEGIN_TASK
     task_0000` at tick 1 / `COMPLETE_TASK SUCCESS` at tick 2; asserts `society(0/1/2)["tasks"]`
     = open 5 / open 4+in_progress 1 / open 4+done 1, `world_source: "graph-at-tick"`,
     `world_approximation: false`, no `_TASKS_QUERY` issued for tick requests, and omitted-tick
     `society()` still returns current graph tasks (`_TASKS_QUERY` issued).

2. **Blocker 2 — graph-at-tick transit was not temporal.**
   - New read-only `_AGENT_LOCATION_HISTORY_QUERY` (`examples/bridge/server.py:121-130`) returns
     each agent's temporal `LOCATED_IN` edges (`from_tick = coalesce(valid_from_tick, 0)`,
     `to_tick = valid_to_tick`), run in the same session (`:697`).
   - `_journey_windows_by_agent` (`:455-511`) builds journey windows from consecutive edges:
     previous `to_tick` = departure D, next `from_tick` = arrival A, `A > D` → window `D..A`.
     `_current_journey_window` (`:514-537`) adds the current move window only when `moving_to` is
     set and `travel_ticks > 0` (`departure = arrival_tick - travel_ticks`, so no in-transit
     before departure). `_window_at_tick` (`:540-545`) selects only windows with `departure_tick
     <= tick < arrival_tick`.
   - `_graph_snapshot_at` (`:673-780`) emits `transit` **only** when the as-of-tick `location_key
     is None` and a window contains `tick` (`:725-754`); `progress = round(clamp((tick -
     departure) / travel), 4)` in the unchanged transit dict shape. When the graph history lacks
     an edge and `reports` is supplied, a MOVE_TO replay (`_trace_movement_at_tick`, `:389-452`,
     shared with the fixture path) fills transit for unplaced agents (`:761-777`).
   - Fixture-derived behaviour is byte-for-byte unchanged: `_fixture_snapshot_at_tick`
     (`:548-577`) delegates to the same `_trace_movement_at_tick` with the fixture initial
     locations; all D87/R1 fixture tests stay green.
   - Tests: `test_graph_at_tick_transit_is_temporal` (`tests/unit/test_d88_playback.py:674`)
     asserts an already-arrived agent (graph currently at `loc_b`, history edges `loc_a 0..2` and
     `loc_b 4..None`, moving fields cleared) is in transit at tick 3 with `progress: 0.5`
     (`departure 2, arrival 4`), placed at `loc_a` with `transit: None` at tick 1 and at `loc_b`
     with `transit: None` at tick 4, and a currently moving agent (`arrival 6, travel 2`) is
     **not** in transit at ticks 0/3 (before departure 4) but is in transit at tick 5
     (`progress 0.5`) and tick 4 (`progress 0.0`).
     `test_graph_at_tick_transit_falls_back_to_trace_move_history`
     (`tests/unit/test_d88_playback.py:746`) covers a graph history with only the destination
     edge plus a trace `MOVE_TO` at tick 2 (`travel_ticks=2`): transit is absent at tick 1,
     progress 0.0 at tick 2, 0.5 at tick 3, and the agent is placed at `loc_0001` with no transit
     at tick 4.

3. **Blocker 3 — test gap hid both defects.**
   - The `_graph_snapshot_at` monkey-patch stub was removed. `test_world_at_tick_graph_source_label_is_graph_at_tick`
     (`tests/unit/test_d88_playback.py:594`) now exercises the real graph-at-tick queries over the
     in-memory fake driver (`_FakeGraphDriver` `:351`, session `:319`, injection helper
     `_replay_with_graph` `:446`), plus the two tests above across multiple ticks. No DB, no
     network, no LLM.
   - Docs refreshed to match the contract implementation: `docs/guides/RUN_GUIDE.md:266-288`
     (graph-at-tick temporal transit + trace fallback; feed-derived task counts for both sources;
     omitted-tick keeps current graph tasks) and `:344-350` (transit window wording).

## A1. Bridge control endpoint + loop state machine (D88-D2)

`examples/bridge/server.py`:

- Loop-owned control state: `begin_loop` (`:953`), `_control_event` (`:963`), `control_state`
  (`:968`), `is_stopped` (`:978`); `health` keeps its D87 fields and adds `{running, paused,
  stopped, ticks_completed, ticks_requested}` (`:1010-1018`).
- `POST /api/control`: `do_POST` (`:1394-1445`) rejects replay with `409 replay_mode`
  (`:1405-1408`) and post-stop non-control posts with `409 stopped` (`:1410-1414`), then
  dispatches to `DemoBridge.control` (`:1200-1216`) → `_apply_control` via `_run_on_loop`
  (`:1160-1165`, `asyncio.run_coroutine_threadsafe`). Invalid action → `400 bad_action`
  (`:1209-1214`); `step` while running → `409 not_paused` (`:1180-1185`); after stop, non-`stop`
  controls → `409 stopped` (`:1170-1176`).
- `_apply_control` (`:1167-1198`) sets/clears the loop-owned pause, one-tick step budget and stop
  flag and wakes the wait event; a tick is never aborted mid-commit.
- `run_stepping_loop` (`:1584-1647`) waits on an `asyncio.Event` while paused (no busy-wait),
  consumes one budget per `step`, updates `ticks_requested`/`ticks_completed`, exits on `stop`
  after the in-flight tick and sets `running=False`. `_run_live_async` (`:1650-1732`) keeps the
  HTTP server up after Stop serving the recorded trace until interrupted.
- Post-stop refusals in `do_POST` (`:1410-1414`), `say` (`:1224-1228`) and `act`
  (`:1251-1255`) return `409 {"error": "stopped"}`.
- Tests: `test_live_control_pause_step_resume_stop_and_health_fields`
  (`tests/unit/test_d88_playback.py:897`), `test_pause_takes_effect_after_in_flight_tick_completes`
  (`:1025`), `test_control_in_replay_returns_409_replay_mode` (`:1051`).

## A2. Feed/world/society at tick + source labels + approximation disclosure (D88-D3)

`examples/bridge/server.py`:

- `GET /api/feed?tick=N`: handler branch (`:1327-1365`) rejects `tick` with `after` (`400`),
  validates integer `tick >= 0` (`400`), returns `{row: ...}` for exactly N via `feed_at`
  (`:1027-1033`), and `404 tick_not_found` when absent (`:1349`). Existing `after`/`limit` cursor
  path unchanged (`:1362-1365`).
- `GET /api/world?tick=N` and `GET /api/society?tick=N`: handler branch (`:1366-1382`) parses and
  validates `tick` (`400` invalid); omitting `tick` keeps the D87 behaviour/shape
  (`world_source: "graph"` or `"fixture"`, no `world_approximation`).
- Temporal graph queries `_AGENTS_AT_TICK_QUERY` (`:102-112`) / `_KNOWS_AT_TICK_QUERY`
  (`:113-120`) use `coalesce(valid_from_tick, 0) <= $tick AND (valid_to_tick IS NULL OR
  valid_to_tick > $tick)`; `_AGENT_LOCATION_HISTORY_QUERY` (`:121-130`) supplies the temporal
  `LOCATED_IN` history; `_graph_snapshot_at` (`:673-780`) and `get_at` (`:811-843`) label
  `world_source: "graph-at-tick"`, `world_approximation: false`. Transit is emitted only when the
  agent is unplaced at N and `departure_tick <= N < arrival_tick`, from history gaps + current
  journey window + trace MOVE_TO fallback (`:725-777`).
- Fixture-derived fallback: `_fixture_snapshot_at_tick` (`:548-577`) starts from fixture
  `LOCATED_IN`/`KNOWS`, replays each `MOVE_TO` with the route's `travel_ticks` via
  `_trace_movement_at_tick` (`:389-452`), and `_task_counts_from_feed` (`:279-330`) derives task
  counts from `BEGIN_TASK`/`COMPLETE_TASK` rows up to N. `get_at` labels `world_source:
  "fixture-derived"`, `world_approximation: true`, and adds `world_approximation_detail`
  disclosing that trust stays at fixture values because S2 deltas are not in the trace
  (`:827-839`).
- `world(tick)` (`:1070-1095`) and `society(tick)` (`:1097-1150`): society uses the same trust
  source rule, slices speech counts, activation (`active_per_tick` + `routine`) and the S2
  timeline to ticks `<= N`, and uses the as-of task counts set in `get_at` (`:826`).
- Tests: `test_feed_tick_returns_exact_row_and_rejects_bad_or_conflicting_query` (`:475`),
  `test_world_at_tick_fixture_fallback_move_transit_and_arrival` (`:513`),
  `test_society_at_tick_slices_trust_activation_speech_s2_and_tasks` (`:553`),
  `test_world_at_tick_graph_source_label_is_graph_at_tick` (`:594`),
  `test_graph_at_tick_society_tasks_are_as_of_tick` (`:624`),
  `test_graph_at_tick_transit_is_temporal` (`:674`),
  `test_graph_at_tick_transit_falls_back_to_trace_move_history` (`:746`).

## A3. Town 2D legibility pass mapped to the screenshot failures + society legibility (D88-D5/D6)

`examples/town2d/index.html` (unchanged since D88-R1):

- **Bubbles never accumulate / screenshot pile-up:** literal `var MAX_MAP_BUBBLES = 3;` (`:494`);
  `mapBubbleEntries` slices to `MAX_MAP_BUBBLES` (`:1235-1271`); `drawBubbleLane` (`:1927-2005`)
  reserves a fixed top lane outside the clipped/zoomed room plot, draws at most 3 boxes side by
  side (never overlapping each other, rooms or agent labels), wraps/truncates to ≤40 chars/line and
  ≤3 lines with ellipsis (`fitBubbleLines`, `:1580-1628`); full text lives in the panel.
- **Conversation panel as reading surface:** `conversationPanel` / `conversationList` DOM
  (`:448-461`), chronological entries with tick, speaker → target, full text and italic/dim thought
  entries (`collectEntries` `:1160-1225`, `updateConversation` `:1286-1356`), filter chips All /
  Selected agent / Dialogue only / Thoughts only (`:451-454`), auto-scroll with pause-on-hover,
  unread counter (`:2110-2180`), click-a-line selects the actor. Thoughts (`rationale`) are never
  passed to `mapBubbleEntries`.
- **Rooms visible/labelled, no jams, labels collision-avoided:** `computeMapModel` (`:1412-1558`)
  builds bounded room rects from the layout with a reserved title band and places agents on a
  padded non-overlapping grid inside each zone (`gridSlots`), with `AGENT_SIZE = 16` (≥14 px);
  `drawRooms` (`:1766-1795`) draws outline + title + region; `placeAgentLabels` (`:1630-1728`)
  uses always-on first-word short names with candidate positions and rect collision avoidance
  against room titles, agent squares and prior labels; full name in `agentTooltip` (`:2100-2155`)
  and selected panel; selected agent gets a ring and others are dimmed (`:1855-1870`).
- **Zoom/pan/fit:** `+`/`−`/`fit` buttons (`:436-439`) and wheel zoom/pan handlers
  (`:2210-2310`); camera transform applied to plot drawing and inverse-mapped for hit testing;
  dark-theme contrast with minimum 11 px fonts.
- **In-transit agents:** `computeMapModel` places agents with `transit.from/to/progress` on the
  route between room centers (`:1475-1495`) and `drawAgents` draws the route highlight and progress
  bar (`:1798-1825`), rather than teleporting them into a room.
- Preserved D87 features: say/act with receipts, agent details, agent list, S2 ticker, tick/day,
  movement arrows, cognitive markers, degraded marker, world-unavailable banner.

`examples/society/index.html` (unchanged since D88-R1):

- Same transport/badge/as-of-tick bar and scrub logic (`:289-323`, `:702-880`).
- Trust graph hover highlighting: `hoverNode` set on mousemove with tooltip (`:1480-1525`),
  `drawTrustGraph` (`:1009-1160`) dims unrelated nodes/edges and redraws incident edges
  thicker/brighter with stronger opacity/weight; short labels with collision avoidance via
  `placeGraphLabels` (`:952-1007`) and full name/key/role tooltip; no overlapping labels;
  readable 11 px minimum text. Stats, task bar, speech chart, activation histogram and S2 timeline
  all render from as-of-tick responses in scrub mode.

Tests: `test_html_transport_markers_legibility_markers_and_no_external_urls`
(`tests/unit/test_d88_playback.py:1074`) asserts the markers, `MAX_MAP_BUBBLES` ≤ 3, and zero
`http://`/`https://`/`cdn` substrings in both pages.

## A4. Transport bar + scrub in both views (D88-D4)

- Both pages contain `#transportBar`, `#modeBadge` (LIVE | PAUSED | STOPPED | REPLAY),
  `#asOfTick` (`as of tick ...`), live `⏸ Pause` / `▶ Resume` / `⏭ Step` / `⏹ Stop` buttons with
  `data-control` markers, and replay/stopped `⏮ First` / `◀ Prev` / numeric tick field + range
  slider / `Next ▶` / `Last ⏭` / play-pause / `0.5×`, `1×`, `2×`, `4×` speed select
  (`examples/town2d/index.html:402-431`, `examples/society/index.html:289-317`).
- Live controls POST `/api/control` (`town2d/index.html:1124-1170`,
  `society/index.html:840-880`); errors (409/400) are shown in the transport status line.
- Replay/stopped scrub renders `?tick=N` on feed + world + society
  (`requestScrubTick`: `town2d/index.html:1042-1080`, `society/index.html:751-785`) and never POSTs
  control or steps the engine; playback advances the viewed tick at the selected speed
  (`playbackTimer`: `town2d/index.html:1086-1122`, `society/index.html:790-817`). On health
  `stopped: true` both pages wait for `running: false` (so the in-flight final tick is recorded)
  then load the live trace by cursor paging and continue in scrub mode without reload
  (`enterScrubMode`: `town2d/index.html:994-1040`, `society/index.html:702-748`).
- Replay starts in scrub mode with the trace loaded via cursor paging and badge REPLAY.

## A5. Tests (D88-D7)

Module `tests/unit/test_d88_playback.py` (no DB, no network, no LLM): 12 tests, all passing.
The D87 health assertions were extended for the new required health fields (same 22 collected / 21
passed / 1 environment skip).

Commands and outputs (`D88-R2`):

```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/unit/test_d87_demo_bridge.py tests/unit/test_d88_playback.py -q -o addopts="" -p no:cacheprovider -rs
33 passed, 1 skipped in 0.82s
SKIPPED [1] tests/unit/test_d87_demo_bridge.py:705: environment-limited: loopback bind denied by sandbox ([Errno 1] Operation not permitted)

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider -rs
1983 passed, 1 skipped in 9.16s
```

Tests by name: `test_feed_tick_returns_exact_row_and_rejects_bad_or_conflicting_query`,
`test_world_at_tick_fixture_fallback_move_transit_and_arrival`,
`test_society_at_tick_slices_trust_activation_speech_s2_and_tasks`,
`test_world_at_tick_graph_source_label_is_graph_at_tick`,
`test_graph_at_tick_society_tasks_are_as_of_tick`, `test_graph_at_tick_transit_is_temporal`,
`test_graph_at_tick_transit_falls_back_to_trace_move_history`,
`test_live_control_pause_step_resume_stop_and_health_fields`,
`test_pause_takes_effect_after_in_flight_tick_completes`,
`test_control_in_replay_returns_409_replay_mode`,
`test_html_transport_markers_legibility_markers_and_no_external_urls`,
`test_html_inline_scripts_pass_node_check` (runs `node --check` on both extracted scripts).

## A6. Scope proof (D88-D1)

`git diff --name-only main...HEAD` at the committed tree:

```text
docs/engineering/AUDIT_ANSWERS.md
docs/engineering/AUDIT_REPORT.md   # auditor's Round 177 commit c677ddf
docs/guides/RUN_GUIDE.md
examples/bridge/server.py
examples/society/index.html
examples/town2d/index.html
tests/unit/test_d87_demo_bridge.py
tests/unit/test_d88_playback.py
```

`git diff --name-only main...HEAD -- src benchmarks world migrations scenarios Makefile
pyproject.toml uv.lock docs/thesis docs/engineering/TASKS.md docs/engineering/BACKLOG.md
docs/engineering/TECH_DEBT.md README.md` → empty. `TECH_DEBT.md` untouched (candidates below).
No dependency/lockfile change; no external URLs in either page. Manifest unchanged:
`.venv/bin/python tools/prompt_manifest.py manifest --s2 --out /tmp/d88-r2-manifest.json` → sha256
`d2c2f51f003586aa8562b10b12d521b1f09155ba70f69302608761695ae5a7e3`. Zero provider arms. The
owner's untracked screenshot is not in the diff or worktree status. Note: `git diff --name-only
main...HEAD` also lists `docs/engineering/AUDIT_REPORT.md` — that is the auditor's own Round 177
commit `c677ddf`, not touched by the implementer (the R2 commit `de7ff16` touches only the 4
files listed under D88-R2). Because of that auditor commit, `bash
automation/workflow/check-role-scope.sh implementer main` reports only
`docs/engineering/AUDIT_REPORT.md`; the implementer's own delta is in scope. Under D84-D1 there
are 0 qualifying paths (`src/`, `benchmarks/`, `world/`, `migrations/`, `scenarios/` untouched),
so cleanup-D88 is skip-eligible.

## A7. Green gates (D88 pins)

```text
$ make lint
All checks passed!
326 files already formatted

$ make typecheck
Success: no issues found in 115 source files
Success: no issues found in 2 source files

$ make test-prompts
PASS  prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)

$ make audit
audit: 0 fail, 0 warn, 12 info
INFO dead-ref           1552 path-like tokens checked in 31 docs; 26 allowlisted/historical
INFO gate-status        README gate-status block matches 121 closed gates README.md

$ bash automation/workflow/preflight.sh
preflight: 0 fail, 1 warn   (after commit; 2 warn while uncommitted: + "feature worktree has uncommitted changes")
WARN 19 headless sandbox network denial(s) recorded in .runtime/sandbox-denials.jsonl
```

`make test-fast` rc=0 (`1983 passed, 1 skipped` with `-o addopts=""` as above). The preflight
warning is the pre-existing recorded headless sandbox network denials. `git diff --check` clean.

## A8. Candidates for the architect's housekeeping fold (TECH_DEBT untouched)

- **TD candidate — demo scrub loads full trace client-side:** `enterScrubMode`/`loadTraceRows` in
  both views pages through up to 1000 × 100 rows into `rowsByTick` so the slider has a full range;
  fine for demo traces, but long 80/200-tick traces with large command payloads would benefit from
  a bounded/server-side range endpoint. (Demo-only, `examples/`-only.)
- **TD candidate — fixture-derived world approximation limits:** `world?tick=N` without a graph
  approximates only fixture `LOCATED_IN`/`KNOWS`, sequential `MOVE_TO` commands and
  `BEGIN_TASK`/`COMPLETE_TASK` counts; task creations/outcome `PARTIAL` and S2 relationship deltas
  are not in the trace (disclosed via `world_approximation_detail` and RUN_GUIDE §12). If
  replay-time exactness becomes required, the trace would need location/relationship records.
- **TD candidate — duplicated transport/scrub JS across the two single-file demo views:** the
  D88 transport state machine/playback loop is intentionally duplicated in `town2d/index.html`
  and `society/index.html` to keep each page single-file and dependency-free; if more demo views
  are added, extract a shared inline script.
- **TD candidate — live-loop stop keeps the engine context open while the server serves the
  trace:** `_run_live_async` awaits an uninterruptible `asyncio.Event()` after Stop so the server
  stays up; unit tests cover the loop exiting + server answering in-process, not a real
  process/KeyboardInterrupt shutdown against Neo4j.
- **TD candidate — graph-at-tick task counts are feed-derived, not graph-temporal:** `/api/society?tick=N`
  counts come from `BEGIN_TASK`/`COMPLETE_TASK` rows in the trace (contract D88-D3) while the
  graph's `Task` nodes have no temporal status history; a task created/updated outside those rows
  would need either a feed row or an engine-side task history. (No contract change here.)
- **TD candidate — `T19_arrive` does not refresh `valid_from_tick` on a revisited `LOCATED_IN`
  edge** (`src/socius_engine/graph/cypher/write/T19_arrive.cypher`, `ON MATCH SET` only bumps
  version and clears `valid_to_tick`): a graph-at-tick query for a revisited location can see the
  old `valid_from_tick` and overlapping edges. Pre-existing `src/` quirk outside D88's
  `examples/`-only boundary; demo transit window reconstruction tolerates it but a future
  graph-temporal gate should fix the write.
- **D88-a** remains parked in `BACKLOG.md` as recorded (live rewind-and-continue via D55
  `save_session`/`rewind`); not implemented.
