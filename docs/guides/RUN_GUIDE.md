# Running socius-engine from a fresh repo root

This is the practical, copy-paste guide. No GUI: the output is the CLI, the trace, the graph and the reports.

> Note: the DeepSeek/remote-provider wiring (`X1`) shipped and is archived in the gate history. The local/mock path is selected with `--mock`; a real provider runs when configured in `.env` (see §3/§6).

## 0. Prerequisites

- macOS/Linux with Docker Desktop (or Docker Engine + compose)
- Python is provided by `uv` (3.11 is installed automatically from the lockfile)
- Network access for `uv sync` and, if used, the model API

```bash
cd /path/to/socius-engine
```

## 1. uv: bundled runtime or install

This repo may contain a **local, git-ignored runtime** in `.runtime/` (uv + CPython 3.11). If present,
you need neither system Python nor a global uv:

```bash
. automation/runtime/use-runtime.sh      # puts .runtime/bin on PATH and points uv at the local Python/cache
uv --version
```

The Makefile also detects it automatically (`UV := $(command -v uv || echo $(CURDIR)/.runtime/bin/uv)`),
so `make audit`, `make init-world`, `make test` work without sourcing anything.

Otherwise install uv (it brings its own Python 3.11):

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
# or: python3 -m pip install --user uv
uv --version
```

## 2. Install the project (Python 3.11 + lockfile)

```bash
uv sync --frozen
uv run python -V          # expect 3.11.x
```

If `--frozen` complains about the lockfile, `uv lock && uv sync` once.

## 3. Configure `.env`

`cp .env.example .env` if you do not have one, then edit:

```dotenv
# Neo4j (compose uses the same variable for NEO4J_AUTH)
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=socius
NEO4J_DATABASE=neo4j

# Model provider
LLM_BASE_URL=https://api.deepseek.com
LLM_MODEL_ALIAS=deepseek-flash
LLM_API_KEY=...                    # never commit this file
ALLOW_REMOTE=true                  # required for any non-localhost URL

# Remote latency is ~2–3 s, so raise the local SLO defaults
LLM_TIMEOUT_MS=60000
TTFT_BUDGET_MS=30000

# Determinism / budgets
LLM_SEED=42
MAX_CONTEXT_TOKENS=1200
BATCH_SIZE=16
COGNITIVE_BUDGET=160
```

`LLM_SYSTEM2_*` is only needed when the narrator is wired into the run; the CLI run currently uses System 1, so the key is unused there.

`.env` is git-ignored. Do not paste keys into issues or commits.

## 4. Start Neo4j (the only required service)

```bash
make up
docker compose ps          # socius-neo4j should be healthy
```

`make up` starts Neo4j only. The reference `llama-cpp` provider is optional (`make up-provider`) and is not needed for DeepSeek.

## 5. Initialise the world (migrations + demo seed)

```bash
make init-world
# equivalent:
# uv run socius init-world --scenario demo --seed 42 --reset
```

You should see the migration list and the seeded agents/locations/facts/tasks.

## 6. Run the simulation

Deterministic, free, no API:

```bash
uv run socius run --scenario demo --ticks 20 --mock
```

Real model (DeepSeek):

```bash
uv run socius run --scenario demo --ticks 5
```

Options:

```text
--scenario demo            world fixture
--ticks N                  number of ticks
--seed 42                  session seed (determinism)
--out traces/              trace root; output is traces/<scenario>-<seed>/trace.jsonl
--adapter scripted|null    ScriptedAdapter (3 agents / 2 locations) or NullAdapter
--mock                     deterministic mock inference, no network
--depth 2                   GraphRAG traversal depth (1..3)
```

Expected output ends with:

```text
run complete N ticks → traces/demo-42/trace.jsonl
committed turns=... degraded=...
```

A remote run with correct timeouts should have `degraded` near zero. If every turn is degraded, raise `TTFT_BUDGET_MS`/`LLM_TIMEOUT_MS` or check the API key.

## 7. Watch it live

`socius run` is batch: it prints a summary at the end and writes one JSONL record per tick. To watch it while it runs, use two terminals:

```bash
# terminal 1
uv run socius run --scenario demo --ticks 50 --out traces/live

# terminal 2 (follows the append-only trace)
uv run python tools/watch_trace.py traces/live/demo-42/trace.jsonl --follow
```

Add `--from-start` to print the ticks already written. The output shows tick, status, ACTIVE count, degraded flag, commands, and per-agent action/attempts/context/TTFT/errors.

For the graph, keep Neo4j Browser open and re-run a query after a few ticks (there is no push-based graph view); for example:

```cypher
MATCH (a:Agent)-[r:LOCATED_IN]->(l:Location) WHERE r.valid_to_tick IS NULL RETURN a, r, l
```

The trace is append-only; use a fresh `--out` directory per run, or the live viewer will show both runs.

## 8. Inspect what happened

```bash
# per-tick view: agent, action, attempts, degraded, context tokens, commands
uv run socius view traces/demo-42/trace.jsonl --tick 5

# verify the recorded digests (integrity of the log, not a regeneration of the model's decisions)
uv run socius replay traces/demo-42/trace.jsonl --verify-checksums

# invariants + trace checks
uv run socius consistency-check --run traces/demo-42/trace.jsonl

# or open the graph in a browser
open http://localhost:7474     # user/password from .env
```

Useful Cypher in the Neo4j Browser:

```cypher
MATCH (a:Agent) RETURN a.key, a.location_key, a.last_think_tick ORDER BY a.key;
MATCH (a:Agent)-[r:LOCATED_IN]->(l:Location) WHERE r.valid_to_tick IS NULL RETURN a.key, l.key;
MATCH (f:Fact) WHERE f.truth = 'claim' RETURN f.key, f.predicate, f.statement;
```

## 9. Repeatable runs / reset

```bash
# wipe the graph and reseed
uv run socius init-world --scenario demo --seed 42 --reset

# stop Neo4j
make down
```

## 10. Optional: remote pilot (quality + remote TTFT)

This starts its own throwaway Neo4j via testcontainers (Docker required), so it does **not** need `make up`:

```bash
uv run python benchmarks/harness/external_pilot.py --ticks 5 --out benchmarks/results/external
```

It prints provider/capabilities and writes `pilot.json` + `pilot-trace.jsonl` with turns, degraded, repair rate, context tokens, TTFT per turn. Results are marked `dirty=true` until the X1 changes are committed — they are valid for “does it work”, not for citation.

## 11. Quality gates (optional but recommended)

```bash
make audit        # docs/claims/benchmark provenance; must be 0 fail
make test         # unit + contract + integration (Docker/testcontainers)
make test-race    # six concurrency scenarios × 20
make lint
make typecheck
```

## 12. Optional read-only demos (town 2D + society view)

Two optional demos under `examples/` let you *feel* a live or recorded run without adding a
frontend to the core. They are **read-only consumers** of the D58 trace cursor and read-only
graph reads, fed by one small stdlib HTTP bridge — **not a thesis deliverable**. Nothing in
`src/` changes, no extra dependency is needed, and the bridge binds `127.0.0.1` only (no
authentication; local demo). Traces and session output stay under `/tmp/socius-demo` (or
`--out`), never in the repo.

### Live mode (default)

Requires Neo4j (`make up`); add `--mock` for the deterministic mock backend or omit it to use the
configured provider:

```bash
uv run python examples/bridge/server.py --scenario scenarios/scale-20.json --seed 42 --mock --ticks 20 --tick-pause 0.5
```

```text
http://127.0.0.1:8765/          landing page
http://127.0.0.1:8765/town2d/   interactive 2D town (agents as squares, actions/dialogue/thoughts)
http://127.0.0.1:8765/society/  society view (trust, tasks, speech, activation, S2)
```

Live mode seeds the world (`seed_world(reset=True)`), creates one engine session (the session
keeps its `DriverLock`, so a second live bridge on the same trace path fails), runs
`engine.step(deadline_ms=120000)` (default; TD-240 — the 5 s engine default degrades live ticks),
sleeps `--tick-pause` between ticks (default 1.0 s, `0` = no pause) and binds one participant
client (`--player alice --agent agent_0000`, D59). The `--system2-every` cadence defaults to 10;
`--interactive` opts into the D55 interactive profile; `--ticks N` stops after N ticks (0 = run
until stopped or a guard fires — see below). In the town view, click an agent for its stats, last
action, last **thought** (`rationale`) and recent dialogue; the input talks to the selected agent
(`POST /api/say`), the WAIT button submits a `WAIT` action (`POST /api/act`), and the **Move
(MOVE_TO)** dropdown lists the bound agent's graph-reachable destinations from the world snapshot
and submits `POST /api/act {"action": {"type": "MOVE_TO", "target_location_id": "l:<loc>"}}`
(the control is disabled while the bound agent is in transit). Typed bridge/engine refusals (for
example `status: "rejected"` with `reason: "E_IN_TRANSIT"` or an `error`/`detail` response) are
surfaced in the receipt panel. The player is never rendered as an agent square: the bound agent
carries the binding label and a `you` marker (list, details, hover tooltip and map label), and
player dialogue still addresses the selected agent. `/api/health` reports the binding as
`player` and `bound_agent`.

### Run until you stop (indefinite mode)

`--ticks 0` is the default: the live loop runs until you press **⏹ Stop**
(`POST /api/control {"action": "stop"}`) or a guard fires. The engine has no tick ceiling; this is
a host-loop demo mode (`examples/`-only). Two optional guards (both default `0` = unlimited) bound
a long or unattended run:

```text
--max-wall-minutes <float>   wall-clock guard measured from the first step (covers S1 and S2)
--max-tokens <int>           stop once reported S1 usage (prompt + completion tokens) reaches N
```

- `--max-wall-minutes` starts counting at the first `engine.step()`, not at process start, and
  covers the whole tick (System 1 and System 2); when it expires the loop stops through the same
  path as **Stop** (the HTTP server stays up serving the recorded trace) and `/api/health` reports
  `stopped_reason: "max_wall_minutes"`.
- `--max-tokens` sums provider-reported usage per S1 call (`prompt_tokens + completion_tokens`,
  falling back to `total_tokens` only when both are absent) through the
  `create_engine(inference=...)` override. System 2 builds its own client inside `create_engine`, so
  **S2 usage is excluded**; `/api/health` discloses this as `tokens_counted_scope: "s1"` and this
  guide repeats it. A clean S1+S2 count would require a `src/` change (out of scope). Mock inference
  reports no usage, so the counter stays at `0` in `--mock` mode and this guard only bites with a
  real provider. At the threshold the loop stops via the **Stop** path with
  `stopped_reason: "max_tokens"`.
- Reaching `--ticks N` stops the same way with `stopped_reason: "ticks"`; a user **Stop** records
  `"user_stop"` (the first reason wins). In replay mode `stopped_reason` is `"replay"`.

`GET /api/health` keeps the D88 fields (`ok, mode, tick, session_id, running, paused, stopped,
ticks_completed, ticks_requested`) and adds:

```text
uptime_s              seconds since the bridge started (float)
world_day             compatibility alias of the forwarded clock day (0 when tick < 0)
day                   engine day number for the viewed tick (D96 clock)
year                  calendar year
day_of_year           day index within the year (1-based)
season                "wiosna" | "lato" | "jesien" | "zima"
holiday               holiday key (e.g. "boze_narodzenie") or null
phase                 "rano" | "poludnie" | "wieczor" | "noc"
hour_of_day           0..23 (derived from the tick + ticks_per_day)
is_night              true when the tick falls inside the night window
trace_bytes           current trace.jsonl size in bytes (0 when absent)
rss_mb                process RSS in MiB (sysfs/statm or stdlib resource; null if unavailable)
tokens                reported S1 tokens counted so far (0 in replay / mock)
stopped_reason        null | "user_stop" | "max_wall_minutes" | "max_tokens" | "ticks" | "replay"
max_wall_minutes      configured guard (0 = unlimited)
max_tokens            configured guard (0 = unlimited)
tokens_counted_scope  "s1" (System 2 usage is not counted)
player                bound participant client id (e.g. "alice")
bound_agent           agent key the participant controls (e.g. "agent_0000")
```

The eight D96 clock keys (`day`, `year`, `day_of_year`, `season`, `holiday`, `phase`,
`hour_of_day`, `is_night`) are the same on feed rows, `/api/world` and `/api/society`, and always
describe the **viewed tick** (see the bridge contract below). `world_day` is kept only as a
compatibility alias of `day` (0 when `tick < 0`, like the rest of the clock on an empty trace).

**How long can it run?** A bounded mock soak at `scenarios/scale-20.json` (seed 42, 420 ticks,
`--tick-pause 0`, `--ticks 420`, no provider cost) completed in **102.1 s** (0.24 s/tick; 410/420
ticks at the active cap 8, 10 ticks with 0 active, max routine 20/tick, 410 degraded ticks with
`E_REF_UNKNOWN_NODE` from the mock `SPEAK_TO` target on this scenario), crossing days 1 → 21
(`ticks_per_day` 20) with 45 open tasks at the end (fixture tasks + planner cap 2/agent). RSS grew
**78.7 → 114.7 MiB** (+36.0 MiB, ≈0.086 MiB/tick) and the trace grew **0 → 7,546,520 bytes**
(≈18 KB/tick; ~65 MB/hour at one tick per second). Growth is linear: the engine keeps every tick
in memory (`SociusEngine._reports`, `TickEngine.tick_decisions` / `tick_degraded_reports` /
`tick_player_turns`) with no retention policy because `save_session`/`rewind` needs tick 0, and the
trace is append-only with no rotation; tasks accumulate up to the planner's 2-open-per-agent cap but
their history keeps growing. Practical ceiling for a demo: hours are fine (watch `rss_mb` and
`trace_bytes` in `/api/health`), and for unattended runs set `--max-wall-minutes` / `--max-tokens`.

### Playback controls and legibility

Both views carry a transport bar with an explicit mode badge (`LIVE | PAUSED | STOPPED | REPLAY`).
In live mode `⏸ Pause`, `▶ Resume`, `⏭ Step` and `⏹ Stop` call `POST /api/control`:

- `pause` takes effect after the in-flight tick completes (a tick is never aborted mid-commit);
  while paused the stepping loop waits without busy-waiting;
- `step` is valid only while paused and runs exactly one tick, then returns to paused;
- `resume` clears the pause and continues stepping;
- `stop` finishes the current tick, exits the stepping loop, and keeps the HTTP server up serving
  the recorded trace (`/api/feed`, `/api/world`, `/api/society`, `/api/health`); after Stop the same
  page switches to scrub mode over the trace that just ran — no restart needed. `/api/say` and
  `/api/act` then return `409 {"error": "stopped"}`.

In replay mode (or after Stop) the bar switches to `⏮ First`, `◀ Prev`, tick field + slider,
`Next ▶`, `Last ⏭`, and play/pause at `0.5× / 1× / 2× / 4×` tick speed. Scrubbing renders the town
and society **as of the viewed tick** by requesting `/api/feed?tick=N`, `/api/world?tick=N` and
`/api/society?tick=N`; it never steps the engine. Seeking (`Next`/`Prev`/`First`/`Last`/inspector)
works in any play state: it pauses playback immediately, applies the target at once (rapid clicks
accumulate; the slider does not snap back), and the scrub horizon stays the full loaded trace
`0..maxTick` regardless of where playback was paused. Playback stops at `maxTick`; `Play` at
`maxTick` restarts from `minTick`. A degraded replay tick renders the degraded marker without
throwing (null/malformed turn-world fields are ignored).

#### Clock theme (D96-a)

Both views are themed from the **forwarded clock of the viewed tick** — one source of truth: the
live feed row / `/api/health`, the replay scrub row from `/api/feed?tick=N`, or the matching
`/api/world` / `/api/society` payload for that tick. Neither view re-derives the day from
`ticks_per_day` anymore; the tick pill appends `(day N)` from the forwarded clock and a `clock`
header pill shows `day N · y<year> · HH:00 · <season>[ · night][ · <holiday>]` (or `–` when no
clock data is present).

The theme is a pure function `themeForClock(clock)` — no `Math.random`, no `Date.now`, so the same
tick + clock always paints the same result:

| Clock input | Visual effect |
|---|---|
| `is_night` / `hour_of_day` | night overlay (deeper in deep night 23:00–04:00) + lamp/glyph intensity |
| `season: "wiosna"` | blossom / green palette |
| `season: "lato"` | warm sun palette |
| `season: "jesien"` | leaves palette |
| `season: "zima"` | snow / bare trees / frost palette |
| `holiday: "boze_narodzenie"` | decorated tree + festive lights on the map, festive panel tint |
| any other `holiday` | light decorations + festive panel tint |

It is applied as CSS custom properties on `:root` (`--sky`, `--ground`, `--panel-tint`,
`--holiday-tint`, `--night-overlay`, `--season-accent`; sky/panel tints on body/header/aside/cards)
and as canvas draw hooks: the town2d seasonal layer, holiday layer and lamp glyphs (rooms and agent
halos), plus a night-overlay pass at the end of the draw loop below the bubble lane; the society
view applies the same palette in a backdrop/theme layer of its trust-graph canvas. Decorations add
no canvas text, so the D88-D5 bubble cap (3), the D88-D6 trust-graph label cap and label
legibility are unchanged. A tick/payload with no clock data renders the default dark theme without
crashing; scrubbing across a season/holiday boundary changes the theme and a future tick's clock
never leaks into an earlier view.

Live and replay agree: live mode forwards the engine's `clock_config`; replay derives one config
from settings (`ticks_per_day`, `days_per_year`, `night_start_hour`, `night_end_hour` — still
env-driven, no new CLI flag). Trace rows without clock keys (pre-D96) are derived with
`clock_for(tick, clock_config)`; both paths agree for the same tick + config.

### Rewind and continue (live)

In live mode (running, paused, **or after Stop**) both views carry a `⏪ Rewind` control with a tick
number input + slider. Confirm it (button or Enter) to call:

```text
POST /api/control {"action": "rewind", "tick": N} -> {ok, state}
```

The bridge first pauses the stepping loop and waits for any in-flight tick to finish, then saves a
D55 session bundle into the session directory beside the live trace — `<trace dir>/session/`
(e.g. `/tmp/socius-demo/scale-20-42/sessions/demo-42-<hash>/session/`, holding `manifest.json`,
`trace.jsonl`, `decisions.jsonl` and `external_events.jsonl`), refreshed on every rewind — and calls
`await engine.save_session(dir)` followed by `await engine.rewind(N, session_dir=dir)` on the engine
loop. On success the bridge is **paused at tick `N`**: `ticks_completed = N + 1`, `stopped = false`,
`stopped_reason = null`, the trace is rewritten to ticks `0..N`, and `/api/health` increments
`rewind_count` (it keeps every D88/D89 field). `▶ Resume` continues at `N + 1`, `⏭ Step` advances
exactly one tick from `N + 1`, and `/api/say` / `/api/act` keep working while paused (queued for
the next tick). The views drop cached rows `> N`, reset their cursor to `N`, re-fetch
`/api/feed?tick=N`, `/api/world?tick=N` (and `/api/society?tick=N`) and show
`PAUSED (rewound to N)` in the mode badge with the health tick/day at `N`. Scrubbing/play in the
stopped state is unchanged (D88); rewinding from stopped returns the page to the live paused view.

Typed responses: a missing, non-integer, boolean or non-numeric `tick` is `400 bad_tick`;
`tick < 0` or `tick >= ticks_completed` is `409 tick_out_of_range`; replay mode refuses with
`409 replay_mode`; a D55 `SessionError` / `SessionIntegrityError` becomes `409 rewind_failed` with
the typed message and leaves the bridge in a usable paused (or stopped, if it was stopped) state.
The feed serves the rewritten trace (`?after=` / `?tick=` never return rows past `N`); the bridge's
`TraceView` reopens on the inode change (`TraceViewPage.reopened`).

**Limits.** Rewind is live-mode only and is a full validated replay from tick `0` — wall time grows
with `N`. It needs the same prompt manifest (the same running session); it does not load a saved
bundle across a process restart (`--replay` remains the trace replay path). The D55 rewind runs
with **zero adapter calls** (the built-in adapter's monotonic tick guard is reset by the
reset/replay path and the scripted adapter's state is reset; custom adapter state is the host's
responsibility, as documented in `API.md` §"Interactive driver profile and session save/rewind
\[D55\]").

### As-of-tick semantics and the fixture-derived approximation

`/api/feed?tick=N` returns exactly tick `N` (`404 tick_not_found` when absent; `tick` with `after`
is `400`). Omitting `tick` on `/api/world` and `/api/society` keeps the latest-visible behaviour and
the existing `world_source` (`graph` or `fixture`). With `?tick=N`:

- when the graph is reachable, `LOCATED_IN` and `KNOWS` are queried temporally
  (`coalesce(valid_from_tick, 0) <= N AND (valid_to_tick IS NULL OR valid_to_tick > N)`) and the
  response is labelled `world_source: "graph-at-tick"` (exact). In-transit state is temporal too:
  an agent is returned in `transit` only when it has no `LOCATED_IN` at `N` and
  `departure_tick <= N < arrival_tick`, reconstructed from the temporal `LOCATED_IN` history
  (previous edge's `valid_to_tick` = departure, next edge's `valid_from_tick` = arrival) plus the
  current journey window (`departure = arrival_tick - travel_ticks`, only when moving); a trace
  `MOVE_TO` replay fills transit when the graph history lacks an edge, still labelled
  `graph-at-tick`;
- when no graph is reachable (`--replay` on a bare trace), the response is labelled
  `world_source: "fixture-derived"` with `world_approximation: true` and a disclosure
  `world_approximation_detail`: fixture `LOCATED_IN`/`KNOWS` plus each `MOVE_TO` command replayed at
  its tick using the route's `travel_ticks` (`arrival_tick = tick + travel_ticks`, in transit
  between with `transit` progress). **Trust stays at fixture values** because System 2 deltas are
  not in the trace;
- task counts are derived from the trace's `BEGIN_TASK`/`COMPLETE_TASK` rows up to `N` for **both**
  sources (omitting `tick` keeps the current graph task counts);
- `/api/society?tick=N` uses the same trust source rule, slices `activation`, speech counts and the
  S2 timeline to ticks `<= N`, and uses the task counts as of `N`.

Town legibility: map bubbles are hard-capped at 3 (`MAX_MAP_BUBBLES = 3`) in a reserved top lane
(≤40 chars/line, ≤3 lines, ellipsis; full text in the conversation panel); the right-side
conversation panel is the reading surface (dialogue and italic thoughts, filter chips, auto-scroll
with pause-on-hover and unread counter, click to select); rooms are bounded/labelled zones with
non-overlapping agent grids, ≥16 px squares, collision-avoiding short-name labels (full name on
hover), selected-agent ring/dimming, zoom/pan/fit, and in-transit agents drawn on the route with
progress. Live mode reads the same transit shape as the as-of-tick path (`moving_from`/`moving_to`/
`arrival_tick`/`travel_ticks` plus temporal `LOCATED_IN` history windows), so an in-transit agent's
tooltip reads `in transit: <from> → <to> (N%)` and it is never parked in the `__unplaced__` strip;
that strip is reserved for genuinely unknown keys, and `player:*` (or any non-world actor key) is
never rendered as an agent in either view. The society view gets the same transport/as-of-tick bar
and trust-graph hover highlighting with collision-avoiding short labels; its S2 timeline renders
one row per committed proposal (sticky `system2_last_committed` repeats are deduped) with the
committing tick and kind, and its trust graph uses a deterministic force/spring layout seeded from
the sorted agent keys and edge topology (same input → same coordinates) with direction arrows,
trust sign/width and labels on emergent (out-of-chain) edges while the `trust` block keeps its
`edges`/`density`/`mean_degree` counts from the graph.

Action labels (D92-a): every committed command is identified by its uppercase engine action type
(`SPEAK_TO`, `MOVE_TO`, `BEGIN_TASK`, `COMPLETE_TASK`, `WAIT`, `PAY_GOLD`, `IMPROVISE`,
`INTERACT_WITH`, `INTENT`) plus a short target when the command has one (`MOVE_TO → Karczma`,
`SPEAK_TO → Barris`, `BEGIN_TASK → task_alpha`), with keys resolved to display names where the
payload has them and falling back to the key otherwise. The town conversation feed tags every
command entry: dialogue keeps its text and gains the `[TYPE → target]` tag, non-speech actions
appear as tagged entries with their rationale/thought kept; each agent-list row shows
`name · TYPE → target`; the selected-agent panel's `Last action` row shows the same tag; the map
hover tooltip adds `last action: TYPE → target` without selecting (the speech lane stays capped at
3, no bubble pile-up); and the society view's **Actions** panel lists the latest action per agent
(`name · TYPE → target · t<tick>`) for the viewed tick, reading the same feed rows. All four
surfaces follow live updates, replay scrub and as-of-tick data, never show a later tick's action
in an earlier view, and clear to no action on a tick with no commands as of that view.

### Replay mode (no engine, no LLM, no seed)

```bash
uv run python examples/bridge/server.py --replay traces/demo-42/trace.jsonl
```

Replay feeds the views from the public `TraceView` cursor API. World/society data come from the
graph when reachable, otherwise from the fixture and are labelled `world_source: "fixture"`.
`POST /api/say`, `POST /api/act` and `POST /api/control` refuse with
`409 {"error": "replay_mode"}`. The replay view starts in scrub mode over the trace and can move
back/forward to any tick.

### Bridge contract (JSON)

```text
GET  /api/health                       {ok, mode, tick, session_id, running, paused, stopped,
                                       ticks_completed, ticks_requested, rewind_count, uptime_s,
                                       world_day, day, year, day_of_year, season, holiday, phase,
                                       hour_of_day, is_night, trace_bytes, rss_mb, tokens,
                                       stopped_reason, max_wall_minutes, max_tokens,
                                       tokens_counted_scope, player, bound_agent}
GET  /api/feed?after=-1&limit=100      {cursor, rows: [{tick, status, degraded, ticks_per_day,
                                       day, year, day_of_year, season, holiday, phase,
                                       hour_of_day, is_night, active, deferred, duration_ms,
                                       agents, commands, s2, conflicts}]}   (invalid -> 400)
GET  /api/feed?tick=N                  {row}  (404 tick_not_found; tick+after -> 400)
GET  /api/world[?tick=N]               {world_source, tick, day, year, day_of_year, season,
                                       holiday, phase, hour_of_day, is_night, locations, routes,
                                       agents, knows, layout[, world_approximation, world_approximation_detail]}          (tick: graph-at-tick | fixture-derived)
GET  /api/society[?tick=N]             {trust, tasks, speech, activation, s2, day, year,
                                       day_of_year, season, holiday, phase, hour_of_day, is_night}
                                       (sliced to <= N; still no `tick` field — its clock is the
                                        viewed/slice tick)
POST /api/control                      {"action": "pause"|"resume"|"step"|"stop"} -> {ok, state}
                                       (invalid -> 400 bad_action; step while running -> 409 not_paused;
                                        replay -> 409 replay_mode; stopped say/act -> 409 stopped)
POST /api/control                      {"action": "rewind", "tick": N} -> {ok, state}
                                       (live only, incl. after Stop; bad tick -> 400 bad_tick;
                                        out of range -> 409 tick_out_of_range; replay -> 409 replay_mode;
                                        SessionError/SessionIntegrityError -> 409 rewind_failed)
POST /api/say                          {"target": "agent_0001", "message": "..."} -> PlayerReceipt
POST /api/act                          {"action": {...}} -> PlayerReceipt (rationale filled if absent;
                                       typing: action.type MOVE_TO targets l:<location>; rejections
                                       carry status "rejected"/"deferred"/error + reason + detail)
GET  /, /town2d/, /society/           static views
```

Clock forwarding (D96-a): every payload above carries the eight D96 clock keys (`day`, `year`,
`day_of_year`, `season`, `holiday`, `phase`, `hour_of_day`, `is_night`), always describing the
**viewed/slice tick**; on `/api/health`, `world_day` is a **compatibility alias of `day`** (no
longer a separate hand-computed value). Per-tick source rule: the trace row's own engine-derived
D96 clock wins when the row carries a consistent clock (D96+ traces, e.g. one recorded with a
non-default calendar); otherwise — pre-D96 rows without clock keys, or a stale default-only row —
the bridge derives with `clock_for(tick, clock_config)`. Both agree for the same tick + config. On
an empty trace (`tick = -1`) the clock is zero/empty (`day=0`, `year=0`, `day_of_year=0`,
`season=""`, `phase=""`, `holiday=null`, `hour_of_day=0`, `is_night=false`) and `world_day=0`.

### Known limits

- The demos are read-only consumers, not a thesis deliverable; the core stays headless and
  `socius view --tui` remains accepted-and-discarded. The clock theme (D96-a) is demo-only and
  cosmetic: the forwarded clock values are read-only derived observability (digest-excluded), and
  no clock state is stored or fed back into the engine.
- Indefinite demo runs keep per-tick state and the trace in memory/on disk without retention
  (disclosed above); `--max-tokens` counts S1 usage only (`tokens_counted_scope: "s1"`).
- No auth and localhost bind only (`127.0.0.1`); do not expose the port.
- Live rewind (`POST /api/control {"action":"rewind"}`) is a validated replay from tick `0`
  (time grows with `N`), live-mode only, same prompt manifest/process, and the bundle path is
  `<trace dir>/session/` refreshed on each rewind. The feed's trace reader reopens on the rewrite;
  the views drop cached rows `> N`.
- The location layout is a deterministic **demo-side** function of the route graph (BFS order from
  the lexicographically first location on a square grid); no coordinates come from the engine or
  fixtures.
- The society numbers are **demo-local approximations**, not the harness metrics (the bridge does
  not import `benchmarks/harness/metrics.py`): trust shape uses the same edge/mean-degree/density
  formulas over the current world snapshot; task counts come from the graph or the fixture (or the
  feed's `BEGIN_TASK`/`COMPLETE_TASK` rows in tick mode); speech and activation/routine are read
  from the trace rows; the S2 timeline is derived from changes in the cumulative
  `system2_last_committed` string (at most one entry per tick). The town view's feed still renders
  when `/api/world` fails.
- World-at-tick without a reachable graph is **fixture-derived**: labelled `world_approximation:
  true` and `world_source: "fixture-derived"`; positions/movements come from fixture `LOCATED_IN`
  plus replayed `MOVE_TO` commands and `travel_ticks`, tasks from the feed, and trust **stays at
  fixture values** (System 2 relationship deltas are not in the trace). Graph-at-tick is exact for
  `LOCATED_IN`/`KNOWS` and labelled `world_source: "graph-at-tick"`. In-transit agents are placed
  on the route with progress only for `departure_tick <= N < arrival_tick`: graph-at-tick
  reconstructs the journey window from temporal `LOCATED_IN` history and the current journey
  fields (with a trace `MOVE_TO` fallback), fixture-derived replays `MOVE_TO` commands.

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| `uv: command not found` | install uv (step 1) or use `/tmp/uvtool/bin/uv` if that is where you installed it |
| `ValueError: allow_remote=False ... base_url is not loopback` | set `ALLOW_REMOTE=true` in `.env` |
| `401` / `AuthenticationError` | `LLM_API_KEY` missing/incorrect; verify `curl -H "Authorization: Bearer $LLM_API_KEY" https://api.deepseek.com/v1/models` |
| `degraded=1` on every turn | remote TTFT > `TTFT_BUDGET_MS`; raise it (and `LLM_TIMEOUT_MS`) |
| `make up` unhealthy | Docker Desktop not running, or port 7687 already in use |
| `init-world` fails “world already initialised” | add `--reset` (or `--force`) |
| empty/truncated JSON from the model | JSON-object mode only guarantees syntax; increase `max_tokens` / check the repair rate in the trace |
| `testcontainers` errors | Docker daemon unavailable; `make test` needs it for integration/race tests |

## What is not available yet

- No built-in web UI in the core CLI; `socius view --tui` remains accepted-and-discarded. Optional
  read-only demos live under `examples/` (§12); use `socius view` / Neo4j Browser for trace/graph
  inspection.
- No runtime agent spawning; agents come from the seeded world.
- No local TTFT/VRAM verification: WN_01/WN_02 remain unverified; DeepSeek gives a remote datapoint only.
