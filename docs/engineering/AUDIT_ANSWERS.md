# AUDIT_ANSWERS

Gate: D95
Round: D95-R2
Status: READY_FOR_AUDIT

Implementer handoff for **D95** (lower degradation + dialogue on any action), worktree
`.worktrees/d95-degradation`, branch `feature/d95-degradation`, contract root `main`
(`Gate: D95`, `Worktree: .worktrees/d95-degradation`, `Branch: feature/d95-degradation`,
`ImplementerWrite: benchmarks/results`), branch base `f954d78` (cleanup-D94 merged).

**D95-R2 remediation scope (audit report `D95-R1 PARTIAL`, commit `eb05ed8`).** Fixed only the
three reported items: (1) `MOVE_TO` + dialogue now emits the appended `speak` write before
`move`, so `T2_speak` observes the actor's pre-move origin stay, writes `OCCURRED_AT` + co-located
witness edges, and the next-tick stimulus targets the witnesses (code/tests/API); (2) completed
the A5/D95-D4 counts table with the missing `PYTANIA`/answerhood and D71/D77 metrics, negatives
stated, plus the corpus-scope disclosure; (3) `run_replay` now preserves an explicit
`--rejection-excerpt-chars 0` via `_apply_capture_settings` and a baseline-failing test pins it.
No new scope was added; `TASKS.md`/`BACKLOG.md`/`AUDIT_REPORT.md` were not edited.

**Subagents used.** All dispatched with `agentScope="both"`, `confirmProjectAgents=false` (trusted
repo); no built-in `worker` or `tester` was used.
- `impl-docs` — D95-R1: initial `### D95 extensions — dialogue on any action` section in
  `docs/engineering/API.md`; D95-R2: updated its commit paragraph for the `MOVE_TO` speak-first
  order/idx 0 and the replay-path excerpt handling.
- `impl-orchestrator` — D95-R2: `gatekeeper.py` `MOVE_TO` speak-before-move ordering plus the
  unit and integration tests (origin `OCCURRED_AT`, witnesses, next-tick stimulus, key idx 0).
- `impl-bench` — D95-R2: mock benchmark re-stamp at the clean remediation commit `60f97af`
  (`benchmarks/results/{summary,ablations/summary}.{csv,json}`), value-identical to the prior
  `156c039` rows; the bench sandbox needed a `/tmp` loopback-port shim for testcontainers
  (plumbing only; the CLI arguments and mock provider were unchanged).
- The lead implementer handled `examples/bridge/server.py` + its test and `AUDIT_ANSWERS.md`.

**Commits on the branch.**
- `156c039` — `feat(D95): dialogue on any action + lower degradation` (all `src/`, `tests/`,
  `examples/bridge/server.py`, `docs/engineering/API.md`; the **implementation commit** at
  which both provider arms were measured).
- `a3ca3fb` — `test(D95): tie the rejection-excerpt test to the bridge capture flag wiring
  (baseline-failing)` (test-only follow-up, benchmark-neutral; src unchanged since `156c039`).
- `ed79b52` — D95-R1 recorded pair (`benchmarks/results/external/d95-pair/**`,
  `ab-armB-d95-base/**`), manifest pair (`ab-d95-manifests/**`), mock re-stamp
  (`benchmarks/results/{summary,ablations/summary}.{csv,json}`) and D95-R1 evidence.
- `eb05ed8` — auditor's D95-R1 `PARTIAL` report (auditor-owned; not edited by the implementer).
- `60f97af` — D95-R2 `fix(D95)`: `MOVE_TO` appended speech before `move`; replay path preserves
  `--rejection-excerpt-chars 0`; updated unit/integration tests + `docs/engineering/API.md`.
- `f614713` — D95-R2 `bench(D95)`: mock re-stamp at clean `60f97af` (30 + 40 rows,
  `dirty=false`; 0 non-stamp/non-wall cell diffs vs `156c039`).
- This commit — D95-R2 evidence in `AUDIT_ANSWERS.md`.

**Main sync / handoff state.** `main` is `f288f2e` (`gate: D95-D4 reconciliation`, contract-only);
the branch already contains it through the conductor merge `5f7e6a3`, and before the final test run
`git -C .worktrees/d95-degradation merge main` returned `Already up to date.` The worktree is left
clean at handoff; no contract file was edited by the implementer.

---

## A1 — dialogue on any action: code, commit shape, listener/broadcast, no relation_note, stimulus

| Claim | Evidence |
|---|---|
| `AgentDecision.dialogue` is legal on any action; `SPEAK_TO` keeps required `action.dialogue`; `tone`/`private`/`introduces_as` stay `SPEAK_TO`-only | `src/socius_engine/domain/decision.py:387-400` (`_consistency`: the `dialogue requires action SPEAK_TO` raise is gone; action models unchanged `extra=forbid`). Test `tests/unit/test_d95_dialogue_any_action.py:189` and updated `tests/unit/test_decision.py::test_dialogue_is_legal_on_any_action_and_speak_to_keeps_action_dialogue` |
| Action-level `dialogue` on a non-`SPEAK_TO` action is hoisted to the decision level (never dropped); `SPEAK_TO` keeps action wins | `src/socius_engine/orchestrator/turn_envelope.py:284-293` (hoist), `:330-339` (SPEAK_TO override, counted `dialogue_overridden`). Test `tests/unit/test_d95_dialogue_any_action.py:235` |
| Gatekeeper adds **one** `speak` write for a non-`SPEAK_TO` decision with dialogue, reusing `T2_speak`: public, tone neutral, no `relation_note`, listener = `PAY_GOLD.target_agent_id`, otherwise no addressee (broadcast). It is appended last for every action except `MOVE_TO`, where it is emitted **before** `move` so `T2_speak` sees the actor's pre-move origin stay (`valid_to_tick IS NULL`) at the departure tick | `src/socius_engine/orchestrator/gatekeeper.py:180-227` (`_base_actions` → `_dialogue_speech_write`: `targets=[listener] if listener else []`, `private=False`, `visibility="PUBLIC"`, `owner_id=None`; `actions.insert(0, speech)` for `MoveTo`, `append` otherwise; no `relation_note`/`introduce` appended). Tests `tests/unit/test_d95_dialogue_any_action.py:334` and `:412` |
| Deterministic event key `e_<turn>:speak:<idx>` (idx = commit action index) is returned by the gatekeeper for the accepted turn | `src/socius_engine/orchestrator/gatekeeper.py:625-636`; `tests/unit/test_d95_dialogue_any_action.py:412` (PAY_GOLD idx 2, WAIT idx 1, `MOVE_TO` idx **0**) and `tests/integration/test_d95_dialogue_any_action.py:116` (real graph: `e_d95:test:1:kael:speak:2`), `:227` (`e_d95:test:3:kael:speak:0`) |
| Broadcast appended speak (no addressee) skips the T26 named-target guard; a named listener keeps it | `src/socius_engine/graph/writer.py:285-303`; updated pinned test `tests/unit/test_d83_writer_depth.py::test_speak_target_guard_without_usable_target_skips_guard_and_commits_t2`; named-listener guards unchanged (`test_speak_target_guard_present_checks_t26_then_commits_t2`, `test_speak_target_guard_departed_target_raises_regenerate`) |
| One attempt, both the action and the dialogue Event, for PAY_GOLD / MOVE_TO / WAIT (no `E_SCHEMA_TYPE`, no `WAIT` fallback) | `tests/unit/test_d95_dialogue_any_action.py:412` (`attempts == 1`, `rejected_attempts == ()`, `degraded is False`, `appended_speech == {key: dialogue}`) |
| Real graph: PAY_GOLD + dialogue commits gold transfer **and** a dialogue Event with actor + listener + co-located witness + `OCCURRED_AT`; only the payment's `relation_note` (trust 0.3→0.4, affinity 0.4→0.45, `last_reason='pay_gold'`), no CALLS/extra KNOWS edge | `tests/integration/test_d95_dialogue_any_action.py:116` |
| Real graph: WAIT + dialogue broadcasts to co-located witnesses (actor + witnesses, no listener), `OCCURRED_AT` at the room, trust untouched; `MOVE_TO` + dialogue commits the movement Event and the move state plus a broadcast speech Event carrying departure origin `OCCURRED_AT -> karczma`, actor + co-located witnesses (`barris`, `marta`), trust-free/no CALLS | `tests/integration/test_d95_dialogue_any_action.py:190` (WAIT), `:227` (MOVE_TO) |
| Stimulus enqueue sees the turn's appended speech write and wakes listener + co-located witnesses next tick (derived event id, 200-char summary); read failure records a stimulus error with no targets | `src/socius_engine/orchestrator/tick_turns.py:94-107` (signature accepts `reports`), `:198-236` (appended-speech loop); `src/socius_engine/orchestrator/tick_engine.py:626-628` (call site); `tests/unit/test_d95_dialogue_any_action.py:661` and `:696` |
| Real graph next-tick stimulus for `MOVE_TO` + dialogue: tick-1 `AGENT_SPEECH` targets the co-located witness pair `("barris", "marta")` (actor excluded), payload is the spoken line, and both witnesses get an `event` activation reason | `tests/integration/test_d95_dialogue_any_action.py:447` (`test_move_to_with_dialogue_stimulates_colocated_witnesses_next_tick`) |

**Commit-shape / ordering rule table (recorded).**

| Decision shape | Commit actions (deterministic order) | `e_<turn>:speak:<idx>` |
|---|---|---|
| `PAY_GOLD` + dialogue | `transfer_gold`, `relation_note` (pay_gold), `speak` with `targets=[target_agent_id]` | `idx=2` |
| `WAIT` + dialogue | `idle`, `speak` with `targets=[]` (broadcast) | `idx=1` |
| `MOVE_TO` + dialogue | `speak` with `targets=[]` (broadcast, **first**, pre-move origin stay), then `move` (T18 closes the origin stay at this tick) | `idx=0` |
| `INTERACT_WITH`/`BEGIN_TASK`/`COMPLETE_TASK`/`IMPROVISE` + dialogue | the action's own write(s), then `speak`, no listener (broadcast; none of these actions has a target agent) | after the base writes |
| `SPEAK_TO` (± top-level dialogue) | `speak` (+ `introduce`/`relation_note`); none appended (no duplicate) | unchanged `idx=0` |
| no dialogue | unchanged baseline mapping | — |

`MOVE_TO` + dialogue (D95-R2 remediation): the appended `speak` is committed **before** `T18_move`,
so `T2_speak` observes the actor's open origin `LOCATED_IN` at the departure `$tick`, writes
`OCCURRED_AT` to that origin and `PARTICIPATED_IN` edges for the actor plus the co-located
witnesses (broadcast, no listener, no `relation_note`, trust-free), and the next-tick
`AGENT_SPEECH` stimulus targets those witnesses. `tests/integration/test_d95_dialogue_any_action.py:227`
asserts the origin `karczma` and participants `{kael: actor, barris: witness, marta: witness}`;
`:447` asserts the tick-1 stimulus targets `("barris", "marta")`. The D95-R1 recorded provider
post-arm (`156c039`) was captured before this ordering fix and therefore contains 42 `MOVE_TO`
dialogue commits under the old speak-last order; the remediation is verified deterministically and
the mock matrix re-stamp at `60f97af` is value-identical to `156c039` (A2/A5).

---

## A2 — digest / replay evidence

| Claim | Evidence |
|---|---|
| New diagnostics are digest-excluded by construction (no digest code touched) | `src/socius_engine/domain/diagnostics.py:154-162` (`TurnDiagnostics` is excluded as one unit in `TickReport.deterministic_digest`); `tests/unit/test_d95_dialogue_any_action.py:743` (`plain` vs populated D95 diagnostics → identical `deterministic_digest()`) |
| No-dialogue mapping is unchanged | `tests/unit/test_d95_dialogue_any_action.py:440` (mapping) and `:449` (`TurnRunner` no-dialogue PAY_GOLD → `appended_speech == {}` and only `transfer_gold`,`relation_note`) |
| Replaying a dialogue-carrying turn is a no-op with the same deterministic event key, zero writes, no dispatch | `tests/integration/test_d95_dialogue_any_action.py:300` (`run_recorded` on the same decision: graph version/gold unchanged, one Event, `command is None`) |
| Mock benchmark behaviour is byte-identical across re-stamps apart from commit stamp / wall time | `benchmarks/results/summary.csv` (30 rows) and `benchmarks/results/ablations/summary.csv` (40 rows): comparing `156c039` rows to the D95-R2 re-stamp at clean `60f97af` ignoring `commit`/`wall_s` → **0 differing cells** in every row (`non-stamp/wall diffs: {}`), and the same 0 diffs vs the D94 re-stamp |
| `SPEAK_TO` unchanged | `tests/unit/test_d95_dialogue_any_action.py:334` (`SPEAK_TO` → `["speak","relation_note"]`, no appended duplicate); post-arm trace: 358 non-degraded `SPEAK_TO` turns (base 373; fewer turns overall, same mapping) |

---

## A3 — residual repair table + `/dialogue` pointer

Rule table (implemented in `src/socius_engine/orchestrator/turn_envelope.py:344-383` and the
existing D16 envelope filter; applied in `src/socius_engine/orchestrator/turn.py:799-811`):

| Rule | Shape | Deterministic repair | Diagnostic |
|---|---|---|---|
| R1 (existing D16, kept) | `tone` / `private` / `introduces_as` on a non-`SPEAK_TO` action (action-level or decision-level) | field dropped; the action commits if it validates without it | `dropped_key_histogram["action.<field>"]` or `["<field>"]` |
| R3 | `SPEAK_TO` whose **present** `action.dialogue` is blank/whitespace (after both D20 hoists found no non-blank text) | repaired to `WAIT {duration_ticks: 1}`, target dropped, no speech | `repair_applications["empty_speak_to"]` |
| R4 | differing non-empty decision-level `dialogue` on `SPEAK_TO` | normalised to canonical `action.dialogue` | `repair_applications["dialogue_overridden"]` |
| R5 | blank/whitespace decision-level `dialogue` on a non-`SPEAK_TO` action | dropped; the action is untouched | `repair_applications["blank_dialogue_dropped"]` |

A **missing** `SPEAK_TO.action.dialogue` is not repaired: it stays `E_SCHEMA_MISSING_FIELD` (the
D20 repair prompt names the missing field; `test_d20_repair::test_repair_prompt_names_the_pointer_and_the_action_fields`
stays green).

Evidence: `tests/unit/test_d95_dialogue_any_action.py:273` (all four rules + the missing-dialogue
non-repair); rule table mirrored in `docs/engineering/API.md:692-701`. Leak pointer:
`src/socius_engine/orchestrator/validators.py:344-346` — a leaking decision-level dialogue returns
`E_CYPHER_LEAK` at `/dialogue` (retryable `False`), while a `SPEAK_TO` leak keeps `/action/dialogue`;
test `tests/unit/test_d95_dialogue_any_action.py:489`. The repeated-dialogue gate covers
decision-level dialogue too: `src/socius_engine/orchestrator/turn.py:270-310`; test
`tests/unit/test_d95_dialogue_any_action.py:472` (`E_REPEATED_DIALOGUE` ×3, `repetitions_blocked=3`).

---

## A4 — diagnostics: TD-287 bridge flag, unknown-target repair, attempt diagnosis

| Claim | Evidence |
|---|---|
| Bridge CLI `--capture-rejections` (off by default) and bounded `--rejection-excerpt-chars` (0..8192), threaded into engine settings; `/api/health` reports both; `DemoBridge` rejects out-of-range | `examples/bridge/server.py:1923-1937` (flags), `:2126-2139` (`_apply_capture_settings`), `:1098-1102` (DemoBridge fields), `:1264-1266` (health); `tests/unit/test_d95_bridge_rejections.py:31`, `:45`, `:80`, `:137` |
| Replay path preserves an explicit `--rejection-excerpt-chars 0` (not coerced to 2048) and defaults to 2048; both live and replay go through `_apply_capture_settings` | `examples/bridge/server.py:1960-1980` (`run_replay` resolves `settings = _apply_capture_settings(get_settings(), args)` then passes `settings.capture_rejections`/`settings.rejection_excerpt_chars`); test `tests/unit/test_d95_bridge_rejections.py:185` (asserts `0` with the explicit flag and `2048` by default) |
| A captured rejection carries a bounded, redacted excerpt (32 chars in the test) and a payload hash | `tests/unit/test_d95_bridge_rejections.py:137` (`len(payload_excerpt) <= 32`, `payload_sha256` set) |
| Unknown-target repair: `target_agent_id` (SPEAK_TO/PAY_GOLD) that is not a key but matches **unambiguously** the observer-scoped D93 display name/claim of one prompt-visible Agent/Player resolves to its key before validation (`a:<key>` for Agent, `player:<id>` for Player); ambiguous/unknown stay the typed `E_REF_UNKNOWN_NODE` refusal whose hint lists the visible candidate keys | `src/socius_engine/orchestrator/context_builder.py:604-655` (`resolve_display_target`), `src/socius_engine/orchestrator/turn.py:319-351` (`_repair_target_display_name`), `src/socius_engine/orchestrator/validators.py:310-320` (`_with_visible_agent_keys`, ≤300 chars); tests `tests/unit/test_d95_dialogue_any_action.py:545` (agent `Maja→a:barris`, player `alice→player:alice`, `target_name_repairs==1`) and `:577` (ambiguous two-claim `Maja`: 0 repairs + `E_REF_UNKNOWN_NODE` + hint `visible targets: a:barris, a:kael, a:agent…`; unknown `Zdzisław`: 0 repairs + typed refusal) |
| Attempt diagnosis in the post-arm sample (captured because `--capture-rejections` is on) | `benchmarks/results/external/d95-pair/post/trace.jsonl` — the single `E_REF_UNKNOWN_NODE` attempt (recovered in-turn, not degraded) has `payload_excerpt` `…"target_agent_id": "a:agent_0015 (Alfred z Bramy)"…`: the model used the rendered `a:<key> (<display>)` handle as the key. Base arm rejection excerpts capture the class `Value error, dialogue requires action SPEAK_TO` (96 attempts). This residual rendered-handle shape is disclosed under A5 negatives rather than repaired post-hoc (the repair rule is bounded to display-name/claim matches by D95-D3.3) |

---

## A5 — recorded pair, counts table, negatives

**Eligibility / manifest pair (V1/V6).**
- `benchmarks/results/external/ab-d95-manifests/base.json` — file sha256
  `c0d08b7085848be95f353e4420cc3dbd973853e924d0acb81ecf71172633441c`, byte-identical to the
  architect's `benchmarks/results/external/ab-armB-d95-base/base-manifest.json` (verified by
  regenerating at `f954d78`; content equal).
- `benchmarks/results/external/ab-d95-manifests/new.json` — file hash
  `0ade27eb06f828158c90a84b35fca9181b93a3afdc3aaf6d554eae04a95904ac`.
- `benchmarks/results/external/ab-d95-manifests/eligibility.json` → `verdict: pair_required`,
  `reasons: ["manifest_hash_changed", "measurement_gate", "no_prior_activation"]`,
  `activation_count: 0` (**negative: no prior recorded activation of this feature**),
  `changed_hashes: mock_context_sha256.{repeat_turn_0,repeat_turn_1,repeat_turn_1_repair,turn_0,turn_0_repair}, structured_hint_sha256.json_object, system_prompt_sha256`;
  `action_schema_sha256` (`37d749b2…`), `behaviour_sha256`, S2 hashes and `repair_texts_sha256`
  are unchanged; `digest_changed: false`, `dispatch_changed: false`.

**V3 collision and clean serial re-run (architect reconciliation `f288f2e`).** The architect's
shared-DB pre-run and the first implementer base attempt collided (stale-snapshot/G3 contention);
that contaminated pair is discarded. The clean pair was produced **serially**:
- **Base arm**: detached checkout of `f954d78` (temp worktree `/tmp/d95-base-run`, removed after
  the run), shared `neo4j` DB on `:7687`, `--database neo4j`, command identical to D95-D4:
  `ab_external.py --arm B_d95_base --ticks 80 --seed 42 --scenario scenarios/scale-20.json --s2 --system2-every 5 --batch-size 16 --pause 0 --budget-tokens 12000000 --cognitive-budget 8 --capture-rejections --workers 1 --database neo4j`.
  Artefacts: `benchmarks/results/external/ab-armB-d95-base/{summary.json,trace.jsonl}` (also copied
  byte-identically to `benchmarks/results/external/d95-pair/base/`); summary sha256
  `8547611d…`, trace sha256 `e8d4b398…`. `commit=f954d7842aa465df95dc6f4fe01bc4cd1ba96cb0`,
  `dirty=false`, `reset_verified=true`, `ticks_completed=80`, `model_resolved.id=deepseek-flash`
  (`DeepSeek-V4.1-Flash`), `capture_rejections=true`, `incomplete=false`, `budget_ok=true`.
- **Post arm**: run immediately after the base arm on the isolated test container
  (`NEO4J_URI=bolt://localhost:7688`, `NEO4J_PASSWORD=testpass`, `NEO4J_DATABASE=neo4j`,
  `--database neo4j`), at implementation commit `156c03981c9519ccf90650bae6c824a452c058e6`
  (`dirty=false`), arm `B_d95`, same flags. Artefacts:
  `benchmarks/results/external/d95-pair/post/{summary.json,trace.jsonl}`; summary sha256
  `7f270966…`, trace sha256 `2421f55b…`; `reset_verified=true`, `ticks_completed=80`,
  `model_resolved.id=deepseek-flash` (`DeepSeek-V4.1-Flash`), `capture_rejections=true`,
  `incomplete=false`, `budget_ok=true`.
- **D95-R2 note on pair provenance (disclosed):** the recorded pair above stays the D95-D4 pair
  measured at `156c039`; the D95-R2 remediation (`60f97af`: `MOVE_TO` speech-before-move ordering
  and replay-path `--rejection-excerpt-chars 0`) landed after that pair and was **not** re-run
  against the provider (audit remediation item 4 asks for the affected tests/gates and the
  existing summary values). The deterministic tests cover the remediation; the mock matrix
  re-stamp at `60f97af` has **0** non-stamp/non-wall cell diffs vs `156c039`; the 42 post-arm
  `MOVE_TO` dialogue commits in the trace are the old speak-last shape disclosed in A1.

**Counts table (single seed 42, single provider `deepseek-flash` — observability, not a
distribution; the deterministic mechanism tests are the proof).**

| Metric | base `B_d95_base` (`f954d78`) | post `B_d95` (`156c039`) |
|---|---:|---:|
| turns | 549 | 528 |
| **degraded turns / rate** | **18 / 3.28 %** | **1 / 0.19 %** (goal ≤ 1 % **met**) |
| degraded by code | `E_SCHEMA_TYPE` 15, `E_TARGET_LEFT` 2, `E_REPEATED_DIALOGUE` 1 | `E_REPEATED_DIALOGUE` 1 |
| rejected attempts by code | `E_SCHEMA_TYPE` 96, `E_TARGET_LEFT` 21, `E_REPEATED_DIALOGUE` 7, `E_SCHEMA_MISSING_FIELD` 1, `E_STALE_SNAPSHOT` 1 | `E_TARGET_LEFT` 20, `E_REPEATED_DIALOGUE` 7, `E_JSON_PARSE` 1, `E_REF_UNKNOWN_NODE` 1 |
| `E_SCHEMA_TYPE` `dialogue requires action SPEAK_TO` | **96 attempts / 15 degraded turns** | **0 / 0** (class gone) |
| `E_SCHEMA_TYPE` (all) | 96 | 0 |
| `E_TRUNCATED` | 0 | 0 |
| `E_STALE_SNAPSHOT` | 1 attempt / 0 degraded | 0 |
| `E_REPEATED_DIALOGUE` | 7 attempts / 1 degraded | 7 attempts / 1 degraded |
| `E_TARGET_LEFT` | 21 attempts / 2 degraded | 20 attempts / 0 degraded |
| `E_REF_UNKNOWN_NODE` | 0 | 1 attempt / 0 degraded (rendered-handle shape, see A4) |
| `conflict_retry` | 8 | 7 |
| `repair_applications` | `{}` | `{}` (**negative: no R3/R4/R5 repair fired in this sample**; R1-D16 drops unaffected) |
| `target_name_repairs` | 0 | **0** (**negative: no unambiguous display-name target in this sample**; unit tests prove the repair) |
| dialogue-on-action commits (appended speech writes) | 0 | **136**: `BEGIN_TASK` 47, `COMPLETE_TASK` 42, `MOVE_TO` 42, `WAIT` 3, `IMPROVISE` 2, `PAY_GOLD` 0 |
| non-degraded `SPEAK_TO` turns | 373 | 358 |
| `PYTANIA` questions / answered@5 / answered@15 | 136 / 92 (67.65 %) / 99 (72.79 %) | 107 / 68 (63.55 %) / 75 (70.09 %) (**negative: both ratios fell**, A5 negatives) |
| answerhood lexical@5 / lexical@15 | 86/136 (63.24 %) / 92/136 (67.65 %) | 65/107 (60.75 %) / 71/107 (66.36 %) (**negative: both fell**) |
| speech `id_leakage` (`SPEAK_TO` corpus) | 0/373 (0.00 %) | 0/358 (0.00 %) (unchanged zero) |
| S2 summary `id_leakage` | 2/14 (14.29 %) | 0/14 (0.00 %) (improved) |
| `name_match_ratio` (named/addresses) | 0.7105 (265/373, 0 unresolvable) | 0.5447 (195/358, 0 unresolvable) (**worse negative**) |
| `six_gram_reuse.reused_ratio` | 0.0331 (187/5650 positions) | 0.0252 (147/5824 positions) (lower reuse) |
| `distinct_opener_ratio` | 0.2466 | 0.2933 (more varied openers) |
| `distinct_first_content_token_ratio` | 0.3566 | 0.3492 |
| active max / ticks at cap 8 (`cognitive_budget=8`, 80 ticks) | 8 / 65 ticks | 8 / 63 ticks (same max, fewer at cap) |
| S2 calls / committed / rejected (by kind) | 14 / 14 / 0 (`REFLECTION` 7, `RELATIONSHIP_DELTA` 7) | 14 / 14 / 0 (`REFLECTION` 6, `RELATIONSHIP_DELTA` 8) |
| tick duration p50 / p95 (ms) | 9,718 / 22,259 | 6,019 / 16,337 |
| verified task closures / claimed | 51 / 53 (precision 0.9623) | 55 / 56 (precision 0.9821) |
| non-WAIT rate / moves / speaks / improv | 0.9454 / 34 / 373 / 2 | 0.9867 / 48 / 358 / 2 |
| threads (both speakers) / stimulus follow-ups | 147 (71) / 288 | 173 (67) / 255 |
| provider tokens (prompt+completion) | 4,252,655 | 3,639,522 (−14.4 %) |
| wall seconds | 830.06 | 582.56 |
| `incomplete` / `budget_ok` | false / true | false / true |

**Metric corpus scope (D95-D4/D71/D77).** The D71 degeneracy/answerhood/name-match/speech-id-leakage
corpus scans only committed **`SPEAK_TO` utterances** (373 base / 358 post) — it does **not** include
the 136 appended dialogue-on-action speech writes in the post arm. The S2 summary id-leakage
columns are a separate 14-summary corpus. Therefore the `PYTANIA`/answerhood, degeneracy, name-match
and speech-id-leakage figures above describe `SPEAK_TO` dialogue only; no claim is made about the
appended dialogue-on-action text for those metrics.

**Negatives and disclosed causes (as results, not caveats).**
- **Answerhood fell** (negative): `PYTANIA` answered@5 67.65 % → 63.55 % and answered@15 72.79 % →
  70.09 %; lexical answerhood@5 63.24 % → 60.75 %, @15 67.65 % → 66.36 %. Total questions fell
  136 → 107, in line with fewer turns (549 → 528).
- **`name_match_ratio` fell** (negative): 0.7105 (265/373 named) → 0.5447 (195/358 named), even
  though unresolvable addresses stayed 0 both arms. `distinct_first_content_token_ratio` was flat
  (0.3566 → 0.3492).
- **Speech `id_leakage` stayed 0** (0/373 → 0/358); **S2 summary `id_leakage` improved** 2/14
  (14.29 %) → 0/14 (0 %); `six_gram_reuse` fell 0.0331 → 0.0252 and `distinct_opener_ratio` rose
  0.2466 → 0.2933 (improvements).
- **Active budget** max stayed 8 in both arms (65 vs 63 ticks at cap); **S2 calls/committed** were
  14/14 both arms (0 rejected; kinds shifted `REFLECTION` 7→6, `RELATIONSHIP_DELTA` 7→8); tick
  p50/p95 improved 9,718/22,259 ms → 6,019/16,337 ms.
- The **post feature fired**: 136 dialogue-on-action speech writes committed across 5 action
  types (not zero). `PAY_GOLD` + dialogue is **0** in this sample (negative; proven deterministically
  in unit + integration tests).
- `target_name_repairs` = **0** and `repair_applications` = **{}** in the sample (negative results;
  the repairs themselves are proven by the baseline-failing unit tests; the single post
  `E_REF_UNKNOWN_NODE` was the rendered-handle `a:agent_0015 (Alfred z Bramy)` shape outside the
  display-name rule, recovered in-turn, not degraded).
- One post degraded turn remains: `E_REPEATED_DIALOGUE` (same class as base's 1) — the repeated
  line exhausted the 3 attempts; the gate is the D20/D50 policy, not weakened.
- `threads with both speakers` 71 → 67 and `stimulus_followups` 288 → 255 fell; total turns fell
  549 → 528 (base's 15 dialogue-rejected turns fell back to WAIT with no speech stimulus; base's
  extra `E_TARGET_LEFT`/stale retries also changed graph state). Disclosed, not hidden.
- Single-seed, single-provider pair: base and post wall times differ (830 s vs 583 s) and the
  provider is non-deterministic; the mechanism is proven by the deterministic tests. No hard
  threshold is invented; the ≤ 1 % goal was met at 0.19 %.

---

## A6 — docs / API + updated pinned tests (disclosed)

- **API.md**: `docs/engineering/API.md:658-724` — `### D95 extensions — dialogue on any action`
  (schema, commit/stimulus — including the D95-R2 `MOVE_TO` speak-first order/idx 0 and witness
  stimulus — validation, repair table R1/R3/R4/R5, target repair, diagnostics, prompt clause,
  bridge rider including replay-path excerpt resolution).
- **Prompt clause**: `src/socius_engine/domain/prompts_pl.py:37-39` (`SYSTEM_PROMPT`),
  `:61` and `:89-90` (`STRUCTURED_HINT_TEXT` contract/example + rule). The
  `dialogue requires action SPEAK_TO` rejection message no longer exists in `src/`.
- **Updated pinned tests (disclosed):**
  - `tests/unit/test_d63_contract_split.py` — the D63 prompt hash pins
    `system_prompt_sha256` `c5e3385e…→1fb63bb0…` and `structured_hint_sha256.json_object`
    `a2bcaf41…→b1b7645f…` (the D95 clause), and `DIAGNOSTIC_FIELDS` now includes
    `repair_applications`, `target_name_repairs`, `appended_speech` (21 fields).
  - `tests/unit/test_d64_properties_domain.py` — `_DIAGNOSTIC_STRATEGIES` for the 3 new
    `TurnDiagnostics` fields (digest-exclusion property).
  - `tests/unit/test_d64_properties_orchestrator.py` — the independent envelope reference now
    models the D95 hoist/override; `counters` allowed set includes `dialogue_overridden`.
  - `tests/unit/test_d64_schema_roundtrip.py` — 18 → 21 diagnostic fields populated/round-tripped.
  - `tests/unit/test_d83_writer_depth.py` — the no-usable-target speak test now asserts the
    broadcast T26-guard skip (D95-D2.2) instead of guarding an empty target key.
  - `tests/unit/test_d87_demo_bridge.py`, `tests/unit/test_d88_playback.py` — health key set adds
    `capture_rejections`, `rejection_excerpt_chars`.
  - `tests/unit/test_decision.py` — `test_dialogue_requires_speak_to` replaced by
    `test_dialogue_is_legal_on_any_action_and_speak_to_keeps_action_dialogue` (the old schema pin
    is the opposite of D95-D2.1).
  - `tests/unit/test_x2_closeout.py` — compact-hint length bound 2000 → 2300 (the hint grew to
    2154 bytes with the D95 clause; still not the pydantic schema).
  - D95-R2: `tests/unit/test_d95_dialogue_any_action.py` MOVE_TO order/key now `["speak", "move"]`
    / `e_<turn>:speak:0`; `tests/integration/test_d95_dialogue_any_action.py` MOVE_TO event key
    `speak:0` + origin `OCCURRED_AT` + witness edges + new next-tick stimulus test;
    `tests/unit/test_d95_bridge_rejections.py` new replay `0` test.
- **Test-infra rider (disclosed, `tests/**`):** `tests/conftest.py:36-58` adds an optional
  `SOCIUS_TEST_NEO4J_URI` external-Neo4j override so the integration/concurrency suites can run
  under the role sandbox's loopback port allowlist (only 7474/7687/7688 are permitted;
  testcontainers maps a random port). Without the env var behaviour is unchanged (testcontainers).

---

## A7 — green gates (exact commands and outputs on the final tree)

```
$ git -C .worktrees/d95-degradation merge main
Already up to date.
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY make test-fast
# (pytest -qq via pyproject addopts; exit 0. Explicit same suite:)
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider
2194 passed, 1 skipped in 20.06s        # the 1 skip is the D87 loopback-bind sandbox skip
$ make lint
All checks passed! / 346 files already formatted
$ make typecheck
Success: no issues found in 116 source files
Success: no issues found in 2 source files
$ make test-prompts
PASS  prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)
$ make audit
audit: 0 fail, 0 warn, 12 info
# includes: INFO bench stamped 60f97af...; only docs/artefacts changed since
#           for benchmarks/results/{summary,ablations/summary}.csv
```

- Plain `make test-fast` (with the launcher-exported `LLM_API_KEY`) fails **only**
  `tests/unit/test_provider_keys.py::test_settings_defaults_to_no_key`: `Settings(_env_file=None)`
  reads the exported environment keys. Reproduced unchanged on the base checkout
  (`PYTHONPATH=/tmp/d95-ref/src` → same failure), so it is an environment artefact (like the
  DOCX WARN), not a D95 finding; with the two env vars unset the suite is green above.
- **Integration + concurrency** (separate processes as `make test-full` does; external test
  container `:7688`):
  ```
  $ SOCIUS_TEST_NEO4J_URI=bolt://localhost:7688 UV_CACHE_DIR=/tmp/d95-uvcache uv run --offline pytest tests/integration -q -o addopts="" -p no:cacheprovider
  229 passed in 50.64s
  $ SOCIUS_TEST_NEO4J_URI=bolt://localhost:7688 UV_CACHE_DIR=/tmp/d95-uvcache uv run --offline pytest tests/concurrency -q -o addopts="" -p no:cacheprovider
  6 passed in 4.23s
  ```
  (Running both directories in one pytest invocation reorders concurrency before
  `test_consistency_check` and fails that pre-existing cross-suite assumption; `make test-full`
  runs them as separate processes, as above. Note the new D95-R2 integration test
  `test_move_to_with_dialogue_stimulates_colocated_witnesses_next_tick` is included in the 229.)
- **Mock re-stamp** at the D95-R2 remediation commit `60f97af` on a clean tree: 30 rows
  `benchmarks/results/summary.{csv,json}` + 40 rows
  `benchmarks/results/ablations/summary.{csv,json}`, all `commit=60f97af…`, `dirty=false`;
  non-stamp/non-wall diffs vs the prior `156c039` re-stamp = `{}` (benchmark-neutral behaviour).
  `make bench`/`make bench-ablations` in the role sandbox needed a `/tmp` loopback-port shim
  for testcontainers (random port blocked; 7688 allowed); the CLI arguments/output artefacts are
  otherwise identical.

**D95-R2 remediation baseline-fail evidence (pre-remediation tree `eb05ed8`).**
- Updated MOVE_TO unit tests (`tests/unit/test_d95_dialogue_any_action.py`) on the pre-remediation
  gatekeeper: **2 failed, 14 passed** —
  `test_gatekeeper_appends_public_neutral_speak_with_listener_or_broadcast`:
  `assert ['move', 'speak'] == ['speak', 'move']`; and
  `test_turn_runner_commits_action_plus_dialogue_in_one_attempt[MOVE_TO]`:
  `assert ['move', 'speak'] == ['speak', 'move']`.
- Updated/new MOVE_TO integration tests (`tests/integration/test_d95_dialogue_any_action.py`) on
  the pre-remediation gatekeeper: **2 failed, 3 passed** —
  `test_move_to_with_dialogue_commits_move_event_and_broadcast_speech_event`:
  `appended_speech` was `{...:speak:1}` not `{...:speak:0}`;
  `test_move_to_with_dialogue_stimulates_colocated_witnesses_next_tick`: participants for
  `speak:0` were `{}` (no Event/witnesses).
- New replay-path test
  `tests/unit/test_d95_bridge_rejections.py::test_run_replay_preserves_an_explicit_zero_rejection_excerpt_chars`
  on the pre-fix `examples/bridge/server.py` (`eb05ed8`): **1 failed** —
  `assert captured[-1]["rejection_excerpt_chars"] == 0` → `assert 2048 == 0`.

**Baseline-fail evidence for every new test (pre-gate result on a `f954d78` checkout).**
- `tests/unit/test_d95_dialogue_any_action.py` (16 tests): collection on base fails at
  `ImportError: cannot import name 'repair_residual_shapes'` (the module API does not exist
  pre-gate). Per-mechanism base probe (`/tmp/d95-baseline-probe.txt`) confirms the pre-gate
  behaviour each test asserts against:
  - schema test: `ValidationError -> Value error, dialogue requires action SPEAK_TO`;
  - envelope hoist test: base puts action-level dialogue in `histogram = {'action.dialogue': 1}`, not hoisted (`dialogue in decision = False`);
  - target-repair tests: base `E_REF_UNKNOWN_NODE`, hint `every id must exist in the EGO-SUBGRAPH; never invent ids` (no candidate keys, no repair);
  - diagnostics/digest + stimulus tests: `TurnDiagnostics` rejects `appended_speech` (`Extra inputs are not permitted`) and `_ingest_speech_stimuli` has no `reports`/appended path;
  - GATEKEEPER/TurnRunner one-attempt tests: base cannot construct the decision at all (`dialogue requires action SPEAK_TO` → 3 attempts → degraded `WAIT`).
- `tests/unit/test_d95_bridge_rejections.py` (5 tests; first 4 are the D95-R1 tests): run on base → all 4 R1 FAILED:
  `test_bridge_cli_exposes_capture_rejections_off_by_default` (argparse `error: unrecognized arguments: --capture-rejections`, SystemExit 2), `test_apply_capture_settings_threads_flag_and_bounds_the_excerpt` (`AttributeError: _apply_capture_settings`), `test_demo_bridge_health_reports_capture_rejection_fields` (no `capture_rejections`/`rejection_excerpt_chars`), `test_capture_rejections_flag_records_bounded_payload_excerpt_on_the_turn` (`AttributeError: module 'd95_bridge_server' has no attribute '_apply_capture_settings'`, checked after the `a3ca3fb` test follow-up).
- `tests/integration/test_d95_dialogue_any_action.py` (5 tests; first 4 are the D95-R1 tests):
  run on base with the same container → all 4 R1 FAILED at the first assertion (`result.report.degraded is True`, 3 attempts,
  the dialogue-on-action payload rejected with `E_SCHEMA_TYPE`; no move/gold/dialogue commit).
- `tests/unit/test_decision.py::test_dialogue_is_legal_on_any_action_and_speak_to_keeps_action_dialogue`:
  on base raises `ValidationError: dialogue requires action SPEAK_TO`.

---

## A8 — scope proof

- `git diff --name-status main...HEAD`: `src/socius_engine/{domain/decision.py,
  domain/diagnostics.py,domain/prompts_pl.py,graph/writer.py,
  orchestrator/{context_builder,gatekeeper,tick_engine,tick_turns,turn,turn_envelope,turn_models,
  validators}.py}`, `tests/**` (including the new D95 test files),
  `examples/bridge/server.py` (the declared TD-287 rider), `docs/engineering/API.md`,
  `docs/engineering/AUDIT_ANSWERS.md`, `docs/engineering/AUDIT_REPORT.md` (the auditor's D95-R1
  report commit `eb05ed8`, not edited by the implementer at R2), and `benchmarks/results/**`
  (`ImplementerWrite: benchmarks/results`: mock re-stamp, manifest pair, pair artefacts). No
  `world/**`, `scenarios/**`, `migrations/**`, `automation/**`, `.pi/**`, `Makefile`, `tools/**`,
  `benchmarks/harness/**`, `README.md`, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, thesis/DOCX, new
  dependency or new workflow script.
- D95-R2 remediation diff (`eb05ed8..60f97af`): `src/socius_engine/orchestrator/gatekeeper.py`,
  `examples/bridge/server.py`, `docs/engineering/API.md`, `tests/unit/test_d95_dialogue_any_action.py`,
  `tests/unit/test_d95_bridge_rejections.py`, `tests/integration/test_d95_dialogue_any_action.py`;
  re-stamp commit `f614713` touches only `benchmarks/results/{summary,ablations/summary}.{csv,json}`.
- Scope check on the implementer delta after the auditor's D95-R1 report commit:
  `bash automation/workflow/check-role-scope.sh implementer eb05ed8` → `check-role-scope: OK
  (implementer, base=eb05ed8)`; `git diff --name-status eb05ed8..HEAD` lists exactly the 11
  paths above (`benchmarks/results/**`, `docs/engineering/API.md`,
  `docs/engineering/AUDIT_ANSWERS.md`, `examples/bridge/server.py`,
  `src/socius_engine/orchestrator/gatekeeper.py`, and the three D95 test files).
  `bash automation/workflow/check-role-scope.sh implementer main` now reports only
  `docs/engineering/AUDIT_REPORT.md` — the auditor's D95-R1 report commit `eb05ed8`, which is
  auditor-owned and was not edited by the implementer at R2 (the pre-audit check at `156c039`
  was `check-role-scope: OK (implementer, base=main)`).
- Tracked pair artefacts: base `summary.json` + force-added `trace.jsonl` at
  `benchmarks/results/external/ab-armB-d95-base/` and `d95-pair/base/`; post `summary.json` +
  force-added `trace.jsonl` at `d95-pair/post/`; manifests at `ab-d95-manifests/`.
- No `examples/**` change beyond the single declared rider `examples/bridge/server.py`
  (`--capture-rejections` / `--rejection-excerpt-chars` + health fields); `tests/conftest.py`
  external-Neo4j env override disclosed in A6.
