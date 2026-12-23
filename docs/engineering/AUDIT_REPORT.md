# AUDIT_REPORT

Gate: D87
Commit: 7e5dc3bf0163c94b7845a00ebd3717ddadb7d9c5
Verdict: PASS
Ready for merge: yes
Waiver: none
Benchmark: neutral — no re-stamp (examples/docs/tests-only; manifest unchanged, zero provider arms)

> Round 176 — independent feature audit of **D87** (two read-only demos: town 2D + society view,
> `examples/`-only). Contract read from `main`
> (`docs/engineering/TASKS.md`: `Gate: D87`, `Worktree: .worktrees/d87-demos`,
> `Branch: feature/d87-demos`, `Lifecycle: implementing`, `ImplementerWrite: —`, no `Waiver:`
> header), resolved with `automation/workflow/gate-root.sh --status` → `Gate: D87`,
> `Lifecycle: implementing`, `Branch: feature/d87-demos`, `Worktree:
> /Users/marcinnisio/Repos/socius-engine/.worktrees/d87-demos`, `HEAD: 7e5dc3b`,
> `Contains main: yes`, `Clean: yes`. All evidence was read and all commands were run from this
> worktree, not from `main`'s older `AUDIT_REPORT.md`. Feature evidence is
> `docs/engineering/AUDIT_ANSWERS.md` (`Gate: D87`, `Round: D87-R1`, `Status: READY_FOR_AUDIT`,
> `:3-5`). Read-only audit: only this report was written and committed on `feature/d87-demos`; no
> source, test, benchmark, world, automation, tool, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`,
> `CLEANUP_ANSWERS.md`, `README.md`, DOCX or thesis file was edited; nothing was merged or pushed.

---

## Verdict
PASS

D87 is complete within its declared examples/docs/tests-only scope and satisfies every decision
D87-D1–D9 and task D87-T1–T4. The branch diff at the audited commit is 6 files, +4,425/−245:
new `examples/bridge/server.py` (1100 lines), `examples/town2d/index.html` (1194 lines),
`examples/society/index.html` (805 lines), `tests/unit/test_d87_demo_bridge.py` (923 lines), plus
`docs/guides/RUN_GUIDE.md` and `docs/engineering/AUDIT_ANSWERS.md`. It contains no `src/`,
`benchmarks/`, `world/`, `migrations/`, `scenarios/`, `Makefile`, dependency/lockfile, tooling,
schema, fixture, thesis or DOCX change, and no inline-Cypher source-scan violation (demo-side
Cypher is under `examples/`, allowed by D87-D3). Under D84-D1 this is docs/tooling/examples/tests-
only (0 qualifying paths), so cleanup-D87 is skipped after merge and the architect folds the
handoff/candidates into housekeeping.

The gate's own features fired in the audited sample:

- **Bridge HTTP contract (replay, real `BaseHTTPRequestHandler` over in-memory transport): 21
  passed / 1 named environment skip** in `tests/unit/test_d87_demo_bridge.py` (22 collected):
  health, feed cursor paging/shape, 9 invalid-query 400 cases, fixture world/source/deterministic
  layout, graph-failure fallback, graph-source label, society shape/metrics, replay POST 409
  (say/act/malformed), 404/405/traversal routing, static views/no external URLs, CLI defaults,
  empty trace, and live POST receipts with rationale fill.
- **Live participant POST path (unit fake engine, no DB/LLM): 3 valid `PlayerReceipt` responses**
  (`/api/say` 1, `/api/act` 2 — one auto-filled rationale, one explicit) and **4 malformed
  requests → 400**.
- **Deadline default is 120000 ms** (`DEFAULT_DEADLINE_MS` and argparse default asserted); the
  live loop passes `args.deadline_ms` to `engine.step()` (`examples/bridge/server.py:1058`).
- **Static views**: both single-file HTML views exist, each has a `<canvas>`, the forbidden
  substring scan (`http://`, `https://`, `cdn`) has 0 matches, and both extracted scripts pass
  `node --check`.
- **Real TCP loopback bind test: 0 executed in this sandbox (negative result, environment-limited)**
  — `test_cli_defaults_deadline_120000_and_localhost_contract` records a named skip on
  `PermissionError [Errno 1]` from the Seatbelt role sandbox's missing `network-bind`. The same
  test asserts the parser defaults and builds the bridge on this host and performs the ephemeral
  `127.0.0.1` TCP `/api/health` check where loopback bind is permitted; the full contract is
  independently exercised in-process here.
- **Provider arms: 0** (negative result by D87-D1/D87-D4 — examples/tests/docs-only, no provider
  pair; manifest hash unchanged at
  `d2c2f51f003586aa8562b10b12d521b1f09155ba70f69302608761695ae5a7e3`).

## Tree audited

| Field | Value |
|---|---|
| Worktree | `/Users/marcinnisio/Repos/socius-engine/.worktrees/d87-demos` (matches `TASKS.md`) |
| Branch | `feature/d87-demos` |
| HEAD (audited) | `7e5dc3bf0163c94b7845a00ebd3717ddadb7d9c5` (`feat(D87): read-only demo bridge + town 2D and society views`) |
| Main at audit | `ebc70cca94b040924ac084573a3941c71d875de0` (`Contains main: yes`; `git merge-base --is-ancestor main HEAD` rc=0) |
| Worktree status | clean at audit start and after all checks (`git status --porcelain` empty) |
| Branch diff vs `main` | 6 files, +4,425/−245 |
| Forbidden / sensitive-path diff | `src/**`, `benchmarks/**`, `world/**`, `migrations/**`, `scenarios/**`, `Makefile`, `pyproject.toml`, `uv.lock`, `docs/thesis/**`, `docs/engineering/TASKS.md`, `docs/engineering/BACKLOG.md`, `docs/engineering/TECH_DEBT.md`, `README.md` → empty |
| Waiver | none |

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| Contract / worktree resolution | PASS | `automation/workflow/gate-root.sh --status` → `Gate: D87`, `Lifecycle: implementing`, `Branch: feature/d87-demos`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d87-demos`, `HEAD: 7e5dc3b`, `Contains main: yes`, `Clean: yes`. `git rev-parse HEAD main` → `7e5dc3bf0163c94b7845a00ebd3717ddadb7d9c5`, `ebc70cca94b040924ac084573a3941c71d875de0`; `git merge-base --is-ancestor main HEAD` rc=0. `bash automation/workflow/check-role-scope.sh implementer main` → `check-role-scope: OK (implementer, base=main)` (rc=0); `git diff --check` clean (rc=0). |
| D87-T1 / D2 live + replay bridge ownership | PASS | `examples/bridge/server.py`: live loop acquires `DriverLock` before touching the world (`:1010`, released `:1015`), clears a stale demo trace under `--out` (`:1012-1013`), calls `seed_world(..., reset=True)` (`:1017`), `create_engine(...)` with `mock`, `system2_enabled=True`, `system2_every`, `interactive`, explicit `trace_path` (`:1018-1029`), binds one participant client `engine.bind_client(args.player, args.agent)` (`:1042`), and runs `await engine.step(deadline_ms=int(args.deadline_ms))` (`:1058`) with `--tick-pause` (`:1062-1063`) and `--ticks` stop cap (`:1060-1061`). Defaults: `/tmp/socius-demo` (`:65`), port 8765 (`:66`), deadline 120000 (`:67`); argparse flags `:875-939`. Replay mode (`run_replay`, `:961-986`) starts no engine/LLM/seed and reads `TraceView`/`TraceCursor` (`_read_page` `:541-543`, `_all_reports` `:549-558`). `_BridgeHTTPServer` binds only `("127.0.0.1", port)` (`:858-869`), no auth (disclosed in module docstring, landing page, RUN_GUIDE). Test `test_cli_defaults_deadline_120000_and_localhost_contract` (`tests/unit/test_d87_demo_bridge.py:675-762`) asserts `deadline_ms == 120_000`, `port == 8765`, `out == "/tmp/socius-demo"`, and loopback-only server address when bind is permitted. |
| D87-T1 / D3 read-only world data + deterministic layout | PASS | `_WorldProvider` (`examples/bridge/server.py:336-430`) performs read-only `READ_ACCESS` Cypher for locations/agents/`LOCATED_IN`/`KNOWS`/`CONNECTS`/tasks and labels `world_source: "graph"` or falls back to fixture with `world_source: "fixture"` (`_fixture_snapshot`, `:252+`; get `:410-426`). `layout_for` (`:205-230`) is a deterministic BFS over the undirected route graph on a square grid; no coordinates come from the engine/fixtures. Tests: `test_world_fixture_source_and_deterministic_layout` (`:476`), `test_world_graph_read_failure_falls_back_to_fixture` (`:522`), `test_world_graph_source_uses_graph_snapshot_when_available` (`:831`), `test_layout_for_is_deterministic_for_single_and_empty` (`:547`). Independent replay check on `benchmarks/evidence/run-1/trace.jsonl` (2 ticks, graph disabled) produced `world_source=fixture tick=1 locations=4 routes=3 agents=20 knows=19 layout={'loc_0000':{'x':0.25,'y':0.25},'loc_0001':{'x':0.75,'y':0.25},'loc_0002':{'x':0.25,'y':0.75},'loc_0003':{'x':0.75,'y':0.75}}`, matching A5. |
| D87-T1 / D4 HTTP contract + static serving | PASS | `DemoBridge.health/feed/world/society/say/act` (`examples/bridge/server.py:562-722`) and `_BridgeHandler.do_GET/do_POST` (`:772-855`): health `{ok,mode,tick,session_id}`; feed `{cursor,rows:[...]}` with required row/agent/command fields incl. rationale and dialogue, `after` default -1, `limit` bounded 1..100, invalid → 400 JSON (`:781-792`, `_int_query_param` `:485-494`); world and society shapes as specified; replay POST 409 `replay_mode` before body parse and live body validation 400; `act` auto-fills rationale `"player action"` (`:715-717`); unknown route 404 JSON, wrong method 405 JSON; static `/`, `/town2d/`, `/society/` served with traversal-safe `_static_target` (`:728-738`). Tests: `test_health_reports_replay_mode_and_tick` (`:361`), `test_feed_cursor_paging_and_row_shape` (`:367`), `test_feed_invalid_query_returns_400_json` (`:465`, 9 cases), `test_post_say_and_act_refused_409_in_replay` (`:590`), `test_unknown_routes_return_404_json` (`:614`), `test_static_views_exist_and_reference_no_external_resources` (`:638`), `test_live_post_say_and_act_return_player_receipts_and_fill_rationale` (`:765`), `test_empty_replay_trace_reports_start_cursor` (`:897`). Independent replay smoke reproduced health/feed/world/society and both 409 POST responses exactly. |
| D87-T2 / D5 town 2D view | PASS | `examples/town2d/index.html`: single-file vanilla JS + Canvas 2D, no build step/external resources. One square per agent positioned from `location_key` + layout (`computeTargetPositions`, `:548`, `slotOffset`, `:537`); cognitive state distinguished by colour (`TOWN_COLORS`/`cognitiveColor`, `:279-331`) plus in-square marker (ACTIVE dot, ROUTINE bar, ASLEEP `z`), degraded agents get red outline + `!`; speech bubbles draw `commands[].dialogue` (`drawSpeechBubbles`, `:632`, `:880`); movement arrows on location change (`drawMovementArrows`, `:681`, `:802`); click agent → side panel with name/role/mood/energy/gold, last action, last **Thought (last rationale)** and recent dialogue (`updateUI`, `:939`, thought at `:1038-1040`); tick clock/active/deferred/degraded/S2 ticker (`:236-244`, `:939-978`); say input `POST /api/say` (`:1146`) and WAIT button `POST /api/act` (`:1164`); `/api/world` failure shows "world unavailable" banner/marker while feed polling continues (`:460-500`, `:910`, `:983`, `:1058`). `node --check` on the extracted script rc=0; forbidden substring scan 0 matches. |
| D87-T3 / D6 society view | PASS | `examples/society/index.html`: single-file vanilla JS + Canvas 2D, no external resources. Trust graph from `/api/world` agents/`knows` with edge width/opacity/colour driven by trust magnitude and affinity and arrowhead (`drawTrustGraph`, `:405-510`) plus edge/density/mean-degree/nodes stats (`:740-748`); task bar from `/api/society.tasks` (`updateTaskBar`, `:653-690`); speech volume per agent (`drawSpeechChart`, `:514-580`); activation/routine histogram (`drawActivationChart`, `:582-649`); S2 reflection timeline (`updateS2Timeline`, `:692-711`); feed/world/society/health polling with cursor pagination (`:307-370`). `node --check` rc=0; forbidden substring scan 0 matches. |
| D87-T4 / D7 tests | PASS | `tests/unit/test_d87_demo_bridge.py` builds synthetic `TickReport` rows in `tmp_path`, drives the bridge's real `BaseHTTPRequestHandler` in-process (no DB/network/LLM), and covers every D87-D7 assertion (health replay, feed cursor paging/invalid 400, world deterministic layout/keys/`world_source`, society shape, replay POST 409, unknown route 404 JSON, both HTML files exist with no external URLs). `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit/test_d87_demo_bridge.py -q -o addopts="" -p no:cacheprovider -rs` → `21 passed, 1 skipped in 0.13s` (skip = named environment-limited loopback bind, `:695`). Full fast suite: `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` → `1971 passed, 1 skipped in 8.49s` (rc=0). |
| D87-T4 / D9 docs + A4 known limits | PASS | `docs/guides/RUN_GUIDE.md:209-281` adds §12 with live and `--replay` bridge commands, URLs, JSON contract, and known limits; `:294-299` states the core has no built-in web UI and `--tui` remains accepted-and-discarded. A4 discloses replay fixture fallback, no auth/localhost only, demo-side layout, demo-local society approximations (trust formulas match `benchmarks/harness/metrics.py:2421-2446`; speech/activation from trace rows; S2 timeline from cumulative `system2_last_committed`, at most one entry per tick), and that live smoke was optional/not run. |
| Scope proof (D87-D1/D8) / cleanup-skip / manifest | PASS | `git diff --name-only main...HEAD` = `docs/engineering/AUDIT_ANSWERS.md`, `docs/guides/RUN_GUIDE.md`, `examples/bridge/server.py`, `examples/society/index.html`, `examples/town2d/index.html`, `tests/unit/test_d87_demo_bridge.py`. `git diff --name-only main...HEAD -- src benchmarks world migrations scenarios Makefile pyproject.toml uv.lock docs/thesis docs/engineering/TASKS.md docs/engineering/BACKLOG.md docs/engineering/TECH_DEBT.md README.md` → empty. `TECH_DEBT.md` untouched; candidates handed off in `AUDIT_ANSWERS.md` A8 (D87-D8). No dependency change (bridge uses existing stdlib + existing `neo4j` driver). Independent manifest `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python tools/prompt_manifest.py manifest --s2 --out /tmp/d87-audit-manifest.json` → sha256 `d2c2f51f003586aa8562b10b12d521b1f09155ba70f69302608761695ae5a7e3`, unchanged. Zero provider arms; 0 qualifying paths, so cleanup-D87 is skipped per D84-D1. |
| `make audit` | PASS | `UV_CACHE_DIR="$PWD/.venv/.cache/uv" make audit` (from worktree) → `audit: 0 fail, 0 warn, 12 info` (rc=0), including `INFO dead-ref 1558 path-like tokens checked in 31 docs; 26 allowlisted/historical` and `INFO gate-status README gate-status block matches 120 closed gates`. |
| Lint / format / typecheck | PASS | `make lint` → `All checks passed!` and `325 files already formatted` (rc=0). `make typecheck` → `Success: no issues found in 115 source files` and `Success: no issues found in 2 source files` (rc=0). `make test-prompts` → `PASS prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)` (rc=0). |
| Preflight / independent syntax+replay checks | PASS | `bash automation/workflow/preflight.sh` → `preflight: 0 fail, 1 warn` (rc=0; warn = 19 pre-existing recorded headless sandbox network denials). Extracted inline scripts from both HTML views `node --check` rc=0; `grep -inE "http://|https://|cdn"` on both HTML views → no matches. Independent replay smoke on a 2-tick slice of `benchmarks/evidence/run-1/trace.jsonl` reproduced health, feed rows/commands, world, society and both replay 409 responses. |

## Blockers

None.

Non-blocking notes:

- **Environment-limited verification (not a finding):** the real ephemeral-port `127.0.0.1` bind
  test is a named skip in this Seatbelt role sandbox (`[Errno 1] Operation not permitted`), matching
  the implementer's disclosure; it runs on a host/CI without the sandbox bind denial. The full HTTP
  contract is exercised in-process over the real handler, and the in-process design matches D87-D7's
  no-network requirement.
- **Live-loop test coverage (not a gate blocker):** the `engine.step(deadline_ms=...)` call is
  verified by code inspection (`examples/bridge/server.py:1058`) and the parser-default test
  (`tests/unit/test_d87_demo_bridge.py:678-679`); D87-D7 does not require a live-loop integration
  test, and the live provider smoke is explicitly optional (A5). Live mode's create/seed/bind flow
  remains unit/CI-covered only indirectly; a future widening of the example tests could stub
  `_run_live_async`.
- **Architect housekeeping (handed off in `AUDIT_ANSWERS.md` A8):** add the architect-owned
  one-line README pointer to the optional demos under `examples/`, record the D84-D1 cleanup skip
  (0 qualifying paths), and fold the three TD candidates (bridge outside mypy strict; demo-side
  inline Cypher if the scan ever widens repo-wide; cumulative `system2_last_committed` S2 timeline
  approximation) into housekeeping.
- **Environment note:** `make test-fast` was run with `LLM_API_KEY`/`LLM_SYSTEM2_API_KEY` unset
  because this launcher exports them and the pre-existing `test_settings_defaults_to_no_key`
  expects an isolated env (same workaround recorded in the D85 audit).

## Required remediation for this gate

None. D87 is ready for the architect to request merge approval. Only
`docs/engineering/AUDIT_REPORT.md` was written and committed on `feature/d87-demos`; `TASKS.md`,
`BACKLOG.md`, `TECH_DEBT.md`, `README.md`, `AUDIT_ANSWERS.md` and all source, test, benchmark,
world, thesis and DOCX files were not edited by the auditor. Per D84-D1, after merge the architect
records the D87 **cleanup skip** in housekeeping and opens no cleanup-D87 worktree or loop.
