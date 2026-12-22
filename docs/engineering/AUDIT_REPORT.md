# AUDIT_REPORT

Gate: D51
Commit: 9a25311caec3622726fd3f76a9a7608d207b5672
Verdict: PASS
Ready for merge: yes
Waiver: none

> Round 104 — independent feature audit of **D51** (improvised acts + declarative task conditions)
> on `feature/d51-improv-conditions`. Contract read from `main`
> (`docs/engineering/TASKS.md`: `Gate: D51`, `Worktree: .worktrees/d51-improv-conditions`,
> `Branch: feature/d51-improv-conditions`, `Lifecycle: feature`, no waiver), resolved with
> `automation/workflow/gate-root.sh --status`. All evidence was read and all commands were run in
> the recorded worktree; `main`'s older `AUDIT_REPORT.md` was not audited.
>
> Audited HEAD `9a25311caec3622726fd3f76a9a7608d207b5672` is the evidence commit on top of the
> implementation commit `092690a64f5a2852405620fbfd9bd247cc5dce45`; `main` is
> `8cb8289a30978c3355949afec227d56bdc7a1fd4` and is an ancestor of HEAD. Read-only audit: only
> this report was written and committed; no source, tests, benchmarks, world, automation, tools,
> Makefile, DOCX, README, TASKS, BACKLOG, TECH_DEBT or AUDIT_ANSWERS was edited; nothing was
> merged or pushed.

---

## 1. Tree audited

| Field | Value |
|---|---|
| Worktree | `/Users/marcinnisio/Repos/socius-engine/.worktrees/d51-improv-conditions` (matches `TASKS.md`) |
| Branch | `feature/d51-improv-conditions` (matches `TASKS.md`) |
| Audited HEAD | `9a25311caec3622726fd3f76a9a7608d207b5672` (evidence commit) |
| Implementation commit | `092690a64f5a2852405620fbfd9bd247cc5dce45` |
| `main` | `8cb8289a30978c3355949afec227d56bdc7a1fd4`; `git merge-base --is-ancestor main HEAD` `rc=0` |
| Worktree state | clean (`git status --porcelain` empty) before/after audit commands |
| Pending approvals (`--gate D51`) | `[]` |

```text
$ automation/workflow/gate-root.sh --status
Gate: D51
Lifecycle: feature
Branch: feature/d51-improv-conditions
Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d51-improv-conditions
HEAD: 9a25311
Contains main: yes
Clean: yes
```

Branch diff `git diff --name-status main...HEAD` (37 files): `src/socius_engine/{domain,graph,orchestrator}`
(domain actions/conditions/decision/enums/ontology/writes, graph seed/writer + `T17`/`T22..T25` +
`tasks.cypher`, orchestrator context_builder/executor/gatekeeper/tick_engine/turn/validators),
`benchmarks/harness/{metrics,ab_external}.py`, `benchmarks/results/**` (mock re-stamp, manifest
pair/eligibility, base/treatment summaries), `tests/{unit,integration}/test_d51_improv_conditions.py`,
the two disclosed D48 test companions, and `docs/engineering/AUDIT_ANSWERS.md`.

---

## Verdict
PASS

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| **D51-T1 / A1** — `IMPROVISE` action, hint, `T17_improv_event`, event-only write | PASS | `domain/actions.py:112-126` (`Improvise` + union; only `type`/`what`/inherited `rationale`), `domain/enums.py:105-107` (only new kind `EventKind.ACTION = "action"`), `orchestrator/turn.py:209-211,826-835` and `:92,133,152,760` (system prompt + structured hint + coercion; missing/blank `what` not invented), `orchestrator/gatekeeper.py:201-215` (one `kind="improv"` action), `graph/writer.py:38,57-105` (template/version/lease/CAS mapping), `graph/cypher/write/T17_improv_event.cypher:1-34` (one PUBLIC `kind='action'` Event keyed `e_<turn_id>:improv`, actor + D35-T2 co-located witnesses `PARTICIPATED_IN`, `OCCURRED_AT`, Agent version CAS; no Fact/Item/Task/relation/belief write), `orchestrator/executor.py:162-168` (neutral `OBSERVE` command, no world mutation). Unit `test_improvise_schema_bounds_and_no_new_fields`, `test_event_kind_action_is_the_only_new_event_kind`, `test_prompt_and_hint_open_the_improvise_door_explicitly`, `test_t17_template_is_an_event_only_write_with_version_guard_and_witnesses`, `test_improvise_maps_to_one_event_only_write_and_executor_command`; integration `test_improvise_writes_only_action_event_with_witnesses_and_visibility` confirms Event count +1, Fact/Item/Task unchanged, roles `{kael: actor, barris: witness, marta: witness}` (no dorian), replay leaves count at 1. |
| **D51-T1 / A2** — validation, leak scan, in-transit, counters | PASS | `domain/actions.py:112-121` (1..200, non-blank via `_what_not_blank`), `orchestrator/validators.py:150,266-279,400,585-595` (IMPROVISE in known types, cypher scan includes `what` with `/action/what` pointer, `_IN_TRANSIT` refusal), `orchestrator/gatekeeper.py:148-156` (same `E_IN_TRANSIT` mapping layer), `domain/decision.py:140-142,374-378` (diagnostic `attempted_action_type`, digest-excluded), `orchestrator/turn.py:876,953-991,1086-1110,1184-1322` (attempted-type diagnostic), `benchmarks/harness/metrics.py:373-409,1718-1760,2157-2159` and `ab_external.py:973-975,1001-1003` (`improv_commits`, `improv_degraded`, `cypher_leak_on_what`). Tests `test_grammar_and_semantic_accept_valid_improvise_and_reject_bad_shape`, `test_cypher_leak_scan_covers_improvise_what_and_points_at_it`, `test_in_transit_improvise_is_refused_with_existing_code_in_both_layers`, `test_turn_runner_records_improvise_commit_and_failed_attempt_diagnostic`, `test_metrics_count_improv_commits_degraded_and_cypher_leak_on_what` all pass (39 D51 unit tests). No LLM judge/prose score added. |
| **D51-T2 / A3** — stimulus + visibility | PASS | `orchestrator/tick_engine.py:633-735` extends the D46 loop only for `SpeakTo` and `Improvise`: `event_key = e_<tx>:improv`, participants read from committed `PARTICIPATED_IN`, actor stripped/excluded, deterministic id `derive_seed(session_seed, tick_id, "improv:" + event_key)`, `tick_id + 1`, `OBJECT_INTERACTION` payload `f"{actor}: {what}"[:200]`, actor excluded; non-speech typed effects enqueue nothing. Existing `ego_vis_d*` Event gate unchanged; integration test proves witnesses see the Event in `ZDARZENIA`, dorian does not see key or `what`, witness activation reason includes `event`, actor excluded, replay enqueues once (`depth` stays 1). Tests `test_improvise_enqueues_one_next_tick_witness_stimulus_actor_excluded`, `test_improvise_stimulus_id_is_event_key_derived_and_replay_once`, `test_improvise_participant_read_failure_records_error_and_still_stimulates_nobody`, `test_non_speech_typed_effect_enqueues_no_stimulus`; integration `test_committed_improvise_stimulates_co_located_witnesses_next_tick`, `test_replaying_improvise_tick_enqueues_one_stimulus`. |
| **D51-T3 / A4** — declarative conditions, guards, `deliver_item` equivalence | PASS | `domain/conditions.py:33-202` (`TaskCondition` closed model `extra="forbid"`, four predicates, required/unknown/type/key validation, `format_condition`, `condition_from_props` legacy compile, pure `evaluate_condition`), `domain/ontology.py:298-312,416-451` (`TaskSeed.condition`, `effective_condition`, fixture-load dangling-ref `ValueError` for all four predicates), `graph/seed.py:117-145,221-228` (condition props persisted; legacy compiled to `condition_kind='item_at'`), read guards `T22_condition_at`, `T23_condition_item_at`, `T24_condition_item_owned`, `T25_condition_debt_amount` (read-only, self-filter by `condition_kind`, return row only when unmet), `graph/writer.py:57-62,268-289` (canonical guard dispatch; `T12_task_settled_guard` still runs; `T21_delivery_guard` retained read-only and tested equivalent to `T23`), `graph/cypher/read/tasks.cypher` exposes condition fields. `world/demo_v1.json` sha256 `19c65886…c0019` identical to `main`. Unit tests schema/validation/dangling refs/evaluator/legacy compile/templates; integration `test_legacy_deliver_item_precheck_commit_backstop_and_t21_equivalence`, `test_at_condition_precheck_and_commit_guard`, `test_item_owned_condition_precheck_and_commit_guard`, `test_debt_amount_condition_precheck_and_commit_guard` all pass. |
| **D51-T4 / A5** — unmet-condition visibility + repairable precheck + commit backstop | PASS | `orchestrator/context_builder.py:502-548` renders `warunek: <cond> — NIESPEŁNIONY/SPEŁNIONY/NIEZNANY`; tasks without a condition stay unchanged. `orchestrator/validators.py:561-582` prechecks `COMPLETE_TASK SUCCESS` snapshot-derivable unmet conditions with `_fail` default `retryable=True` (`:671-690`), pointer `/action/task_id`, no `guard=`; `PARTIAL`/`FAILED` skipped; non-derivable passes to backstop. Commit-time guard in `graph/writer.py:268-289` raises `Conflict(E_TASK_REQUIREMENT_UNMET, policy=REJECT, guard=f"condition_{kind}")`. `benchmarks/harness/metrics.py:325-370,1718-1760,2150-2160` computes `condition_refusal` split. Integration asserts repairable precheck detail and direct-writer backstop `guard=condition_<kind>` for all four predicates; task line flips to `— SPEŁNIONY` on closure. Unit `test_semantic_validator_prechecks_unmet_condition_repairably_and_skips_non_success`, `test_context_task_line_renders_condition_status_and_keeps_plain_tasks_unchanged`, `test_condition_refusal_split_counts_repairable_recovered_degraded_and_backstop`. |
| **D51-T5 / A6** — manifest pair, eligibility, V3 base pre-run | PASS | Re-generated `manifest --s2` and `eligibility --activation-count 0 --measurement-gate`: `/tmp` files sha256 match committed `new.json` `2b9aa8aa…dfff` and `eligibility.json` `45f5e37d…8ffd`; base manifest sha `1bafb3d9…2ebe`. Eligibility content verified: `verdict: pair_required`, `pair_required: true`, `reasons: [manifest_hash_changed, measurement_gate, no_prior_activation]`, `digest_changed: false`, `dispatch_changed: false`, changed hashes exactly action schema, five mock contexts, structured hint, system prompt; fixture/S2/repair hashes unchanged. Base copy `benchmarks/results/external/ab-armB-d51-base/summary.json` sha `8e45d43d…b08b`: `arm B_d51_base`, commit `84caeb5…`, `dirty=false`, `reset_verified=true`, 80/80 ticks, seed 42, `s2.enabled=true`, resolved `DeepSeek-V4.1-Flash`; record matches contract V3 pre-run. |
| **D51-T5 / A7, A8** — recorded pair, D50 metrics, honest reading | PASS | Treatment `ab-armB-d51/summary.json` sha `01a8b9ab…15eb5`: commit `092690a…`, `dirty=false`, `reset_verified=true`, 80/80, seed 42, `s2.enabled=true`, `DeepSeek-V4.1-Flash`, `database=neo4j`. Numbers independently read from the JSON match A7: turns 107→124, degraded 56/0.5234→49/0.3952, reasons base `{E_SCHEMA_TYPE 32, E_STALE_SNAPSHOT 9, E_TASK_ILLEGAL_TRANSITION 5, E_TASK_REQUIREMENT_UNMET 8, E_TRUNCATED 2}` vs treatment `{E_SCHEMA_TYPE 47, E_CYPHER_LEAK 2}`; non-WAIT 0.6542→0.5806; closures/claims/precision 0/19/0.0→1/5/0.2; usage 244/281/1,325,444→263/287/1,448,038; transport failures 0/0 (base causes `RetryableError: empty response: 2`); `improv_commits=0`, `improv_degraded=0`, `cypher_leak_on_what=0`; `condition_refusal` all zeros; base `repair_outcomes.E_TASK_REQUIREMENT_UNMET={recovered: 0, recovered_on_attempt_2: 0, degraded: 8}` and all 8 `error_details` are `guard=delivery_guard node=t_seed_herbs expected=none actual=unknown`; treatment's only 2 leaks are `E_CYPHER_LEAK [/rationale]`. A8 is honest: zero `IMPROVISE` emitted (negative activation), condition class zero-observation (not a measured rate reduction), single-seed/single-provider caveat stated; mechanism proof is the deterministic suite. |
| **D51-T5 / A9** — regression, lint, typecheck, tests, audit, mock re-stamp | PASS | Commands below: `make lint` clean (226 files), `make typecheck` clean (51 source files), unit/contract/e2e `1114 passed`, integration `159 passed`, concurrency `6 passed`, D51 files `39 passed` / `7 passed`, `make audit` `0 fail, 1 warn, 8 info` (WARN is the documented TD-010 DOCX mtime artefact from `tools/audit_repo.py:134-145`; bench rows `INFO … stamped 092690a…; only docs/artefacts changed since`). Both mock CSVs stamped `092690a…`, `dirty=False`; main matrix 30/30 rows degraded 0, ablations 40/40 rows degraded 10 (unchanged). Diff vs `main` is `commit`, `wall_s`, `context_tokens_mean` on all rows; no behavioural column changed. |
| **D51-T5 / A10** — scope boundary | PASS | All 37 changed paths are inside `ImplementerWrite` (`src/socius_engine/{domain,orchestrator,graph}`, `benchmarks/harness`, `benchmarks/results`, `tests/`, `docs/engineering`); `git diff main...HEAD -- world docs/thesis '*.docx' README.md docs/engineering/TASKS.md docs/engineering/BACKLOG.md` is empty; fixture sha identical on both sides; only `EventKind.ACTION` added; no D52 affordance/intent code, no new action field, digest tests still pass. Only the two disclosed D48 test companions were adjusted (T17 now registered; wrong-delivery precheck repairable so refusal repeats 3 attempts). |

### Commands run in the recorded worktree

| Command | Output |
|---|---|
| `make lint` | `All checks passed!` / `226 files already formatted` (`rc=0`) |
| `make typecheck` | `Success: no issues found in 51 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` | `1114 passed in 4.01s` (`rc=0`) |
| `.venv/bin/python -m pytest tests/unit/test_d51_improv_conditions.py -q …` | `39 passed in 0.08s` (`rc=0`) |
| `PYTHONPATH=/private/tmp/d70-shim … .venv/bin/python -m pytest tests/integration -q …` | `159 passed in 14.91s` (`rc=0`) |
| `PYTHONPATH=/private/tmp/d70-shim … .venv/bin/python -m pytest tests/integration/test_d51_improv_conditions.py -q …` | `7 passed in 1.30s` (`rc=0`) |
| `PYTHONPATH=/private/tmp/d70-shim … .venv/bin/python -m pytest tests/concurrency -q …` | `6 passed in 5.78s` (`rc=0`) |
| `make audit` | `audit: 0 fail, 1 warn, 8 info` (`rc=0`); WARN = `thesis DOCX is older than its sources` (TD-010 checkout-mtime artefact) |
| `git diff --name-status main...HEAD` / `git status --porcelain` | 37 files, clean tree |

Environment notes: integration/concurrency used the standard `seeded` fixture pointed at the
allowed loopback test container `bolt://127.0.0.1:7688` via the environment-only
`/private/tmp/d70-shim` (no repo file changed); suites were run sequentially because two suites
sharing that single test database interfere with each other. `git diff --check main...HEAD`
reports trailing whitespace on the CRLF benchmark CSV artefacts only (pre-existing CSV line-ending
convention, not a source/doc change).

## Blockers

None.

## Required remediation for this gate

None.

Non-blocking evidence note: A9 says the mock re-stamp's non-stamp diff vs `main` is limited to
`context_tokens_mean`; the actual CSV diff also includes the non-deterministic `wall_s` timing
column (and `commit`). Behavioural columns, degraded counts and consistency flags are unchanged,
so this does not affect the re-stamp's validity; the architect may note the wording convention
(`commit`/`wall_s`/`dirty` excluded) for future evidence.

## Advisory observations (no action for D51)

- Commit-time condition guards rely on the seeded `condition_kind` props; a graph seeded by
  pre-D51 code has no such props (fresh seeding compiles legacy `deliver_item`), while the
  snapshot precheck still compiles legacy via `condition_from_props`. No migration was required
  by the D51 contract.
- The recorded treatment pair sampled zero `IMPROVISE` and zero `E_TASK_REQUIREMENT_UNMET`
  occurrences; the D51 mechanism is proven by the deterministic unit/integration suite, not by
  that single-seed pair (honestly stated in A8).
