# AUDIT_ANSWERS

Gate: D87
Round: D87-R1
Status: READY_FOR_AUDIT

Implementer gate: D87 (two read-only demos: town 2D + society view — `examples/`-only, no `src/`
change). Branch: `feature/d87-demos` (worktree `.worktrees/d87-demos`). Contract: `TASKS.md` on
`main` (`Baseline: main db22fde`, branch contains `main` at `ebc70cc`); `git merge main --no-edit`
before the final test run → `Already up to date.`
Subagents used: `impl-tooling` (`agentScope="both"`, `confirmProjectAgents=false`, one dispatch;
authored `examples/town2d/index.html` and `examples/society/index.html`). The lead authored
`examples/bridge/server.py`, `tests/unit/test_d87_demo_bridge.py`, the `docs/guides/RUN_GUIDE.md`
demos section and this file, reviewed both HTML files and the whole diff, and ran all commands.

Gate feature firing counts (recorded sample; zero is a negative result):

- **Bridge endpoints (replay, in-process real HTTP handler): 21 passed / 1 named environment
  skip** in `tests/unit/test_d87_demo_bridge.py` (22 collected): health 1 case; feed cursor/row
  shape 1 + invalid-query 400 9 cases; world fixture/source/layout 2 + layout pure 1 + graph
  read-failure fallback 1 + graph-source label 1; society shape/metrics 1; replay POST 409 3 cases
  (`say`, `act`, malformed body); routing/static-traversal/missing-static/405 4 cases; static
  views/no-external-resources 1; CLI deadline/localhost contract 1; empty replay trace 1.
- **Live POST participant path fired (unit fake engine, no DB/LLM): 3 valid `PlayerReceipt`
  responses** (`/api/say` 1, `/api/act` 2 — one with `rationale` auto-filled to `"player action"`,
  one keeping an explicit rationale) and **4 malformed requests → 400** (non-object action, missing
  message, blank target, non-JSON body) in
  `test_live_post_say_and_act_return_player_receipts_and_fill_rationale`.
- **Deadline default is 120000 ms**: `DEFAULT_DEADLINE_MS = 120_000` and argparse default asserted
  by `test_cli_defaults_deadline_120000_and_localhost_contract` (1 case).
- **Static views**: 2 files exist, each has 1 `<canvas>`; forbidden-substring scan
  (`http://`, `https://`, `cdn`) has **0 matches**; town view references `/api/feed`, `/api/world`,
  `/api/say`, `/api/act`; society view references `/api/feed`, `/api/society`, `/api/world`.
- **Real TCP loopback bind test: 0 executed in this sandbox (negative result, environment-limited)**
  — `test_cli_defaults_deadline_120000_and_localhost_contract` attempts `create_server(port=0)` and
  records a named skip because the implementer/auditor Seatbelt profile is `(deny network*)` with
  only outbound proxy/loopback allowlist entries (no `network-bind`). The full HTTP contract is
  exercised through the bridge's real `BaseHTTPRequestHandler` over an in-memory transport; on a
  host/CI without that Seatbelt profile the same test starts the real server on an ephemeral
  `127.0.0.1` port and checks `/api/health` over TCP.
- **Provider arms: 0** (negative result per D87-D1/D87-D4 — `examples/`/tests/docs-only, no provider
  pair, no `src/` change; manifest hash unchanged at `d2c2f51f003586aa8562b10b12d521b1f09155ba70f69302608761695ae5a7e3`).

## A1. Bridge (`examples/bridge/server.py`) — D87-D2/D3/D4

File created: `examples/bridge/server.py` (1100 lines). One process owns the session; stdlib
`http.server.ThreadingHTTPServer` + `asyncio`, no FastAPI/uvicorn/WebSocket/npm/CDN.

Diff highlights (`file:line`):

- Live config + defaults: `DEFAULT_OUT = Path("/tmp/socius-demo")` (`:65`), `DEFAULT_PORT = 8765`
  (`:66`), `DEFAULT_DEADLINE_MS = 120_000` (`:67`), argparse flags `--replay`, `--scenario`
  (default `scenarios/scale-20.json`), `--seed`, `--mock`, `--system2-every`, `--interactive`,
  `--ticks`, `--tick-pause`, `--deadline-ms`, `--player`, `--agent`, `--out`, `--session-id`,
  `--port` (`:875-939`).
- Live loop (`_run_live_async`, `:995-1069`): `DriverLock.acquire(trace_path, session_id)`
  fail-fast before touching the world (`:1010`, released `:1015`), clears a stale demo trace under
  `--out` (`:1012-1013`), `await seed_world(..., reset=True)` (`:1017`), `await create_engine(...)`
  with `mock`, `system2_enabled=True`, `system2_every`, `interactive`, explicit `trace_path` from
  `session_trace_path(args.out, ...)` (`:1018-1029`), one participant binding
  `engine.bind_client(args.player, args.agent)` (`:1042`), and the host loop
  `await engine.step(deadline_ms=int(args.deadline_ms))` (`:1058`) with `--tick-pause` (`:1062-1063`)
  and `--ticks` stop cap (`:1060-1061`). The server binds only `("127.0.0.1", port)`
  (`_BridgeHTTPServer.__init__`, `:862-864`; `create_server`, `:867-869`).
- Replay mode (`run_replay`, `:961-986`): no engine, no LLM, no seed; `session_id` read from the
  first complete trace line (`_resolve_replay_session_id`, `:942-958`); feed from `TraceView` /
  `TraceCursor` (`DemoBridge._read_page`, `:541-543`; `_all_reports`, `:549-558`).
- World data (`_WorldProvider`, `:336-430`): read-only Cypher over the `READ_ACCESS` role session
  (`:336-348`: locations/agents/`LOCATED_IN`/`KNOWS`/`CONNECTS`/tasks), falls back to fixture when
  the driver is absent/unreachable/empty and labels `world_source: "fixture"` or `"graph"`
  (`:410-426`). Fixture-derived snapshot (`_fixture_snapshot`, `:252+`) reads agents, locations,
  `LOCATED_IN`, `CONNECTS` + `travel_ticks`, `KNOWS` trust/affinity and task counts.
- Deterministic demo-side layout: `layout_for` (`:205-230`) — BFS over the undirected route graph
  from the lexicographically first location (`_bfs_location_order`, `:172-202`), laid out row-major
  on a `ceil(sqrt(n))`-column grid in normalized 0..1 coordinates; no engine/fixture coordinates.
- Endpoint list (`_BridgeHandler.do_GET`/`do_POST`, `:772-855`; handlers on `DemoBridge`):
  - `GET /api/health` → `{ok, mode, tick, session_id}` (`health`, `:562-568`; route `:778-780`).
  - `GET /api/feed?after=<tick>&limit=<n>` (default `after=-1`, `limit<=100`; invalid → 400 JSON)
    → `{cursor, rows: [{tick, status, degraded, ticks_per_day, active, deferred, duration_ms,
    agents, commands, s2, conflicts}]}` (`feed`, `:570-610`; validation `:781-792`;
    `_int_query_param`, `:485-494`). Per-agent fields map `agent_id`→`key`, fixture name→`name`,
    `action_type`, `cognitive_state`, `attempts`, `degraded`, `fallback_reason`, `ttft_ms`,
    `context_tokens` (`:577-593`). Commands map `{agent, type, target?, dialogue?, rationale?,
    target_location?}` (`_command_row`, `:442-467`; `rationale` is carried on every command,
    `dialogue` only when the action has it). `s2` is `{calls, committed, last}` (`:604-608`);
    `conflicts` is the report dict (`:609`).
  - `GET /api/world` → `{world_source, tick, locations, routes, agents, knows, layout}`
    (`world`, `:612-622`; route `:794-796`).
  - `GET /api/society` → `{trust: {edges, density, mean_degree}, tasks: {open, in_progress,
    blocked, done, failed, cancelled, total}, speech: {utterances, by_speaker}, activation:
    {active_per_tick, routine}, s2: [{tick, kind, summary}]}` (`society`, `:624-672`; route
    `:797-799`). Trust uses the harness edge/mean-degree/density formulas over the world snapshot
    (`:627-636`); speech/activation are computed from trace rows (`:637-657`); S2 timeline is
    derived from changes in cumulative `system2_last_committed` (`:658-665`,
    `_parse_system2_summary`, `:470-482`).
  - `POST /api/say` `{"target": "...", "message": "..."}` and `POST /api/act` `{"action": {...}}`
    → `PlayerReceipt` JSON via `submit_player_message` / `submit_player_action` (`say`,
    `:682-702`; `act`, `:704-722`); `act` fills `rationale` with `"player action"` when
    absent/empty (`:715-717`); malformed request → 400; replay → 409 `replay_mode` in both handler
    dispatch (`:823-828`) and methods (`:683-687`, `:705-709`); body parsing/JSON errors → 400
    (`:829-843`); unknown route / bad method → 404/405 JSON (`:817-822`, `:807`).
  - Static: `/` inline landing page (`:800-802`), `/town2d/`, `/society/` and files under those
    dirs served from `examples/` with a traversal-safe resolve (`_static_target`, `:728-738`;
    `_send_static`, `:765-770`).

## A2. Town 2D + society views — D87-D5/D6

Files created: `examples/town2d/index.html` (1194 lines), `examples/society/index.html` (805
lines). Both are single files, vanilla JS + Canvas 2D, no build step, no external resources.

Town 2D (`examples/town2d/index.html`):
- Canvas 2D with locations/routes drawn from `/api/world` (`:248`, `:440-458`, routes/locations
  drawing around `:740-800`), one square per agent placed by `location_key` and the layout with
  deterministic per-location slot offsets (`computeTargetPositions`, `slotOffset`).
- Cognitive state distinguished by colour (`TOWN_COLORS`/`cognitiveColor`, `:279-331`) plus an
  in-square marker (dot = ACTIVE, bar = ROUTINE, `z` = ASLEEP) and degraded agents get a red
  warning outline + `!` badge.
- Speech bubbles with `dialogue` text (`drawSpeechBubbles`, `:632`, `:880`); movement shown via
  interpolated position + dashed arrow when `location_key` changes between world polls
  (`drawMovementArrows`, `:681`, `:802`).
- Click an agent (canvas hit map / agent list) → side panel with name/role/mood/energy/gold, last
  action, last **rationale (thought)** and recent dialogue (`:920-1075`, thought section at
  `:1038-1040`); feed rows populate per-agent rationale/dialogue/recent list (`applyRow`,
  `:359-408`).
- Status bar: tick, mode, active, deferred, degraded, S2 ticker (`:236-244`).
- Say input → `POST /api/say` (`:1146`) and WAIT button → `POST /api/act {"action":{"type":"WAIT"}}`
  (`:1164`), with receipt display.
- Feed-only fallback: `/api/world` errors are captured (`:460-500`), canvas draws an agent grid and
  a visible `world unavailable` marker (`:904-910`, status `:983`) while feed polling continues
  (`:410-436`, `:1182-1185`).

Society view (`examples/society/index.html`):
- Trust graph on canvas (`drawTrustGraph`, `:405-510`) from `/api/world` agents/`knows`: node ring,
  directed edges with width/opacity/colour driven by trust magnitude/affinity and an arrowhead;
  stats edges/density/mean_degree (`:214-225`, `:740-748`).
- Task bar from `/api/society` `tasks` counts (`updateTaskBar`, `:653-690`, markup `:228-233`).
- Speech volume per agent bar chart from `speech.by_speaker` (`drawSpeechChart`, `:514-580`,
  `:751-758`).
- Activation/routine histogram from `activation.active_per_tick` + `routine`
  (`drawActivationChart`, `:582-649`).
- S2 reflection timeline from `s2` list (`updateS2Timeline`, `:692-711`, markup `:253-256`).
- Feed/world/society/health polling with cursor pagination (`:306-370`), error banner (`:760-770`),
  same no-external-resource constraint.

No-CDN/no-external check (`test_static_views_exist_and_reference_no_external_resources`,
`tests/unit/test_d87_demo_bridge.py:638-642`):
```text
$ grep -inE "http://|https://|cdn" examples/town2d/index.html examples/society/index.html
(no output; exit 1 = no matches)
```
Inline JS syntax check (extracted `<script>` blocks, temp files outside repo):
```text
examples/town2d/index.html scripts= 1 chars= 31991
  node --check rc= 0
examples/society/index.html scripts= 1 chars= 19338
  node --check rc= 0
```
(The `node` stderr line in this sandbox is only the pre-existing `UNDICI-EHPA` EnvHttpProxyAgent
experimental warning.)

## A3. Tests — D87-D7

File created: `tests/unit/test_d87_demo_bridge.py` (923 lines, 22 tests collected). No DB, no
network, no LLM: synthetic `TickReport` rows built in `tmp_path`; the bridge's real
`BaseHTTPRequestHandler` is driven over an in-memory request/response transport; graph reads are
disabled for the fixture tests and replaced by a failing/available monkeypatch for the graph
fallback/source branches.

Tests (`tests/unit/test_d87_demo_bridge.py`):
- `test_health_reports_replay_mode_and_tick` (`:361`) — `/api/health` mode=replay, tick, session.
- `test_feed_cursor_paging_and_row_shape` (`:367`) — `after=-1` all, `after=0` strictly greater,
  `limit=1`, `after=2` empty, row/agent/command fields incl. rationale/dialogue/target/
  target_location, S2 row shape, conflicts.
- `test_feed_invalid_query_returns_400_json` (`:465`) — 9 invalid query cases (bad ints, `after<-1`,
  `limit` 0/101, duplicate `after`) → 400 JSON.
- `test_world_fixture_source_and_deterministic_layout` (`:476`) — required keys, `world_source ==
  "fixture"`, 4 locations / 3 routes / 20 agents / 19 knows, exact deterministic layout for the
  4-location world, same layout on repeat and reversed route order.
- `test_world_graph_read_failure_falls_back_to_fixture` (`:522`) — graph read exception → fixture
  label.
- `test_layout_for_is_deterministic_for_single_and_empty` (`:547`) — pure layout determinism and
  distinct positions.
- `test_society_shape_and_demo_local_metrics` (`:563`) — trust `{edges:19, density:0.05,
  mean_degree:0.95}`, task counts, speech `{utterances:2, by_speaker:{"agent_0000":2}}`,
  activation `[2,1,0]`/`[1,2,0]`, one deduplicated S2 timeline entry.
- `test_post_say_and_act_refused_409_in_replay` (`:590`) — both POST endpoints and a malformed body
  → 409 `replay_mode`.
- `test_unknown_routes_return_404_json` (`:614`) — `/api/nope`, `/nope`, two traversal attempts,
  missing static file → 404 JSON; POST `/api/health` → 405 JSON.
- `test_static_views_exist_and_reference_no_external_resources` (`:638`) — both HTML files exist,
  no `http://`/`https://`/`cdn`, canvas + endpoint references, `/` landing links, `/town2d/` and
  `/society/` serve the exact files.
- `test_cli_defaults_deadline_120000_and_localhost_contract` (`:675`) — parser defaults
  (`deadline_ms=120000`, port 8765, out `/tmp/socius-demo`), `create_server` binds `127.0.0.1`
  (real TCP connect check when the host permits bind; named skip in this sandbox — see A4/A7).
- `test_live_post_say_and_act_return_player_receipts_and_fill_rationale` (`:765`) — fake engine +
  running event loop: valid say/act return `PlayerReceipt` JSON, rationale auto-filled when absent,
  explicit rationale preserved, 4 malformed requests → 400.
- `test_world_graph_source_uses_graph_snapshot_when_available` (`:831`) — graph snapshot monkeypatch
  → `world_source == "graph"`, layout, society tasks/trust/empty trace blocks.
- `test_empty_replay_trace_reports_start_cursor` (`:897`) — empty trace: health tick -1, feed
  cursor -1 / empty rows.

Command/output:

```text
$ UV_CACHE_DIR="$PWD/.venv/.cache/uv" .venv/bin/python -m pytest tests/unit/test_d87_demo_bridge.py -q -o addopts="" -p no:cacheprovider
..................s...                                                   [100%]
21 passed, 1 skipped in 0.15s
```

Full fast suite (`make test-fast` target files; keys unset because the launcher exports
`LLM_API_KEY`/`LLM_SYSTEM2_API_KEY` and the pre-existing `test_settings_defaults_to_no_key` expects
an isolated env — same workaround recorded in the D85 audit):

```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider
1971 passed, 1 skipped in 8.72s
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY make test-fast
... dots ... (exit 0)
```
(Bare `make test-fast` with the launcher's exported keys failed only
`tests/unit/test_provider_keys.py::test_settings_defaults_to_no_key`; with the two keys unset it is
green. No DB/network/LLM is required by the new test file.)

## A4. Known-limits disclosure

- **Replay world fallback**: replay mode uses the graph if reachable/non-empty, otherwise the
  fixture derived from `--scenario` (default `scenarios/scale-20.json`) and labels
  `world_source: "fixture"`; in fixture mode agent moods/energy/gold are initial fixture values and
  task counts are all `open` (fixture tasks) — not live graph state.
- **`--tui` stays discarded**: no `src/` or CLI change; `socius view --tui` remains
  accepted-and-discarded; the demos are optional `examples/` consumers and not a thesis
  deliverable. RUN_GUIDE §12 says so (`docs/guides/RUN_GUIDE.md:209`, `:267`, `:297`).
- **No auth, localhost only**: `_BridgeHTTPServer` hardcodes `("127.0.0.1", port)` and has no
  authentication (`examples/bridge/server.py:862-864`); disclosed in the docstring, landing page
  and RUN_GUIDE. Do not expose the port.
- **Layout is demo-side**: `layout_for` is a deterministic BFS-over-routes square grid
  (`examples/bridge/server.py:205-230`); no coordinates come from the engine or fixtures.
- **Society numbers are demo-local approximations, not the harness metrics** (the bridge does not
  import `benchmarks/harness/metrics.py`): trust `{edges, density, mean_degree}` uses the same
  formulas as the harness over the current world snapshot (`edges`, `edges/nodes`,
  `edges/(nodes*(nodes-1))`), not the harness's report-derived graph snapshot; tasks are graph
  `Task.status` counts or fixture counts; speech/activation are recomputed from trace rows; the S2
  timeline is derived from changes in the cumulative `system2_last_committed` string, so at most one
  entry per tick and multiple commits between ticks would collapse.
- **Live smoke not run (optional A5)**: no provider call (`Provider arms: 0`); the live path also
  requires Neo4j and a loopback bind which this role sandbox denies (Seatbelt `(deny network*)` has
  no `network-bind` allow). The live loop is covered by code inspection + the fake-engine POST unit
  test + the CLI-defaults test; real TCP bind is tested conditionally on a host/CI that permits it.
- **Skipped test**: the single `1 skipped` in the fast suite is the real-TCP loopback bind check in
  `test_cli_defaults_deadline_120000_and_localhost_contract`; it raises `pytest.skip` with
  `environment-limited: loopback bind denied by sandbox (PermissionError ...)` on this host and runs
  normally elsewhere. The same test still asserts the parser defaults and builds the bridge.
- **Typecheck coverage**: `make typecheck` covers `src/socius_engine` + `tests/conftest.py` +
  `tests/helpers.py` as configured; `examples/bridge/server.py` is linted/formatted by `ruff check .`
  / `ruff format --check .` but is not under mypy strict (candidate for housekeeping note, A8).

## A5. Replay smoke output (live smoke optional, not run)

Replay smoke was run in-process through the bridge's real HTTP handler on a 2-tick slice of the
tracked `benchmarks/evidence/run-1/trace.jsonl` (graph disabled so the fixture fallback is
deterministic; the script lives in `/tmp/d87_replay_smoke.py`, nothing written to the repo):

```text
health: {"ok": true, "mode": "replay", "tick": 1, "session_id": "evidence"}
feed: 200 cursor= 1 rows= 2 ticks= [0, 1]
feed row0 keys: ['active', 'agents', 'commands', 'conflicts', 'deferred', 'degraded', 'duration_ms', 's2', 'status', 'tick', 'ticks_per_day']
feed row0 commands: [{'agent': 'kael', 'type': 'SPEAK_TO', 'rationale': 'rozmawia', 'target': 'a:barris', 'dialogue': 'Dobry wieczór.'}, {'agent': 'marta', 'type': 'BEGIN_TASK', 'rationale': 'zaczyna pracę', 'target': 't_seed_herbs'}]
world: {'world_source': 'fixture', 'tick': 1, 'locations': 4, 'routes': 3, 'agents': 20, 'knows': 19} layout= {'loc_0000': {'x': 0.25, 'y': 0.25}, 'loc_0001': {'x': 0.75, 'y': 0.25}, 'loc_0002': {'x': 0.25, 'y': 0.75}, 'loc_0003': {'x': 0.75, 'y': 0.75}}
society: {"trust": {"edges": 19, "density": 0.05, "mean_degree": 0.95}, "tasks": {"open": 5, "in_progress": 0, "blocked": 0, "done": 0, "failed": 0, "cancelled": 0, "total": 5}, "speech": {"utterances": 1, "by_speaker": {"kael": 1}}, "activation": {"active_per_tick": [2, 2], "routine": [0, 0]}, "s2": []}
post say: (409, '{"error": "replay_mode", "detail": "POST endpoints are disabled in replay mode"}')
post act: (409, '{"error": "replay_mode", "detail": "POST endpoints are disabled in replay mode"}')
```

Live provider run was **not** executed (optional, zero provider arms); no tick/token counts are
claimed for D87.

## A6. Scope proof

Expected/actual branch diff vs `main` after the single D87 commit (only these 6 files):
`docs/engineering/AUDIT_ANSWERS.md`, `docs/guides/RUN_GUIDE.md`, `examples/bridge/server.py`,
`examples/society/index.html`, `examples/town2d/index.html`, `tests/unit/test_d87_demo_bridge.py`.

```text
$ git diff --name-only main...HEAD -- src benchmarks world migrations scenarios
(empty)
$ git diff --name-only main...HEAD
docs/engineering/AUDIT_ANSWERS.md
docs/guides/RUN_GUIDE.md
examples/bridge/server.py
examples/society/index.html
examples/town2d/index.html
tests/unit/test_d87_demo_bridge.py
$ bash automation/workflow/check-role-scope.sh implementer main
check-role-scope: OK (implementer, base=main)
$ git diff --check
(clean)
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python tools/prompt_manifest.py manifest --s2 --out /tmp/d87-manifest.json && sha256sum /tmp/d87-manifest.json
d2c2f51f003586aa8562b10b12d521b1f09155ba70f69302608761695ae5a7e3  /tmp/d87-manifest.json
```
Manifest unchanged (identical to the D84/D85 recorded hash); zero provider arms; no `src/`,
`benchmarks/`, `world/`, `migrations/`, `scenarios/`, `Makefile`, dependency/lockfile, DOCX or
thesis change. Under D84-D1 this is docs/tooling/examples/tests-only (0 qualifying paths), so
cleanup-D87 is skipped after merge and the architect folds the candidates/handoff below.

## A7. Green command outputs

```text
$ make audit
audit: 0 fail, 0 warn, 12 info
INFO bench              stamped f2abae18fafcfbd6e56c732921fa407bd3252024; benchmark-neutral cleanup since (tests/imports/deletions) benchmarks/results/summary.csv
INFO bench              stamped f2abae18fafcfbd6e56c732921fa407bd3252024; benchmark-neutral cleanup since (tests/imports/deletions) benchmarks/results/ablations/summary.csv
INFO dead-ref           1558 path-like tokens checked in 31 docs; 26 allowlisted/historical
INFO gate-status        README gate-status block matches 120 closed gates README.md
... (other 8 info lines: budget, cli, compose×2, phony, stub×3)

$ make lint
All checks passed!
325 files already formatted

$ make typecheck
Success: no issues found in 115 source files
Success: no issues found in 2 source files

$ make test-prompts
PASS  prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider
1971 passed, 1 skipped in 8.72s

$ bash automation/workflow/preflight.sh
preflight: 0 fail, 2 warn   (pre-commit: the second warn is 'feature worktree has uncommitted changes')
preflight: 0 fail, 1 warn   (re-run after the D87 commit: only '19 headless sandbox network denials recorded')
(OK: LF, bundled runtime, python, Docker socket, main tree clean, active branch feature/d87-demos,
 evidence/worktree match, contains main, workflow files match main, .env present, provider creds
 available, audit 0 fail, autonomy prerequisites)
```

`make audit` was also run with `--strict` in the worktree: `audit: 0 fail, 0 warn, 12 info` (no
thesis link FAIL or DOCX WARN in this checkout).

## A8. Handoff / candidates for the architect's housekeeping fold

- **README line handed off (architect-owned)**: add the one-line pointer that optional read-only
  demos (town 2D + society view) live under `examples/` behind a stdlib bridge, documented in
  `docs/guides/RUN_GUIDE.md` §12, not a thesis deliverable, with no `src/` change.
- **Cleanup-skip record**: 0 qualifying paths (`src/`, `benchmarks/`, `world/`, `migrations/`,
  `scenarios/` all untouched); cleanup-D87 skipped per D84-D1.
- **TD candidates (do not edit TECH_DEBT.md here)**:
  1. `examples/bridge/server.py` is outside `make typecheck` (mypy strict covers
     `src/socius_engine` + `tests/conftest.py` + `tests/helpers.py` only) — a future typecheck
     widening could include `examples/` (it is already covered by `ruff check .`).
  2. The demo bridge uses demo-side inline Cypher (`examples/bridge/server.py:74-104`), allowed by
     D87-D3 because the D61 inline-Cypher scan covers `src/socius_engine` only; if the scan ever
     widens repo-wide, move those reads to static read templates or an API read surface.
  3. `TickReport.system2_last_committed` is cumulative, so the society view's S2 timeline collapses
     multiple commits between ticks (approximation disclosed at `examples/bridge/server.py:658-665`
     and in RUN_GUIDE §12); a per-tick S2 event stream on the trace would remove the approximation
     if the society view becomes more than a demo.
- **Environment note (not a code defect)**: the Seatbelt proxy role sandbox denies `network-bind`
  (`PermissionError: [Errno 1] Operation not permitted` on `127.0.0.1:0`), so the real ephemeral-port
  bind test is a named skip here and runs on a host/CI without that profile; the in-process HTTP
  handler tests cover the full contract in the sandbox.
- **`docs/guides/RUN_GUIDE.md`**: demos section added at `:209-281` (live + replay commands, URLs,
  JSON contract, known limits) and the "What is not available yet" bullet updated at `:297-298`;
  `make test-fast` needs `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY` in this launcher environment
  (pre-existing `test_settings_defaults_to_no_key` behaviour, same as D85).
