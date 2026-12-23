# AUDIT_ANSWERS

Gate: D88
Round: D88-R1
Status: READY_FOR_AUDIT

Implementer gate: D88 (demo playback controls + legibility pass — `examples/`-only, no `src/`
change). Branch: `feature/d88-playback` (worktree `.worktrees/d88-playback`). Contract: `main`
(`TASKS.md`, baseline `79d2414`). Current `main` was merged into the branch before the final test
run: the gate merge commit has parents `249010e` (branch tip) and `3776991` (`main`, which only
parked D89 in architect-owned `docs/engineering/BACKLOG.md`). The role sandbox denyWrites
`docs/engineering/BACKLOG.md` (`Operation not permitted` on checkout), so the merge tree carries
`main`'s exact BACKLOG blob (zero diff vs `main`: `git diff --name-only main...HEAD --
docs/engineering/BACKLOG.md` is empty) and the worktree copy is index-marked `skip-worktree`;
`git status --porcelain` is clean and `main` is an ancestor of `HEAD`.

Subagents used: `impl-tooling` (`agentScope="both"`, `confirmProjectAgents=false`, one dispatch;
authored `examples/town2d/index.html` and `examples/society/index.html`). The lead authored
`examples/bridge/server.py`, `tests/unit/test_d88_playback.py`, the D87 health-assertion update,
the `docs/guides/RUN_GUIDE.md` §12 update and this file, reviewed both HTML files and the whole
diff, and ran all commands.

Gate feature firing counts (recorded sample; zero is a negative result):

- **New D88 tests: 9 passed / 0 skipped** in `tests/unit/test_d88_playback.py` (`node --check` ran
  on both extracted scripts, rc=0). **D87 bridge regression: 21 passed / 1 named environment
  skip** (unchanged count; loopback bind still denied by the Seatbelt role sandbox), **30 passed,
  1 skipped** combined.
- **Live control state machine fired** in the fake-engine live-loop tests: `pause` 1,
  `step` 1, `resume` 1, `stop` 1; `step` while running → 409 `not_paused`; invalid actions →
  400 `bad_action`; control in replay → 409 `replay_mode`; post-stop `/api/say` and `/api/act` →
  409 `stopped`. The in-flight test blocked tick 1, paused, released it, and observed exactly one
  completed tick before the loop stayed paused.
- **Scrub/world-at-tick fired**: `/api/feed?tick=N` exact rows for ticks 0/1/2, 404
  `tick_not_found` for tick 99, 400 for invalid/conflicting queries; fixture-derived world at tick
  0/1 in transit and tick 2 at destination, `world_approximation: true`, `world_source:
  "fixture-derived"`; graph stub labelled `graph-at-tick` / `world_approximation: false`;
  `/api/society?tick=1,2,0` sliced activation/speech/S2/tasks.
- **Provider arms: 0** (negative result per D88-D1 — `examples/`/tests/docs-only, no provider
  pair, no `src/` change; manifest hash unchanged at
  `d2c2f51f003586aa8562b10b12d521b1f09155ba70f69302608761695ae5a7e3`).

## A1. Bridge control endpoint + loop state machine (D88-D2)

`examples/bridge/server.py`:

- Loop-owned control state: `begin_loop` (`:795`), `_control_event` (`:805`),
  `control_state` (`:810`), `is_stopped` (`:820`); `health` keeps its D87 fields and adds
  `{running, paused, stopped, ticks_completed, ticks_requested}` (`:852-863`).
- `POST /api/control` handler path (`do_POST`, `:1240-1276`) dispatches to `DemoBridge.control`
  (`:1042-1063`), which validates `{"action": "pause"|"resume"|"step"|"stop"}` (invalid/non-string
  → `400 bad_action`) and schedules `_apply_control` on the asyncio loop through
  `_run_on_loop` (`asyncio.run_coroutine_threadsafe`; HTTP thread only signals, the loop owns the
  state machine). Replay mode returns `409 replay_mode` before body parsing.
- `_apply_control` (`:1009-1039`): `pause` sets `paused=True` and wakes the wait event (takes
  effect after the in-flight tick returns, never aborts mid-commit); `resume` clears `paused` and
  wakes; `step` returns `409 not_paused` while running, otherwise sets a one-tick budget; `stop`
  sets `stopped=True` and wakes; after stop, non-`stop` controls return `409 stopped`.
- `run_stepping_loop` (`:1426-1513`): awaits an `asyncio.Event` while paused with no step budget
  (no busy-wait); consumes one budget per `step` then returns to paused; increments
  `ticks_requested` before and `ticks_completed` after `engine.step`; on `stop` exits after the
  current tick and sets `running=False`. `_run_live_async` (`:1553-1570`) keeps the HTTP server up
  after a control Stop serving the recorded trace until interrupted; `--ticks` keeps the old
  shutdown behaviour.
- Post-stop refusals: `do_POST` returns `409 {"error":"stopped"}` for `/api/say` and `/api/act`
  (`:1252-1258`), with the same guard in `say` (`:1066`) and `act` (`:1093`).
- Tests: `test_live_control_pause_step_resume_stop_and_health_fields`
  (`tests/unit/test_d88_playback.py:610`), `test_pause_takes_effect_after_in_flight_tick_completes`
  (`:738`), `test_control_in_replay_returns_409_replay_mode` (`:764`).

## A2. Feed/world/society at tick + source labels + approximation disclosure (D88-D3)

`examples/bridge/server.py`:

- `GET /api/feed?tick=N`: handler branch (`:1169-1198`) rejects `tick` with `after` (`400`),
  validates integer `tick >= 0` (`400`), returns `{row: ...}` for exactly N via `feed_at`
  (`:869-876`), and `404 tick_not_found` when absent. Existing `after`/`limit` cursor path
  unchanged (`:1199-1207`).
- `GET /api/world?tick=N` and `GET /api/society?tick=N`: handler branch (`:1208-1222`) parses and
  validates `tick`; omitting `tick` keeps the D87 behaviour/shape (`world_source: "graph"` or
  `"fixture"`, no `world_approximation`).
- Temporal graph queries `_AGENTS_AT_TICK_QUERY` / `_KNOWS_AT_TICK_QUERY` (`:101-120`) use
  `coalesce(valid_from_tick, 0) <= $tick AND (valid_to_tick IS NULL OR valid_to_tick > $tick)`;
  `_graph_snapshot_at` (`:542+`) and `get_at` (`:654-683`) label `world_source: "graph-at-tick"`
  and `world_approximation: false`, including in-transit `transit` progress from
  `moving_from`/`moving_to`/`arrival_tick`/`travel_ticks`.
- Fixture-derived fallback: `_fixture_snapshot_at_tick` (`:381-440`) starts from fixture
  `LOCATED_IN`/`KNOWS`, replays each `MOVE_TO` with the route's `travel_ticks`
  (`arrival_tick = tick + travel_ticks`; `location_key: null` and `transit` with `progress` while
  between, destination from arrival), and `_task_counts_from_feed` (`:271-337`) derives task
  counts from `BEGIN_TASK`/`COMPLETE_TASK` rows up to N. `get_at` labels
  `world_source: "fixture-derived"`, `world_approximation: true`, and adds
  `world_approximation_detail` disclosing that trust stays at fixture values because S2 deltas are
  not in the trace (`:671-679`).
- `world(tick)` (`:912-937`) and `society(tick)` (`:939-999`): society uses the same trust source
  rule, slices speech counts, activation (`active_per_tick` + `routine`) and the S2 timeline to
  ticks `<= N`, and uses the as-of task counts.
- Tests: `test_feed_tick_returns_exact_row_and_rejects_bad_or_conflicting_query`
  (`tests/unit/test_d88_playback.py:331`), `test_world_at_tick_fixture_fallback_move_transit_and_arrival`
  (`:369`), `test_society_at_tick_slices_trust_activation_speech_s2_and_tasks` (`:409`),
  `test_world_at_tick_graph_source_label_is_graph_at_tick` (`:450`).

## A3. Town 2D legibility pass mapped to the screenshot failures + society legibility (D88-D5/D6)

`examples/town2d/index.html`:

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

`examples/society/index.html`:

- Same transport/badge/as-of-tick bar and scrub logic (`:289-323`, `:702-880`).
- Trust graph hover highlighting: `hoverNode` set on mousemove with tooltip (`:1480-1525`),
  `drawTrustGraph` (`:1009-1160`) dims unrelated nodes/edges and redraws incident edges
  thicker/brighter with stronger opacity/weight; short labels with collision avoidance via
  `placeGraphLabels` (`:952-1007`) and full name/key/role tooltip; no overlapping labels;
  readable 11 px minimum text. Stats, task bar, speech chart, activation histogram and S2 timeline
  all render from as-of-tick responses in scrub mode.

Tests: `test_html_transport_markers_legibility_markers_and_no_external_urls`
(`tests/unit/test_d88_playback.py:787`) asserts the markers, `MAX_MAP_BUBBLES` ≤ 3, and zero
`http://`/`https://`/`cdn` substrings in both pages.

## A4. Transport bar + scrub in both views (D88-D4)

- Both pages contain `#transportBar`, `#modeBadge` (LIVE | PAUSED | STOPPED | REPLAY),
  `#asOfTick` (`as of tick ...`), live `⏸ Pause` / `▶ Resume` / `⏭ Step` / `⏹ Stop` buttons with
  `data-control` markers, and replay/stopped `⏮ First` / `◀ Prev` / numeric tick field + range
  slider / `Next ▶` / `Last ⏭` / play-pause / `0.5×`, `1×`, `2×`, `4×` speed select
  (`examples/town2d/index.html:402-431`, `examples/society/index.html:289-317`).
- Live controls POST `/api/control` (`town2d/index.html:1124-1170`,
  `society/index.html:840-...`); errors (409/400) are shown in the transport status line.
- Replay/stopped scrub renders `?tick=N` on feed + world + society
  (`requestScrubTick`: `town2d/index.html:1042-1080`, `society/index.html:751-785`) and never POSTs
  control or steps the engine; playback advances the viewed tick at the selected speed
  (`playbackTimer`: `town2d/index.html:1086-1122`, `society/index.html:790-817`). On health
  `stopped: true` both pages wait for `running: false` (so the in-flight final tick is recorded)
  then load the live trace by cursor paging and continue in scrub mode without reload
  (`enterScrubMode`: `town2d/index.html:994-1040`, `society/index.html:702-748`).
- Replay starts in scrub mode with the trace loaded via cursor paging and badge REPLAY.

## A5. Tests (D88-D7)

New module `tests/unit/test_d88_playback.py` (no DB, no network, no LLM): 9 tests, all passing.
The D87 health assertions were extended for the new required health fields (same 22 collected / 21
passed / 1 environment skip).

Commands and outputs:

```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/unit/test_d87_demo_bridge.py tests/unit/test_d88_playback.py -q -o addopts="" -p no:cacheprovider -rs
30 passed, 1 skipped in 0.83s
SKIPPED [1] tests/unit/test_d87_demo_bridge.py:705: environment-limited: loopback bind denied by sandbox ([Errno 1] Operation not permitted)

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider -rs
1980 passed, 1 skipped in 9.16s
```

New tests by name: `test_feed_tick_returns_exact_row_and_rejects_bad_or_conflicting_query`,
`test_world_at_tick_fixture_fallback_move_transit_and_arrival`,
`test_society_at_tick_slices_trust_activation_speech_s2_and_tasks`,
`test_world_at_tick_graph_source_label_is_graph_at_tick`,
`test_live_control_pause_step_resume_stop_and_health_fields`,
`test_pause_takes_effect_after_in_flight_tick_completes`,
`test_control_in_replay_returns_409_replay_mode`,
`test_html_transport_markers_legibility_markers_and_no_external_urls`,
`test_html_inline_scripts_pass_node_check` (runs `node --check` on both extracted scripts).

## A6. Scope proof (D88-D1)

`git diff --name-only main...HEAD` at the merged commit:

```text
docs/engineering/AUDIT_ANSWERS.md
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
`python tools/prompt_manifest.py manifest --s2 --out /tmp/d88-manifest.json` → sha256
`d2c2f51f003586aa8562b10b12d521b1f09155ba70f69302608761695ae5a7e3`. Zero provider arms. The
owner's untracked screenshot is not in the diff or worktree status. Under D84-D1 there are 0
qualifying paths (`src/`, `benchmarks/`, `world/`, `migrations/`, `scenarios/` untouched), so
cleanup-D88 is skip-eligible.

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
preflight: 0 fail, 1 warn
WARN 19 headless sandbox network denial(s) recorded in .runtime/sandbox-denials.jsonl
```

(The preflight warning is the pre-existing recorded headless sandbox network denials; no
uncommitted-changes warning after commit.)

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
- **D88-a** remains parked in `BACKLOG.md` as recorded (live rewind-and-continue via D55
  `save_session`/`rewind`); not implemented.
