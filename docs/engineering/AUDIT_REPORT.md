# AUDIT_REPORT

Gate: D92
Commit: a19fb543c2c80b642034d9ab8a15a0e0b09a882c
Verdict: FAIL
Ready for merge: no
Waiver: none

> Round D92-R1 — independent feature audit of **D92** (demo truth + player agency,
> `examples/`-only). Contract read from `main` (`docs/engineering/TASKS.md`: `Gate: D92`,
> `Worktree: .worktrees/d92-demo-truth`, `Branch: feature/d92-demo-truth`,
> `Lifecycle: implementing`, `ImplementerWrite: —`, `Baseline: main 37fb7e4`, no `Waiver:`
> header), resolved with `automation/workflow/gate-root.sh --status` → `Gate: D92`,
> `Branch: feature/d92-demo-truth`, `Worktree:
> /Users/marcinnisio/Repos/socius-engine/.worktrees/d92-demo-truth`, `HEAD: a19fb54`,
> **`Contains main: yes`**, **`Clean: yes`**. All evidence was read and all commands were run
> from this worktree, not from `main`'s older `AUDIT_REPORT.md`. Read-only audit: only this
> report was written and committed on `feature/d92-demo-truth`; no source, test, example,
> benchmark, world, automation, tool, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, `README.md`,
> DOCX or thesis file was edited; nothing was merged or pushed.

---

## Verdict
FAIL

D92-T1, D92-T2, D92-T3, D92-T5 and the gate/scope checks pass, but **D92-T4 (D92-D5) has a
reproducible correctness defect**: the society view re-dedupes the server's already-deduped S2
timeline by `kind + summary` instead of by proposal identity. Two distinct committed proposals
that share the same kind and summary are collapsed into one row, violating “one row per
committed proposal” and the gate's second D5 test clause (“a report with two distinct proposals
renders two ordered rows with their ticks/kinds”).

## Tree audited

| Field | Value |
|---|---|
| Worktree | `/Users/marcinnisio/Repos/socius-engine/.worktrees/d92-demo-truth` (matches `TASKS.md`) |
| Branch | `feature/d92-demo-truth` |
| HEAD (audited) | `a19fb543c2c80b642034d9ab8a15a0e0b09a882c` (`feat(D92): demo truth + player agency …`) |
| Main at audit | `ad5759684ff088fdc464b53ad081d038c19a76e9` |
| `Contains main` | **yes** (`gate-root.sh --status`; `git merge-base --is-ancestor main HEAD` rc=0) |
| Worktree status | clean (`git status --porcelain` empty; `Clean: yes`) |
| Branch diff vs `main` (`main...HEAD`) | 8 files: `docs/engineering/AUDIT_ANSWERS.md`, `docs/guides/RUN_GUIDE.md`, `examples/bridge/server.py`, `examples/society/index.html`, `examples/town2d/index.html`, `tests/unit/test_d87_demo_bridge.py`, `tests/unit/test_d88_playback.py`, `tests/unit/test_d92_demo_truth.py` (+2094/−519) |
| Forbidden / sensitive-path diff | `src/**`, `benchmarks/**`, `world/**`, `migrations/**`, `scenarios/**`, `automation/**`, `tools/**`, `Makefile`, `README.md`, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, thesis/DOCX, lockfiles → empty |
| Waiver | none (no `Waiver:` header in the active `TASKS.md` gate block) |

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| Worktree resolves to the gate, is clean, and contains `main` | **PASS** | `automation/workflow/gate-root.sh --status` → `Gate: D92`, `Lifecycle: implementing`, `Branch: feature/d92-demo-truth`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d92-demo-truth`, `HEAD: a19fb54`, `Contains main: yes`, `Clean: yes`. `git rev-parse HEAD main` → `a19fb543c2c80b642034d9ab8a15a0e0b09a882c` / `ad5759684ff088fdc464b53ad081d038c19a76e9`; `git status --porcelain` empty at audit start and end. |
| D92-T1 / D92-D2 — live snapshot transit + both-view rendering | **PASS** | `examples/bridge/server.py:184-192` adds `moving_from/moving_to/arrival_tick/travel_ticks` to `_AGENTS_QUERY`; `:706-807` `_graph_snapshot(tick)` reads `_AGENT_LOCATION_HISTORY_QUERY` and emits the same `transit` shape (`from/to/departure_tick/arrival_tick/travel_ticks/progress`) as `_graph_snapshot_at`; `_graph_snapshot_at` and its D91-D4 fresh-stay dependence are untouched by the diff. `examples/bridge/server.py:918-946` keys the world cache by tick so live progress advances. `examples/town2d/index.html:1704-1748` places in-transit agents on the route (`room: null`) and reserves `__unplaced__` for genuinely unknown keys; `:2391-2418` tooltip renders `in transit: <from> → <to> (N%)`. Test `tests/unit/test_d92_demo_truth.py:614::test_live_graph_snapshot_carries_transit_and_history_windows` asserts the exact transit dict (`progress: 0.5`), no `location: —`, positioned transit, and `unplacedKeys == ["agent_0003"]`. Firing counts in that scenario: **1** in-transit agent exposed/rendered, **0** in-transit agents in `__unplaced__`, **1** genuinely unknown unplaced key. |
| D92-T2 / D92-D3 — no phantom `player:*`; binding label/`you` marker | **PASS** | `examples/town2d/index.html:597-599` rejects non-world actor prefixes; `:658-675` `ensureAgent` returns a non-stored display object for them; feed/world/map/list/selection paths filter at `:749,773,879,903,1710,1772,1808,2536,2766`; binding label/`you` marker rendered at `:644-647,1913,2122-2129,2399-2408,2704,2741-2743,2782`. `examples/society/index.html:444-465,1282-1292,1882-1885` filters non-world actors from trust nodes/edges and node count. Test `tests/unit/test_d92_demo_truth.py:715::test_no_phantom_player_agent_and_binding_marker` supplies a `player:alice` feed row/health binding and a society world with a synthetic `player:alice` agent; asserts **0** `player:*` entries in town `state.agents`, map positions, society `state.trustNodes` and `collectTrustGraph().nodes`, **1** rendered bound-agent marker/binding label, and `trustNodes == "2"`. |
| D92-T3 / D92-D4 — `MOVE_TO` control + typed rejection receipt | **PASS** | `examples/town2d/index.html:484-490` adds destination `<select>` + `MOVE (MOVE_TO)` button beside existing say/WAIT controls; `:2541-2596` computes graph-reachable legal destinations over symmetric `CONNECTS` routes (matching `src/socius_engine/domain/ontology.py:201-238::find_route`) and disables in transit; `:2989-3016` posts `{"action":{"type":"MOVE_TO","target_location_id":"l:<loc>",...}}` to `/api/act`; `:2943-2959` surfaces `status/reason/detail/error` in the receipt; existing say path (`:2961-2982`) still targets the selected agent. Bridge `/api/act` already forwards `submit_player_action` (`examples/bridge/server.py:1599-1622`); engine `MOVE_TO` validation is present at `src/socius_engine/orchestrator/validators.py:674-702` and `resolve_handle` supports `l:` at `:188-195`, so no `BLOCKED` handoff or `src/` change was needed. Test `tests/unit/test_d92_demo_truth.py:900::test_act_endpoint_forwards_move_to_and_returns_typed_rejection` drives both the HTTP endpoint and the Node DOM view: **1** `MOVE_TO` payload forwarded with `target_location_id=l:loc_0001`, **1** typed `E_IN_TRANSIT` rejection rendered in `#receipt`, **1** say request targeting `agent_0001`. |
| D92-T4 / D92-D5 — society S2 timeline dedupe | **FAIL** | Partially correct: `examples/bridge/server.py:1019-1039,1374-1385` dedupes reports by `_system2_proposal_id` (actual format `<uuid> kind=<KIND> summary=<≤400 text>` from `src/socius_engine/orchestrator/synthesizer.py:504-509`) and keeps the first committing tick/kind/stored summary; `test_society_timeline_dedupes_sticky_and_keeps_distinct_proposals` (`tests/unit/test_d92_demo_truth.py:1009`) passes for distinct summaries. **Defect:** the server emits each timeline row as `{tick, kind, summary}` with no proposal id (`examples/bridge/server.py:1385`), and the view then re-dedupes every server response with `dedupeTimeline` (`examples/society/index.html:1795-1809,1811-1814`), whose fallback key is `kind + "\u0000" + summary`. Therefore two distinct proposals sharing kind+summary are collapsed to one row, even though the server kept both. Reproduced against the real view with `/api/society.s2 = [{tick:1,kind:"REFLECTION",summary:"same text"},{tick:2,kind:"REFLECTION",summary:"same text"}]`: output `rawLen: 2, dedLen: 1, dedTicks: [1], rowCount: 1`. Violates “one row per committed proposal” and the required “two distinct proposals renders two ordered rows with their ticks/kinds”. |
| D92-T5 / D92-D6 — deterministic topology-reflecting trust layout | **PASS** | `examples/society/index.html:1142-1271` replaces the key-ordered ellipse with deterministic force/spring layout seeded from sorted nodes/edges (no randomness/clock/canvas), `:1273-1299` filters non-world edges/nodes and sorts before layout; `:1436-1521` records/renders edge `direction`, `trustSign`, signed width/colour and direction arrows; `:1303-1404,1524` draws collision-aware labels for emergent (out-of-chain, `agent_i → agent_{i-1}` is in-chain per `src/socius_engine/simulation/worldgen.py:353-363`) edges and hovered incident edges; `:1587-1601` tooltip shows direction/sign/label. Test `tests/unit/test_d92_demo_truth.py:1087::test_trust_layout_is_deterministic_and_topology_reflecting` asserts identical chain coordinates across reversed input, chain vs hub layouts differ with hub centre nearer centroid and lower eccentricity, and **2** rendered fixture edges carry `direction/trustSign/emergent/label` (`agent_0001→agent_0000` positive chain `+0.20`; `agent_0000→agent_0002` negative emergent `-0.40 emergent`), with canvas text and stroke styles observed. |
| Tests + gates (D92-D7) | **PASS** | Pre-gate baseline reproduced independently in `/tmp/d92base` (`git archive main` + the new `tests/unit/test_d92_demo_truth.py`): `5 failed in 0.86s` (all five D92 tests fail on `main`). In this worktree: `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` → **`2104 passed, 1 skipped in 19.88s`** (rc=0; skip is the named loopback-bind test); D92 + existing D87/D88/D88-a/D89 demo suites → **`55 passed, 1 skipped in 8.03s`** (rc=0). `make lint` → `All checks passed!`, `336 files already formatted` (rc=0). `make typecheck` → `Success: no issues found in 116 source files` / `Success: no issues found in 2 source files` (rc=0). `make test-prompts` → `PASS  prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)` (rc=0). `make audit` → **`audit: 0 fail, 0 warn, 12 info`** (rc=0), both bench rows `stamped 9fdd67a9…; benchmark-neutral cleanup since (tests/imports/deletions)`, dead-ref `1633 path-like tokens checked in 33 docs; 26 allowlisted/historical`, README gate-status `128 closed gates`. Existing D87/D88/D88-a/D89 demo suites stay green; only two existing health-key pins gained `player`/`bound_agent` and the D87 fake snapshot lambda accepts the new optional `tick`. |
| Scope proof | **PASS** | `git diff --name-status main...HEAD` lists only the 8 allowed files above (`examples/**`, `tests/unit/**`, `docs/guides/RUN_GUIDE.md`, `docs/engineering/AUDIT_ANSWERS.md`); forbidden-path diff empty; `git diff --check` clean; `bash automation/workflow/check-role-scope.sh implementer main` → `check-role-scope: OK (implementer, base=main)` (rc=0). No new dependency, generated benchmark artefact, world fixture, migration, scenario, `src/`, tool or workflow script changed. |
| Integration / concurrency (not applicable to diff) | **N/A** | The diff touches no `src/`, migration, fixture or harness code, and D92-D7 requires only the Docker-free gates above. Local attempt still recorded for transparency: `tests/integration` → `1 passed, 211 errors` and `tests/concurrency` → `6 errors`, all at testcontainers Reaper setup with `PermissionError: [Errno 1] Operation not permitted` (socket connect blocked by the role sandbox) — an environment-only limitation, not a code finding; the merged D91 Round D91-R1 audit recorded 212 integration + 6 concurrency passing on `bafa4d3`. |

## Findings (blocking)

1. **D92-D5 timeline dedupe collapses distinct proposals that share kind+summary.**
   - Code: `examples/bridge/server.py:1385` emits `{tick, kind, summary}` (no proposal identity);
     `examples/society/index.html:1795-1809` keys fallback dedupe on `kind + "\u0000" + summary`,
     applied to the server payload at `:1813-1814`.
   - Reproduction: two server rows with different proposal ids but identical
     `kind="REFLECTION"` and `summary="same text"` at ticks 1 and 2 (the server keeps both)
     render `dedLen: 1`, `dedTicks: [1]`, `rowCount: 1` in the real view.
   - This contradicts D92-D5 (“one row per committed proposal”) and its required second test
     (“two distinct proposals renders two ordered rows with their ticks/kinds”). The existing
     D92 test only covers distinct summaries and therefore does not catch it.

## Findings (non-blocking)

None.

## Blockers

- D92-D5 distinct-proposal identity is lost across the server→view timeline boundary; one
  required gate behaviour is wrong for a valid input.

## Required remediation for this gate

1. Preserve proposal identity end to end in the S2 timeline: include the proposal id in each
   emitted `society()["s2"]` entry (the id is already available as `proposal_id` at
   `examples/bridge/server.py:1378-1385`), and have `dedupeTimeline`
   (`examples/society/index.html:1795-1809`) collapse by `proposal_id` when present (keeping the
   `kind+summary` fallback only for legacy/pre-dedupe payloads that lack proposal ids). If the
   existing D88 at-tick test (`tests/unit/test_d88_playback.py:552`, exact `s2` dict shape) or the
   D92 server-timeline assertion pins the old entry shape, update that expectation for the
   legitimate shape extension (allowed by D92-D1 for a behaviour that legitimately changes).
2. Add a regression assertion in `tests/unit/test_d92_demo_truth.py::test_society_timeline_dedupes_sticky_and_keeps_distinct_proposals`
   (or a companion test) where two distinct committed proposals share the same kind+summary and
   assert two ordered rows with their ticks/kinds are rendered, while the sticky repeat of one
   proposal still collapses to one row.
3. Re-run `make test-fast`, `make lint`, `make typecheck`, `make test-prompts`, `make audit`,
   capture the commands/outputs and baseline-fail for the added assertion in
   `docs/engineering/AUDIT_ANSWERS.md`, then commit the remediation on
   `feature/d92-demo-truth` for the next audit round. Do not widen scope beyond D92.
