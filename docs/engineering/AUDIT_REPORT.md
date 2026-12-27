# AUDIT_REPORT

Gate: D92
Commit: 89c34befae92a31dd74cb2978e37a857d91c8bc0
Verdict: PASS
Ready for merge: yes
Waiver: none

> Round D92-R2 — independent re-audit of **D92** (demo truth + player agency,
> `examples/`-only) after remediation of Round D92-R1's D92-D5 finding. Contract read from
> `main` (`docs/engineering/TASKS.md`: `Gate: D92`, `Worktree: .worktrees/d92-demo-truth`,
> `Branch: feature/d92-demo-truth`, `Lifecycle: implementing`, `ImplementerWrite: —`,
> `Baseline: main 37fb7e4`, no `Waiver:` header), resolved with
> `automation/workflow/gate-root.sh --status` → `Gate: D92`, `Branch:
> feature/d92-demo-truth`, `Worktree:
> /Users/marcinnisio/Repos/socius-engine/.worktrees/d92-demo-truth`, `HEAD: 89c34be`,
> **`Contains main: yes`**, **`Clean: yes`**. All evidence was read and all commands were run
> from this worktree, not from `main`'s older `AUDIT_REPORT.md`. Read-only audit: only this
> report was written and committed on `feature/d92-demo-truth`; no source, test, example,
> benchmark, world, automation, tool, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, `README.md`,
> DOCX or thesis file was edited; nothing was merged or pushed.

---

## Verdict
PASS

All D92 tasks (D92-T1 through D92-T6) pass. The Round D92-R1 blocking defect in D92-D5 is
fixed: the bridge now emits a `proposal_id` on every `society()["s2"]` timeline entry, and the
society view dedupes by `proposal_id` when present (keeping the kind+summary fallback only for
legacy proposal-id-less payloads). Two distinct committed proposals sharing the same kind and
summary now render as two ordered rows with their ticks, while sticky repeats of one proposal
collapse to one row. No new blocking or non-blocking findings remain.

## Tree audited

| Field | Value |
|---|---|
| Worktree | `/Users/marcinnisio/Repos/socius-engine/.worktrees/d92-demo-truth` (matches `TASKS.md`) |
| Branch | `feature/d92-demo-truth` |
| HEAD (audited) | `89c34befae92a31dd74cb2978e37a857d91c8bc0` (`fix(D92): preserve S2 proposal_id across bridge timeline (D92-R2)`) |
| Main at audit | `ad5759684ff088fdc464b53ad081d038c19a76e9` |
| `Contains main` | **yes** (`gate-root.sh --status`; `git merge-base --is-ancestor main HEAD` rc=0) |
| Worktree status | clean (`git status --porcelain` empty; `Clean: yes`) |
| Branch diff vs `main` (`main...HEAD`) | 9 files: `docs/engineering/AUDIT_ANSWERS.md`, `docs/engineering/AUDIT_REPORT.md` (auditor-owned prior R1 report), `docs/guides/RUN_GUIDE.md`, `examples/bridge/server.py`, `examples/society/index.html`, `examples/town2d/index.html`, `tests/unit/test_d87_demo_bridge.py`, `tests/unit/test_d88_playback.py`, `tests/unit/test_d92_demo_truth.py` (+2,299/−589) |
| Forbidden / sensitive-path diff | `src/**`, `benchmarks/**`, `world/**`, `migrations/**`, `scenarios/**`, `automation/**`, `tools/**`, `Makefile`, `README.md`, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, thesis/DOCX, lockfiles → empty |
| Waiver | none (no `Waiver:` header in the active `TASKS.md` gate block) |

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| Worktree resolves to the gate, is clean, and contains `main` | **PASS** | `automation/workflow/gate-root.sh --status` → `Gate: D92`, `Lifecycle: implementing`, `Branch: feature/d92-demo-truth`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d92-demo-truth`, `HEAD: 89c34be`, `Contains main: yes`, `Clean: yes`. `git rev-parse HEAD main` → `89c34befae92a31dd74cb2978e37a857d91c8bc0` / `ad5759684ff088fdc464b53ad081d038c19a76e9`; `git merge-base --is-ancestor main HEAD` rc=0; `git status --porcelain` empty. |
| D92-T1 / D92-D2 — live snapshot transit + both-view rendering | **PASS** | `examples/bridge/server.py:184-192` adds `moving_from/moving_to/arrival_tick/travel_ticks` to `_AGENTS_QUERY`; `:706-807` `_graph_snapshot(tick)` reads `_AGENT_LOCATION_HISTORY_QUERY` and emits the same `transit` shape (`from/to/departure_tick/arrival_tick/travel_ticks/progress`) as `_graph_snapshot_at`; `:918-946` keys the world cache by tick; `_graph_snapshot_at` is untouched by the diff. `examples/town2d/index.html:1704-1748` places in-transit agents on the route (`room: null`) and reserves `__unplaced__` for genuinely unknown keys; `:2391-2418` tooltip renders `in transit: <from> → <to> (N%)`. Test `tests/unit/test_d92_demo_truth.py:614::test_live_graph_snapshot_carries_transit_and_history_windows` asserts the exact transit dict (`progress: 0.5`), no `location: —`, positioned transit, and `unplacedKeys == ["agent_0003"]`. Firing counts in that scenario: **1** in-transit agent exposed/rendered, **0** in-transit agents in `__unplaced__`, **1** genuinely unknown unplaced key. |
| D92-T2 / D92-D3 — no phantom `player:*`; binding label/`you` marker | **PASS** | `examples/town2d/index.html:597-599` rejects non-world actor prefixes; `:658-675` `ensureAgent` returns a non-stored display object for them; feed/world/map/list/selection paths filter at `:749,773,879,903,1710,1772,1808,2536,2766`; binding label/`you` marker rendered at `:644-647,1913,2122-2129,2399-2408,2704,2741-2743,2782`. `examples/society/index.html:444-465,1282-1292,1882-1885` filters non-world actors from trust nodes/edges and node count. Test `tests/unit/test_d92_demo_truth.py:715::test_no_phantom_player_agent_and_binding_marker` supplies a `player:alice` feed row/health binding and a society world with a synthetic `player:alice` agent; asserts **0** `player:*` entries in town `state.agents`, map positions, society `state.trustNodes` and `collectTrustGraph().nodes`, **1** rendered bound-agent marker/binding label, and `trustNodes == "2"`. |
| D92-T3 / D92-D4 — `MOVE_TO` control + typed rejection receipt | **PASS** | `examples/town2d/index.html:484-490` adds destination `<select>` + `Move (MOVE_TO)` button beside existing say/WAIT controls; `:2541-2596` computes graph-reachable legal destinations over symmetric `CONNECTS` routes and disables in transit; `:2989-3016` posts `{"action":{"type":"MOVE_TO","target_location_id":"l:<loc>",...}}` to `/api/act`; `:2943-2959` surfaces `status/reason/detail/error` in the receipt; existing say path (`:2961-2982`) still targets the selected agent. Bridge `/api/act` forwards `submit_player_action` (`examples/bridge/server.py:1599-1622`); engine `MOVE_TO` validation exists at `src/socius_engine/orchestrator/validators.py:674-702`, so no `BLOCKED` handoff or `src/` change was needed. Test `tests/unit/test_d92_demo_truth.py:900::test_act_endpoint_forwards_move_to_and_returns_typed_rejection` drives both the HTTP endpoint and the Node DOM view: **1** `MOVE_TO` payload forwarded with `target_location_id=l:loc_0001`, **1** typed `E_IN_TRANSIT` rejection rendered in `#receipt`, **1** say request targeting `agent_0001`. |
| D92-T4 / D92-D5 — society S2 timeline dedupe | **PASS** | **R1 defect remediated.** `examples/bridge/server.py:1034-1039` `_system2_proposal_id` extracts the `<proposal_id>` prefix of the real `system2_last_committed` format `<id> kind=... summary=...` (`src/socius_engine/orchestrator/synthesizer.py:504-509`); `:1374-1392` dedupes reports by that id, keeps the first committing tick/kind/stored ≤400-char summary, and emits `{"proposal_id", "tick", "kind", "summary"}`. `examples/society/index.html:1795-1809` `dedupeTimeline` collapses by `proposal_id` when present (`:1801-1803`) and falls back to kind+summary only for legacy payloads without ids; `:1811-1831` renders one `<li>` per entry with tick/kind/summary. Test `tests/unit/test_d92_demo_truth.py:1009::test_society_timeline_dedupes_sticky_and_keeps_distinct_proposals` asserts proposal ids `[p-1, p-2, p-3]`, ticks `[1, 4, 6]`, kinds, and the intact 400-char summary, plus **2** rows from a raw duplicate payload. New regression test `:1085::test_society_timeline_keeps_distinct_proposals_sharing_kind_and_summary` uses two distinct proposals (p-1 at t1, p-2 at t2) with identical `REFLECTION`/`same text` plus a sticky p-1 repeat at t3: server emits ids `[p-1, p-2]`, ticks `[1, 2]`; the view fed that payload plus the t3 p-1 repeat renders **2** ordered rows (`dedupedProposalIds == [p-1, p-2]`, ticks `[1, 2]`, t3 dropped, `same text` twice). Pre-R2 baseline (43e6241 + new test file) → **2 failed** (`KeyError: 'proposal_id'` at `:1028` and `:1103`). |
| D92-T5 / D92-D6 — deterministic topology-reflecting trust layout | **PASS** | `examples/society/index.html:1142-1271` deterministic force/spring layout seeded from sorted nodes/edges (no randomness/clock/canvas), `:1273-1299` filters non-world edges/nodes and sorts before layout; `:1436-1521` records/renders edge `direction`, `trustSign`, signed width/colour and direction arrows; `:1363-1404,1524` draws collision-aware labels for emergent (out-of-chain) edges and hovered incident edges; `:1587-1601` tooltip shows direction/sign/label. Test `tests/unit/test_d92_demo_truth.py:1161::test_trust_layout_is_deterministic_and_topology_reflecting` asserts identical chain coordinates across reversed input, chain vs hub layouts differ with hub centre nearer centroid and lower eccentricity, and **2** rendered fixture edges carry `direction/trustSign/emergent/label` (`agent_0001→agent_0000` positive chain `+0.20`; `agent_0000→agent_0002` negative emergent `-0.40 emergent`), with canvas text and stroke styles observed. |
| Tests + gates (D92-D7) | **PASS** | Pre-gate baseline reproduced independently in `/tmp/d92base-audit` (`git archive main` + current `tests/unit/test_d92_demo_truth.py`): **`6 failed in 0.86s`** (all six D92 tests, including the R2 regression test, fail on `main`). Pre-R2 baseline in `/tmp/d92prer2-audit` (`git archive 43e6241` + current test file, `-k timeline`): **`2 failed`**, both timeline tests with `KeyError: 'proposal_id'`. In this worktree: `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY UV_CACHE_DIR=/tmp/uv-cache-d92-audit make test-fast` → rc=0; direct same-suite command `.venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` → **`2105 passed, 1 skipped in 20.18s`** (skip is the named loopback-bind test); D92 + existing D87/D88/D88-a/D89 demo suites → **`56 passed, 1 skipped in 8.15s`**; D92 module alone → **`6 passed in 1.86s`**. `make lint` → `All checks passed!`, `336 files already formatted` (rc=0). `make typecheck` → `Success: no issues found in 116 source files` / `Success: no issues found in 2 source files` (rc=0). `make test-prompts` → `PASS  prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)` (rc=0). `make audit` → **`audit: 0 fail, 0 warn, 12 info`** (rc=0), both bench rows `stamped 9fdd67a9…; benchmark-neutral cleanup since (tests/imports/deletions)`, dead-ref `1633 path-like tokens checked in 33 docs; 26 allowlisted/historical`, README gate-status `128 closed gates`. Existing D87/D88/D88-a/D89 demo suites stay green; only the two existing health-key pins gained `player`/`bound_agent`, the D87 fake snapshot lambda accepts the new optional `tick`, and the exact `s2` entry shape in `test_d87_demo_bridge.py` / `test_d88_playback.py` includes the legitimate `proposal_id` addition. |
| Scope proof | **PASS** | `git diff --name-status main...HEAD` lists only the allowed implementer files (`examples/**`, `tests/unit/**`, `docs/guides/RUN_GUIDE.md`, `docs/engineering/AUDIT_ANSWERS.md`) plus the auditor-owned `docs/engineering/AUDIT_REPORT.md` (prior R1 commit); forbidden-path diff empty; `git diff --check` clean; `bash automation/workflow/check-role-scope.sh implementer 43e6241` → `check-role-scope: OK (implementer, base=43e6241)` (rc=0). No new dependency, generated benchmark artefact, world fixture, migration, scenario, `src/`, tool or workflow script changed; no provider/benchmark run was made (no manifest move expected). |
| Integration / concurrency (not applicable to diff) | **N/A** | The diff touches no `src/`, migration, fixture or harness code, and D92-D7 requires only the Docker-free gates above. R1 already recorded the sandbox-only testcontainers limitation (integration/concurrency green on merged D91); nothing in this examples-only diff changes engine/database behaviour. |

## Findings (blocking)

None.

## Findings (non-blocking)

None.

## Blockers

None.

## Required remediation for this gate

None. The D92 branch is ready for the architect to request merge approval; the README
milestone/status row remains architect-owned.
