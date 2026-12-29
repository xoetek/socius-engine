# AUDIT_ANSWERS

Gate: D96-a
Round: D96-a-R1
Status: READY_FOR_AUDIT

Implementer handoff for **D96-a** (demo clock theme: day/night + seasons + holidays —
Living world roadmap #1a, `examples/`-only), worktree `.worktrees/d96a-demo-clock-theme`, branch
`feature/d96a-demo-clock-theme`, contract root `main` (`Gate: D96-a`,
`Worktree: .worktrees/d96a-demo-clock-theme`, `Branch: feature/d96a-demo-clock-theme`,
`Lifecycle: implementing`, `ImplementerWrite: —`), base `5a5f0dc` (D96-a promotion +
fresh pre-D96-a survey; cleanup-D96 merged `4c5a16c`).

**Subagents used.** Dispatched with `agentScope="both"`, `confirmProjectAgents=false` (trusted
repo); no built-in `worker` or `tester` was used.
- `impl-docs` — updated only `docs/guides/RUN_GUIDE.md` §12 (health field table, new
  "Clock theme (D96-a)" subsection, bridge JSON contract, known-limits bullet).
- The lead implementer wrote `examples/bridge/server.py`, both `examples/**/index.html` views,
  `tests/unit/test_d96a_demo_clock_theme.py`, the pinned key-set updates in
  `tests/unit/test_d87_demo_bridge.py` / `tests/unit/test_d88_playback.py`, and this evidence.

**Files changed** (scope proof: only `examples/**`, `tests/unit/**`,
`docs/guides/RUN_GUIDE.md`, `docs/engineering/AUDIT_ANSWERS.md`; no `src/**`, `benchmarks/**`,
`world/**`, `scenarios/**`, `migrations/**`, `automation/**`, `.pi/**`, `tools/**`, `Makefile`,
`README.md`/`TASKS.md`/`BACKLOG.md`/`TECH_DEBT.md`, thesis/DOCX, dependencies):
- `examples/bridge/server.py` (+144/−0)
- `examples/town2d/index.html` (+375/−2)
- `examples/society/index.html` (+307/−1)
- `tests/unit/test_d96a_demo_clock_theme.py` (new, 13 tests)
- `tests/unit/test_d87_demo_bridge.py` (+43/−1) — pinned payload key sets only
- `tests/unit/test_d88_playback.py` (+41/−2) — pinned payload key sets only
- `docs/guides/RUN_GUIDE.md` (+78/−9) — §12 only
- `docs/engineering/AUDIT_ANSWERS.md` — this handoff

**Main sync / handoff state.** `main` is `5a5f0dc`; `git -C .worktrees/d96a-demo-clock-theme merge
main` returned `Already up to date.` before the final test run. No `TASKS.md`, `BACKLOG.md`,
`AUDIT_REPORT.md`, `TECH_DEBT.md`, `README.md`, benchmark artefact, world fixture or DOCX was
edited. Manifest neutral: `git diff --name-only main -- src world scenarios
tools/prompt_manifest.py benchmarks/results` is empty; mock manifest run sha256
`3212af53a889d43d6e70c331c6d53ccb95ac509f75734d244b892ddd7b236430` (rc=0); no provider pair, no
mock re-stamp.

**Feature firing in the recorded sample.** No provider/benchmark sample for this gate
(`examples/`-only, manifest neutral). Firing evidence is the test sample: bridge clock forwarding
5/5 tests, client theme/scrub node-harness 8/8 tests, all 13 new tests fail on the pre-gate
baseline (see A6), and all existing demo suites stay green (61 passed, 1 named skip).

---

## A1 — bridge clock evidence

**Claim (D96a-D2).** The bridge resolves one `ClockConfig` per session, wires it into
`TraceView`, and forwards the eight D96 clock values (`day`, `year`, `day_of_year`, `season`,
`holiday`, `phase`, `hour_of_day`, `is_night`) on `health()`, every `_feed_row`, `world(tick)` and
`society(tick)`.

- Config resolution: `examples/bridge/server.py:113-120` (`_clock_config_from_settings`, from
  `settings.ticks_per_day/days_per_year/night_start_hour/night_end_hour`), set in
  `DemoBridge.__init__` at `examples/bridge/server.py:1184-1189` (also passed to `TraceView` at
  `:1187-1189`, so `world_state()` stops defaulting).
- Live authority: `examples/bridge/server.py:1218-1232` (`attach_engine`: reads
  `engine.clock_config` at `:1223`, rebuilds `TraceView(..., clock_config=engine_clock)` and
  updates `self._clock_config`); `clock_config` property `:1298-1301`; `ticks_per_day` unchanged
  `:1292-1296`.
- Per-tick source rule: `examples/bridge/server.py:1312-1328` (`_clock_for_tick`): `tick < 0` →
  zero clock; a row carrying all eight keys and a consistent `day == tick // ticks_per_day + 1`
  (`_report_carries_clock`, `:137-151`) wins; otherwise `clock_for(tick, self._clock_config)`
  (`_clock_payload`, `:123-134`). `EMPTY_CLOCK` at `:99-110`.
- Forwarded clock fields: `CLOCK_FIELDS` `:89-98`; `_feed_row` `:1415-1442` (`**` at `:1437`);
  `health()` `:1369-1397` (`world_day` kept as compatibility alias of `day` at `:1382`, `**clock`
  at `:1384`); `world()` `:1451-1481` (`:1463`, `:1477`); `society()` `:1483-1553` (`:1551`).

**Tests / commands / output.**

```
.venv/bin/python -m pytest tests/unit/test_d96a_demo_clock_theme.py -o addopts="" -q -p no:cacheprovider
13 passed in 3.48s
```

- `test_bridge_replay_forwards_clock_on_feed_health_world_society` (`:214`) — custom calendar
  (`ticks_per_day=4, days_per_year=8`, night 21..5) over ticks 0/7/8/23/24/31; asserts every feed
  row, `feed?tick=8`, `health`, `world?tick=N`, `society?tick=N` and latest `world`/`society`
  equal `clock_for(tick, config)`; crosses the season boundary (tick 7 `wiosna` day 2 → tick 8
  `lato` day 3), the holiday boundary (tick 23 `holiday=None` → tick 24 `boze_narodzenie`,
  `zima`), night flag (tick 0 hour 0 night / tick 7 hour 18 day) and `world_day == day == 8`.
- `test_bridge_live_uses_engine_clock_config_as_the_clock_authority` (`:284`) — `attach_engine`
  with `engine.clock_config = ClockConfig(4, 12, 22, 4)` (differs from settings) makes the engine
  config the authority for health/feed/world/society.
- `test_bridge_engine_derived_row_clock_wins_over_session_config` (`:327`) — a D96+ row recorded
  under `ClockConfig(20, 8, 5, 7)` at tick 140 forwards its own engine-derived `zima` /
  `boze_narodzenie` / `is_night=False` even though the replay settings derive `lato` / `None` /
  `True`.
- `test_bridge_legacy_and_stale_default_rows_fall_back_to_clock_for` (`:372`) — a pre-D96 row
  (clock keys stripped) and a stale default-only dump at tick 39 both derive `day=2`, `wiosna`,
  `is_night=True` (with `world_day == 2`) via `clock_for`.
- `test_bridge_empty_trace_reports_zero_clock_without_crashing` (`:403`) — empty trace
  (`tick=-1`) reports the zero/empty clock and `world_day=0` on health/world/society without
  raising.

**Disclosed choice (D96a-D2).** `world_day` was **kept** in `/api/health` as a compatibility
alias of the forwarded `day` (0 when `tick < 0`) rather than dropped; documented at
`docs/guides/RUN_GUIDE.md:283,303-306,495,525-533`. Extra guard disclosed: a row's own D96 clock
is trusted only when `day` is consistent with its own tick/`ticks_per_day`, so a stale default
dump (pre-D96 fixtures written from `model_dump` defaults) falls back to `clock_for` instead of
forwarding `day=1` at tick 39 (`examples/bridge/server.py:137-151`).

## A2 — one source of truth (client reads the forwarded clock)

**Claim (D96a-D4).** Both views read the forwarded clock of the viewed tick; the client-side day
re-derivation from `row.ticks_per_day` is gone.

- Client clock readers: `examples/town2d/index.html:700-736` (`clockFromPayload`,
  `clockForViewed` — row first, then matching `world.tick`, then live `health.tick` only when it
  equals the viewed tick; never uses a payload for another tick) and
  `examples/society/index.html:563-599` (same functions).
- Display + theme application: `examples/town2d/index.html:3090-3100` and
  `examples/society/index.html:2269-2279` (`var clock = clockForViewed(); applyTheme(clock);` then
  `dayText += " (day " + clock.day + ")"` from the forwarded field; `#clockVal` pill from
  `clockSummary`, `:758-770` / `:621-633`). Header `clock` pill: `examples/town2d/index.html:416`,
  `examples/society/index.html:311`.
- Diff proof that the `ticks_per_day` math is gone: both HTML files contain **0** occurrences of
  `ticks_per_day` (`grep -c ticks_per_day` → `0` for each); the removed blocks were
  `examples/town2d/index.html` old `:2744-2746` and `examples/society/index.html` old
  `:1980-1982` (`if (row && row.ticks_per_day != null) dayText += " (day " + (Math.floor(viewed /
  Math.max(1, row.ticks_per_day)) + 1) + ")"`).

**Tests / commands / output.**

- `test_views_use_forwarded_clock_day_not_ticks_per_day_math` (`:834`) — row at tick 39 carries
  `ticks_per_day: 20` but forwarded `day: 7` (the math would say 2); both views render
  `tickVal == "39 (day 7)"` and `clockVal` = `day 7 · y3 · 22:00 · lato · night`; `state.theme`
  reflects the forwarded clock.
- `test_theme_function_is_static_pure_and_views_drop_ticks_per_day_math` (`:813`) — asserts
  `"ticks_per_day" not in town` and `"ticks_per_day" not in society`.
- `test_views_fall_back_to_forwarded_health_clock_before_first_row` (`:898`) — no feed row yet;
  both views paint the forwarded live `health` clock (`zima` + `boze_narodzenie`).

## A3 — theme evidence

**Claim (D96a-D3).** Each view defines one pure `themeForClock(clock)` mapping the clock to a
palette + flags, applied through `:root` CSS custom properties and canvas draw hooks:
night overlay + lamps, four seasons, holiday decorations; same tick+clock paints the same
result, no `Math.random`/`Date.now` in the theme.

- Pure function: `examples/town2d/index.html:658-698`, `examples/society/index.html:521-561`.
  Palette table `THEME_SEASONS` (`town2d:602-634`, `society:465-497`) with mapping:

  | clock | theme output (key parts) |
  |---|---|
  | no clock / unknown season | `season="default"`, `decoration="none"`, `nightAlpha=0`, `lampIntensity=0`, `holidayDecoration=null`, sky `#0d1219` |
  | `wiosna` | `decoration="blossom"`, glyph `#f4a7c3`, ground `rgba(72,158,104,0.22)` |
  | `lato` | `decoration="sun"`, glyph `#ffe08a`, ground `rgba(230,184,76,0.20)` |
  | `jesien` | `decoration="leaves"`, glyph `#e58b3c`, ground `rgba(201,112,46,0.22)` |
  | `zima` | `decoration="snow"` (snow dots + bare trees), glyph `#eaf4ff`, ground `rgba(196,219,241,0.22)` |
  | `is_night=true` | `nightAlpha` 0.46 deep night (`hour>=23 or <=4`) / 0.36 otherwise, `nightOverlay="rgba(4, 8, 20, <alpha>)"`, `lampIntensity` 1 / 0.75; day → both 0 |
  | `holiday="boze_narodzenie"` | `holidayDecoration="tree_lights"`, `holidayTint="rgba(255, 199, 84, 0.12)"` (decorated tree + festive lights) |
  | other holiday | `holidayDecoration="lights"`, `holidayTint="rgba(255, 199, 84, 0.10)"` |

- CSS custom properties on `:root`: `examples/town2d/index.html:738-753`,
  `examples/society/index.html:601-616` set `--sky`, `--ground`, `--panel-tint`, `--holiday-tint`,
  `--night-overlay`, `--season-accent`; consumed by body/header/aside (`town2d:24,37-42,186-193`)
  and body/header/`.card` (`society:21,29-36,118-123`).
- Exact draw hooks (town2d): `drawSeasonLayer` `examples/town2d/index.html:2318-2389` (ground
  tint, snow/bare trees, blossoms, leaves, sun), `drawHolidayLayer` `:2391-2437` (centre tree with
  lights + frame light dots), `drawNightOverlay` `:2439-2445`, called from the `draw()` loop at
  `:2765-2766,2770,2808` (overlay pass at the end of the loop, below the bubble lane); lamp glyphs
  in `drawRooms` `:2447-2498` (lamp at `:2481-2497`, title width shortened by 14 px when lit)
  and night halo around agents in `drawAgents` `:2500-2545` (halo at `:2533-2540`).
- Exact draw hooks (society): `drawThemeBackdrop` `examples/society/index.html:1624-1723`
  (sky/ground, season decoration, night overlay, festive lights + tree) called at
  `drawTrustGraph` `:1725-1741`; night lamp halo behind nodes `:1859-1867`.

**Tests / commands / output.**

- `test_theme_mapping_table_is_deterministic_day_night_seasons_holidays` (`:711`) — both views via
  the node harness: repeated calls (and calls on cloned/mutated clocks) are byte-identical
  (`deterministic: true`, `stableAfterMutation: true`), every season/decoration/palette branch,
  day vs night overlay/lamp values, holiday `tree_lights`/`lights`/tint, default `none` theme.
- `test_theme_function_is_static_pure_and_views_drop_ticks_per_day_math` (`:813`) — the
  `themeForClock` body (up to `clockFromPayload`) contains no `Math.random(` and no `Date.now(` in
  either HTML file; no `Math.random(` anywhere in either file.
- `test_town2d_draw_applies_night_overlay_lamps_season_and_holiday_without_text_spam` (`:960`) —
  day `lato` run emits the sun glyph `#ffe08a`, no overlay colour and no lamp core; night `zima` +
  `boze_narodzenie` run emits `theme.nightOverlay`, lamp core `#fff3c4`, snow glyph `#eaf4ff`,
  holiday tree `#2f7d4f` and festive light colours; `fillText` lists of the day and night runs at
  the same tick are identical (decorations/overlay add no canvas text).
- `test_society_draw_applies_night_overlay_lamps_season_and_holiday_without_text_spam` (`:1013`)
  — same assertions on the society trust-graph canvas (day `wiosna` blossom `#f4a7c3`; night
  `zima`+holiday overlay/`#ffd166` lamps/`#eaf4ff` snow/`#2f7d4f` tree; identical `fillText`).
- `test_views_render_default_theme_without_clock_data_and_do_not_crash` (`:925`) — legacy payloads
  without any clock keys paint `season="default"`, `nightAlpha=0`, `decoration="none"`,
  `clockVal="–"`, `tickVal="5"`, and `draw()` / `redraw()` raise nothing (`errors == []`).

## A4 — replay/live parity evidence

**Claim (D96a-D4).** The theme follows the viewed tick in live and replay scrub; scrubbing across
a season/holiday boundary changes the theme; a future tick's clock never leaks into an earlier
view; live uses `engine.clock_config`, replay derives the same config from settings and derives
pre-D96 rows with `clock_for`.

- Scrubbed tick drives the client: `requestScrubTick` stores the fetched viewed row
  (`town2d:1448-1484`, `society:1089-1132`), then `updateUI()` recomputes `clockForViewed()` →
  `applyTheme()` (`town2d:3090-3100`, `society:2269-2279`). `clockForViewed` only reads a payload
  whose `tick` equals the viewed tick and never reads `state.health` in scrub mode
  (`town2d:719-736`, `society:582-599`).
- Live vs replay clock authority: live from `engine.clock_config`
  (`examples/bridge/server.py:1218-1232`), replay from settings
  (`examples/bridge/server.py:113-120,1184-1189`); both feed the same `clock_for` derivation for
  legacy rows (`:1312-1328`).

**Tests / commands / output.**

- `test_replay_scrub_across_season_and_holiday_boundaries_follows_viewed_tick` (`:1062`) — real
  `DemoBridge` in replay mode over a legacy trace with the custom calendar (`ticks_per_day=4,
  days_per_year=8`), payloads fed to both node-harness views; scenario seeds a future tick-24 row
  in `rowsByTick` before viewing tick 0, then scrubs 0→7→8→24→31→0→7:
  - season boundary 7 (`wiosna`, day 2) → 8 (`lato`, day 3), keys and `clockVal` change;
  - night/lamp follows the viewed clock (tick 0 hour 0 night + lamps; tick 7 day no lamps);
  - holiday boundary 23→24: tick 24 `zima` + `boze_narodzenie` (`key` ends
    `:boze_narodzenie:0`), tick 31 still holiday (`31 (day 8)`);
  - no future leak: tick 0 stays `wiosna`, `holiday=null`, `0 (day 1)` despite the cached tick-24
    row, and `themeAt(0)`/`themeAt(7)` after viewing the holiday/night tick are identical to the
    first visit (`back0 == at0`, `back7 == at7`).
- Live parity: `test_bridge_live_uses_engine_clock_config_as_the_clock_authority` (`:284`) and
  `test_views_fall_back_to_forwarded_health_clock_before_first_row` (`:898`) cover the live-mode
  path; live/replay equality for the same tick+config is asserted across A1 tests
  (`clock_for(tick, config)` expected on every payload).

## A5 — legibility preserved

**Claim (D96a-D5).** D88-D5 bubble cap, D88-D6 trust-graph label cap, the no-external-URL check
and the D92/D92-a demo-truth assertions stay green; decorations add no canvas text and hide no
labels.

- Bubble cap unchanged: `examples/town2d/index.html` still `MAX_MAP_BUBBLES = 3`
  (`grep -n "MAX_MAP_BUBBLES = " examples/town2d/index.html` → `525:  var MAX_MAP_BUBBLES = 3;`).
- Trust-graph label cap (`society` `drawTrustLabels`, collision-aware) untouched; only the
  backdrop/lamp layer was added around `drawTrustGraph`.
- Room titles: when lamps are lit the title width budget shrinks by 14 px so the lamp never
  overlaps room text (`examples/town2d/index.html:2470`), and `fillText` equality in both draw
  tests proves no text was added or removed (`tests/unit/test_d96a_demo_clock_theme.py:1010,1056`).
- No external URLs/CDN: both HTML files still pass the D88 check (no `http://`, `https://`,
  `cdn`).

**Tests / commands / output.**

```
.venv/bin/python -m pytest tests/unit/test_d87_demo_bridge.py tests/unit/test_d88_playback.py \
  tests/unit/test_d88a_rewind.py tests/unit/test_d89_indefinite.py \
  tests/unit/test_d92_demo_truth.py tests/unit/test_d92a_action_label.py \
  -o addopts="" -q -p no:cacheprovider
61 passed, 1 skipped in 9.83s
```

(1 named skip is the pre-existing loopback-bind/Node-environment-limited skip; the node-based
tests ran — node v22.23.3 present.)

**Disclosed changed pinned assertions.** Only the exact-payload key-set assertions were updated
for the added clock keys (no assertion weakened, other assertions untouched):
- `tests/unit/test_d87_demo_bridge.py:377` (health keys: +8 clock keys, `world_day` kept),
  `:414` (feed row keys: +8), `:519` (world latest keys: +8), `:606` (society keys: +8).
- `tests/unit/test_d88_playback.py:556` (`society?tick` keys: +8), `:980` (live health keys: +8),
  `:1082` (live society keys: +8).
- Not changed: `tests/unit/test_d89_indefinite.py` (`health["world_day"] == 2` at tick 39 stays
  true because the bridge derives the clock for the stale default-dump row; see A1), D88/D92/D92-a
  HTML/legibility assertions, `test_d88_playback.py::test_html_inline_scripts_pass_node_check`.

## A6 — green gates + scope proof

**Commands / output (final run on the merged tree, clean before this evidence commit):**

```
UV_CACHE_DIR=/tmp/uvcache-d96a env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY make test-fast
# rc=0 (Makefile passes -q on top of pyproject addopts "-q", summary line suppressed); equivalent:
.venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider
2319 passed, 1 skipped in 25.71s

make lint
All checks passed!
348 files already formatted

make typecheck
Success: no issues found in 116 source files
Success: no issues found in 2 source files

make test-prompts
PASS  prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)

make audit
audit: 0 fail, 0 warn, 12 info   (dead-ref: 1790 path-like tokens in 33 docs, 26 allowlisted/historical)
```

These are the final post-merge, post-evidence-run outputs on the committed tree (no thesis link
`FAIL` and no DOCX `WARN` appeared in this worktree's audit).

**Baseline-fails evidence (pre-gate result).** Implementation diff stashed (`git stash push --
examples`, baseline `5a5f0dc`) while the new test module was kept:

```
.venv/bin/python -m pytest tests/unit/test_d96a_demo_clock_theme.py -q -p no:cacheprovider --tb=no
FFFFFFFFFFFFF
13 failed in ...
```

All 13 new tests fail on the pre-gate baseline (5 bridge tests: missing forwarded clock keys /
`clock_config` property; 8 node-harness tests: missing `themeForClock`, forwarded-clock display,
drawn theme layers and scrub theme). The 7 updated pinned key-set assertions in
`test_d87_demo_bridge.py` / `test_d88_playback.py` also fail on the baseline (the baseline payload
lacks the clock keys).

**Scope proof.**

```
git diff --name-status main  (before this evidence commit)
M docs/guides/RUN_GUIDE.md
M examples/bridge/server.py
M examples/society/index.html
M examples/town2d/index.html
M tests/unit/test_d87_demo_bridge.py
M tests/unit/test_d88_playback.py
A tests/unit/test_d96a_demo_clock_theme.py
git diff --name-only main -- src world scenarios tools/prompt_manifest.py benchmarks/results
(empty)
bash automation/workflow/check-role-scope.sh implementer main
check-role-scope: OK (implementer, base=main)
git diff --check main -- docs examples tests   # rc=0
```

No `src/**` change, no manifest/prompt/fixture/benchmark change (manifest neutral, no pair, no
mock re-stamp), no new endpoint/CLI flag/dependency.

## Docs (D96a-T5)

`docs/guides/RUN_GUIDE.md` §12 updated (via `impl-docs`): health field table with the eight clock
keys and `world_day` alias (`:283-291`, note `:303-306`), new `#### Clock theme (D96-a)` subsection
(`:345-379`), bridge JSON contract with the clock keys and forwarding/source rule (`:492-515`,
`:525-533`), known-limits bullet (`:537-540`).

## Open questions

None. No requirement was found impossible or wrong; no `BLOCKED` handoff.
