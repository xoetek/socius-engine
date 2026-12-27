# AUDIT_ANSWERS

Gate: D92-a
Round: D92-a-R1
Status: READY_FOR_AUDIT

Implementer handoff for **D92-a** (show each agent's action type visibly in the demos,
`examples/`-only), worktree `.worktrees/d92a-action-label`, branch
`feature/d92a-action-label`, contract root `main` @ `b87db02` (`Gate: D92-a`,
`Lifecycle: implementing`, `ImplementerWrite: —`). `git merge main` →
`Already up to date.` (main `b87db023c8313d54ebc07a655f06f47c75747853` is an ancestor of the
branch). No `src/**`, `benchmarks/**`, `world/**`, `scenarios/**`, `migrations/**`,
`automation/**`, `tools/**`, `Makefile`, `README.md`, `TASKS.md`, `BACKLOG.md`,
`TECH_DEBT.md`, thesis/DOCX or bridge file was edited; no new dependency was added; `/api/feed`
and `/api/world` payload shapes are unchanged (the views read the existing `type`, `target`,
`target_location`, `dialogue`, `rationale` fields).

**Subagents used:** none. D92-a is `examples/`-only (two inline demo views + a unit test module +
one guide section); the routing table has no `examples/` category, so the lead implemented and
reviewed the diff directly and never dispatched the built-in `worker` or `tester`. No
`src/`/graph/orchestrator/inference/simulation/bench/tooling/docs-tool file was touched.

**Implementation summary**
- `examples/town2d/index.html` — one action-tag helper (`actionTargetDisplay`,
  `commandActionType`, `commandActionTarget`, `formatActionTag`, `latestActionTag`); latest
  action stored per agent from feed commands (`lastAction`) and reset on as-of replay; every
  committed command rendered in the conversation feed (dialogue keeps text + gains
  `[TYPE → target]`, non-speech actions get tagged `action` entries, rationale/thought entries
  kept and tagged); agent-list rows show `name · TYPE → target`; selected-agent `Last action`
  row shows the same tag; map hover tooltip adds `last action: TYPE → target` without selecting
  (bubble lane still capped at 3, no pile-up).
- `examples/society/index.html` — compact **Actions** panel (`#actionList`) showing the latest
  action per agent (`name · TYPE → target · t<tick>`) computed from the same feed rows as of the
  viewed tick (`computeLatestActions` filters `tick <= viewed`), so live/replay scrub/as-of-tick
  never leaks a future action; deterministic key-sorted output; empty state when no action exists
  as of that view.
- `docs/guides/RUN_GUIDE.md` — §12 note "Action labels (D92-a)" (`:414-426`).
- `tests/unit/test_d92a_action_label.py` — new 4-test module (no DB/network/LLM), synthetic
  replay trace built from real `TickReport`/`DispatchCommand` models and served through the real
  bridge for feed rows; browser behaviour driven with Node over a minimal DOM/fetch harness.

**Feature firing counts (unit scenario evidence; no provider/benchmark sample and no manifest
move for this examples-only gate):**
- **A1 conversation feed:** 6 committed commands across ticks 1–3 (`SPEAK_TO`, `WAIT`,
  `MOVE_TO`, `BEGIN_TASK`, `PAY_GOLD`, `IMPROVISE`) render **12** tagged entries
  (dialogue/action + kept rationale/thought entries) with **6** distinct action tags; the
  negative empty-tick view at tick 0 renders **0** tags (no stale/future action), and tick 1
  renders **2** tags only.
- **A2 agent list/panel:** tick-2 as-of view shows **2** agent latest-action labels with targets
  (`Kael · MOVE_TO → Karczma`, `Barris · BEGIN_TASK → task_alpha`) in the list, panel and
  tooltip; tick-1 view shows **2** tick-1 tags and **0** future `MOVE_TO` labels; tick-0 empty
  view shows **0** stale action tags.
- **A3 map label/tooltip:** **1** hovered agent tooltip carries `last action: MOVE_TO → Karczma`
  at tick 2 without selecting, and `last action: —` at empty tick 0; **0** extra map bubbles
  added (lane cap unchanged at 3).
- **A4 society Actions panel:** live tick-4 view shows **2** rows (latest committed tick-3
  actions); scrub tick 2 shows **2** rows (`MOVE_TO → Karczma`, `BEGIN_TASK → task_alpha`) with
  **0** future tick-3 rows; scrub tick 1 shows **2** tick-1 rows; empty tick 0 shows **0**
  rows/no stale action; a second tick-2 render is byte-identical (**1** deterministic comparison).
- **Negative results recorded:** no future-tick action appears in any earlier as-of view
  (0 leaks); empty tick 0 renders 0 actions in both views; no bridge/payload shape change.

---

## A1. D92a-T1 — town2d conversation feed tags every command (D2/D3.1)

**Code.**
- `examples/town2d/index.html:667-721` — action-tag helpers: `actionTargetDisplay` resolves
  agent keys through loaded names/agents and target locations through `locationName`, falling
  back to the stripped key; `formatActionTag` renders `TYPE` or `TYPE → target`;
  `latestActionTag` resolves a stored action + target at render time.
- `examples/town2d/index.html:829-855` — `applyRowToAgents` stores the latest command as
  `cinfo.lastAction = {type, target, targetLocation, tick}` (upper-cased type, raw keys kept for
  later name resolution); `:861-877` `refreshAgentsAsOf` clears `lastAction` before replaying rows
  `<= tick`.
- `examples/town2d/index.html:1516-1572` — `collectEntries(upToTick)` (already filtering
  `tick <= upTo`) tags every command: dialogue entry keeps its text and carries `actionTag`
  (`:1529-1541`), non-speech commands add a `kind: "action"` entry tagged with type (+ target)
  (`:1542-1554`), and the existing `kind: "thought"` rationale entry is kept and also tagged
  (`:1555-1568`).
- `examples/town2d/index.html:1650-1689` — `updateConversation` renders
  `<span class="conv-action">[TYPE → target]</span>` in dialogue, action and thought entry meta
  (`:1652-1679`), and omits an empty text block for action-only entries (`:1680-1688`); CSS at
  `:306` and `:293` (`conv-entry.action`).

**Test.** `tests/unit/test_d92a_action_label.py:523`
`test_town_conversation_feed_tags_dialogue_and_non_speech_actions` — real bridge replay feed for
ticks 0–4 (tick 1 `SPEAK_TO` + `WAIT`, tick 2 `MOVE_TO` + `BEGIN_TASK`, tick 3 `PAY_GOLD` +
`IMPROVISE`, ticks 0/4 empty) driven into `examples/town2d/index.html`; asserts the rendered
`#conversationList` contains `[SPEAK_TO → Barris]` + the dialogue `Cześć, Barris.` and the
non-speech tags `[WAIT]`, `[MOVE_TO → Karczma]`, `[BEGIN_TASK → task_alpha]`,
`[PAY_GOLD → Barris]`, `[IMPROVISE]`; all four rationale texts are still present; entry kinds are
`["action","dialogue","thought"]`; **12** tagged entries with the 6 exact distinct tags; and
`collectEntries(0)` has **0** tags while `collectEntries(1)` has only the tick-1 tags.

**Pre-gate baseline result.** FAILED on `main` (`git archive main` + this test module):
`assert '[SPEAK_TO → Barris]' in '<div class="conv-entry dialogue" …'` (no action tags were
rendered; baseline module run `4 failed in 0.93s`).

---

## A2. D92a-T2 — town2d agent list + selected panel latest action with target (D3.2)

**Code.**
- `examples/town2d/index.html:2838-2885` — selected-agent `Last action` row uses
  `latestActionTag(info) || "—"` (`:2847`, `<dt>Last action</dt><dd>` at `:2867`), so it shows
  `MOVE_TO → Karczma` rather than the bare type.
- `examples/town2d/index.html:2878-2902` — agent-list rows render
  `<span class="agent-action">· TYPE → target</span>` next to the name when a latest action exists
  (`:2886-2895`); CSS at `:336-343`.
- `examples/town2d/index.html:700-721` — `latestActionTag` resolves the stored action's target at
  render time, so a world/location/name payload arriving after the feed still resolves display
  names (falls back to the key).

**Test.** `tests/unit/test_d92a_action_label.py:584`
`test_town_agent_list_panel_and_tooltip_show_latest_action_with_target` — asserts live tick-4
list shows `PAY_GOLD → Barris` and `IMPROVISE`; as-of tick 2 shows
`MOVE_TO → Karczma` / `BEGIN_TASK → task_alpha` in `#agentList` and `#agentDetails`, and
`last action: MOVE_TO → Karczma` in `#agentTooltip`; as-of tick 1 shows
`SPEAK_TO → Barris` / `WAIT` with **0** future `MOVE_TO` in list/details and
`last action: SPEAK_TO → Barris` in the tooltip; empty tick 0 has **0** stale `SPEAK_TO`/`MOVE_TO`
labels and `last action: —`.

**Pre-gate baseline result.** FAILED on `main`: `assert 'PAY_GOLD → Barris' in '<button …'`
(list row had only the name/key; no latest-action label).

---

## A3. D92a-T3 — town2d map last-action label/tooltip (D3.3)

**Code.**
- `examples/town2d/index.html:2529-2530` — `updateTooltip` appends
  `last action: <latestActionTag(info) || "—">` for the hovered agent; visible on hover without
  selecting the agent square. No changes to `mapBubbleEntries`, `MAX_MAP_BUBBLES = 3`, or
  `placeAgentLabels`, so the D88-D5/D6 bubble cap and collision-avoiding map labels are unchanged.

**Test.** Same `tests/unit/test_d92a_action_label.py:584`
`test_town_agent_list_panel_and_tooltip_show_latest_action_with_target` calls
`t.updateTooltip("agent_0000", 120, 120)` without selecting (and the empty-tick test at `:752`
also calls it after clearing) and asserts `last action: MOVE_TO → Karczma` at tick 2,
`last action: SPEAK_TO → Barris` at tick 1, `last action: PAY_GOLD → Barris` before the empty
tick, and `last action: —` at tick 0.

**Pre-gate baseline result.** FAILED on `main`: `assert 'PAY_GOLD → Barris' in '<button …'`
(the same test's earlier agent-list assertion; a baseline tooltip had no `last action:` line).

---

## A4. D92a-T4 — society Actions panel as-of tick / replay scrub (D3.4, D4)

**Code.**
- `examples/society/index.html:394-397` — new compact `<section class="card span-12"><h2>Actions</h2><ul class="action-list" id="actionList"></ul></section>` panel markup; styles at `:245-271`.
- `examples/society/index.html:1863-1906` — `societyAgentName` / `societyLocationName` resolve
  display names from the world payload (fallback key) and `formatActionTag` renders
  `TYPE → target` / `TYPE`.
- `examples/society/index.html:1908-1940` — `computeLatestActions(upToTick)` walks
  `state.rowsByTick` rows with `tick <= upTo` in ascending tick order (never future rows), skips
  non-world `player:*`/actor keys, keeps the latest command per agent, and returns a
  key-sorted deterministic list with `{key,name,tick,type,target,tag}`.
- `examples/society/index.html:1942-1963` — `updateActionPanel` renders one
  `<li class="action-row" data-key data-tick>` per agent as `name · TYPE → target · t<tick>`,
  or `<li><span class="empty">No actions as of this tick.</span></li>` when none;
  `:2044` calls it from `updateUI` (so live polling, replay scrub and as-of-tick refreshes all
  refresh the panel).

**Test.** `tests/unit/test_d92a_action_label.py:652`
`test_society_actions_panel_is_as_of_tick_and_replay_scrub_consistent` — real bridge replay
feed rows in the society view; asserts live tick 4 renders `PAY_GOLD → Barris` / `IMPROVISE`
with computed rows `[(Kael, PAY_GOLD → Barris, 3), (Barris, IMPROVISE, 3)]`; scrub request tick 2
renders `MOVE_TO → Karczma` / `BEGIN_TASK → task_alpha`, `t2`, and **no** tick-3
`PAY_GOLD`/`IMPROVISE`; scrub tick 1 renders only `SPEAK_TO → Barris` / `WAIT` at tick 1;
scrub tick 0 renders `[]` and `No actions as of this tick.` with no `action-row` and no
`SPEAK_TO`; re-scrubbing to tick 2 produces identical HTML (determinism).

**Pre-gate baseline result.** FAILED on `main`: `test_society_actions_panel_is_…` failed at
`assert result["liveHtml"].find("PAY_GOLD → Barris") >= 0` (`-1 >= 0`; the baseline society view
had no Actions panel).

---

## A5. D92a-D5 — empty tick shows no stale action in both views

**Code.** `examples/town2d/index.html:861-877` (`refreshAgentsAsOf` resets `lastAction` and all
agent fields before replaying rows `<= tick`; `collectEntries` `:1510-1515` filters rows
`<= upTo`); `examples/society/index.html:1908-1940` (`computeLatestActions` rebuilds the map
from rows `<= upTo` on every render, no cached action state).

**Test.** `tests/unit/test_d92a_action_label.py:752`
`test_empty_tick_shows_no_stale_action_in_both_views` — town: views tick 3 (asserts
`PAY_GOLD → Barris` in list and `last action: PAY_GOLD → Barris` in tooltip), then resets to
empty tick 0 and asserts **0** `PAY_GOLD` in list/details/conversation and
`last action: —`; society: scrubs to tick 3 (asserts `PAY_GOLD → Barris` rendered), scrubs to
empty tick 0 and asserts `computeLatestActions(0) == []`, **0** `PAY_GOLD`/`action-row` and the
empty message.

**Pre-gate baseline result.** FAILED on `main`: `assert 'PAY_GOLD → Barris' in '<button …'`
(the same baseline absence of action labels; module run `4 failed in 0.93s`).

---

## A6. Gates, baseline reproduction, and scope proof

**Gates (all run from this worktree after `git merge main` → `Already up to date.`):**

```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY UV_CACHE_DIR=/tmp/uv-cache-d92a make test-fast
... 2109 passed, 1 skipped in 17.77s        (direct same suite, addopts="" -q; rc=0)
$ UV_CACHE_DIR=/tmp/uv-cache-d92a .venv/bin/python -m pytest \
    tests/unit/test_d92a_action_label.py -o addopts="" -q
....                                        4 passed in 1.17s
$ UV_CACHE_DIR=/tmp/uv-cache-d92a .venv/bin/python -m pytest \
    tests/unit/test_d87_demo_bridge.py tests/unit/test_d88_playback.py \
    tests/unit/test_d88a_rewind.py tests/unit/test_d89_indefinite.py \
    tests/unit/test_d92_demo_truth.py tests/unit/test_d92a_action_label.py -o addopts="" -q
........................s....................   60 passed, 1 skipped in 9.27s
$ UV_CACHE_DIR=/tmp/uv-cache-d92a make lint
All checks passed!
337 files already formatted
$ UV_CACHE_DIR=/tmp/uv-cache-d92a make typecheck
Success: no issues found in 116 source files
Success: no issues found in 2 source files
$ UV_CACHE_DIR=/tmp/uv-cache-d92a make test-prompts
PASS  prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)
$ UV_CACHE_DIR=/tmp/uv-cache-d92a make audit
audit: 0 fail, 0 warn, 12 info
INFO bench              stamped 9fdd67a978c8a10f85fc4e6cbc45df5454712298; benchmark-neutral cleanup since (tests/imports/deletions) benchmarks/results/summary.csv
INFO bench              stamped 9fdd67a978c8a10f85fc4e6cbc45df5454712298; benchmark-neutral cleanup since (tests/imports/deletions) benchmarks/results/ablations/summary.csv
INFO dead-ref           1665 path-like tokens checked in 33 docs; 30 allowlisted/historical
INFO gate-status        README gate-status block matches 129 closed gates
```

(Note: `make test-fast` without unsetting the launcher-provided `LLM_API_KEY` /
`LLM_SYSTEM2_API_KEY` fails the pre-existing `tests/unit/test_provider_keys.py::test_settings_defaults_to_no_key`
because those keys are present in the role environment; with them unset the suite is fully green.
`make audit` reported 0 fail, 0 warn in this worktree — no thesis-link/DOCX checkout artefact was
emitted.)

**Baseline reproduction (pre-gate result):** in `/tmp/d92a-base` (`git archive main` at
`b87db023…` extracted, current `tests/unit/test_d92a_action_label.py` copied in):

```text
$ .../.venv/bin/python -m pytest tests/unit/test_d92a_action_label.py \
    -o addopts="" -q --no-header --tb=line -p no:cacheprovider
FFFF
... test_town_conversation_feed_tags_dialogue_and_non_speech_actions  FAILED (no [SPEAK_TO → Barris] in conversation HTML)
... test_town_agent_list_panel_and_tooltip_show_latest_action_with_target  FAILED (no PAY_GOLD → Barris in agent list)
... test_society_actions_panel_is_as_of_tick_and_replay_scrub_consistent  FAILED (empty actionList; assert -1 >= 0)
... test_empty_tick_shows_no_stale_action_in_both_views  FAILED (no PAY_GOLD → Barris in town list)
4 failed in 0.93s
```

**Scope proof.** `git diff --name-status main...HEAD` (after commit with this file):

```text
M  docs/engineering/AUDIT_ANSWERS.md
M  docs/guides/RUN_GUIDE.md
M  examples/society/index.html
M  examples/town2d/index.html
A  tests/unit/test_d92a_action_label.py
```

Only the D92a-D1 allowed paths are touched: `examples/**`, `tests/unit/**`,
`docs/guides/RUN_GUIDE.md`, `docs/engineering/AUDIT_ANSWERS.md`. Forbidden path diff
(`src/**`, `benchmarks/**`, `world/**`, `scenarios/**`, `migrations/**`, `automation/**`,
`tools/**`, `Makefile`, `README.md`, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, thesis/DOCX,
lockfiles) is empty; no payload-shape change; no new dependency; no benchmark/provider run.
`bash automation/workflow/check-role-scope.sh implementer main` →
`check-role-scope: OK (implementer, base=main)` (rc=0); `git diff --check` clean.

**Out of scope / not changed.** `src/**`, `examples/bridge/server.py` (`/api/feed`, `/api/world`
payload shapes), D93/D94/D95, thesis/DOCX, CI, auth, dependencies, UI redesign beyond the
action tags/panel.
