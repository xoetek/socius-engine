# AUDIT_REPORT

Gate: D95
Commit: 95c5824fa934db7e6f8d20b1a0db80bf0a5981b9
Verdict: PASS
Ready for merge: yes
Waiver: none
Round: D95-R2 — independent audit of D95 (feature gate; D95-R1 remediation re-audit)

> Contract read from `main` (`docs/engineering/TASKS.md`: `Gate: D95`,
> `Worktree: .worktrees/d95-degradation`, `Branch: feature/d95-degradation`,
> `Lifecycle: implementing`, `ImplementerWrite: benchmarks/results`, baseline `f954d78`,
> no `Waiver:` header), resolved with `automation/workflow/gate-root.sh --status` →
> `Gate: D95`, `Branch: feature/d95-degradation`, worktree
> `/Users/marcinnisio/Repos/socius-engine/.worktrees/d95-degradation`, `HEAD: 95c5824`,
> `Contains main: yes`, `Clean: yes`. All evidence was read and all commands were run in this
> worktree; `main`'s older `AUDIT_REPORT.md` was not reused. Read-only audit: only this report
> was written and committed on `feature/d95-degradation`; no source, test, benchmark, world,
> automation, tool, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, `AUDIT_ANSWERS.md`, `README.md`,
> DOCX or thesis file was edited; nothing was merged or pushed.

---

## Verdict
**PASS**

D95 is implemented, independently reproduced and green on the current branch tree, and the three
D95-R1 remediation items are closed:

1. **`MOVE_TO` + `dialogue` ordering (R1 blocker 1) is fixed.** `_base_actions`
   (`src/socius_engine/orchestrator/gatekeeper.py:180-199`) now inserts the appended `speak`
   write at index 0 for `MoveTo` (before `move`), so `T2_speak` observes the actor's pre-move
   open origin stay, writes `OCCURRED_AT` to that origin plus actor/listener/witness
   `PARTICIPATED_IN` edges, and the next-tick stimulus loop
   (`src/socius_engine/orchestrator/tick_turns.py:94,198-240`;
   `src/socius_engine/orchestrator/tick_engine.py:629`) targets those witnesses. The updated unit
   shape (`tests/unit/test_d95_dialogue_any_action.py:334-385`, `:412`), integration shape
   (`tests/integration/test_d95_dialogue_any_action.py:227-295`, key
   `e_<session>:3:kael:speak:0`, origin `karczma`, participants `{kael: actor, barris: witness,
   marta: witness}`) and new next-tick stimulus test
   (`tests/integration/test_d95_dialogue_any_action.py:447-494`, stimulus targets
   `("barris", "marta")`, both witnesses get an `event` activation reason) pass.
2. **D95-D4/A5 evidence is complete (R1 blocker 2).** `docs/engineering/AUDIT_ANSWERS.md` A5 now
   contains the required `PYTANIA`/answerhood, speech + S2 `id_leakage`, `name_match_ratio`,
   degeneracy, active-budget, S2-kind, p50/p95 tick, closures, tokens/wall and thread metrics,
   negatives stated as results, and the corpus-scope disclosure (`SPEAK_TO` corpus 373/358
   excludes the 136 appended dialogue-on-action writes). Every value was independently
   recomputed from the tracked `d95-pair/{base,post}/summary.json` and matched.
3. **Replay-path `--rejection-excerpt-chars 0` is preserved (R1 blocker 3).**
   `examples/bridge/server.py:1966` routes replay through `_apply_capture_settings`
   (`:2126-2142`); `tests/unit/test_d95_bridge_rejections.py:185` pins explicit `0` and default
   `2048`.

The core D95 behaviour remains green and unchanged in contract: schema relaxation
(`src/socius_engine/domain/decision.py:388-399`), one appended public/neutral/trust-free `speak`
write reusing `T2_speak` (`gatekeeper.py:202-233`), deterministic event key
`e_<turn>:speak:<idx>`, broadcast T26-guard skip (`src/socius_engine/graph/writer.py:285-303`),
residual repair table (`turn_envelope.py:344-383`), `/dialogue` leak pointer
(`validators.py:345`), unambiguous display-name → key repair
(`context_builder.py:604-655`, `turn.py:319-351`), and TD-287 bridge capture flags. The
`dialogue requires action SPEAK_TO` rejection class is absent from `src/` and from the recorded
pair (base 96 attempts / 15 degraded turns → post 0 / 0). The recorded pair meets the binding
≤ 1 % degraded-turn goal: 18/549 (3.28 %) → 1/528 (0.19 %).

**Disclosed pair provenance (accepted, not a blocker).** The recorded provider pair was measured
at implementation commit `156c039`; the D95-R2 ordering fix landed afterwards at `60f97af`. The
implementer discloses this in A1/A5, supplies pre-remediation baseline-fail proof for the affected
tests, deterministic real-Neo4j coverage for the corrected witness/stimulus shape, and a clean
mock re-stamp at `60f97af`. This matches the D95-R1 remediation instruction (re-run affected
tests/gates, no new scope; no fresh provider pair requested), so the pair remains valid gate
evidence for the ≤ 1 % goal and the gone rejection class.

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| Gate preconditions / worktree | **PASS** | `automation/workflow/gate-root.sh --status` → `Gate: D95`, `Branch: feature/d95-degradation`, worktree `/Users/marcinnisio/Repos/socius-engine/.worktrees/d95-degradation`, `HEAD: 95c5824`, `Contains main: yes`, `Clean: yes`. `git rev-parse main HEAD` = `f288f2e…` / `95c5824…`; `git merge-base --is-ancestor main HEAD` rc=0; `git status --porcelain` empty. |
| A1 — dialogue on any action, commit shape, listener/broadcast, stimulus | **PASS** | Schema: `src/socius_engine/domain/decision.py:388-399`; tests `tests/unit/test_d95_dialogue_any_action.py:189,235`. Appended write: `gatekeeper.py:180-233` (`targets=[listener] if listener else []`, public, neutral, no `relation_note`), deterministic key `gatekeeper.py:632-636`; `tests/unit/test_d95_dialogue_any_action.py:334,412` (PAY_GOLD idx 2, WAIT idx 1, MOVE_TO idx 0, one attempt). Broadcast guard: `graph/writer.py:285-303`; `tests/unit/test_d83_writer_depth.py` updated/passing. Stimulus: `tick_turns.py:94,198-240`, `tick_engine.py:629`; unit `:661,696`, integration `tests/integration/test_d95_dialogue_any_action.py:116,190,227,447`. Real graph verifies PAY_GOLD listener+witness+origin, WAIT trust-free broadcast, MOVE_TO pre-move origin `karczma` + witnesses `{barris, marta}` + next-tick `AGENT_SPEECH` targeting `("barris","marta")` with both witnesses activated by `event`. |
| A2 — digest / replay / `SPEAK_TO` unchanged | **PASS** | Diagnostics digest-excluded via `domain/diagnostics.py:154-164` and `tests/unit/test_d95_dialogue_any_action.py:743`; no-dialogue mapping tests `:440,449`; replay no-op with same event key `tests/integration/test_d95_dialogue_any_action.py:300`; `SPEAK_TO` mapping `:334`. Mock re-stamp independently checked: 30/30 `summary.csv` and 40/40 `ablations/summary.csv` rows vs `156c039`, **0 non-stamp/non-wall cell diffs**. |
| A3 — residual repairs + `/dialogue` leak pointer | **PASS** | Rule table `docs/engineering/API.md:692-701`, implementation `turn_envelope.py:344-383` + `turn.py:799-808`; R1/R3/R4/R5 and missing-dialogue non-repair tests `tests/unit/test_d95_dialogue_any_action.py:273`; repeated-dialogue gate on decision-level dialogue `turn.py:279-310`, test `:472`; `/dialogue` pointer `validators.py:345`, test `:489`; `SPEAK_TO` keeps `/action/dialogue`. |
| A4 — TD-287 bridge rider + unknown-target repair | **PASS** | Bridge flags/health/bounds: `examples/bridge/server.py:1081-1102,1266-1270,1924-1940,1966,2126-2142`; replay `0` preservation `:1966,:2126`; tests `tests/unit/test_d95_bridge_rejections.py:31,45,80,137,185`. Display-name repair: `context_builder.py:604-655`, `turn.py:319-351`, candidate-key hint `validators.py:310-320`; tests `tests/unit/test_d95_dialogue_any_action.py:545,577` (agent `Maja→a:barris`, player `alice→player:alice`; ambiguous/unknown typed refusals with visible-target hint). Attempt diagnosis in post trace: single `E_REF_UNKNOWN_NODE` recovered in-turn, payload uses rendered handle `a:agent_0015 (Alfred z Bramy)`, disclosed as outside the D95-D3.3 rule. |
| A5 — recorded pair, manifest, counts table, negatives | **PASS** | Pair artefacts present and consistent: `d95-pair/base/{summary,trace}` byte-identical to `ab-armB-d95-base/{summary,trace}` (summary sha `8547611d…`, trace sha `e8d4b398…`), commit `f954d78…`, `dirty=false`, 80 ticks, seed 42, resolved `deepseek-flash` (`DeepSeek-V4.1-Flash`), `capture_rejections=true`, `incomplete=false`, `budget_ok=true`; `d95-pair/post` summary sha `7f270966…`, trace sha `2421f55b…`, commit `156c039…`, `dirty=false`, same flags. Manifests: `ab-d95-manifests/base.json` sha `c0d08b70…` == architect `ab-armB-d95-base/base-manifest.json`; `new.json` sha `0ade27eb…`; `eligibility.json` → `pair_required`, `activation_count: 0`, changed hashes only prompt/hint/mock-context, `action_schema_sha256`/`behaviour_sha256`/S2/repair hashes unchanged, `digest_changed: false`, `dispatch_changed: false`. Independent trace/summary recomputation matched the A5 counts table: turns 549/528; degraded 18 (3.28 %)/1 (0.19 %); rejected codes 96/21/7/1/1 → 20/7/1/1; dialogue-on-action commits 0 → 136 (`BEGIN_TASK` 47, `COMPLETE_TASK` 42, `MOVE_TO` 42, `WAIT` 3, `IMPROVISE` 2, `PAY_GOLD` 0), all 136 non-empty `appended_speech`; `repair_applications` empty and `target_name_repairs` 0 for all 528 post turns (negatives recorded); answerhood questions 136/107, `answered_5` 92 (67.65 %)/68 (63.55 %), `answered_15` 99 (72.79 %)/75 (70.09 %), lexical@5 86/65, @15 92/71; speech `id_leakage` 0/373 → 0/358; S2 summary `id_leakage` 2/14 → 0/14; `name_match_ratio` 0.7105 → 0.5447 (negative); `six_gram_reuse` 0.0331 → 0.0252; `distinct_opener_ratio` 0.2466 → 0.2933; `distinct_first_content_token_ratio` 0.3566 → 0.3492; active max 8 → 8 (65/63 ticks at cap); S2 calls/committed 14/14 both, kinds REFLECTION 7→6 / RELATIONSHIP_DELTA 7→8, rejected 0; tick p50/p95 9,718/22,259 → 6,019/16,337 ms; closures 51/53 → 55/56; non-WAIT 0.9454 → 0.9867, moves 34→48, speaks 373→358, improv 2→2; threads 147 (71)/288 → 173 (67)/255; tokens 4,252,655 → 3,639,522; wall 830.06 → 582.56 s. Corpus-scope disclosure present. |
| A6 — docs/API + updated pinned tests disclosed | **PASS** | `docs/engineering/API.md:658-727` documents schema, ordering (`PAY_GOLD` idx 2, `WAIT` idx 1, `MOVE_TO` idx 0 before `move`), listener/broadcast, stimulus, validation, R1/R3/R4/R5 repair table, unknown-target repair, diagnostics, prompt clause, bridge rider including replay `0`. Prompt clause `src/socius_engine/domain/prompts_pl.py:37-39,61,89-90`. Pinned-test updates disclosed in A6 and verified present (`test_d63_contract_split.py`, `test_d64_properties_{domain,orchestrator}.py`, `test_d64_schema_roundtrip.py`, `test_d83_writer_depth.py`, `test_d87_demo_bridge.py`, `test_d88_playback.py`, `test_decision.py`, `test_x2_closeout.py`); `tests/conftest.py` external-Neo4j override disclosed. |
| A7 — green gates + baseline-fail proof | **PASS** | From this worktree: `make audit` → `audit: 0 fail, 0 warn, 12 info` (bench stamped `60f97af…`, only docs/artefacts changed); `make lint` → `All checks passed!` / `346 files already formatted`; `make typecheck` → `Success: no issues found in 116 source files` / `Success: no issues found in 2 source files`; `make test-prompts` → `PASS prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)`; `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` → `2194 passed, 1 skipped in 19.08s` (the 1 skip is the D87 sandbox loopback skip); `SOCIUS_TEST_NEO4J_URI=bolt://localhost:7688 ... pytest tests/integration` → `229 passed in 34.74s`; `... pytest tests/concurrency` → `6 passed in 6.47s`. R2 baseline-fail evidence in A7 is specific and consistent with the changed assertions: pre-remediation `eb05ed8` MOVE_TO unit 2 failed/14 passed, integration 2 failed/3 passed, new replay-zero test 1 failed (`2048 == 0`). R1 baseline-fail evidence for the original new tests independently verified in D95-R1. |
| A8 — scope proof | **PASS** | `git diff --name-status main...HEAD` = 43 files: `src/socius_engine/**` (12 files), `tests/**`, `examples/bridge/server.py` (declared TD-287 rider), `docs/engineering/API.md` (D95-D5), `docs/engineering/AUDIT_ANSWERS.md`, `docs/engineering/AUDIT_REPORT.md` (R1 auditor-owned commit), `benchmarks/results/**` (mock re-stamp, manifest pair, pair artefacts; `ImplementerWrite: benchmarks/results`). No `world/**`, `scenarios/**`, `migrations/**`, `automation/**`, `.pi/**`, `Makefile`, `tools/**`, `benchmarks/harness/**`, `README.md`, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, thesis/DOCX or new dependency. `bash automation/workflow/check-role-scope.sh implementer eb05ed8` → `check-role-scope: OK (implementer, base=eb05ed8)`; `eb05ed8..HEAD` touches exactly the 11 remediation paths. Plain `check-role-scope.sh implementer main` reports only the auditor-owned `docs/engineering/AUDIT_REPORT.md` (R1 commit, not edited by the implementer). |

## Blockers

None.

## Required remediation for this gate

None. D95 meets A1–A8; the recorded pair meets the ≤ 1 % degraded-turn goal and the gone
`dialogue requires action SPEAK_TO` class; the D95-R1 `MOVE_TO` ordering, A5 counts-table and
replay-zero defects are fixed and independently verified. Merge remains the architect's decision
after explicit human approval; this PASS is a verdict, not a merge command.
