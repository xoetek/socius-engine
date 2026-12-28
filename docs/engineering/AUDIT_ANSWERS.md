# AUDIT_ANSWERS

Gate: D95
Round: D95-R1
Status: READY_FOR_AUDIT

Implementer handoff for **D95** (lower degradation + dialogue on any action), worktree
`.worktrees/d95-degradation`, branch `feature/d95-degradation`, contract root `main`
(`Gate: D95`, `Worktree: .worktrees/d95-degradation`, `Branch: feature/d95-degradation`,
`ImplementerWrite: benchmarks/results`), branch base `f954d78` (cleanup-D94 merged).

**Subagents used.**
- `impl-docs` (dispatched with `agentScope="both"`, `confirmProjectAgents=false`, trusted repo):
  the `### D95 extensions — dialogue on any action` section in `docs/engineering/API.md`
  (lines 658–715). No other subagent was dispatched; all `src/`, `tests/`,
  `examples/bridge/server.py`, benchmark-run and evidence work was done by the lead implementer.
  No built-in `worker` or `tester` was used.

**Commits on the branch.**
- `156c039` — `feat(D95): dialogue on any action + lower degradation` (all `src/`, `tests/`,
  `examples/bridge/server.py`, `docs/engineering/API.md`; the **implementation commit** at
  which both provider arms were measured).
- `a3ca3fb` — `test(D95): tie the rejection-excerpt test to the bridge capture flag wiring
  (baseline-failing)` (test-only follow-up, benchmark-neutral; src unchanged since `156c039`).
- This commit — recorded pair (`benchmarks/results/external/d95-pair/**`,
  `ab-armB-d95-base/**`), manifest pair (`ab-d95-manifests/**`), mock re-stamp
  (`benchmarks/results/{summary,ablations/summary}.{csv,json}`) and this evidence file.

**Main sync / handoff state (disclosed).** `main` advanced once while the gate was open:
`f288f2e gate: D95-D4 reconciliation` — it edits **only** `docs/engineering/TASKS.md` (read and
honoured: the architect's base pre-run collided with the implementer's base arm on the shared
`neo4j` DB, so the implementer re-runs base then post **serially**; done below). `git merge main`
from this implementer session was refused by the role write policy because `TASKS.md` is a
deny-write architect-owned path:

```
$ git -C .worktrees/d95-degradation merge main
error: unable to unlink old 'docs/engineering/TASKS.md': Operation not permitted
Merge with strategy ort failed.
```

This is the same sandbox artefact as D94-R1 (no content conflict; the only main delta is the
architect-owned contract file). The worktree is left **clean** at handoff so the conductor's
`main_sync` can merge `main` into the branch before the auditor runs; no contract file was
edited by the implementer.

---

## A1 — dialogue on any action: code, commit shape, listener/broadcast, no relation_note, stimulus

| Claim | Evidence |
|---|---|
| `AgentDecision.dialogue` is legal on any action; `SPEAK_TO` keeps required `action.dialogue`; `tone`/`private`/`introduces_as` stay `SPEAK_TO`-only | `src/socius_engine/domain/decision.py:387-400` (`_consistency`: the `dialogue requires action SPEAK_TO` raise is gone; action models unchanged `extra=forbid`). Test `tests/unit/test_d95_dialogue_any_action.py:189` and updated `tests/unit/test_decision.py::test_dialogue_is_legal_on_any_action_and_speak_to_keeps_action_dialogue` |
| Action-level `dialogue` on a non-`SPEAK_TO` action is hoisted to the decision level (never dropped); `SPEAK_TO` keeps action wins | `src/socius_engine/orchestrator/turn_envelope.py:284-293` (hoist), `:330-339` (SPEAK_TO override, counted `dialogue_overridden`). Test `tests/unit/test_d95_dialogue_any_action.py:235` |
| Gatekeeper appends **one** `speak` write as the last commit action for a non-`SPEAK_TO` decision with dialogue, reusing `T2_speak`: public, tone neutral, no `relation_note`, listener = `PAY_GOLD.target_agent_id`, otherwise no addressee (broadcast) | `src/socius_engine/orchestrator/gatekeeper.py:180-225` (`_base_actions` → `_dialogue_speech_write`: `targets=[listener] if listener else []`, `private=False`, `visibility="PUBLIC"`, `owner_id=None`; no `relation_note`/`introduce` appended). Test `tests/unit/test_d95_dialogue_any_action.py:334` |
| Deterministic event key `e_<turn>:speak:<idx>` (idx = commit action index) is returned by the gatekeeper for the accepted turn | `src/socius_engine/orchestrator/gatekeeper.py:625-636`; `tests/unit/test_d95_dialogue_any_action.py:410` (PAY_GOLD idx 2, WAIT idx 1, MOVE_TO idx 1) and `tests/integration/test_d95_dialogue_any_action.py:103` (real graph: `e_d95:test:1:kael:speak:2`) |
| Broadcast appended speak (no addressee) skips the T26 named-target guard; a named listener keeps it | `src/socius_engine/graph/writer.py:285-303`; updated pinned test `tests/unit/test_d83_writer_depth.py::test_speak_target_guard_without_usable_target_skips_guard_and_commits_t2`; named-listener guards unchanged (`test_speak_target_guard_present_checks_t26_then_commits_t2`, `test_speak_target_guard_departed_target_raises_regenerate`) |
| One attempt, both the action and the dialogue Event, for PAY_GOLD / MOVE_TO / WAIT (no `E_SCHEMA_TYPE`, no `WAIT` fallback) | `tests/unit/test_d95_dialogue_any_action.py:410` (`attempts == 1`, `rejected_attempts == ()`, `degraded is False`, `appended_speech == {key: dialogue}`) |
| Real graph: PAY_GOLD + dialogue commits gold transfer **and** a dialogue Event with actor + listener + co-located witness + `OCCURRED_AT`; only the payment's `relation_note` (trust 0.3→0.4, affinity 0.4→0.45, `last_reason='pay_gold'`), no CALLS/extra KNOWS edge | `tests/integration/test_d95_dialogue_any_action.py:103` |
| Real graph: WAIT + dialogue broadcasts to co-located witnesses (actor + witnesses, no listener), `OCCURRED_AT` at the room, trust untouched; MOVE_TO + dialogue commits the movement Event and the move state plus a broadcast speech Event | `tests/integration/test_d95_dialogue_any_action.py:177` (WAIT), `:214` (MOVE_TO) |
| Stimulus enqueue sees the turn's appended speech write and wakes listener + co-located witnesses next tick (derived event id, 200-char summary); read failure records a stimulus error with no targets | `src/socius_engine/orchestrator/tick_turns.py:94-107` (signature accepts `reports`), `:198-236` (appended-speech loop); `src/socius_engine/orchestrator/tick_engine.py:626-628` (call site); `tests/unit/test_d95_dialogue_any_action.py:659` and `:694` |

**Commit-shape / ordering rule table (recorded).**

| Decision shape | Base writes (in order) | Appended speech write | `e_<turn>:speak:<idx>` |
|---|---|---|---|
| `PAY_GOLD` + dialogue | `transfer_gold`, `relation_note` (pay_gold) | `speak` with `targets=[target_agent_id]` | `idx=2` |
| `WAIT` + dialogue | `idle` | `speak` with `targets=[]` (broadcast) | `idx=1` |
| `MOVE_TO` + dialogue | `move` (T18 closes the origin stay at this tick) | `speak` with `targets=[]` (broadcast) | `idx=1` |
| `INTERACT_WITH`/`BEGIN_TASK`/`COMPLETE_TASK`/`IMPROVISE` + dialogue | the action's own write(s) | `speak`, no listener (broadcast; none of these actions has a target agent) | after the base writes |
| `SPEAK_TO` (± top-level dialogue) | `speak` (+ `introduce`/`relation_note`) | none (no duplicate) | unchanged `idx=0` |
| no dialogue | unchanged baseline mapping | none | — |

`MOVE_TO` consequence disclosed: the T18 departure closes the actor's `LOCATED_IN` at the event
tick, so the appended `T2_speak` write records the dialogue Event with the actor only (no
`OCCURRED_AT`, no witnesses) — the literal `T2_speak` rule at a transit tick; the post-arm sample
shows 42 `MOVE_TO` dialogue commits and the deterministic integration test pins this shape.

---

## A2 — digest / replay evidence

| Claim | Evidence |
|---|---|
| New diagnostics are digest-excluded by construction (no digest code touched) | `src/socius_engine/domain/diagnostics.py:154-162` (`TurnDiagnostics` is excluded as one unit in `TickReport.deterministic_digest`); `tests/unit/test_d95_dialogue_any_action.py:741` (`plain` vs populated D95 diagnostics → identical `deterministic_digest()`) |
| No-dialogue mapping is unchanged | `tests/unit/test_d95_dialogue_any_action.py:438` (mapping) and `:447` (`TurnRunner` no-dialogue PAY_GOLD → `appended_speech == {}` and only `transfer_gold`,`relation_note`) |
| Replaying a dialogue-carrying turn is a no-op with the same deterministic event key, zero writes, no dispatch | `tests/integration/test_d95_dialogue_any_action.py:250` (`run_recorded` on the same decision: graph version/gold unchanged, one Event, `command is None`) |
| Mock benchmark behaviour is byte-identical at baseline vs post apart from commit stamp / wall time | `benchmarks/results/summary.csv` (30 rows) and `benchmarks/results/ablations/summary.csv` (40 rows): comparing `HEAD:156c039` rows to the re-stamped rows ignoring `commit`/`wall_s` → **0 differing cells** in every row (`non-stamp/wall diffs: {}`) |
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
non-repair); rule table mirrored in `docs/engineering/API.md:686-695`. Leak pointer:
`src/socius_engine/orchestrator/validators.py:344-346` — a leaking decision-level dialogue returns
`E_CYPHER_LEAK` at `/dialogue` (retryable `False`), while a `SPEAK_TO` leak keeps `/action/dialogue`;
test `tests/unit/test_d95_dialogue_any_action.py:487`. The repeated-dialogue gate covers
decision-level dialogue too: `src/socius_engine/orchestrator/turn.py:270-310`; test
`tests/unit/test_d95_dialogue_any_action.py:470` (`E_REPEATED_DIALOGUE` ×3, `repetitions_blocked=3`).

---

## A4 — diagnostics: TD-287 bridge flag, unknown-target repair, attempt diagnosis

| Claim | Evidence |
|---|---|
| Bridge CLI `--capture-rejections` (off by default) and bounded `--rejection-excerpt-chars` (0..8192), threaded into engine settings; `/api/health` reports both; `DemoBridge` rejects out-of-range | `examples/bridge/server.py:1923-1937` (flags), `:2125-2138` (`_apply_capture_settings`), `:1098-1102` (DemoBridge fields), `:1264-1266` (health); `tests/unit/test_d95_bridge_rejections.py:31`, `:45`, `:80`, `:137` |
| A captured rejection carries a bounded, redacted excerpt (32 chars in the test) and a payload hash | `tests/unit/test_d95_bridge_rejections.py:137` (`len(payload_excerpt) <= 32`, `payload_sha256` set) |
| Unknown-target repair: `target_agent_id` (SPEAK_TO/PAY_GOLD) that is not a key but matches **unambiguously** the observer-scoped D93 display name/claim of one prompt-visible Agent/Player resolves to its key before validation (`a:<key>` for Agent, `player:<id>` for Player); ambiguous/unknown stay the typed `E_REF_UNKNOWN_NODE` refusal whose hint lists the visible candidate keys | `src/socius_engine/orchestrator/context_builder.py:604-655` (`resolve_display_target`), `src/socius_engine/orchestrator/turn.py:319-351` (`_repair_target_display_name`), `src/socius_engine/orchestrator/validators.py:310-320` (`_with_visible_agent_keys`, ≤300 chars); tests `tests/unit/test_d95_dialogue_any_action.py:543` (agent `Maja→a:barris`, player `alice→player:alice`, `target_name_repairs==1`) and `:575` (ambiguous two-claim `Maja`: 0 repairs + `E_REF_UNKNOWN_NODE` + hint `visible targets: a:barris, a:kael, a:agent…`; unknown `Zdzisław`: 0 repairs + typed refusal) |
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
| verified task closures / claimed | 51 / 53 (precision 0.9623) | 55 / 56 (precision 0.9821) |
| non-WAIT rate / moves / speaks / improv | 0.9454 / 34 / 373 / 2 | 0.9867 / 48 / 358 / 2 |
| threads (both speakers) / stimulus follow-ups | 147 (71) / 288 | 173 (67) / 255 |
| provider tokens (prompt+completion) | 4,252,655 | 3,639,522 (−14.4 %) |
| wall seconds | 830.06 | 582.56 |
| `incomplete` / `budget_ok` | false / true | false / true |

**Negatives and disclosed causes (as results, not caveats).**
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

- **API.md**: `docs/engineering/API.md:658-715` — `### D95 extensions — dialogue on any action`
  (schema, commit/stimulus, validation, repair table R1/R3/R4/R5, target repair, diagnostics,
  prompt clause, bridge rider).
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
- **Test-infra rider (disclosed, `tests/**`):** `tests/conftest.py:36-58` adds an optional
  `SOCIUS_TEST_NEO4J_URI` external-Neo4j override so the integration/concurrency suites can run
  under the role sandbox's loopback port allowlist (only 7474/7687/7688 are permitted;
  testcontainers maps a random port). Without the env var behaviour is unchanged (testcontainers).

---

## A7 — green gates (exact commands and outputs on the final tree)

```
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY make test-fast
2193 passed, 1 skipped in 18.86s        # the 1 skip is the D87 loopback-bind sandbox skip
$ make lint
All checks passed! / 346 files already formatted
$ make typecheck
Success: no issues found in 116 source files
Success: no issues found in 2 source files
$ make test-prompts
PASS  prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)
$ make audit
audit: 0 fail, 0 warn, 12 info
# includes: INFO bench stamped 156c039...; benchmark-neutral cleanup since (tests/imports/deletions)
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
  $ SOCIUS_TEST_NEO4J_URI=bolt://localhost:7688 UV_CACHE_DIR=/tmp/d95-uvcache uv run --offline pytest tests/integration -q -o addopts=""
  228 passed in 30.57s
  $ SOCIUS_TEST_NEO4J_URI=bolt://localhost:7688 UV_CACHE_DIR=/tmp/d95-uvcache uv run --offline pytest tests/concurrency -q -o addopts=""
  6 passed in 3.87s
  ```
  (Running both directories in one pytest invocation reorders concurrency before
  `test_consistency_check` and fails that pre-existing cross-suite assumption; `make test-full`
  runs them as separate processes, as above.)
- **Mock re-stamp** at the implementation commit `156c039` on a clean tree: 30 rows
  `benchmarks/results/summary.{csv,json}` + 40 rows
  `benchmarks/results/ablations/summary.{csv,json}`, all `commit=156c039…`, `dirty=false`;
  non-stamp/non-wall diffs vs the D94 re-stamp = `{}` (benchmark-neutral behaviour).

**Baseline-fail evidence for every new test (pre-gate result on a `f954d78` checkout).**
- `tests/unit/test_d95_dialogue_any_action.py` (14 tests): collection on base fails at
  `ImportError: cannot import name 'repair_residual_shapes'` (the module API does not exist
  pre-gate). Per-mechanism base probe (`/tmp/d95-baseline-probe.txt`) confirms the pre-gate
  behaviour each test asserts against:
  - schema test: `ValidationError -> Value error, dialogue requires action SPEAK_TO`;
  - envelope hoist test: base puts action-level dialogue in `histogram = {'action.dialogue': 1}`, not hoisted (`dialogue in decision = False`);
  - target-repair tests: base `E_REF_UNKNOWN_NODE`, hint `every id must exist in the EGO-SUBGRAPH; never invent ids` (no candidate keys, no repair);
  - diagnostics/digest + stimulus tests: `TurnDiagnostics` rejects `appended_speech` (`Extra inputs are not permitted`) and `_ingest_speech_stimuli` has no `reports`/appended path;
  - GATEKEEPER/TurnRunner one-attempt tests: base cannot construct the decision at all (`dialogue requires action SPEAK_TO` → 3 attempts → degraded `WAIT`).
- `tests/unit/test_d95_bridge_rejections.py` (4 tests): run on base → all 4 FAILED:
  `test_bridge_cli_exposes_capture_rejections_off_by_default` (argparse `error: unrecognized arguments: --capture-rejections`, SystemExit 2), `test_apply_capture_settings_threads_flag_and_bounds_the_excerpt` (`AttributeError: _apply_capture_settings`), `test_demo_bridge_health_reports_capture_rejection_fields` (no `capture_rejections`/`rejection_excerpt_chars`), `test_capture_rejections_flag_records_bounded_payload_excerpt_on_the_turn` (`AttributeError: module 'd95_bridge_server' has no attribute '_apply_capture_settings'`, checked after the `a3ca3fb` test follow-up).
- `tests/integration/test_d95_dialogue_any_action.py` (4 tests): run on base with the same
  container → all 4 FAILED at the first assertion (`result.report.degraded is True`, 3 attempts,
  the dialogue-on-action payload rejected with `E_SCHEMA_TYPE`; no move/gold/dialogue commit).
- `tests/unit/test_decision.py::test_dialogue_is_legal_on_any_action_and_speak_to_keeps_action_dialogue`:
  on base raises `ValidationError: dialogue requires action SPEAK_TO`.

---

## A8 — scope proof

- `git diff --name-status main...HEAD` (plus the unmerged `main` delta noted above):
  `src/socius_engine/{domain/decision.py,domain/diagnostics.py,domain/prompts_pl.py,
  graph/writer.py,orchestrator/{context_builder,gatekeeper,tick_engine,tick_turns,turn,turn_envelope,turn_models,validators}.py}`,
  `tests/**`, `examples/bridge/server.py` (the declared TD-287 rider), `docs/engineering/API.md`,
  `docs/engineering/AUDIT_ANSWERS.md`, and `benchmarks/results/**` (`ImplementerWrite:
  benchmarks/results`: mock re-stamp, manifest pair, pair artefacts). No `world/**`,
  `scenarios/**`, `migrations/**`, `automation/**`, `Makefile`, `tools/**`, `benchmarks/harness/**`,
  `README.md`, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, thesis/DOCX, new dependency or new
  workflow script.
- `bash automation/workflow/check-role-scope.sh implementer main` → `check-role-scope: OK
  (implementer, base=main)` (run after the implementation commit; re-run on the final commit below).
- Tracked pair artefacts: base `summary.json` + force-added `trace.jsonl` at
  `benchmarks/results/external/ab-armB-d95-base/` and `d95-pair/base/`; post `summary.json` +
  force-added `trace.jsonl` at `d95-pair/post/`; manifests at `ab-d95-manifests/`.
- No `examples/**` change beyond the single declared rider `examples/bridge/server.py`
  (`--capture-rejections` / `--rejection-excerpt-chars` + health fields); `tests/conftest.py`
  external-Neo4j env override disclosed in A6.
