# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D94
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d94
Branch: chore/d94
Branch base: main @ 37d8a90 (`git merge main` -> Already up to date.)
Cleanup commit: d503ad167c229229027d0af9a15c7adec9c5b517 (register/archive), ffe4d1f96847923084edd4dc3d18785a9339acb7 (Round R1 evidence corrections)
Verdict: READY
Benchmark: neutral — no re-stamp (docs/register/archive only)
Waiver: none
```

Gate: **post-merge cleanup of D94** (after the Round D94-R1 feature PASS at `91bd7d8`, merge
`23f82b9`, merge record `1855eaf`, worktree record `37d8a90`). Worktree `.worktrees/chore-d94`,
branch `chore/d94`, synced with `main` (`37d8a90`; `git merge main` -> `Already up to date.`).
`bash automation/workflow/gate-root.sh --status` reports `Gate: D94`, `Lifecycle: cleanup`,
`Branch: chore/d94`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d94`,
`Contains main: yes`.

The merged D94 diff (`23f82b9^1..23f82b9`, 46 files, +41,246/−919) is the player-as-distinct-speaker
gate (owner option B): observer-scoped `:Player` refs (`player:<id> (<claim|nieznajomy>)`, `GRACZ`
node line, no true-name leak) with per-observer `CALLS` claims (`submit_player_message(...,
introduces_as=...)`, `T27_player_introduce`, writer `player_introduce`), `SPEAK_TO` may target an
existing `:Player` with bound-agent co-location (`validators._reference_fields`/`_location_of`,
`T2_speak` MATCH, `T26_speak_target_present`, `T23_player_speak.bound_agent_key`), `PYTANIA`/answer
closure both ways (`recent_events.cypher`, `context_builder._question_lines`), trust-neutral human
speech (`gatekeeper._base_actions`, no `relation_note`), same-tick attribution and `you (alice)`
labels (`examples/bridge/server.py`, `examples/society/index.html`, `examples/town2d/index.html`),
player commands excluded from adapter dispatch with per-command fault isolation
(`tick_engine._dispatch_actions`, `simulation/adapter.AdapterCommandFailures`), plus 5 test files,
the D94 manifest/pair/mock-restamp artefacts (`benchmarks/results/**`) and
`AUDIT_ANSWERS.md`/`AUDIT_REPORT.md`. No dependency/lockfile, migration, `world/`, `scenarios/`,
thesis/DOCX, `benchmarks/harness/`, `tools/` or contract (`TASKS.md`/`BACKLOG.md`/`README.md`)
change in the feature diff.

## Clarification / decisions

The deterministic review found that every D94-added or changed `src/` symbol is live or
test-pinned (no dead import, no unused private helper: `ruff check`/`mypy --strict` clean) and that
eight D94-introduced judgement-call candidates remain. **The approval-queue write is denied in this
worktree** — `test -w .runtime/approvals` -> not writable; `node automation/workflow/approvals.mjs
request --role cleaner --blocking ...` -> `Error: EPERM: operation not permitted, open
'/Users/marcinnisio/Repos/socius-engine/.runtime/approvals/D94.jsonl'` (same constraint as
cleanup-D37/D47/D53..D58/D62/D68/D73/D78/D80/D81/D93). Therefore **no ambiguous deletion or
refactor was attempted**: every question below is recorded as `candidate` in
`docs/engineering/TECH_DEBT.md` and needs an architect answer via the queue when writable.

| TD | Question / intent (architect decision needed) | Decision | Rationale |
|---|---|---|---|
| TD-265 | Player-dialogue ticks were degraded and voided the whole tick's adapter dispatch — resolved? | **done (resolved by merged D94-D7)** | D94 excludes non-Agent (`player:*`) actor commands from `adapter.apply_actions` dispatch while keeping them in `TickReport.commands` (`tick_engine.py:644-661`) and makes `AbstractEnvironmentAdapter.apply_actions` per-command fault-isolated with `AdapterCommandFailures` (`simulation/adapter.py:139-155,241-279`); pinned by `tests/unit/test_d94_adapter_isolation.py`, `tests/unit/test_d94_player_speaker.py::test_tick_engine_isolates_one_bad_adapter_command_and_keeps_good_ones`, `tests/integration/test_d94_player_speaker_graph.py::test_engine_player_question_reply_same_tick_attribution_and_dispatch_health`. Row moved to the archive closed rows. |
| TD-270 | Player-bridged `SPEAK_TO` writes no `relation_note` — design gap or decision? | **done (recorded design decision, D94-D5)** | D94-D5: human speech is trust-neutral (player speech writes only `player_speak` + optional `player_introduce`, never `relation_note`; an Agent `SPEAK_TO` with a Player listener returns only `speak`; `PAY_GOLD` stays Agent-only). Documented in `API.md` § "Human speech is trust-neutral (D94-D5, closes TD-270)"; pinned by `test_gatekeeper_player_speak_is_trust_neutral_and_keeps_agent_behaviour` and `test_player_speech_is_trust_neutral_public_and_private`. Row moved to the archive closed rows. |
| TD-273 | Society speech chart counted `player:alice` as a speaker — resolved? | **done (resolved by merged D94-D6)** | D94 labels a human speaker `you (alice)` in the bridge (`examples/bridge/server.py:991-998,1372`), the society chart (`playerActorLabel`, `examples/society/index.html:478-487,1668`) and town2d (`examples/town2d/index.html:672-673`); pinned by `test_d94_player_speaker_labels_you_alice_in_society_and_town2d`. Row moved to the archive closed rows. |
| TD-288 | De-duplicate the name/evidence validation shared by `Writer._introduce_params` and `_player_introduce_params`? | **candidate (not changed)** | Deletion-only/source refactor of two private static helpers needs an architect decision (queue `EPERM`); both paths are pinned. |
| TD-289 | Trim `turn_player._player_keys_in_row` to the row fields actually produced (`actor_key`/`target_key`/`target`/`targets`) or keep the tolerant parsing? | **candidate (not changed)** | `"actor"` never exists and the `target` comma split is unreachable for current row shapes; narrowing is a source edit with no recorded approval. |
| TD-290 | Simplify the trust-neutral Player-listener early return to `is_player_key(listener)` (drop the `ctx.nodes` label scan) or keep as defence-in-depth? | **candidate (not changed)** | A `:Player` key is always `player:*`; the extra lookup duplicates the key rule and scans `ctx.nodes` per speak. Source/control-flow edit needs approval. |
| TD-291 | Consolidate the two prompt-ref "speaker reference" predicates (`{"Agent","Player"} or is_player_key`) into one private helper? | **candidate (not changed)** | Prompt-adjacent source refactor (manifest hashes pinned); needs approval. |
| TD-292 | Share the deadline/timeout/failure wrapper between `tick_engine._dispatch_actions` and `tick_ingress._adapter_call`? | **candidate (not changed)** | The bodies duplicate the deadline/failure contract; extraction crosses two tick mixins and needs approval. |
| TD-293 | Restrict `examples/society/index.html` `playerActorLabel` to the `player:` prefix? | **candidate (not changed)** | The guard (`isPlayerActorKey`) also matches `narrator:`/`system:`/`world:`/`engine:`, which the label would render as `you (…)`; latent demo mislabel, examples behaviour edit needs approval. |
| TD-294 | Narrow or add tests for the untested fail-open/defensive branches of `turn_player._with_player_nodes`? | **candidate (not changed)** | `except Exception`, the sequence-shape guard, the Mapping skip and the `requested[index]` fallback have no direct test; source/test decision needs approval. |
| TD-295 | Reuse the validated `action.introduces_as` instead of reading `introduces_as` twice in `tick_player`? | **candidate (not changed)** | Two `getattr` extraction points for the same value (`:123`, `:173`); source simplification needs approval. |
| Shifted refs | Did D94 move active candidate citations? | **refreshed (mechanical delta)** | Exact old -> new list recorded in the cleanup-D94 review section of `TECH_DEBT.md`; `T23_player_speak.cypher:7-10` -> `:9-14` fixed by hand (range spans the inserted `bound_agent_key` lines); refs already stale before D94 were handled honestly: TD-076 `turn.py:1295-1301` and TD-127 `tick_engine.py:1138-1163` were mechanically shifted with the D94 delta (`turn.py:1298-1304`/`:1303-1309`, `tick_engine.py:1178-1203`) and remain pre-existing stale debt beyond EOF (`turn.py` 1046 lines, `tick_engine.py` 761 lines), while TD-274 `context_builder.py:142-152` was genuinely unchanged (D94 shifted only `prompts_pl.py:43-50` -> `:43-53`); all are pre-existing debt left unrepaired, not untouched. |
| Existing candidates | prior open rows | **candidate (unchanged decisions)** | Cleanup-D94 provides no new approval for any prior candidate. |

## Removed / changed

- **Cleanup-D94 Round R1 remediation (docs/register/evidence only):** corrected the `make audit`
  dead-ref figure (`1709 path-like tokens checked in 33 docs; 26 allowlisted/historical`) in
  `TECH_DEBT.md` and this file; corrected the archived cleanup-D93 review citation to the worktree
  range `docs/engineering/archive/TECH_DEBT-HISTORY.md:2340-2352`; replaced the contradicted
  "left untouched" claim with truthful disclosure that pre-D94-stale TD-076/TD-127 refs were
  mechanically shifted with the D94 delta and remain beyond EOF, while TD-274 `context_builder.py`
  was genuinely unchanged.
- **No `src/`, test, tooling/harness, benchmark, dependency, generated-artefact, fixture,
  thesis/DOCX, contract (`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_REPORT.md` or
  `AUDIT_ANSWERS.md` change, and no source deletion/refactor.**
- `docs/engineering/TECH_DEBT.md` (`d503ad1`): closed **TD-265**, **TD-270**, **TD-273** as `done`
  (rows moved verbatim-plus-evidence to the archive closed rows); moved the architect-appended
  live-run row **TD-287** into the live table and updated its evidence (D94 fixed the
  addressability half; the bridge `--capture-rejections` flag is still absent) — stays `candidate`;
  registered **TD-288..TD-295** as `candidate`; updated D94-affected candidate evidence (**TD-134**,
  **TD-240**); refreshed D94-shifted refs in active candidate rows (mechanical delta, exact map in
  the cleanup-D94 review section); removed the cleanup-D93 review block (already archived verbatim
  at `docs/engineering/archive/TECH_DEBT-HISTORY.md:2340-2352`) and appended the cleanup-D94 review
  section. Live table: **201 rows** (196 `candidate`, 3 `closed-by-note`, 2 `done`); archive closed
  rows: **88** (was 85).
- `docs/engineering/archive/TECH_DEBT-HISTORY.md` (`d503ad1`): added the **TD-265**, **TD-270**,
  **TD-273** `done` rows in ID order after TD-249.
- `docs/engineering/CLEANUP_ANSWERS.md`: this cleanup-D94 handoff (follow-up commit on `chore/d94`
  above `d503ad1`).

## Why safe

- The cleanup diff is docs/register/archive-only; `make audit` reports both bench rows
  `stamped 3067aaf1544166df7c3790f5d7d8070d617a4a6c; only docs/artefacts changed since
  benchmarks/results/{summary,ablations/summary}.csv` — benchmark-neutral, no re-stamp needed.
- No production symbol, test, query or harness behaviour changed; no candidate was deleted or
  refactored without approval (approval queue unwritable — `EPERM`).
- Row closures are backed by merged D94 code + tests (TD-265/270/273, verified against
  `23f82b9` and Round D94-R1 PASS); the archive lost no history, and the D93 review block was
  already archived verbatim.

## Tests / audit

Run in `.worktrees/chore-d94` (branch `chore/d94`, base `main` @ `37d8a90`; `git merge main` ->
`Already up to date.`), before the `CLEANUP_ANSWERS.md` follow-up commit:

- `bash automation/workflow/gate-root.sh --status` -> `Gate: D94`, `Lifecycle: cleanup`,
  `Branch: chore/d94`, `Contains main: yes`.
- `.venv/bin/ruff check .` -> `All checks passed!`
- `.venv/bin/ruff format --check .` -> `343 files already formatted`
- `MYPY_CACHE_DIR=/tmp/chore-d94-mypy .venv/bin/mypy --strict src/socius_engine` ->
  `Success: no issues found in 116 source files`
- `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract
  tests/e2e -q -o addopts="" -p no:cacheprovider` -> `2173 passed, 1 skipped in 18.95s` (the named
  loopback-bind skip).
- `make audit` -> `audit: 0 fail, 0 warn, 12 info` (dead-ref `1709 path-like tokens checked in 33
  docs; 26 allowlisted/historical`; both bench rows `stamped
  3067aaf1544166df7c3790f5d7d8070d617a4a6c; only docs/artefacts changed since` the summaries;
  gate-status README block matches 133 closed gates).
- `bash automation/workflow/check-role-scope.sh cleaner main` -> `check-role-scope: OK (cleaner,
  base=main)`; `git diff --check` clean.
- `vulture`/`deptry`/`pip-audit` are not installed in `.venv` and the sandbox blocks pypi, so they
  were not run; `rg`/AST inspection of every D94-added or changed symbol was used instead.
- Integration/concurrency suites were not re-run in cleanup (docs/register/archive-only diff; no
  `src/` or test change).

## Remaining candidates

- New D94 candidates: **TD-288..TD-295** (see table above; all `candidate`, awaiting an architect
  decision via the approval queue when writable).
- D94-affected prior candidates: **TD-287** (bridge `--capture-rejections` flag still absent; the
  addressability half landed), **TD-134** (`T23` now stamps `bound_agent_key`, `T27` added; nodes
  still minimal), **TD-240** (dispatch/deadline moved into `_dispatch_actions`), plus all other open
  `candidate` rows (TD-008..TD-286 not resolved here).

## Handoff

CLEANUP READY — commit `ffe4d1f96847923084edd4dc3d18785a9339acb7` (Round R1 remediation of the
cleanup audit's three documentation/evidence findings, on top of register/archive commit
`d503ad167c229229027d0af9a15c7adec9c5b517`; this `CLEANUP_ANSWERS.md` update is the follow-up commit
on `chore/d94`). Auditor: audit against
`TECH_DEBT.md` and this file. Architect: answer the TD-288..TD-295 candidates when the approval
queue is writable; no `src/`/test change was made and no merge or push was performed by the cleaner.
