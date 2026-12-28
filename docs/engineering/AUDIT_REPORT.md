# AUDIT_REPORT

Gate: D94
Commit: 91bd7d8d9aa767defbbbb851a7d6d034ecc89ee6
Verdict: PASS
Ready for merge: yes
Waiver: none

> Round D94-R1 — independent audit of **D94** (player as a distinct, contactable speaker — owner
> option B). Contract read from `main` (`docs/engineering/TASKS.md`: `Gate: D94`,
> `Worktree: .worktrees/d94-player-speaker`, `Branch: feature/d94-player-speaker`,
> `Lifecycle: implementing`, `ImplementerWrite: benchmarks/results`, no `Waiver:` header),
> resolved with `automation/workflow/gate-root.sh --status` → `Gate: D94`,
> `Lifecycle: implementing`, `Branch: feature/d94-player-speaker`,
> `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d94-player-speaker`, `HEAD: 91bd7d8`,
> `Contains main: yes`, `Clean: yes`. All evidence was read and all commands were run in this
> worktree; `main`'s older `AUDIT_REPORT.md` was not reused. Evidence file is
> `docs/engineering/AUDIT_ANSWERS.md` (`Gate: D94`, `Round: D94-R1`,
> `Status: READY_FOR_AUDIT`). Read-only audit: only this report was written and committed on
> `feature/d94-player-speaker`; no source, test, benchmark, world, automation, tool, `TASKS.md`,
> `BACKLOG.md`, `TECH_DEBT.md`, `AUDIT_ANSWERS.md`, `README.md`, DOCX or thesis file was edited;
> nothing was merged or pushed.

---

## Verdict
**PASS**

D94 implements the owner's option B (the player stays a distinct speaker, never the bound agent's
voice) and makes the human a named, addressable participant who can be replied to and can have
questions closed both ways. Independent verification of A1–A8 succeeded:

- **A1** observer-scoped Player refs render as `player:<id> (<claim|nieznajomy>)` (never an `AGENT`
  line, never the true `name` prop); `introduces_as` is validated 1..40 on the player speech path
  and writes `CALLS (:Agent → :Player)` claims via T27 for listener + witnesses only;
  `evidence_event_id` equals the speech Event; C15/INV-16 accept `:Player` as a `CALLS` target.
- **A2** `SPEAK_TO.player:alice` commits when co-located with the bound agent (T26/T2 MATCH), refuses
  with `E_TARGET_LEFT` when the bound agent leaves, creates no phantom `:Agent`, writes the listener
  edge, and refuses a non-existent `player:*` target typed (`E_REF_UNKNOWN_NODE`).
- **A3** a player's question surfaces in the listener's `PYTANIA` and closes after the agent's
  `SPEAK_TO player:alice`; witnesses to other players' questions see none; the unchanged harness
  answerhood metrics count `:Player` targets like Agent targets (pinned by a unit test).
- **A4** player speech (public and private) leaves every `KNOWS` edge/version unchanged; same-tick
  player + bound-agent speech produces two attributed Events in deterministic command order; the
  society speaker chart and town2d label show `you (alice)`, never the raw `player:*` key.
- **A5** player commands are excluded from `adapter.apply_actions` dispatch while remaining in
  `TickReport.commands`; a player-dialogue tick is `COMMIT` with `dispatch_failures == 0` and
  `degraded == False`; adapter dispatch is per-command fault-isolated.
- **A6** `API.md`, the pinned prompt clause/hint and the two updated existing tests are as
  disclosed; no harness/tool line was changed.
- **A7** the manifest is `pair_required` (reproduced from the current tree and matching
  `ab-d94-manifests/new.json`), the 80-tick pair is recorded with `dirty=false`, resolved model id,
  expected flags and the reported metrics/counts, and the mock re-stamp changed only `commit` and
  `wall_s` across all 30 bench + 40 ablation rows.
- **A8** `make test-fast`, unit/contract/e2e, integration, concurrency, `make lint`,
  `make typecheck`, `make test-prompts`, `make coverage-ratchet` and `make audit` are green;
  baseline-fails reproduce for every new test file/behaviour; scope is inside the gate boundary and
  `check-role-scope.sh implementer main` is OK.

## Tree audited

| Field | Value |
|---|---|
| Worktree | `/Users/marcinnisio/Repos/socius-engine/.worktrees/d94-player-speaker` (matches `TASKS.md`) |
| Branch | `feature/d94-player-speaker` |
| HEAD (audited) | `91bd7d8d9aa767defbbbb851a7d6d034ecc89ee6` (`Merge branch 'main' into feature/d94-player-speaker`) |
| Base / main | baseline `e0e5c12`, current `main` `8b9bafa` (`git merge-base --is-ancestor main HEAD` rc=0) |
| Worktree status | clean (`git status --porcelain` empty; `Clean: yes`) |
| Branch diff vs `main` (`main...HEAD`) | 45 files: 23 `src/socius_engine/**`, 6 `tests/**`, 3 `examples/**` labels, `API.md` + `AUDIT_ANSWERS.md`, 11 `benchmarks/results/**` artefacts |
| Forbidden / sensitive-path diff | `world/**`, `scenarios/**`, `migrations/**`, `automation/**`, `.pi/**`, `tools/**`, `benchmarks/harness/**`, `Makefile`, `README.md`, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, lockfiles, thesis/DOCX → empty |
| Waiver | none (`TASKS.md` has no `Waiver:` header for D94) |
| ImplementerWrite | `benchmarks/results` declared and respected |

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| Gate preconditions / worktree | **PASS** | `automation/workflow/gate-root.sh --status` → `Gate: D94`, `Lifecycle: implementing`, `Branch: feature/d94-player-speaker`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d94-player-speaker`, `HEAD: 91bd7d8`, `Contains main: yes`, `Clean: yes`. `git status --porcelain` empty; `git merge-base --is-ancestor main HEAD` rc=0; `git diff --check` rc=0. |
| D94-T1 / A1 — named participant (D94-D2) | **PASS** | Code: `src/socius_engine/orchestrator/context_builder.py:670-688` (`_agent_ref` Player form with key intact and claim/placeholder), `:913-920` (`_node_line` `GRACZ …`, never `AGENT`), `:552-601` (`_observer_name_map` joins Player keys but reads only the observer's `CALLS` claim/placeholder), `:604-668` (`_redactor` redacts Player true names); `src/socius_engine/api/engine.py:474-503,585` (`submit_player_message(..., introduces_as=...)`, extra id part only when set); `src/socius_engine/orchestrator/turn_player.py:279-340` (carries `introduces_as` into `SPEAK_TO`); `src/socius_engine/orchestrator/tick_player.py:123-185` (adds `player_introduce` in the same turn commit); `src/socius_engine/graph/cypher/write/T27_player_introduce.cypher:1-15` (observer `:Agent` from listener/witness participation, `(o)-[:CALLS]->(pl)`, supersede in place); `src/socius_engine/graph/writer.py:41,598-624,955-956`; `src/socius_engine/graph/cypher/checks/C15_calls_integrity.cypher:1-17` (`NOT (t:Agent OR t:Player)`), `src/socius_engine/domain/invariants.py:126-135` (INV-16 text); `src/socius_engine/domain/prompts_pl.py:48-51,62-63,82-87`. Tests: `tests/unit/test_d94_player_speaker.py::test_player_ref_renders_claim_or_placeholder_without_agent_line_or_true_name_leak`; `::test_validate_player_dialogue_accepts_and_validates_introduces_as`; `::test_prompts_carry_human_participant_and_trust_neutral_clause`; `tests/unit/test_d94_graph_contracts.py::test_c15_and_inv16_accept_player_as_calls_target_only`; `tests/integration/test_d94_player_speaker_graph.py::test_player_introduction_writes_claims_to_player_for_listener_and_witnesses_only` (claims only for listener `barris` + co-located witness `kael`, never `marta`; `evidence_event_id == event_key`; re-intro bumps version; C15 green; observer-scoped prompt rendering). |
| D94-T2 / A2 — addressable listener (D94-D3) | **PASS** | Code: `src/socius_engine/orchestrator/validators.py:873-889` (`SPEAK_TO → ("Agent","Player")`, `PAY_GOLD` stays Agent-only), `:235-244` (`_location_of` follows `bound_agent_key` for a Player), `:637-676` (label membership + typed refusal), `:695-710` (`E_TARGET_LEFT`); `src/socius_engine/graph/cypher/write/T2_speak.cypher:1-45` (MATCH existing Agent/Player, no `MERGE` phantom Agent); `src/socius_engine/graph/cypher/read/T26_speak_target_present.cypher:1-22` (Agent target own stay, Player target bound-agent stay at same location); `src/socius_engine/graph/cypher/write/T23_player_speak.cypher:1-15` (`bound_agent_key` stamped/refreshed). Tests: `tests/unit/test_d94_player_speaker.py::test_semantic_speak_to_player_uses_bound_agent_location_and_typed_refusals` (co-located accepted, elsewhere `E_TARGET_LEFT` on `/action/target_agent_id`, `player:ghost` `E_REF_UNKNOWN_NODE`); `tests/unit/test_d94_graph_contracts.py::test_t2_speak_matches_existing_agent_or_player_listener_without_phantom_agent`; `tests/integration/test_d94_player_speaker_graph.py::test_agent_speak_to_player_commits_colocated_and_refuses_when_bound_agent_leaves` (listener edge on Player, zero Agent `player:alice`, refusal `E_TARGET_LEFT` after bound agent moves with no event written). |
| D94-T3 / A3 — reply/question closure + harness metrics (D94-D4) | **PASS** | Code: `src/socius_engine/graph/cypher/read/recent_events.cypher:1-14` (listener/target may be Agent or Player); `src/socius_engine/orchestrator/context_builder.py:1127-1200` (`_question_lines` asker/addressee closure works with `player:*`); harness untouched (`benchmarks/harness/metrics.py:746-774,1133-1218`). Tests: `tests/unit/test_d94_player_speaker.py::test_pytania_player_question_surfaces_closes_on_reply_and_witness_sees_none` (player asker in `PYTANIA`, reply to `player:alice` closes it, witness to a player→barris question sees none); `::test_same_tick_player_and_agent_speeches_attribute_distinctly_and_close_selectively` (reply to `player:alice` closes only the player's question); `::test_answerhood_metrics_count_player_target_questions_and_replies` (`answered_any=1`, `answered_lexical=1` for reply to `player:alice`; 0/0 for reply to `a:kael`); `tests/integration/test_d94_player_speaker_graph.py::test_engine_player_question_reply_same_tick_attribution_and_dispatch_health` (real graph: `barris` tick-1 prompt carries `PYTANIE od player:alice (Alicja) …`, tick-2 prompt no longer carries it; consistency check green). |
| D94-T4 / A4 — trust-neutral, same-tick, labels (D94-D5/D6, TD-273) | **PASS** | Code: `src/socius_engine/orchestrator/gatekeeper.py:248-257` (Player listener → only `speak`, no `relation_note`); `src/socius_engine/orchestrator/tick_player.py:168-176` player speech writes only `player_speak` + optional `player_introduce`; `src/socius_engine/orchestrator/tick_engine.py:439-443,649-663` player commands precede/coexist with the bound agent's S1 turn and are never suppressed; labels `examples/bridge/server.py:991-997,1372`, `examples/society/index.html:479-489,1668`, `examples/town2d/index.html:672-673`. Tests: `tests/unit/test_d94_player_speaker.py::test_gatekeeper_player_speak_is_trust_neutral_and_keeps_agent_behaviour` (`["speak"]` for Player vs `["speak","relation_note"]` for Agent); `tests/integration/test_d94_player_speaker_graph.py::test_player_speech_is_trust_neutral_public_and_private` (`after == before` for every Agent `KNOWS` edge/version, zero `KNOWS` to `:Player`, both ticks `COMMIT`/not degraded); `::test_engine_player_question_reply_same_tick_attribution_and_dispatch_health` (tick 0 dialogue actors `["kael","player:alice"]`, player command first, both addressed to `barris`; listener prompt shows `player:alice (Alicja)` and `a:kael (nieznajomy)` with no `a:player:`); `tests/unit/test_d92_demo_truth.py::test_d94_player_speaker_labels_you_alice_in_society_and_town2d` (`by_speaker == {"agent_0000":1,"you (alice)":1}`, chart texts contain `you (alice)` not `player:alice`, town2d `actionTargetDisplay("player:alice") == "you (alice)"`). |
| D94-T5 / A5 — dispatch (D94-D7, TD-265) | **PASS** | Code: `src/socius_engine/orchestrator/tick_engine.py:199-232` (`_dispatch_actions` deadline/failure handling and typed `AdapterCommandFailures` unpacking), `:649-663` (`dispatch_commands = [c for c in commands if not is_player_key(c.agent_id)]`; player command remains in `report.commands`); `src/socius_engine/simulation/adapter.py:139-155` (`AdapterCommandFailures`), `:241-279` (one fresh command at a time, partial → `AdapterCommandFailures`, all-failed → original exception, ledger records only successes); export `src/socius_engine/simulation/__init__.py:10,40`. Tests: `tests/unit/test_d94_adapter_isolation.py` (bad command isolated, good commands applied, mismatched-id count failure, failed command not ledger-recorded, all-success order, replayed + fresh across ticks); `tests/unit/test_d94_player_speaker.py::test_tick_engine_isolates_one_bad_adapter_command_and_keeps_good_ones`; `tests/integration/test_d94_player_speaker_graph.py::test_engine_player_question_reply_same_tick_attribution_and_dispatch_health` (`status == "COMMIT"`, `dispatch_failures == 0`, `adapter_failures == ()`, `degraded is False`, player command present in `report0.commands`). Replay/digest: existing `tests/unit/test_d59_participant.py::test_tick_digest_excludes_player_receipts_and_keeps_default_digest` and `tests/unit/test_d62_tick_truth.py::test_replay_tick_digest_equals_live_tick_digest` green in the unit run; `introduces_as=None` adds no id input (`api/engine.py:502-524`). |
| D94-T6 / A6 — docs, prompt clause, updated tests | **PASS** | `docs/engineering/API.md` diff adds `### D94 extensions: the player as a named, addressable speaker (D94-D2..D94-D8)` and `### D94 compatibility` (named speaker/`introduces_as`/`T27`/C15, addressable Player + bound-agent co-location + `T2` MATCH/`T26` + parked private-to-Player, `PYTANIA`/metrics, trust-neutral D94-D5 closing TD-270, same-tick + `you (alice)` labels, dispatch contract D94-D7 closing TD-265, prompt/manifest `pair_required`; D59-D1 unchanged, D59-D2 extended; old "no prompt change" paragraph replaced and disclosed). Prompt diff: `src/socius_engine/domain/prompts_pl.py:48-51,62-63,82-87`; pinned hashes updated in `tests/unit/test_d63_contract_split.py:111-119` (`system_prompt` `123699f8…`→`c5e3385e…`, `structured_hint_json_object` `b0f7b9d4…`→`a2bcaf41…`; other three unchanged). Updated existing test disclosed: `tests/unit/test_d92_demo_truth.py:349-386` adds `actionTargetDisplay` to the town2d injection helper list plus the new D94 label test. Harness/tool files untouched (`benchmarks/harness/ab_external.py`, `benchmarks/harness/metrics.py`, `tools/prompt_manifest.py` absent from diff). |
| D94-T6 / A7 — manifest, pair, re-stamp, counts/negatives | **PASS** | Manifest: independently regenerated with `PYTHONPATH=src .venv/bin/python tools/prompt_manifest.py manifest --s2 --ticks 1 --out /tmp/d94-manifest-new.json` → byte-equal to `benchmarks/results/external/ab-d94-manifests/new.json`; re-ran `eligibility` → byte-equal to `eligibility.json`, `verdict: pair_required`, `reasons: ["manifest_hash_changed","no_prior_activation"]`, base `9372de0c…` vs new `be586b00…`, `digest_changed: false`, `dispatch_changed: false`. Pair: `benchmarks/results/external/d94-pair/{base,post}/{summary.json,trace.jsonl}` committed (80 trace lines each); `base` commit `e0e5c126ef1b…` `dirty=false`, `post` commit `39d5b3e12895…` `dirty=false`; both `ticks_completed=80`, `incomplete=false`, `reset_verified=true`, model resolved `DeepSeek-V4.1-Flash`/`deepseek`, declared budget 12,000,000, `budget_ok=true`; flags include `--ticks 80 --seed 42 --scenario scenarios/scale-20.json --s2 --system2-every 5 --batch-size 16 --pause 0 --budget-tokens 12000000 --cognitive-budget 8 --workers 1`. Observed table values match: base/post tokens `3,871,627`/`4,340,062`; wall `902.83`/`1042.12`; degraded `10/522 (1.92 %, E_SCHEMA_TYPE 10)` / `20/554 (3.61 %, E_SCHEMA_TYPE 19 + E_TRUNCATED 1)`; `conflict_retry` 1/2; question counts 100/91; `answered_any@5` 0.7400/0.7582, `answered_lexical@5` 0.6900/0.6923, `@15` 0.8400→0.7912 / 0.7800→0.7143; `reply_was_question` 8/10 vs 12/12; utterances/speakers 348/20 vs 365/20; speech `id_leakage` 0/348 and 0/365; S2 `id_leakage` 0/14 vs 1/14 (5 matches, `agent_0004/0008/0012/0016`, `item_0000`); `distinct_opener_ratio` 0.2500→0.2247, `six_gram_reuse` 0.0210→0.0435; `verified_task_closures` `52/56` vs `57/58` (`metrics.outcome.verified_task_closures`/`_n`); trace aggregates: player commands 0/0, `SPEAK_TO.introduces_as` 116/128, dispatch_failure sum 484/527, tick-degraded rows 64/69 (both arms' adapter failures are `TimeoutError`, not TD-265 `ValueError`). Prompt sidecar (`post/prompts.jsonl`, gitignored evidence sidecar present in worktree like the D93 pair): 672 S1 + 14 S2 prompts; 672/672 S1 prompts carry the D94 clause; `PYTANIA` context section in 258/686 (all S1); `a:player:` 0; raw `player:` outside the clause 0. Mock re-stamp: `benchmarks/results/{summary,ablations/summary}.{csv,json}` commit stamp `e76348461f19…`→`3067aaf15441…`, dirty false; independent field diff: 30 bench + 40 ablation rows changed only `commit` and `wall_s`. Honest negatives disclose the post-arm degraded/answerhood/S2-id-leakage regressions and the 0-player-input pair as a negative result; no improvement claimed. |
| A8 — green gates | **PASS** | From the worktree (clean env `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY`): `make audit` → **`audit: 0 fail, 0 warn, 12 info`**, bench rows `stamped 3067aaf1544166df7c3790f5d7d8070d617a4a6c; only docs/artefacts changed since benchmarks/results/summary.csv` (and ablations), dead-ref `1680 path-like tokens checked in 33 docs; 26 allowlisted/historical`; `make lint` → `All checks passed!`, `343 files already formatted`; `make typecheck` → `Success: no issues found in 116 source files` + `Success: no issues found in 2 source files`; `make test-prompts` → `PASS  prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)`; `make test-fast` rc=0; clean-env `.venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` → **`2173 passed, 1 skipped in 18.84s`** (named loopback skip); targeted D94 set `tests/unit/test_d94_player_speaker.py tests/unit/test_d94_adapter_isolation.py tests/unit/test_d94_graph_contracts.py tests/unit/test_d92_demo_truth.py::test_d94_player_speaker_labels_you_alice_in_society_and_town2d tests/integration/test_d94_player_speaker_graph.py` → **`44 passed in 2.38s`**; `tests/integration` → **`224 passed in 34.63s`**; `tests/concurrency` → **`6 passed in 3.71s`**; `make coverage-ratchet` → `Total coverage: 94.36%`, `PASS: all 5 modules at or above recorded baseline`. |
| A8 — baseline-fails (independently reproduced) | **PASS** | Extracted `main` into `/tmp/d94-base-audit`, copied the new D94 test files over base `src/` (repo untouched) and ran them: `test_d94_player_speaker.py` → **8 failed, 1 passed** (only `test_answerhood_metrics_count_player_target_question…` passes, the unchanged-metrics pin; all behaviour tests fail); `test_d94_adapter_isolation.py` → collection `ImportError: cannot import name 'AdapterCommandFailures' from 'socius_engine.simulation'`; `test_d94_graph_contracts.py` → collection `ImportError: cannot import name 'is_player_key' from 'socius_engine.domain.ontology'`; `test_d92_demo_truth.py::test_d94_player_speaker_labels_you_alice_in_society_and_town2d` → **1 failed** (raw `player:alice` in society chart, expected `you (alice)`); `tests/integration/test_d94_player_speaker_graph.py` → **4 failed** (`ValidationError`/`Conflict E_TARGET_LEFT`/`TypeError: submit_player_message() got an unexpected keyword argument 'introduces_as'` ×2). Matches `AUDIT_ANSWERS.md` claims. |
| A8 — scope proof / role scope | **PASS** | `git diff --name-only main...HEAD` lists only allowed paths: 23 `src/socius_engine/**`, 6 `tests/**` (4 new D94 files + 2 disclosed updates), `docs/engineering/API.md`, `docs/engineering/AUDIT_ANSWERS.md`, 3 small `examples/` label files (`bridge/server.py`, `society/index.html`, `town2d/index.html`), and `benchmarks/results/**` (4 re-stamped summary files, 3 manifest files, 4 pair files — declared `ImplementerWrite: benchmarks/results`, force-added like the merged D93 pair). `bash automation/workflow/check-role-scope.sh implementer main` → `check-role-scope: OK (implementer, base=main)`; no forbidden path in the diff; `git diff --check` rc=0. |

## Blockers

None.

## Non-blocking observations

- **Evidence count nit (does not affect scope).** `docs/engineering/AUDIT_ANSWERS.md:322` describes
  `src/socius_engine/**` as "30 files"; the audited diff contains **23** `src/` files (45 files
  total). Every changed path is inside the allowed gate boundary and `check-role-scope.sh` is OK,
  so the scope conclusion is unaffected; the parenthetical is simply miscounted and can be corrected
  opportunistically in a future edit.
- **Integration/concurrency runner environment.** In this auditor sandbox the testcontainers
  Reaper cannot connect to the Docker socket (`PermissionError` on `s._connect((container_host,
  container_port))`), so the unmodified `tests/integration`/`tests/concurrency` commands fail at
  fixture setup. Both suites were run against the real Neo4j container on port 7688 with
  `PYTHONPATH=/tmp/audit-d91-shim` (a stdlib-only `testcontainers.neo4j` stub, the same shim the
  implementer disclosed), after clearing the database: `224 passed in 34.63s` and `6 passed in
  3.71s`. This is an environment-only limitation, not a repo finding.
- **Prompt sidecar is untracked.** `benchmarks/results/external/d94-pair/post/prompts.jsonl` is
  present in the worktree and verified for the prompt-clause/PYTANIA counts, but is gitignored and
  not committed (same pattern as the merged D93 pair; `summary.json` records `capture_prompts:
  true` and `prompt_sidecar: "prompts.jsonl"`). No gate finding; the tracked pair trace/summary and
  the deterministic engine tests carry the gate evidence.

## Required remediation for this gate

None. A1–A8 are independently verified, all required gates are green, baseline-fails reproduce, the
recorded pair describes the audited source tree (`git diff 39d5b3e..HEAD -- src tests examples
benchmarks/harness tools` is empty), scope is inside `D94-D1`, and `Ready for merge: yes` is a
verdict only — no merge or push was performed by the auditor.
