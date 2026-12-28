# AUDIT_REPORT

Gate: D95
Commit: 5f7e6a3a989688579b7c29a926f43e3212603212
Verdict: PARTIAL
Ready for merge: no
Waiver: none
Round: D95-R1 — independent audit of D95 (feature gate)

> Contract read from `main` (`docs/engineering/TASKS.md`: `Gate: D95`,
> `Worktree: .worktrees/d95-degradation`, `Branch: feature/d95-degradation`,
> `Lifecycle: implementing`, `ImplementerWrite: benchmarks/results`, baseline `f954d78`,
> no `Waiver:` header), resolved with `automation/workflow/gate-root.sh --status` →
> `Gate: D95`, `Branch: feature/d95-degradation`, worktree
> `/Users/marcinnisio/Repos/socius-engine/.worktrees/d95-degradation`, `HEAD: 5f7e6a3`,
> `Contains main: yes`, `Clean: yes`. All evidence was read and all commands were run in this
> worktree; `main`'s older `AUDIT_REPORT.md` (cleanup-D94) was not reused. Read-only audit: only
> this report was written and committed on `feature/d95-degradation`; no source, test, benchmark,
> world, automation, tool, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, `AUDIT_ANSWERS.md`,
> `README.md`, DOCX or thesis file was edited; nothing was merged or pushed.

---

## Verdict
**PARTIAL**

The core D95 mechanism is implemented, independently reproduced and green: `AgentDecision.dialogue`
is legal on any action, the gatekeeper appends one public/neutral/trust-free `speak` write in the
same commit, listener vs broadcast works for `PAY_GOLD`/`WAIT` (and for non-moving actions), the
`dialogue requires action SPEAK_TO` rejection class is gone from `src/` and from the recorded pair
(96 attempts / 15 degraded turns → 0 / 0), the recorded pair meets the ≤ 1 % goal
(18/549 = 3.28 % → 1/528 = 0.19 %), the V1/V6 manifest pair is valid, the mock re-stamp is
behaviour-identical, baseline-failing tests are real, and `make audit`, lint, format, strict mypy,
`test-prompts`, `test-fast`, integration and concurrency are green.

Two binding acceptance items do **not** hold, so the gate is not ready to merge:

1. **`MOVE_TO` + `dialogue` violates D95-D2.2/D2.3/D2.6 (A1).** Because the appended `speak`
   write is always placed after the action write, the `T18_move` departure closes the actor's
   `LOCATED_IN` stay at the event tick before `T2_speak` runs. `T2_speak` filters
   `valid_to_tick > $tick`, so the resulting speech Event has **no `OCCURRED_AT`, no co-located
   witnesses, and enqueues a stimulus with no targets** (the actor is excluded). The contract
   requires the appended speech Event to carry the listener/co-located witnesses and
   `OCCURRED_AT`, requires witness/listener edges to follow the `SPEAK_TO` rules for `MOVE_TO` +
   dialogue, and requires the stimulus to wake listener + witnesses next tick. The integration
   test currently pins the non-compliant actor-only shape
   (`tests/integration/test_d95_dialogue_any_action.py:246-247`), and the post-arm sample has
   **42 `MOVE_TO` dialogue commits** affected. This is a functional contract gap, not just a
   disclosure.
2. **The D95-D4 counts table / A5 evidence is incomplete.** The required `PYTANIA`/answerhood and
   D71/D77 metric set are absent from `AUDIT_ANSWERS.md` A5 (the table has turns/degradation/
   errors/repairs/dialogue-on-action/`SPEAK_TO`/closures/tokens/threads/wall only). The recorded
   pair data contains important negatives that are therefore not stated as results:
   `answered_5` 92/136 (67.65 %) → 68/107 (63.55 %), `answered_15` 99/136 (72.79 %) → 75/107
   (70.09 %), `name_match_ratio` 0.7105 → 0.5447 (worse), `six_gram_reuse` 0.0331 → 0.0252,
   `distinct_opener_ratio` 0.2466 → 0.2933, speech `id_leakage` 0/373 → 0/358, S2 summary
   `id_leakage` 2/14 (14.29 %) → 0/14 (0 %), S2 calls/committed 14/14 → 14/14, active max 8 → 8.
   (The D71 degeneracy/answerhood corpus also covers only the 358 `SPEAK_TO` utterances, not the
   136 appended dialogue-on-action writes — that scope must be disclosed with the metric set.)

A minor D95-D3.2 rider defect is also recorded below (`--rejection-excerpt-chars 0` is lost in the
replay path).

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| Gate preconditions / worktree | **PASS** | `automation/workflow/gate-root.sh --status` → `Gate: D95`, `Branch: feature/d95-degradation`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d95-degradation`, `HEAD: 5f7e6a3`, `Contains main: yes`, `Clean: yes`. `git merge-base --is-ancestor main HEAD` rc=0 (`main` = `f288f2e`); `git status --porcelain` empty; worktree clean and contains `main`. |
| A1 — dialogue on any action, scope/commit shape | **PARTIAL** | Schema relaxed: `src/socius_engine/domain/decision.py:387-398`; tests `tests/unit/test_decision.py::test_dialogue_is_legal_on_any_action_and_speak_to_keeps_action_dialogue`, `tests/unit/test_d95_dialogue_any_action.py:189,235,273,334,410,438,447`. Gatekeeper appends one public/neutral `speak` with no `relation_note` (`orchestrator/gatekeeper.py:180-225`), deterministic key `e_<turn>:speak:<idx>` (`:624-636`), broadcast T26-guard skip (`graph/writer.py:285-303`), stimulus loop (`tick_turns.py:94-110,198-240`; call site `tick_engine.py:626-628`). `PAY_GOLD`/`WAIT` integration shapes pass (`tests/integration/test_d95_dialogue_any_action.py:103,177`); unit tests prove `PAY_GOLD`/`WAIT`/`MOVE_TO` one-attempt commit and stimulus enqueue. **FAIL for `MOVE_TO`:** T2_speak requires `valid_to_tick IS NULL OR valid_to_tick > $tick` (`graph/cypher/write/T2_speak.cypher:24-43`), while T18 sets `old.valid_to_tick = $tick` (`T18_move.cypher:8-9`) before the appended speak (`gatekeeper.py:188-191`), so the MOVE_TO speech Event gets no `OCCURRED_AT`/witnesses and its stimulus targets are empty; the integration test pins `{"kael": "actor"}` (`tests/integration/test_d95_dialogue_any_action.py:246-247`), contradicting D95-D2.2/D2.3/D2.6 and A1 (“witness/listener edges follow the SPEAK_TO rules”, “stimulus wakes the room”). |
| A2 — digest/replay no-dialogue parity, SPEAK_TO unchanged | **PASS** | New diagnostics are digest-excluded as part of `TurnDiagnostics` (`domain/diagnostics.py:154-162`; test `tests/unit/test_d95_dialogue_any_action.py:741`); no-dialogue mapping unchanged (`:438,447`); replay of a dialogue-carrying turn is a graph-version no-op with one Event (`tests/integration/test_d95_dialogue_any_action.py:250-272`); `SPEAK_TO` mapping unchanged (`:334`, pair 373 → 358 non-degraded). Mock benchmark rows at `156c039` vs current re-stamp: 30/30 and 40/40 rows, **0 non-stamp/wall diffs** (independently recomputed). |
| A3 — residual repairs + `/dialogue` leak pointer | **PASS** | Rule table documented (`docs/engineering/API.md:686-695`, `orchestrator/turn_envelope.py:344-383`, applied `orchestrator/turn.py:799-811`); R1/R3/R4/R5 unit tests `tests/unit/test_d95_dialogue_any_action.py:235,273`; missing `SPEAK_TO.action.dialogue` stays `E_SCHEMA_MISSING_FIELD`; decision-level leak returns `/dialogue` (`validators.py:344-346`, test `:487`) and repeated-dialogue gate covers decision-level dialogue (`turn.py:279-310`, test `:470`). |
| A4 — TD-287 bridge rider + unknown-target repair | **PASS (with minor rider defect)** | `examples/bridge/server.py:1923-1937,2125-2138,1098-1102,1264-1266`; tests `tests/unit/test_d95_bridge_rejections.py:31,45,80,137` (bounded excerpt + payload hash). Display-name/claim → key repair `context_builder.py:603-652`, `turn.py:319-351`, candidate-key hint `validators.py:310-320`; tests `tests/unit/test_d95_dialogue_any_action.py:543,575` (agent/player unambiguous, ambiguous/unknown typed refusal). Post-arm diagnosis confirmed: single `E_REF_UNKNOWN_NODE` excerpt has `"target_agent_id": "a:agent_0015 (Alfred z Bramy)"`. Minor defect: `run_replay` substitutes `2048` for an explicit `--rejection-excerpt-chars 0` (`examples/bridge/server.py:1973`, `... or 2048`), so the documented `0..8192` range is not preserved on the replay path. |
| A5 — recorded pair, manifest, counts table, negatives | **PARTIAL (invalid gate evidence as written)** | Pair artefacts exist and recompute: base `d95-pair/base/{summary,trace}.jsonl` == `ab-armB-d95-base/*` (summary sha `8547611d…`, trace sha `e8d4b398…`), commit `f954d78…`, `dirty=false`, 80 ticks, seed 42, resolved `deepseek-flash` (`DeepSeek-V4.1-Flash`), `capture_rejections=true`, flags match D95-D4; post `d95-pair/post/*` (summary sha `7f270966…`, trace sha `2421f55b…`), commit `156c039…`, `dirty=false`, same flags, `incomplete=false`, `budget_ok=true`; `ab-d95-manifests/{base,new}.json` match the architect base file sha `c0d08b70…` / regenerated HEAD `--s2` manifest sha `0ade27eb…`, canonical eligibility hashes `be586b00…`/`2b5d78bd…` match `eligibility.json` (`pair_required`, `activation_count: 0`, changed hashes identical to the prompt/hint/system-prompt move only). Independent trace aggregation matches the table: turns 549/528, degraded 18 (3.28 %)/1 (0.19 %), degraded codes base `E_SCHEMA_TYPE` 15 / `E_TARGET_LEFT` 2 / `E_REPEATED_DIALOGUE` 1 → post `E_REPEATED_DIALOGUE` 1; rejected attempts base `E_SCHEMA_TYPE` 96 (all `dialogue requires action SPEAK_TO`) / `E_TARGET_LEFT` 21 / `E_REPEATED_DIALOGUE` 7 / `E_SCHEMA_MISSING_FIELD` 1 / `E_STALE_SNAPSHOT` 1 → post `E_TARGET_LEFT` 20 / `E_REPEATED_DIALOGUE` 7 / `E_JSON_PARSE` 1 / `E_REF_UNKNOWN_NODE` 1; dialogue-on-action 136 = `BEGIN_TASK` 47 / `COMPLETE_TASK` 42 / `MOVE_TO` 42 / `WAIT` 3 / `IMPROVISE` 2 / `PAY_GOLD` 0; `repair_applications {}` / `target_name_repairs 0` both arms. **Missing required evidence:** D95-D4 requires the counts table to include `PYTANIA`/answerhood and the D71/D77 metric set; A5 (`AUDIT_ANSWERS.md:166-192`) omits them and therefore omits the negative `name_match_ratio` 0.7105 → 0.5447 and answerhood drops (values from the tracked summaries above). |
| A6 — docs/API + updated pinned tests | **PASS** | `docs/engineering/API.md:658-715` documents schema/commit/validation/repair/target/diagnostics/prompt/bridge; prompt clause `src/socius_engine/domain/prompts_pl.py:37-39,61,89-90`; `dialogue requires action SPEAK_TO` absent from `src/` (only historical benchmark result files); disclosed pinned-test updates verified in `tests/unit/test_d63_contract_split.py`, `test_d64_properties_{domain,orchestrator}.py`, `test_d64_schema_roundtrip.py`, `test_d83_writer_depth.py`, `test_d87_demo_bridge.py`, `test_d88_playback.py`, `test_decision.py`, `test_x2_closeout.py`; `tests/conftest.py:36-49` external-Neo4j override disclosed. |
| A7 — green gates + baseline-fail proof | **PASS** | From this worktree: `make audit` → `audit: 0 fail, 0 warn, 12 info` (bench stamped `156c03981c9519ccf90650bae6c824a452c058e6`, benchmark-neutral cleanup since tests/imports/deletions); `make lint` → `All checks passed!` / `346 files already formatted`; `make typecheck` → `Success: no issues found in 116 source files` / `Success: no issues found in 2 source files`; `make test-prompts` → `PASS prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)`; `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` → `2193 passed, 1 skipped in 19.04s`; `SOCIUS_TEST_NEO4J_URI=bolt://localhost:7688 ... pytest tests/integration` → `228 passed in 36.04s`; `... pytest tests/concurrency` → `6 passed in 4.99s`. Independent baseline-fail on an extracted `f954d78` tree: `test_d95_dialogue_any_action.py` collection `ImportError: cannot import name 'repair_residual_shapes'`; `test_d95_bridge_rejections.py` 4/4 failed; `test_decision.py::test_dialogue_is_legal_on_any_action_and_speak_to_keeps_action_dialogue` failed with `dialogue requires action SPEAK_TO`; `tests/integration/test_d95_dialogue_any_action.py` 4/4 failed `assert result.report.degraded is False` (true, 3 attempts). |
| A8 — scope proof | **PASS** | `git diff --name-status main...HEAD` = 42 files: `src/socius_engine/**` (12 files), `tests/**`, `examples/bridge/server.py` (declared TD-287 rider), `docs/engineering/API.md` (allowed by D95-D5), `docs/engineering/AUDIT_ANSWERS.md`, `benchmarks/results/**` (mock re-stamp, manifest pair, pair artefacts; `ImplementerWrite: benchmarks/results`). No `world/**`, `scenarios/**`, `migrations/**`, `automation/**`, `.pi/**`, `Makefile`, `tools/**`, `benchmarks/harness/**`, `README.md`, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, thesis/DOCX or new dependency. `bash automation/workflow/check-role-scope.sh implementer main` → `check-role-scope: OK (implementer, base=main)`. |

## Blockers

1. **`MOVE_TO` + dialogue does not meet D95-D2.2/D2.3/D2.6 / A1.** The appended speech Event is
   committed after `T18_move` has closed the actor's origin stay, so it has no
   `OCCURRED_AT`/co-located witnesses and its next-tick stimulus has empty targets. The
   integration test `tests/integration/test_d95_dialogue_any_action.py:214-247` currently pins the
   actor-only shape (`:246-247`) instead of the contract's `SPEAK_TO`-equivalent witness rules.
   42 of the 136 post-arm dialogue-on-action commits are `MOVE_TO`.
2. **D95-D4/A5 counts table is incomplete.** `docs/engineering/AUDIT_ANSWERS.md:166-192` omits
   `PYTANIA`/answerhood and the D71/D77 metric set (including the negative `name_match_ratio`
   0.7105 → 0.5447 and answerhood 67.65 %/72.79 % → 63.55 %/70.09 %), and does not state that the
   D71 dialogue-degeneracy corpus covers only the 358 `SPEAK_TO` utterances, not the 136 appended
   dialogue-on-action speech writes.
3. **Minor D95-D3.2 rider defect:** `run_replay` turns an explicit
   `--rejection-excerpt-chars 0` into `2048` (`examples/bridge/server.py:1973`), and no test pins
   the replay-path `0` value.

## Required remediation for this gate

1. **Fix `MOVE_TO` + dialogue speech placement.** Make the appended `speak` Event observe the
   actor's origin location/witnesses at the departure tick (e.g. emit the appended speech write
   before the move write, or have `T2_speak` resolve the departing actor's pre-move origin
   location explicitly), so the speech Event carries `OCCURRED_AT` to the origin, co-located
   witnesses as `PARTICIPATED_IN` edges, and the next-tick `AGENT_SPEECH` stimulus has the
   witness targets (listener-less broadcast, no `relation_note`, trust untouched). Update
   `tests/integration/test_d95_dialogue_any_action.py:214-247` (and the unit expected action
   order / `e_<turn>:speak:<idx>` index if ordering changes) to assert the origin `OCCURRED_AT`,
   witnesses, and a next-tick stimulus for the witness; update the recorded commit-shape rule
   table (`AUDIT_ANSWERS.md` A1) and `docs/engineering/API.md` accordingly. If the architect
   instead decides the transit-tick actor-only shape is acceptable, reconcile `TASKS.md`
   explicitly (auditor cannot rewrite the contract).
2. **Complete the A5/D95-D4 evidence** in `docs/engineering/AUDIT_ANSWERS.md`: add
   `PYTANIA`/answerhood (`questions`, `answered_5`, `answered_15`), speech + S2 `id_leakage`,
   `name_match_ratio`, `six_gram_reuse`/`distinct_opener_ratio`, active max/ticks-at-cap, S2
   calls/committed, tick p50/p95 to the counts table, with the observed values and negatives
   stated as results (the values are already present in
   `benchmarks/results/external/d95-pair/{base,post}/summary.json`), and disclose that the D71
   degeneracy/answerhood corpus excludes appended dialogue-on-action speech.
3. **Fix the replay-path `0` handling** in `examples/bridge/server.py:1973` (check `is None`
   rather than `or 2048`) and add a baseline-failing test covering
   `--replay ... --capture-rejections --rejection-excerpt-chars 0`.
4. Re-run the affected tests/gates and update `AUDIT_ANSWERS.md` for the next round; no new scope
   beyond D95.
