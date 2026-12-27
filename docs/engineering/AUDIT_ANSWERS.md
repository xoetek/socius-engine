# AUDIT_ANSWERS

Gate: D92
Round: D92-R2
Status: READY_FOR_AUDIT

Implementer handoff for **D92** (demo truth + player agency, `examples/`-only), worktree
`.worktrees/d92-demo-truth`, branch `feature/d92-demo-truth`, contract root `main` @ `ad57596`
(`Gate: D92`, `Lifecycle: implementing`, `ImplementerWrite: —`). `main` is an ancestor of the
branch (`git merge main` → `Already up to date.`; `gate-root.sh --status` reports `Contains main:
yes`). No `src/**`, `benchmarks/**`, `world/**`, `migrations/**`, `scenarios/**`, `automation/**`,
`tools/**`, `Makefile`, `README.md`, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, thesis or DOCX file
was edited; no new dependency was added.

Implementation changes in this worktree (uncommitted at handoff time; committed with this file):
- `examples/bridge/server.py` — live graph snapshot transit/journey shape + history query,
  tick-aware world cache, health binding fields, S2 proposal-id timeline dedupe.
- `examples/town2d/index.html` — live transit placement/tooltip, non-world actor filtering
  (`player:*` never becomes an agent), binding/`you` marker, `MOVE_TO` control + typed receipt.
- `examples/society/index.html` — non-world actor filtering in trust graph/counts, deterministic
  topology-reflecting trust layout with direction/sign/emergent labels, S2 timeline dedupe.
- `docs/guides/RUN_GUIDE.md` — §12 updated for the new controls, health fields, live transit,
  timeline dedupe and trust layout.
- `tests/unit/test_d92_demo_truth.py` — new D92 unit/Node-DOM suite (5 tests, no DB/network/LLM).
- `tests/unit/test_d87_demo_bridge.py`, `tests/unit/test_d88_playback.py` — health key-set pins
  include the new `player`/`bound_agent` fields and the D87 fake graph snapshot lambda accepts the
  new optional `tick` argument; no other existing demo test changed.
- **D92-R2 remediation (audit Round D92-R1 finding D92-D5):** `examples/bridge/server.py` now
  emits `proposal_id` on every `society()["s2"]` entry so the view's existing `dedupeTimeline`
  preserves distinct proposals that share `kind`+`summary`; `tests/unit/test_d92_demo_truth.py`
  gained the same-kind/summary regression test and a proposal-id assertion; the exact S2 shape
  pins in `test_d87_demo_bridge.py` / `test_d88_playback.py` were extended for the legitimate
  shape addition.

**Subagents used:** `impl-orchestrator` (Round D92-R2 scoped remediation: demo bridge S2
`proposal_id` shape + unit tests, `agentScope="both"`, no commit). Round D92-R1 used none
(`examples/`-only had no matching domain routing category); the lead reviewed the diff, updated
`RUN_GUIDE.md`/evidence, ran all gates, and never dispatched the built-in worker/tester.

**Feature firing counts (unit scenario evidence; this gate has no provider/benchmark sample and no
manifest move):**
- D2 live transit: **1** in-transit agent (`agent_0001`) exposed with `transit.progress = 0.5` and
  rendered on the route; **0** in-transit agents placed in `__unplaced__` (the only unplaced key is
  the genuinely location-less `agent_0003`, count **1**).
- D3 phantom player: **0** `player:*` entries in the town `state.agents` map, **0** in map
  positions, **0** in society trust nodes, with **1** synthetic `player:alice` row supplied to the
  view; **1** bound-agent `you`/Binding marker is rendered.
- D4 player agency: **1** `MOVE_TO` payload forwarded to `submit_player_action`; **1** typed
  rejection (`E_IN_TRANSIT`) rendered in the receipt; **1** `say` request still targets the
  selected agent.
- D5 S2 timeline: **7** proposal-bearing sticky reports (p-1 four times at ticks 1/2/3/7, p-2 twice
  at ticks 4/5, p-3 once at tick 6) render **3** ordered rows (`[1, 4, 6]`); a raw view payload
  with **4** rows (p-1 repeated at ticks 1/2/1, p-2 at 4) renders **2** rows; the R2 same-kind/
  same-summary scenario has **2** distinct proposals (p-1 at t1 plus sticky repeat at t3, p-2 at
  t2) rendered as **2** ordered rows (`[1, 2]`, ids `[p-1, p-2]`).
- D6 trust layout: 7-node chain and 7-node hub layouts are deterministic across reversed input
  order (**same coordinates**, count equal) and differ (**1** distinct layout pair); the world
  fixture's **2** edges carry direction/sign/emergent metadata (1 positive chain edge, 1 negative
  emergent edge), with labels drawn through the canvas.

---

## A1. D92-D2 — live snapshot transit shape + both-view rendering

**Code.**
- `examples/bridge/server.py:184-192` — `_AGENTS_QUERY` now returns `a.moving_from`,
  `a.moving_to`, `a.arrival_tick`, `a.travel_ticks` alongside the open `LOCATED_IN` location.
- `examples/bridge/server.py:220-225` — the existing temporal `LOCATED_IN` history query
  (`agent_key/location_key/from_tick/to_tick`) is used by the live path too.
- `examples/bridge/server.py:706-807` — `_graph_snapshot(tick=None)` reads
  `_AGENT_LOCATION_HISTORY_QUERY` (`:725`), builds history windows via
  `_journey_windows_by_agent` and the current moving window via `_current_journey_window`, and
  emits the same `transit` shape as `_graph_snapshot_at` (`from`, `to`, `departure_tick`,
  `arrival_tick`, `travel_ticks`, `progress` at `:758-765`) for a location-less moving agent;
  `_graph_snapshot_at` was not modified (D91-D4 fresh-stay semantics preserved).
- `examples/bridge/server.py:918-935` — world cache is keyed by `tick` (`_cache_tick`) so live
  progress advances with the trace tick instead of serving a stale tick-shifted copy.
- `examples/town2d/index.html:1704-1748` — in-transit agents are positioned on the route
  between the from/to room centres using `transit.progress` (`:1717-1737`, `room: null`), never
  pushed into `unplaced`; `:1705-1748,1768-1800` keeps `__unplaced__` only for genuinely
  unknown keys.
- `examples/town2d/index.html:2391-2418` — tooltip prints `in transit: <from> → <to> (N%)`
  (`:2410-2414`) and never `location: —` for an in-transit agent.

**Test.** `tests/unit/test_d92_demo_truth.py:614`
`test_live_graph_snapshot_carries_transit_and_history_windows` — fake graph driver with a moving
agent (`moving_from=loc_a`, `moving_to=loc_b`, `arrival_tick=6`, `travel_ticks=2`, closed stay
0–4); asserts the history query ran, `world["agents"]["agent_0001"]["transit"]` is exactly
`{"from":"loc_a","to":"loc_b","departure_tick":4,"arrival_tick":6,"travel_ticks":2,"progress":0.5}`,
the town view model places it with `transit: true`/`room: null`, tooltip contains
`in transit:`, `→`, `50%` and not `location: —`, and `unplacedKeys == ["agent_0003"]`.

**Pre-gate baseline result.** FAILED:
`AssertionError: ... _AGENT_LOCATION_HISTORY_QUERY ... not in [... _LOCATIONS_QUERY,
_AGENTS_QUERY, _KNOWS_QUERY, _ROUTES_QUERY, _TASKS_QUERY]` (the live snapshot did not query
history or emit `transit`).

---

## A2. D92-D3 — no phantom `player:*` agent; binding label/`you` marker

**Code.**
- `examples/town2d/index.html:597-599` — `isPlayerActorKey` rejects `player:/narrator:/system:/
  world:/engine:` actor keys; `:658-675` — `ensureAgent` returns a non-stored display object for
  such keys, so they never enter `state.agents`; feed/world/map/list paths skip them
  (`:749,773,879,903,1710,1772,1808,2766`); `:2536` rejects selecting them.
- `examples/town2d/index.html:644-647,2399-2408` — player dialogue is named `you (alice)` via
  `actorName`; `:2406-2408` adds the binding marker to the tooltip; `:1913,2122-2129` renders
  `you · <name>` and a `you` marker on the bound agent's square; `:2704,2741-2743,2782` render
  `· you`, `Binding: you as alice (bound agent)` in details and the `you` badge in the agent list.
- `examples/society/index.html:444-465` — `trustNodeEntries` filters non-world actor keys before
  building trust nodes; `:1282-1292` filters `player:*`/non-world actors out of `knows` edges and
  prevents them entering the node set; `:1882-1885` counts displayed trust nodes from
  `trustNodeEntries()`.

**Test.** `tests/unit/test_d92_demo_truth.py:715`
`test_no_phantom_player_agent_and_binding_marker` — feed row with command actor `player:alice`
plus health binding `player=alice`, `bound_agent=agent_0000`; asserts town `state.agents` keys
contain no `player:*`, map positions contain no phantom, `ensureAgent("player:alice")` does not
add it, bound agent details contain `Binding`, `you`, `alice`, list contains `you`; society world
with a synthetic `player:alice` agent row yields no `player:*` in `state.trustNodes` or
`collectTrustGraph().nodes` and `trustNodes == "2"`.

**Pre-gate baseline result.** FAILED: `KeyError: 'player'` (health did not expose the binding
fields; the phantom-square path and missing marker assertions did not hold).

---

## A3. D92-D4 — player agency: `MOVE_TO` control + typed rejection receipt

**Code (no engine change; bridge already forwards `/api/act`).**
- `examples/town2d/index.html:484-490` — adds `<select id="moveSelect">` and
  `<button id="moveBtn">Move (MOVE_TO)</button>` beside the existing `say` and `WAIT` controls.
- `examples/town2d/index.html:2541-2596` — `legalMoveDestinations()` computes graph-reachable
  destinations from the bound agent's snapshot location over symmetric `CONNECTS` routes (matches
  the engine's `find_route` reachability in `src/socius_engine/domain/ontology.py:201-238` and
  `src/socius_engine/orchestrator/validators.py:674-702`), returns no destinations while in transit;
  `:2598-2628` populates/refreshes the selector and disables the button in transit/no-location.
- `examples/town2d/index.html:2989-3016` — click handler posts
  `{"action": {"type": "MOVE_TO", "target_location_id": "l:<loc>", "rationale": "player move"}}`
  to `/api/act`; `:3008-3012` calls `showReceipt` and refreshes the view; `:2943-2959` renders
  `status: rejected`, `reason`, `detail` and HTTP/bridge errors in the receipt; the existing
  `WAIT` (`:3018-3026`) and `say` (`:2961-2982`) paths remain, with say targeting the selected
  agent.
- `examples/bridge/server.py:1599-1622` — `act()` forwards `submit_player_action(self.player,
  action)` (MOVE_TO accepted by the existing engine contract; no `BLOCKED` handoff needed).

**Test.** `tests/unit/test_d92_demo_truth.py:900`
`test_act_endpoint_forwards_move_to_and_returns_typed_rejection` — fake action engine returns
`PlayerReceipt(status="rejected", reason="E_IN_TRANSIT", detail="agent is in transit and has no
turn")`; asserts `/api/act` forwards the exact `MOVE_TO` action with rationale, then the town
view's move control lists `loc_0001` (not `loc_0000`), posts
`{"action":{"type":"MOVE_TO","target_location_id":"l:loc_0001",...}}`, renders `rejected`,
`E_IN_TRANSIT` and the detail in `#receipt`, and the say path sends
`{"target":"agent_0001","message":"Witaj w Karczmie"}` after selecting `agent_0001`.

**Pre-gate baseline result.** FAILED: `assert result["hasLegalFn"] is True` → `assert False is
True` (no `legalMoveDestinations`/move control existed; the baseline view had no `MOVE_TO` UI).

---

## A4. D92-D5 — society S2 timeline dedupe

**Code.**
- `examples/bridge/server.py:1034-1039` — `_system2_proposal_id` extracts the proposal id prefix
  of `system2_last_committed` (`<id> kind=... summary=...`).
- `examples/bridge/server.py:1374-1392` — `society()` keeps a `seen_proposals` set and emits one
  timeline entry per committed proposal id with `proposal_id` (`:1387`), the first committing
  tick, parsed kind and stored summary (`_parse_system2_summary` at `:1019-1031`, no 512-char
  slice; D91 stores ≤400 chars).
- `examples/society/index.html:1795-1809` — client-side `dedupeTimeline` collapses by
  `proposal_id` when present (`:1801-1803`), falling back to kind+summary only for legacy
  proposal-id-less payloads; `:1811-1831` renders one `<li>` per entry with `t<tick>`, kind and
  summary.

**Test.** `tests/unit/test_d92_demo_truth.py:1009`
`test_society_timeline_dedupes_sticky_and_keeps_distinct_proposals` — eight reports with sticky
`system2_last_committed` repeats (p-1 at ticks 1/2/3 and again at 7, p-2 at 4/5, p-3 at 6);
`/api/society` returns proposal ids `[p-1, p-2, p-3]` (`:1028`), ticks `[1, 4, 6]`, kinds
`["REFLECTION","TASK_CREATION","RELATIONSHIP_DELTA"]`, and the 400-char summary intact; the
view fed the raw sticky/duplicate payload renders `dedupedCount == 2`, ticks `[1, 4]` and
`rowCount == 2` `<li>` rows. `tests/unit/test_d92_demo_truth.py:1085`
`test_society_timeline_keeps_distinct_proposals_sharing_kind_and_summary` — two distinct
proposals with identical `REFLECTION`/`same text` (p-1 t1 + sticky p-1 t3, p-2 t2) survive as
two ordered rows (`dedupedProposalIds == [p-1, p-2]`, ticks `[1, 2]`, `rowCount == 2`, `t3`
dropped, `same text` rendered twice).

**Pre-gate baseline result.** FAILED:
`AssertionError: assert [1, 4, 6, 7] == [1, 4, 6]` (sticky p-1 repeated as a fourth row).
**R2 pre-remediation baseline-fail (new/changed D92-D5 assertions):** with only
`examples/bridge/server.py` reverted to pre-R2 HEAD, `pytest tests/unit/test_d92_demo_truth.py
-k timeline` → **2 failed** (`KeyError: 'proposal_id'` at `test_d92_demo_truth.py:1028` and
`:1103`).

---

## A5. D92-D6 — deterministic topology-reflecting trust layout

**Code.**
- `examples/society/index.html:448-464` — trust node entries (non-world-key filtered, sorted
  downstream); `:469-479` — fixture-chain detection (`agent_i → agent_{i-1}`) and trust sign.
- `examples/society/index.html:1142-1271` — deterministic force/spring `computeTrustLayout`:
  sorted-by-key initial placement with deterministic key-hash jitter, 180 fixed iterations of
  pair repulsion + edge attraction + centre gravity, no `Math.random`/clock/canvas APIs, then
  fit/scale into the viewport; same nodes+edges (even reversed input) → identical rounded
  coordinates, and chain vs hub topology produces different layouts.
- `examples/society/index.html:1273-1299` — `collectTrustGraph` filters non-world actor edges,
  sorts nodes, and calls `computeTrustLayout`.
- `examples/society/index.html:1436-1461` — each rendered edge gets `direction`
  (`from→to`), `trustSign` (`positive`/`negative`/`zero`), `emergent` flag and signed label
  (`:1300-1304`, e.g. `+0.20`, `-0.40 emergent`); `:1463-1521` draws direction arrows and
  trust-sign colours/width; `:1363-1400,1524` draws collision-aware labels for emergent edges
  (and incident edges on hover) through the canvas; `:1587-1601` shows direction/sign/label in
  the hover tooltip.
- `examples/society/index.html:1882-1885` — `trustNodes` count uses filtered node entries;
  `examples/bridge/server.py:1335-1352` — the society `trust` block keeps
  `edges`/`density`/`mean_degree` computed from graph `knows` counts (shape unchanged).

**Test.** `tests/unit/test_d92_demo_truth.py:1087`
`test_trust_layout_is_deterministic_and_topology_reflecting` — drives the real view with 7
`agent_0000..agent_0006` nodes and chain vs hub edges; asserts chain coordinates are identical
across reversed input (`chainDeterministic: true`), chain and hub layouts differ
(`chainVsHubDiffer: true`), the hub centre is closer to the centroid than its leaves
(`hubCenterDist < hubAvgLeaf * 0.6`) and has smaller eccentricity than the chain
(`hubEcc < chainEcc`); rendered edge metadata has `direction`, `trustSign`, `emergent`, `label`
(`agent_0001→agent_0000` positive non-emergent `+0.20`; `agent_0000→agent_0002` negative
emergent `-0.40 emergent`), canvas text includes `emergent`/`-0.40`, stroke styles include the
green positive and red negative colours, and line widths are recorded.

**Pre-gate baseline result.** FAILED: `KeyError: 'hasLayoutFn'` (no `computeTrustLayout` or
`state.trustEdges` metadata; the old layout was a key-ordered ellipse without edge metadata).

---

## A6. Gates and pre-gate baseline

**Pre-gate baseline-fails.** With the tracked changes temporarily reverted to `main` @ `ad57596`
(keeping only the new test file), command:

```text
.venv/bin/python -m pytest tests/unit/test_d92_demo_truth.py -o addopts="" -p no:cacheprovider -v
```

Output: **5 failed in 0.81s** — all five D92 tests failed:
`test_live_graph_snapshot_carries_transit_and_history_windows`,
`test_no_phantom_player_agent_and_binding_marker`,
`test_act_endpoint_forwards_move_to_and_returns_typed_rejection`,
`test_society_timeline_dedupes_sticky_and_keeps_distinct_proposals`,
`test_trust_layout_is_deterministic_and_topology_reflecting`. The working tree was then restored
from the saved patch and the same five tests pass (**5 passed in 1.65s**).

**Green gates (from this worktree, round D92-R2; `git merge main` → `Already up to date.`).**
The worktree sandbox cannot write the launcher's `main/.runtime/cache`; commands used a writable
temp cache `UV_CACHE_DIR=/tmp/uv-cache-d92` with `uv run --offline`. `test-fast` also unsets the
developer `.env` provider keys, as the previous audit did:

```text
env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY UV_CACHE_DIR=/tmp/uv-cache-d92 make test-fast
# rc=0
env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY UV_CACHE_DIR=/tmp/uv-cache-d92 \
  uv run --offline pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider
# 2105 passed, 1 skipped in 20.20s  (tests/unit tests/contract tests/e2e)
# existing demo suites + D92: 56 passed, 1 skipped in 8.28s
#   (test_d92_demo_truth.py test_d87_demo_bridge.py test_d88_playback.py
#    test_d88a_rewind.py test_d89_indefinite.py)
# D92 module alone: 6 passed in 1.87s
```

- `UV_CACHE_DIR=/tmp/uv-cache-d92 make lint` → `All checks passed!`, `336 files already
  formatted` (rc=0).
- `UV_CACHE_DIR=/tmp/uv-cache-d92 make typecheck` → `Success: no issues found in 116 source
  files`; `Success: no issues found in 2 source files` (rc=0).
- `make test-prompts` → `PASS  prompt templates/routing consistent (13 templates, 13
  assignments, 13 short-command rows)` (rc=0).
- `UV_CACHE_DIR=/tmp/uv-cache-d92 make audit` → `audit: 0 fail, 0 warn, 12 info` (rc=0);
  both benchmark rows remain `stamped 9fdd67a978c8a10f85fc4e6cbc45df5454712298;
  benchmark-neutral cleanup since (tests/imports/deletions)`; dead-ref `1633 path-like tokens
  checked in 33 docs; 26 allowlisted/historical`; gate-status README matches 128 closed gates.
  No DOCX warning in this worktree; no docs/thesis link FAIL.

**Existing demo tests status.** D87, D88, D88-a and D89 demo suites remain green:
`56 passed, 1 skipped` including D92 in R2 (skip is the named loopback-bind test). Existing
tests updated because their pinned contract legitimately extended: R1 added `player`/
`bound_agent` health fields and the D87 fake snapshot lambda `tick` argument; R2 extended the
exact `s2` entry shape in `test_d87_demo_bridge.py:622` and `test_d88_playback.py:561` with
`"proposal_id": "p-1"`. `test_d88a_rewind.py` and `test_d89_indefinite.py` were not edited.
The R2 S2 shape/regression assertions fail on the pre-remediation baseline (`KeyError:
'proposal_id'`), while all other existing demo assertions pass unchanged.

---

## A7. Scope proof

Allowed paths for D92 (D92-D1): `examples/**`, `tests/**`, `docs/guides/RUN_GUIDE.md`,
`docs/engineering/AUDIT_ANSWERS.md`; no `src/`, `benchmarks/results/`, `world/`, `migrations/`,
`scenarios/`, `Makefile`, `README.md`, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, thesis/DOCX.

R1 gate files (committed `a19fb54`; 8 allowed files):

```text
M  docs/engineering/AUDIT_ANSWERS.md
M  docs/guides/RUN_GUIDE.md
M  examples/bridge/server.py
M  examples/society/index.html
M  examples/town2d/index.html
M  tests/unit/test_d87_demo_bridge.py
M  tests/unit/test_d88_playback.py
A  tests/unit/test_d92_demo_truth.py
```

R2 remediation delta (audit Round D92-R1 FAIL D92-D5; 4 code/test files + this evidence file):

```text
M  docs/engineering/AUDIT_ANSWERS.md
M  examples/bridge/server.py
M  tests/unit/test_d87_demo_bridge.py
M  tests/unit/test_d88_playback.py
M  tests/unit/test_d92_demo_truth.py
```

The branch also carries the auditor-owned `docs/engineering/AUDIT_REPORT.md` commit `43e6241`
from Round D92-R1, which is not an implementer edit: `check-role-scope.sh implementer main`
reports only that file as out of scope, while the implementer delta check
`bash automation/workflow/check-role-scope.sh implementer 43e6241` → `check-role-scope: OK
(implementer, base=43e6241)`. `git diff --check` is clean. `git diff --name-status main -- src
benchmarks/results world migrations scenarios Makefile` is empty. No generated benchmark
artefact, world fixture, migration, scenario, `src/` file, tool, workflow script or
dependency/lockfile is in the diff; no provider/benchmark run was made (no manifest move
expected).

## Open questions

None. `submit_player_action` already accepts `MOVE_TO` through the existing typed action schema
and validator (`src/socius_engine/domain/actions.py:52`,
`src/socius_engine/orchestrator/validators.py:674-702`), so D92-D4 needed no `src/` edit and no
`BLOCKED` handoff.
