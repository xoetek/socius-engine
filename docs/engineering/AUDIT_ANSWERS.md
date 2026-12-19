Gate: D41
Round: D41-R2
Status: READY_FOR_AUDIT

# D41-R2 — Decision-contract robustness: normalisers, unsupported-verb guard and recorded provider pair

Implementer handoff for D41 (`docs/engineering/TASKS.md`, contract `main` @ `cb57dc9`,
worktree `.worktrees/d41-decision-contract`, branch `feature/d41-decision-contract`).
The stale R1 `BLOCKED` handoff is preserved in history at `6b256a6`; the architect triaged it in
`cb57dc9` (D41-T7 pulled forward, A6 reconciled, A7/A8 added).

Subagents used: **none** (single-writer implementation in the lead session; all edits stay inside
A9).

## Tree state

| Field | Value |
|---|---|
| Worktree | `.worktrees/d41-decision-contract` |
| Branch | `feature/d41-decision-contract` |
| Contract | `main` @ `cb57dc9` (`Gate: D41`, `ImplementerWrite: benchmarks/results`) |
| Contains `main` | yes (`git merge main` -> Already up to date; `git merge-base --is-ancestor main HEAD` rc=0) |
| T1–T4 implementation commit | `af10044` |
| D41-T7 + A8 implementation commit | `7b50ab3` (`D41-T7: reject unsupported INTERACT_WITH verbs inside the attempt loop (E_VERB_UNSUPPORTED) + A8 turn-pipeline tests`) |
| Baseline arm recorded at | `5fd292a` (run at branch base `6a83139`, `dirty=false`) |
| Treatment arm | `benchmarks/results/external/ab-armB-d41/summary.json` (run at clean `7b50ab3`, `dirty=false`) |
| Mock benchmark stamp | `7b50ab3` (`benchmarks/results/{summary,ablations/summary}.{csv,json}`, `dirty=false`) |
| Evidence commit | this commit (adds the treatment `summary.json`, re-stamped mock summaries and this file) |

Changed files since `main` at handoff (`git diff --name-status main...HEAD`, before this evidence
commit): `M benchmarks/results/{summary,ablations/summary}.{csv,json}`, `A
benchmarks/results/external/ab-armB-d41-base/summary.json`, `M
src/socius_engine/domain/{decision.py,errors.py}`, `M
src/socius_engine/orchestrator/{turn.py,validators.py,gatekeeper.py}`, `M
tests/unit/test_d23_settlement.py`, `A tests/unit/test_d41_decision_contract.py`, plus the
worktree-only `docs/engineering/AUDIT_ANSWERS.md`. This evidence commit also adds
`benchmarks/results/external/ab-armB-d41/summary.json`. No `benchmarks/harness/**`,
`automation/**`, `world/**`, `README.md`, `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`,
`docs/thesis/**` or DOCX changed; no prompt or `_structured_hint` text changed.

## A1 — Alias renaming is value-preserving and never guesses — PASS

- **Claim:** inside a known typed action, `target`/`target_id` rename to the type's target field
  (`SPEAK_TO`→`target_agent_id`, `INTERACT_WITH`→`target_object_id`, `MOVE_TO`→
  `target_location_id`, `BEGIN_TASK`/`COMPLETE_TASK`→`task_id`) and `message`/`text`/`utterance`/
  `content` rename to `dialogue` on `SPEAK_TO`; a present canonical value is never overwritten;
  conflicting aliases are left unresolved for the validator; every rename is recorded in
  `aliased_key_histogram`.
- **Code:** `src/socius_engine/orchestrator/turn.py:214` (`_rename_action_aliases`),
  `src/socius_engine/orchestrator/turn.py:248` (`normalise_action_envelope`),
  telemetry field `src/socius_engine/domain/decision.py:162`, turn accumulation
  `src/socius_engine/orchestrator/turn.py:944,1109`.
- **Tests:** `tests/unit/test_d41_decision_contract.py:158` (`test_speak_to_target_aliases_are_renamed`),
  `:183` (`test_speak_to_dialogue_aliases_are_renamed`), `:204`
  (`test_interact_with_target_aliases_are_renamed`), `:225`
  (`test_move_to_target_aliases_are_renamed`), `:245` (`test_task_target_aliases_are_renamed`),
  `:268` (`test_alias_rename_never_overwrites_a_present_canonical_value`), `:289`
  (`test_conflicting_aliases_are_left_to_the_validator`).
- **Command/output:**

```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit/test_d41_decision_contract.py -o addopts="" -q -p no:cacheprovider
26 passed in 0.14s
```

## A2 — Type inference only when exactly one shape is determined — PASS

- **Claim:** an action dict without `type` gets a type only when exactly one shape matches:
  `verb` (with/without object) ⇒ `INTERACT_WITH`; dialogue/alias + target ⇒ `SPEAK_TO`;
  `task_id`+`outcome` ⇒ `COMPLETE_TASK`; `task_id` alone ⇒ `BEGIN_TASK`;
  `target_location_id` ⇒ `MOVE_TO`; no action fields or `duration_ticks` alone ⇒ `WAIT`. Two
  matching shapes or none stay `E_UNKNOWN_ACTION`; `inferred_type_histogram` is counted.
- **Code:** `src/socius_engine/orchestrator/turn.py:117` (`_action_field_present`), `:122`
  (`_infer_action_type`), `:583` (`_coerce_action_shape` inference branch), telemetry field
  `src/socius_engine/domain/decision.py:164`.
- **Tests:** `tests/unit/test_d41_decision_contract.py:320`
  (`test_verb_infers_interact_with_with_or_without_an_object`), `:330`
  (`test_dialogue_plus_target_infers_speak_to`), `:349`
  (`test_task_fields_infer_begin_and_complete_task`), `:368`
  (`test_location_field_infers_move_to`), `:377`
  (`test_empty_or_duration_only_action_infers_wait`), `:387`
  (`test_two_shapes_still_fail_unknown_action`), `:398`
  (`test_no_matching_shape_still_fails_unknown_action`).
- **Command/output:** same 26-passed run above.

## A3 — Single-key action wrapper unwrap is bounded — PASS

- **Claim:** `action: {"SPEAK_TO": {...}}` is lifted and validated with `type` from the key and
  counted in `unwrapped_action_wrapper`; two-key, unknown-key and non-object shapes are untouched.
- **Code:** `src/socius_engine/orchestrator/turn.py:583` (`_coerce_action_shape` unwrap branch),
  telemetry field `src/socius_engine/domain/decision.py:166`.
- **Tests:** `tests/unit/test_d41_decision_contract.py:411`
  (`test_single_key_action_wrapper_is_unwrapped`), `:431`
  (`test_wrapper_unwrap_leaves_other_shapes_untouched`).

## A4 — `tone` tolerance (frozen decision: `"neutral"` + telemetry) — PASS

- **Claim:** an unknown `SPEAK_TO.tone` is coerced to `"neutral"` and counted in `tone_unknown`;
  the five canonical values pass; absent `tone` still defaults to `"neutral"`; a stray `tone` on a
  non-`SPEAK_TO` action is still dropped as an unknown key; the five canonical values remain in
  the unchanged `_structured_hint`; `tone` still never reaches the graph.
- **Code:** `src/socius_engine/orchestrator/turn.py:88` (`_SPEAK_TONES`), `:248-322`
  (coercion inside `normalise_action_envelope`), telemetry field
  `src/socius_engine/domain/decision.py:168`; digest exclusion
  `src/socius_engine/domain/decision.py:353-356`.
- **Tests:** `tests/unit/test_d41_decision_contract.py:451`
  (`test_unknown_tone_is_coerced_to_neutral_and_counted`), `:473`
  (`test_canonical_tones_pass_and_absent_tone_defaults`), `:503`
  (`test_stray_tone_on_non_speak_action_is_still_dropped`), `:524`
  (`test_d41_telemetry_is_recorded_and_digest_neutral`).

## A5 — No regression — PASS (one pre-existing D25 failure excluded, reproduced on main)

```text
$ .venv/bin/ruff check .
All checks passed!
$ .venv/bin/ruff format --check .
173 files already formatted
$ .venv/bin/mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference
Success: no issues found in 48 source files
```

Unit / contract / e2e (sole failure is the pre-existing D25 generator-string test, reproduced
identically on `main` @ `cb57dc9`):

```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider
1 failed, 407 passed in 2.92s
FAILED tests/unit/test_d25_measurement.py::test_tracked_table_is_reproducible_and_labels_indistinguishable
# main @ cb57dc9:
$ .venv/bin/python -m pytest tests/unit/test_d25_measurement.py::test_tracked_table_is_reproducible_and_labels_indistinguishable -o addopts="" -q -p no:cacheprovider
1 failed in 0.14s
```

Integration / concurrency: the default testcontainers reaper loopback is blocked in this sandbox
(`PermissionError: [Errno 1] Operation not permitted`, `testcontainers/core/container.py:371`).
Using a temporary out-of-repo `PYTHONPATH=/tmp/d41-shim` `sitecustomize` mapping `Neo4jContainer`
to a local `neo4j:5.26-community` container on allowed loopback port 7688 (no repository file
changed):

```text
$ PYTHONPATH=/tmp/d41-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/integration tests/concurrency -o addopts="" -q -p no:cacheprovider
68 passed in 15.07s
```

Mock re-stamp: `make bench bench-ablations` at clean `7b50ab3` with the same temporary loopback
shim (no provider calls, all rows `commit=7b50ab349ef910933af77f2b7ea1520bc61c6ed1`, `dirty=False`,
`degraded=0`). Comparing the re-stamped JSON to the previous R1 stamp (`6b256a6`): **zero
behavioural diff** — only `commit` (70 rows) and `wall_s` (70 rows) differ; no other field changed.

```text
$ PYTHONPATH=/tmp/d41-shim make bench bench-ablations
bench complete 30 runs -> benchmarks/results/summary.csv
bench complete 40 runs -> benchmarks/results/ablations/summary.csv
# field diffs vs previous stamp (both summaries): {'commit': 30, 'wall_s': 30} and {'commit': 40, 'wall_s': 40}; non-commit/wall diffs: []
```

`make audit` from the worktree (after writing this evidence file):
`audit: 0 fail, 1 warn, 9 info` (the two bench INFO rows report `stamped 7b50ab3; only docs/artefacts changed since`); the WARN is the documented TD-010 DOCX checkout-mtime artefact
(confirmed on `main`: the two thesis link FAILs named in the checkout-artefact rule also reproduce
there, not a tree finding).

## A6 — Recorded provider pair — PASS (both arms complete, 80/80; single-seed sample)

Both arms were run from the worktree `.env` credentials (`deepseek-flash`, `json_object`, S2 off),
`--ticks 80 --seed 42 --capture-rejections`, with a manual Neo4j 5.26 Community container on
`bolt://127.0.0.1:7687` and `NEO4J_DATABASE=neo4j` (no secret printed or committed). The treatment
arm was run on the clean implementation commit `7b50ab3`; the baseline arm was already recorded on
the clean branch base `6a83139`.

| Field | `B_d41_base` | `B_d41` (treatment) |
|---|---|---|
| Recorded `commit` | `6a83139cb8e53bfbce749a6248885a22fab5a5d0` | `7b50ab349ef910933af77f2b7ea1520bc61c6ed1` |
| `dirty` | `false` | `false` |
| `model` / `model_resolved` | `deepseek-flash` / `DeepSeek-V4.1-Flash` | `deepseek-flash` / `DeepSeek-V4.1-Flash` |
| `ticks_completed` | `80/80` | `80/80` |
| `reset_verified` | `true` | `true` |
| `s2.enabled` | `false` | `false` |
| `turns` | `25` | `21` |
| `degraded` turns | `1` | `2` |
| `degraded_reasons` | `{"E_TASK_ILLEGAL_TRANSITION": 1}` | `{"E_CYPHER_LEAK": 2}` |
| `attempts` / `repairs` | `34` / `8` | `29` / `7` |
| `multi_attempt_turns` | `8` (`8/25 = 32.0 %`) | `7` (`7/21 = 33.3 %`; absolute count `7 <= 8`) |
| `errors` | `{"E_SCHEMA_TYPE": 3, "E_TRUNCATED": 4}` | `{"E_CYPHER_LEAK": 2, "E_SCHEMA_TYPE": 4, "E_TRUNCATED": 2, "E_VERB_UNSUPPORTED": 2}` |
| `turn_errors` | `{"E_EMPTY_RESPONSE": 1, "E_SCHEMA_TYPE": 3, "E_TASK_ILLEGAL_TRANSITION": 1}` | `{"E_CYPHER_LEAK": 2, "E_SCHEMA_TYPE": 4, "E_VERB_UNSUPPORTED": 2}` |

Per-class degraded/rejection table (the three normalised classes, plus the D41-T7 guard):

| Class / rejection detail | `B_d41_base` | `B_d41` |
|---|---|---|
| `E_SCHEMA_MISSING_FIELD` on `action.SPEAK_TO.dialogue` / `target_agent_id` / `action.INTERACT_WITH.target_object_id` | 0 | 0 |
| `E_UNKNOWN_ACTION: unknown action type None` | 0 | 0 |
| invalid-`tone` `E_SCHEMA_ENUM` | 0 | 0 |
| `E_VERB_UNSUPPORTED` (`/action/verb`, D41-T7) | 0 | 2 (both rejected inside the attempt loop on attempt 1; treated/repairable, no abort; turn eventually degraded for `E_CYPHER_LEAK` on attempt 2) |

The sample emitted **none of the three normalised classes in either arm** (the baseline's single
degraded turn is the non-normalisable `E_TASK_ILLEGAL_TRANSITION`; the treatment's two degraded
turns are `E_CYPHER_LEAK`, and its `E_VERB_UNSUPPORTED` occurrences were rejected without an
abort). Therefore no rate-reduction claim is made for the three normalised classes: their proof
rests on A1–A4 and A8. The treatment completed `80/80` and multi-attempt turns are 7 vs the
baseline's 8; the multi-attempt *rate* is marginally higher (7/21 = 33.3 % vs 8/25 = 32.0 %), which
is sample noise on a 21–25-turn sample, recorded here explicitly. **Caveat: this is a single-seed
(42), single-provider (`deepseek-flash`) sample, not a distribution claim** (D17 remains parked).

## A7 — Unsupported `INTERACT_WITH` verbs never abort, and are repairable — PASS

- **Claim:** `SemanticValidator` rejects `OPEN`/`READ`/`USE`/`DESTROY` inside the attempt loop with
  `E_VERB_UNSUPPORTED`, pointer `/action/verb` and a repair hint naming `TAKE`/`GIVE`; a repair
  returning `TAKE`/`GIVE` commits; all-attempts-unsupported degrades with `fallback_reason` whose
  code is `E_VERB_UNSUPPORTED` (the existing turn error format is `CODE:CODE`); a direct
  `to_validated_actions(InteractWith(verb="OPEN"))` raises `TurnRejected(E_VERB_UNSUPPORTED)`,
  never `NotImplementedError`. The shared constant is `SUPPORTED_INTERACT_VERBS = {"TAKE", "GIVE"}`
  in `validators.py`; the action schema/verb literal/prompt are unchanged. The treatment arm
  completed 80/80 (A6).
- **Code:** `src/socius_engine/domain/errors.py:60` (`E_VERB_UNSUPPORTED`),
  `src/socius_engine/orchestrator/validators.py:73` (`SUPPORTED_INTERACT_VERBS`), `:247-256`
  (SemanticValidator rejection), `src/socius_engine/orchestrator/gatekeeper.py:34` (shared import),
  `:113-116` (defence-in-depth `TurnRejected`).
- **Tests:** `tests/unit/test_d41_decision_contract.py:586`
  (`test_unsupported_interact_verbs_rejected_with_pointer_and_hint`), `:607`
  (`test_supported_interact_verbs_pass_semantic_validation`), `:623`
  (`test_to_validated_actions_unsupported_verb_raises_turn_rejected`), `:640`
  (`test_unsupported_verb_repair_returning_take_commits`), `:675`
  (`test_all_attempts_unsupported_degrade_with_fallback_reason`), and updated
  `tests/unit/test_d23_settlement.py:281` (`test_other_verbs_do_not_gain_a_write_path`).
- **Command/output:**

```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
  tests/unit/test_d41_decision_contract.py::test_a8_three_normalised_classes_commit_on_attempt_one \
  tests/unit/test_d41_decision_contract.py::test_unsupported_verb_repair_returning_take_commits \
  tests/unit/test_d41_decision_contract.py::test_all_attempts_unsupported_degrade_with_fallback_reason \
  -o addopts="" -q -p no:cacheprovider
3 passed in 0.07s
```

## A8 — The three classes commit through the turn pipeline, not only the helper — PASS

- **Claim:** `run_prepared` unit tests for alias-only `SPEAK_TO`, typeless `INTERACT_WITH`, typeless
  `SPEAK_TO` and invalid `tone` each use a stub inference returning that payload once and assert
  the turn commits on attempt 1 (`degraded=False`, no repair, one gatekeeper call, one inference
  message) with the matching telemetry counter; each fails if the normaliser is removed.
- **Code:** `src/socius_engine/orchestrator/turn.py:248` (envelope normaliser), `:583`
  (shape/type/wrapper coercion), `:767-946` (`run_prepared` accumulation), telemetry fields
  `src/socius_engine/domain/decision.py:162-168`.
- **Tests:** `tests/unit/test_d41_decision_contract.py:703`
  (`test_a8_three_normalised_classes_commit_on_attempt_one`); the per-class tests at `:158`,
  `:183`, `:204`, `:330`, `:411`, `:451`, `:524` exercise the same pipeline.
- **Command/output:** same 26-passed D41 unit run above; targeted A8 test `3 passed in 0.07s`
  (run together with the two T7 turn-pipeline tests).

## A9 — Scope boundary — PASS

Only the allowed files changed: `turn.py` (normalisers; hint text unchanged),
`validators.py` + `gatekeeper.py` (D41-T7 guard only), `domain/errors.py`
(`E_VERB_UNSUPPORTED`), `domain/decision.py` (telemetry fields only), `tests/**`, the two tracked
`ab-armB-d41*/summary.json`, the optional mock summary re-stamp, and this evidence file. No
prompt/hint text change, no action type/verb added or removed, no `E_REF_UNKNOWN_NODE`/object
existence check change, no `MAX_ATTEMPTS`/budget/retry change (D41-T5 untouched), no provider/model
change, no harness code change, no `automation/**`, no `README.md`/`TASKS.md`/`BACKLOG.md`.
`make audit` from the worktree: `audit: 0 fail, 1 warn, 9 info` (two bench INFO rows: `stamped 7b50ab3; only docs/artefacts changed since`; WARN = documented DOCX
checkout-mtime artefact; thesis link check 0 fail).

## Open questions

None.
