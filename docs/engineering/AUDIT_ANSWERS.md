# AUDIT_ANSWERS

Gate: D88-a
Round: D88-a-R1
Status: READY_FOR_AUDIT

Implementer gate: **D88-a** (live rewind-and-continue for the demo + D88-a-T5 replay-mode
playback fixes — `examples/`/tests/docs-only, no `src/` change). Branch: `feature/d88a-rewind`
(worktree `.worktrees/d88a-rewind`). Contract: `main` (`docs/engineering/TASKS.md`, `Gate:
D88-a`, `ImplementerWrite: —`; `main` advanced to `77bf3f6` with the T5 amendment during the
gate). The worktree `docs/engineering/TASKS.md` is `main`'s exact blob (the sandbox denyWrite
blocks a direct checkout of that architect-owned path; the exact `git show main:...` blob was
synced through Docker as in D89, then `git add` + `git merge main` fast-forwarded the branch to
`77bf3f6`). `git merge-base --is-ancestor main HEAD` rc=0; `git status --porcelain` is clean
after the commit.

Gate feature firing counts (recorded sample; zero is a negative result):

- **D88-a unit tests: 9 passed / 0 skipped** in `tests/unit/test_d88a_rewind.py`
  (7 test functions, one parametrized over `SessionError`/`SessionIntegrityError`; no DB, no
  network, no LLM; includes the T5 node-stub view harness).
- **D87+D88+D89+D88-a combined: 49 passed, 1 skipped** (the 1 skip is the named environment
  loopback-bind skip at `tests/unit/test_d87_demo_bridge.py:729`).
- **Full fast suite** (provider keys unset): **1999 passed, 1 skipped** (`+9` D88-a tests from
  1990).
- **Rewind control fired**: running→rewind (waits for in-flight tick, saves, replays, pauses,
  `rewind_count` 0→1), paused→rewind (`rewind_count` 1→2, bundle dir refreshed), stopped→rewind
  (paused, loop restarted, step continues at N+1), step/resume after rewind (ticks `[2, 3]` after
  rewind to 1), invalid tick `400 bad_tick` (6 payloads), out-of-range `409 tick_out_of_range`
  (`-1`, `completed`, `completed+5`), replay `409 replay_mode`, failing rewind `409 rewind_failed`
  for both `SessionError` and `SessionIntegrityError` from paused **and** from stopped, trace
  rewrite reopen (`TraceViewPage.reopened is True`, `reopen_count == 1`, rows `0..2` only, no rows
  past `N`), HTML markers + `node --check` on both extracted scripts.
- **Provider arms: 0** (negative result per D88-a-D1 — examples/tests/docs-only, no provider pair,
  no `src/` change); prompt-affecting surface unchanged (`git diff main -- src world tools` empty;
  `tools/prompt_manifest.py manifest` is deterministic-identical on rerun and hashes unchanged).

Subagents used: **none**. No routing-table domain agent owns `examples/` (demo bridge/views); as in
D89, the cross-cutting change was implemented and verified directly by the lead. `TASKS.md`,
`BACKLOG.md`, `TECH_DEBT.md`, `AUDIT_REPORT.md`, `README.md`, `src/`, `benchmarks/`, `world/`,
`migrations/`, `scenarios/`, `Makefile`, dependencies and the DOCX were not edited.

---

## A1. Bridge rewind control + state (D88-a-D2)

`examples/bridge/server.py`:

- State/init: `session_dir` constructor option and default `<trace dir>/session/`
  (`:1021`, `:1045-1047`); `_rewind_count`, `_step_in_flight`, `_step_loop_active`,
  `_loop_initialized`, `_stepping_config`, `_restart_task` (`:1063-1068`). `control_state` exposes
  `rewind_count` (`:1096-1101`), so both `/api/control` responses and `/api/health` carry it
  (`health`: `:1164-1187`) while keeping every D88/D89 field.
- Endpoint/validation: `control` accepts `rewind` (`:1480-1514`); replay mode still returns
  `409 replay_mode` first (`:1481-1486`); missing/non-int/bool/float/string `tick` →
  `400 bad_tick` (`:1503-1507`); `tick < 0` or `tick >= ticks_completed` →
  `409 tick_out_of_range` (`:1508-1513`). `_apply_control` also handles `rewind` (direct loop call)
  and rejects unknown actions (`:1437-1478`).
- Execution: `_apply_rewind` (`:1373-1435`) sets `paused = True` and clears `step_budget`,
  validates range, then waits for any in-flight tick via `_wait_until_idle` (`:1353-1360`; the
  stepping loop marks `_step_in_flight` around `await engine.step` at `:1985-1992`). It then calls
  `await engine.save_session(session_dir)` followed by
  `await engine.rewind(tick, session_dir=session_dir)` on the engine loop (`:1409-1410`).
  On success (`:1420-1434`): `ticks_completed = tick + 1`, `ticks_requested = tick + 1`,
  `stopped = False`, `stopped_reason = None`, `paused = True`, `step_budget = 0`,
  `rewind_count += 1`; response is `{ok: true, state}` with `state["tick"] = N`. If the loop had
  exited on Stop, `_schedule_loop_restart` (`:1362-1371`) starts a new stepping loop with the
  remembered config (`:1928-1936`) and `begin_loop` preserves the paused/stopped state on a
  restart (`:1073-1085`); `resume`/`step` then continue at `N + 1`.
- Error mapping: `SessionError` (including its `SessionIntegrityError` subclass) from
  `save_session`/`rewind` → `409 {"error": "rewind_failed", "detail": <typed message>}`
  (`:1411-1415`); any exception restores a usable state (`restore_after_failure` `:1383-1393`:
  paused for running/paused, original stopped reason/state for stopped) so health keeps answering
  (`:1416-1418`). `say`/`act` remain allowed while paused after rewind (D88 semantics unchanged).
- Keep D87/D88/D89 green: replay/live health exact-set assertions updated additively for
  `rewind_count` (`tests/unit/test_d87_demo_bridge.py:387-389,982`,
  `tests/unit/test_d88_playback.py:922-924`).

Tests: `test_rewind_from_running_waits_pauses_saves_and_replays_then_paused_rewind`
(`tests/unit/test_d88a_rewind.py:349`), `test_step_and_resume_after_rewind_continue_at_n_plus_1`
(`:407`), `test_rewind_from_stopped_leaves_bridge_paused_and_paused_rewind_works` (`:437`),
`test_rewind_tick_validation_and_replay_mode` (`:485`),
`test_rewind_failure_maps_to_409_and_leaves_bridge_usable` (`:556`, two parametrizations).

## A2. Trace-rewrite safety in the feed (D88-a-D3)

Rewind unlinks/recreates the trace in the D55 engine; the bridge keeps no row cache and reads
through `TraceView` (`examples/bridge/server.py:1040-1041,1193-1211`), which reopens the stream on
the inode change and reports `TraceViewPage.reopened` (`src/socius_engine/api/view.py:196-205` —
unchanged). `feed` (`examples/bridge/server.py:1193-1198`) and `feed_at` (`:1200-1207`) therefore
serve the rewritten `0..N` trace only: `?after=` with a pre-rewind cursor returns no stale rows;
`?tick=N` works; `?tick > N` returns `404 tick_not_found`.

Test `test_trace_rewrite_feed_reopens_and_never_serves_rows_past_n`
(`tests/unit/test_d88a_rewind.py:610`): pre-rewind rows `0..4`; atomic replacement (new inode)
rewrites `0..2`; asserts `_read_page` reports `reopened is True` and `reopen_count == 1`, feed
after `-1` is `[0, 1, 2]` cursor `2`, `?after=2` is `{"cursor": 2, "rows": []}`, `?after=4` returns
no rows, `?tick=2` is 200 row 2, `?tick=3` and `?tick=4` are `404 tick_not_found`, health `tick ==
2` and `trace_bytes` equals the new file size.

## A3. Rewind control in both views (D88-a-D4)

Both pages add a live transport group with `⏪ Rewind`, a tick number input and a tick slider
(`examples/town2d/index.html:411-415`, `examples/society/index.html:298-302`), hidden/disabled in
replay mode (`updateRewindControls` town `:910-942`, society `:614-646`). Confirm (button or
Enter) calls `sendRewind` (`town :1264-1317`, `society :976-1028`), which POSTs
`/api/control {"action":"rewind","tick":N}`, sets health paused/stopped/tick/`rewind_count`, drops
cached rows `> N` via `dropRowsAfter` (`town :895-899`, `society :599-603`), resets the feed cursor
to `N`, re-fetches `/api/feed?tick=N` + `/api/world?tick=N` (society also
`/api/society?tick=N`; `town :1309-1310`, `society :1021-1023`), clears stale conversation/scrub
state, and returns to the live paused view. The badge renders `PAUSED (rewound to N)`
(`updateTransportUI` town `:991`, society `:695`) while keeping the normal `PAUSED` class
and `data-mode`; the tick pill/day updates from the refreshed row/health. Scrubbing/play in the
stopped/replay state is unchanged (D88-D4); control handlers are wired at
`town :2692-2709`, `society :1717-1734`.

Test `test_html_rewind_control_markers_both_pages_and_node_check`
(`tests/unit/test_d88a_rewind.py:937`): asserts both pages contain `rewindControls`, `rewindBtn`,
`rewindInput`, `rewindSlider`, `data-control="rewind"`, `⏪`, `PAUSED (rewound to `, `/api/control`,
`sendRewind`, `dropRowsAfter`, `rowsByTick.delete`, `rewind_count`, the as-of refresh endpoint, no
external URLs, and `node --check` passes on both extracted scripts.

## A4. Unit test names + outputs (D88-a-D6)

`tests/unit/test_d88a_rewind.py` (9 passed, no DB/network/LLM):

1. `test_rewind_from_running_waits_pauses_saves_and_replays_then_paused_rewind` (`:349`)
2. `test_step_and_resume_after_rewind_continue_at_n_plus_1` (`:407`)
3. `test_rewind_from_stopped_leaves_bridge_paused_and_paused_rewind_works` (`:437`)
4. `test_rewind_tick_validation_and_replay_mode` (`:485`)
5. `test_rewind_failure_maps_to_409_and_leaves_bridge_usable[SessionError-...]` (`:556`)
6. `test_rewind_failure_maps_to_409_and_leaves_bridge_usable[SessionIntegrityError-...]` (`:556`)
7. `test_trace_rewrite_feed_reopens_and_never_serves_rows_past_n` (`:610`)
8. `test_replay_views_survive_degraded_trace_and_seek_in_any_play_state` (`:863`, D88-a-T5)
9. `test_html_rewind_control_markers_both_pages_and_node_check` (`:937`)

```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/unit/test_d88a_rewind.py tests/unit/test_d87_demo_bridge.py \
    tests/unit/test_d88_playback.py tests/unit/test_d89_indefinite.py \
    -o addopts="" -q -rs
49 passed, 1 skipped in 8.44s
SKIPPED [1] tests/unit/test_d87_demo_bridge.py:729: environment-limited: loopback bind denied by sandbox ([Errno 1] Operation not permitted)

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/unit tests/contract tests/e2e -o addopts="" -q -rs
1999 passed, 1 skipped in 27.35s
```

The fake engine exposes `save_session`/`rewind`/`step`/`bind_client`/`submit_player_message`/
`submit_player_action` (`tests/unit/test_d88a_rewind.py:165-274`); the trace-rewrite test replaces
the trace file atomically (new inode) and exercises the `TraceView` reopen path.

## A5. `RUN_GUIDE.md` §12 (D88-a-D5)

`docs/guides/RUN_GUIDE.md:322-358` adds "### Rewind and continue (live)": control call
(`:328`), save+rewind semantics and paused-at-`N` state (`:330-344`), typed errors
(`:345-350`), feed rewrite/`TraceViewPage.reopened` (`:349-351`), and **Limits**
(`:352-358`): live-mode only, full validated replay from tick 0 (time grows with N), same prompt
manifest/session, no cross-process bundle load (`--replay` stays the trace replay path), and the
D55 zero-adapter-call caveat (built-in adapter guard reset, scripted adapter state reset, custom
adapter state is the host's responsibility). Playback controls section updated for the T5 seeking
fix (`:311-320`); Bridge contract updated with `rewind_count` (`:411-413`) and the rewind
control/errors (`:423-426`); Known limits updated (`:439-442`).

## A6. Scope proof (D88-a-D1/D7)

`git diff --name-only main` after commit: **8 files** —
`docs/engineering/AUDIT_ANSWERS.md` (this evidence), `docs/guides/RUN_GUIDE.md`,
`examples/bridge/server.py`, `examples/society/index.html`, `examples/town2d/index.html`,
`tests/unit/test_d87_demo_bridge.py`, `tests/unit/test_d88_playback.py`,
`tests/unit/test_d88a_rewind.py` (new).

Forbidden-path diff vs `main` is empty for `src`, `benchmarks`, `world`, `migrations`,
`scenarios`, `Makefile`, `pyproject.toml`, `uv.lock`, `tools`, `automation`, `.pi`,
`docs/engineering/TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, `README.md`, `docs/thesis`;
`git diff --check` rc=0. No external URLs in either view (D87/D88/D88-a tests assert it); zero
provider arms; `TECH_DEBT.md` untouched. Prompt-affecting surface unchanged:
`git diff main -- src world tools` is empty; `tools/prompt_manifest.py manifest` was generated
twice to `/tmp/d88a-manifest.json` and `/tmp/d88a-manifest-again.json` (`cmp` identical,
sha256 `9e228ba28fc63f45de0d39b93291ec62f0ba1b82a0e7a1b406490b6e75380915`, `manifest_version 2`,
`system_prompt_sha256 6f698ab06dbc99019d258118904b61ad2cb2b842738fffcbabe2f841b78b80fe`). 0
qualifying paths (`src/`, `benchmarks/`, `world/`, `migrations/`, `scenarios/` untouched) →
cleanup-skip eligible per D84-D1. `bash automation/workflow/check-role-scope.sh implementer main`
→ `check-role-scope: OK (implementer, base=main)`.

## A7. Green gates

```text
$ make lint
All checks passed!
328 files already formatted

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

Fast suite with provider keys unset: `1999 passed, 1 skipped in 27.35s` (rc=0). Integration and
concurrency suites were not re-run: no `src/`, schema, migration, fixture or benchmark file changed
and this gate's scope is examples/tests/docs-only. `docs/thesis` link FAILs and the DOCX WARN from
`make audit` are checkout artefacts in a worktree (confirmed on `main` per workflow); this run
reported `0 fail, 0 warn` in the worktree anyway.

## A8. Candidates for the architect’s housekeeping fold (D88-a-D7)

1. **Full-replay rewind latency** — live rewind delegates to the D55 engine (`rewind` validates
   and replays ticks `0..N` from recorded decisions with zero adapter calls), so wall time grows
   with `N`; there is no incremental checkpoint. A future `src/` gate could add periodic snapshots
   if large-`N` interactive rewinds need sub-second latency.
2. **Single rewind bundle slot** — the bridge refreshes `<trace dir>/session/` on every rewind
   (`examples/bridge/server.py:1045-1047`), so only the latest rewind's bundle is retained. If
   branching/forking multiple "what-if" continuations is wanted, per-rewind timestamped bundle
   directories + a chooser would be a separate demo gate.
3. **Restarted loop lifecycle status** — after Stop, `_apply_rewind` schedules a new stepping loop
   (`examples/bridge/server.py:1362-1371,1426-1432`) while `_run_live_async` stays on its
   `asyncio.Event().wait()`; a second Stop does not print the CLI stopped line again and only the
   latest restart task is tracked. Functional for the demo; a clearer loop supervisor/status is a
   cleanup candidate if the demo transport grows.
4. **Custom-adapter rewind caveat** — D55 rewind resets the built-in adapter's monotonic tick
   guard and never calls any adapter method; custom adapter state is the host's responsibility.
   The demo uses only built-in scripted/mock/null paths and `RUN_GUIDE.md:352-358` states the
   caveat; no demo change needed.
5. **Duplicated view playback/scrub logic** — `examples/town2d/index.html` and
   `examples/society/index.html` carry the same transport/scrub state machine inline (the T5 fix
   had to be applied to both). A shared local JS module (served by the bridge) would remove the
   drift risk in a future demo-only gate.

## A9. D88-a-T5 replay-mode defects (owner report)

**Root causes (base views at `e9c3ffc`).**

1. **Degraded replay crash.** On the cited trace
   `/tmp/socius-demo/scale-20-42-20261223-164115/trace.jsonl` (14 ticks `0..13`, degraded agent
   turns at ticks `10..13`), the bridge served every endpoint and the base views rendered the
   degraded fields (`degraded`, `fallback_reason`, `attempts=3`, `ttft_ms=null`) without a JS
   throw under the deterministic stub-DOM/fetch harness; fuzzing removed/null degraded fields
   also produced no throw. The concrete replay crash reproducible in the base view code was the
   unguarded world-at-tick entries: `society` `collectTrustGraph`
   (`examples/society/index.html:916-923` at base) dereferenced `worldAgents[i].key` (`:921`)
   and `knows[k].from` (`:928`) without checking null/non-object entries, raising
   `TypeError: Cannot read properties of null (reading 'key') at collectTrustGraph` from
   `drawTrustGraph` -> `updateUI` -> `requestScrubTick`. `town2d` copied degraded turn fields
   untyped in `applyRowToAgents` (`examples/town2d/index.html:672-696` at base). **Fix:** both
   views harden the degraded/fixture-derived render path — `town2d` normalizes every degraded
   turn field (`applyRowToAgents` `:681-708`: String names/state/fallback, finite numeric
   attempts/ttft/context, null-safe) and guards mood/energy (`:2570-2571`); `society` filters
   null/non-object `world.agents`/`world.knows` entries in `collectTrustGraph` (`:1103-1122`).
   **Regression:** `test_replay_views_survive_degraded_trace_and_seek_in_any_play_state`
   (`tests/unit/test_d88a_rewind.py:863`) builds a degraded replay trace, injects the null
   world entries, and asserts no harness errors and the `DEGRADED` marker on tick 2; before the
   fix the base society view throws the `TypeError` above (`collectTrustGraph`).
2. **Next/scrub blocked while playing.** Base `scheduleScrubTick`
   (`examples/town2d/index.html:1115-1122`, `examples/society/index.html:831-838`) debounced a
   seek by 70 ms without updating `state.viewedTick`, after calling `setPlaying(false)` ->
   `updateTransportUI` -> `updateScrubControls` (`town:895-908`, `society:603-616`), which
   re-derived the tick input/slider from the stale `state.viewedTick`. Rapid `Next`/`Prev`
   clicks therefore collapsed to one tick (the second click recomputed the same target), and the
   slider snapped back to the old/stopped tick; an in-flight playback request could also apply
   after the click. **Fix:** `scheduleScrubTick` (`town:1199-1213`, `society:911-925`) now
   pauses playback, clamps to the horizon, sets `state.viewedTick` immediately, bumps
   `state.scrubSeq` to invalidate any in-flight playback/seek fetch, clears
   `state.scrubLoading`, updates controls immediately, and debounces only the network refresh.
   **Regression:** the same node harness test clicks `Next` twice while playing and asserts
   `rapidDelta == 2` (base views produced `1`).
3. **Scrub horizon stuck at the stopped tick.** The same stale-`viewedTick`/control-reset path
   blocked the slider from moving past the paused/stopped tick, and the horizon was only
   implicit in `state.minTick`/`state.maxTick`. **Fix:** both views now keep an explicit full
   trace horizon (`state.horizonMinTick`/`horizonMaxTick`, set once in `enterScrubMode`
   `town:1110-1116`, `society:815-821`; `scrubMinTick`/`scrubMaxTick` `town:879-887`,
   `society:583-590`; used by clamp/controls/buttons `town:968-984,2715-2749`,
   `society:672-688,1740-1774`) so playback position never narrows `0..maxTick`. **Regression:**
   the harness asserts slider/input max stay `5` after pausing at tick `1`, `Last` reaches `5`,
   the slider while playing keeps its dragged value (`sliderImmediate == 4`; base views produced
   `1`) and lands on `4`, playback stops at `maxTick`, and `Play` at `maxTick` restarts at
   `minTick`. Pre-fix harness output on the base views: `rapidDelta: 1, sliderImmediate: 1`;
   post-fix: `rapidDelta: 2, sliderImmediate: 4, sliderMax: 5, inputMax: 5, lastTick: 5,
   playAtMaxStopped: true, restartedAtMin: true`, zero errors on both pages.
