# AUDIT_REPORT

Gate: D52
Commit: 3b350e9b98de6f18922c4b6dc7de85947d7f0812
Verdict: PASS
Ready for merge: yes
Waiver: none

> Round 106 — independent feature audit of **D52** (affordances + intent resolution) on
> `feature/d52-affordances-intent`. Contract read from `main` (`docs/engineering/TASKS.md`:
> `Gate: D52`, `Lifecycle: feature`, `Worktree: .worktrees/d52-affordances-intent`,
> `Branch: feature/d52-affordances-intent`), resolved with
> `automation/workflow/gate-root.sh --status`. All evidence was read and all commands were run
> in the recorded worktree; `main`'s older `AUDIT_REPORT.md` was not audited.
>
> Audited branch tip `3b350e9b98de6f18922c4b6dc7de85947d7f0812` (implementation commit
> `67175fa5adc6d9944bdd85d8a903263035ac7600` + D52-T4 evidence/artefact commit). `main` is
> `1d01373603192681575c531b024f302de0910573` and is an ancestor of HEAD. Read-only audit: only
> this report was written and committed; no source, tests, benchmarks, world, automation, tools,
> Makefile, DOCX, README, TASKS, BACKLOG or AUDIT_ANSWERS was edited; nothing was merged or
> pushed.

---

## 1. Tree audited

| Field | Value |
|---|---|
| Worktree | `/Users/marcinnisio/Repos/socius-engine/.worktrees/d52-affordances-intent` (matches `TASKS.md`) |
| Branch | `feature/d52-affordances-intent` (matches `TASKS.md`) |
| Audited HEAD | `3b350e9b98de6f18922c4b6dc7de85947d7f0812` |
| Implementation commit | `67175fa5adc6d9944bdd85d8a903263035ac7600` |
| `main` | `1d01373603192681575c531b024f302de0910573`; `git merge-base --is-ancestor main HEAD` `rc=0` |
| Worktree state | clean (`git status --porcelain` empty) before and after audit commands |

```text
$ automation/workflow/gate-root.sh --status
Gate: D52
Lifecycle: feature
Branch: feature/d52-affordances-intent
Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d52-affordances-intent
HEAD: 3b350e9
Contains main: yes
Clean: yes
Contract: /Users/marcinnisio/Repos/socius-engine/docs/engineering/TASKS.md
Evidence: /Users/marcinnisio/Repos/socius-engine/.worktrees/d52-affordances-intent (write AUDIT_ANSWERS/AUDIT_REPORT/CLEANUP_ANSWERS/TECH_DEBT here)
```

Branch diff `git diff --name-status main...HEAD` is 28 files: new/changed `src/socius_engine/domain`
(`intent.py`, `actions.py`, `decision.py`, `errors.py`, `ontology.py`, `__init__.py`),
`src/socius_engine/orchestrator` (`context_builder.py`, `gatekeeper.py`, `intent_rules.py`,
`tick_engine.py`, `turn.py`, `validators.py`), `world/demo_v1.json`,
`benchmarks/harness/{metrics,ab_external}.py`, `benchmarks/results/**` (mock re-stamp, manifest
pair/eligibility, base and treatment summaries), `tests/unit/test_d52_affordances_intent.py`,
`tests/integration/test_d52_affordances_intent.py`, one prefix allowlist line in
`tests/unit/test_context_builder.py`, and `docs/engineering/AUDIT_ANSWERS.md`.
`automation/workflow/check-role-scope.sh implementer main` → `OK`. No contract, README, thesis,
DOCX, tools, automation, Makefile, cli or simulation path changed.

---

## Verdict
PASS

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| **Worktree / contract resolution** | PASS | `automation/workflow/gate-root.sh --status` returned `Gate: D52`, `Lifecycle: feature`, `Branch: feature/d52-affordances-intent`, correct worktree, `Contains main: yes`, `Clean: yes`. `git merge-base --is-ancestor main HEAD` `rc=0`; `main` = `1d01373`, HEAD = `3b350e9`. No waiver, no `Worktree: none`, no `Lifecycle: merged`. |
| **A1 — `DOSTĘPNE` affordance rendering** | PASS | `src/socius_engine/orchestrator/context_builder.py:34-46` (`SECTION_ORDER`, `AFFORDANCE_LEGEND`), `:191-195` (built from authorised `nodes`/`edges` after `_admission_map`), `:530-615` (`_affordance_lines`): items `TAKE` only unowned at actor location, `DROP,USE` (+`GIVE` only with a co-located agent) only owned, agents co-located excluding self with `PAY_GOLD` only when `gold >= 1`, assigned tasks `BEGIN_TASK` for open and `COMPLETE_TASK` only when `condition_from_props`/`evaluate_condition` is true or no condition; sorted deterministic order; empty block adds no header/legend; exits stay in `MIEJSCE`; legend names `MOVE_TO`/exits and `INTENT`; no `IMPROVISE` slice. Tests: `tests/unit/test_d52_affordances_intent.py::test_affordance_items_take_owned_verbs_and_give_co_location`, `::test_affordance_agents_exclude_self_far_and_gate_pay_gold_on_gold`, `::test_affordance_tasks_gate_complete_task_on_snapshot_condition`, `::test_affordance_empty_renders_nothing_and_snapshot_is_deterministic`, `::test_context_snapshot_affordances_and_legend`; integration `::test_affordances_render_from_the_committed_graph_snapshot`. D52 unit file `43 passed`; full unit/contract/e2e `1157 passed`; integration `164 passed`. |
| **A2 — `INTENT` schema + hint** | PASS | `src/socius_engine/domain/actions.py:128-176` (`Intent` frozen `extra="forbid"`, `verb` 1..40 non-blank, optional non-blank refs, `quantity` int 1..1000 rejecting bool/non-int; `IntentAction` in `AgentAction` union); `src/socius_engine/orchestrator/turn.py:95-99`, `:137`, `:157-161` (fields/inference/coercion), `:218-225` (`SYSTEM_PROMPT`), `:843-859` (hint); `validators.py:156-160` (`KNOWN_ACTION_TYPES`). Tests: `::test_intent_schema_bounds_and_action_registration`, `::test_prompt_and_hint_explain_affordances_and_intent`, `::test_grammar_validator_accepts_intent_shape_and_unknown_refs_are_not_guessed`; existing D21/D48/D49/D51 tests pass. |
| **A3 — fixture synonym table + validation** | PASS | `src/socius_engine/domain/intent.py:79-135` (`IntentRule` `extra="forbid"`, normalized verb, allowed target action, bind/fixed field and slot checks, bind/fixed disjoint, placeholder model construction catches unbuildable rules); `domain/ontology.py:382-394` (`intent_synonyms`, duplicate normalized verb rejection, `WorldFixture` `extra="forbid"`); `world/demo_v1.json:54-71` has all 16 demo Polish/English verbs (`zapłać/pay`, `daj/give`, `weź/take`, `upuść/drop`, `użyj/use`, `idź/go`, `zakończ/complete`, `zacznij/begin`). Tests: `::test_demo_fixture_intent_synonyms_cover_the_demo_verbs`, `::test_fixture_intent_synonym_validation_rejects_malformed_rules` (8 mutations), `::test_intent_rule_normalizes_verb_and_is_extra_forbid`. |
| **A4 — resolver + `E_INTENT_UNSUPPORTED` + normal path** | PASS | `domain/intent.py:184-257` pure exact lower/trimmed verb match, no fuzzy/stemming, visible-key reference resolution with prefix-label check, unbound-extra/required-slot rejection, `IntentUnsupported`; `domain/errors.py:101` `E_INTENT_UNSUPPORTED`; `validators.py:319-441` maps failure to repairable `E_INTENT_UNSUPPORTED` pointer `/action/intent` with no write, passes resolved typed action through unchanged semantic checks (in-transit, leak scan, co-location, gold, task FSM/condition, location route); `gatekeeper.py:343-346` refuses any unresolved `IntentAction` typed as defence-in-depth. Tests: `::test_resolver_maps_every_demo_rule_deterministically`, `::test_resolver_rejects_unmapped_missing_unknown_and_unbound_fields` (15 cases), `::test_resolver_accepts_raw_visible_key_without_prefix`, `::test_semantic_validator_intent_refusals_and_normal_path` (unmapped, missing, unknown, extra slot, leak pointer, co-location/gold/route/task-condition/task-FSM/in-transit all reachable), `::test_unresolved_intent_never_maps_to_a_write`, `::test_turn_runner_repairs_unsupported_intent_and_records_diagnostics`; integration `::test_intent_pay_gold_commits_typed_effect_witness_event_and_replay`, `::test_intent_begin_drop_and_complete_task_with_condition`, `::test_unmapped_intent_degrades_without_write`, `::test_engine_tick_commits_a_typed_intent_action`. |
| **A5 — replay diagnostics, no re-inference, digest neutrality** | PASS | `domain/decision.py:143-146`, `:383-384` add `raw_intent`/`resolved_action` and exclude both from `deterministic_digest()`; `orchestrator/turn.py:873-954` recorded-decision seam, `:1034-1035`, `:1253-1320` records raw intent + `{type, rule_id, params}` for the accepted attempt, commits the resolved typed action; `tick_engine.py:236`, `:316-375`, `:625-675` supports `recorded_decisions` replay without inference/resolver. Tests: `::test_intent_diagnostics_are_digest_excluded` (digest byte-identical across differing diagnostics), `::test_replay_commits_recorded_decision_without_calling_resolver` (resolver monkeypatched to raise), `::test_tick_engine_recorded_decisions_replay_without_inference`, integration `::test_intent_pay_gold_commits_typed_effect_witness_event_and_replay` (replay with resolver raising leaves gold/Event unchanged). |
| **A6 — prompt/hint truthfulness + manifest** | PASS | `context_builder.py:44-46` legend explains `DOSTĘPNE`, `MIEJSCE` exits for `MOVE_TO`, `INTENT`; `turn.py:218-225`, `:846-859` prompt/hint state typed actions primary, table verb for `INTENT`, one action per turn, no unsupported verbs. Recomputed manifest in audit: `sha256sum /tmp/d52-audit-new.json` = `4cac7b21…2222`, identical to committed `ab-d52-manifests/new.json`; rerun eligibility with `--activation-count 0 --measurement-gate` matches committed `eligibility.json` byte-for-byte (`pair_required: true`, reasons `manifest_hash_changed, measurement_gate, no_prior_activation`; `activation_count: 0` stated as negative result). Base manifest file hash `2b9aa8aa…dfff` matches D51's recorded new manifest. |
| **A7 — `intent_*` metrics** | PASS | `benchmarks/harness/metrics.py:412-476` helpers (`intent_commits`, `intent_unsupported {repairable,recovered,degraded}`, sorted `intent_resolved_by_action`/`intent_resolved_by_rule`), `:1806-1809` + `:1849-1852` evaluation wiring, `:2254-2257` top-level mirror; `ab_external.py:976`, `:1005` matrix scalar/pooled key. D50 evaluation keys and D51 `improv_*`/`condition_refusal` preserved. Test `::test_metrics_count_intent_commits_unsupported_and_histograms` asserts exact counts/histograms and zero/empty blocks for old reports; integration report asserts `intent_commits 1` / `{PAY_GOLD:1}` / `{zapłać:1}`. Recorded treatment summary emits all four A7 keys (`intent_commits: 0`, `intent_unsupported` all zeros, empty histograms — explicit negative activation). |
| **A8 — manifest pair + V3 base + recorded pair + honest reading** | PASS | Verified committed artefacts: `ab-armB-d52-base/summary.json` sha `877ffe47…b895` records `arm=B_d52_base`, `commit=08ad95a…`, `dirty=false`, `reset_verified=true`, `80/80` ticks, `incomplete=false`, seed 42, `s2.enabled=true`, `DeepSeek-V4.1-Flash`; `ab-armB-d52/summary.json` sha `a73f3959…de6b` records `arm=B_d52`, `commit=67175fa…`, `dirty=false`, `reset_verified=true`, `80/80` ticks, `incomplete=false`, seed 42, `s2.enabled=true`, `DeepSeek-V4.1-Flash`. Recomputed headline numbers match `AUDIT_ANSWERS.md` (base turns 113 / degraded 30 / rate 0.2655 / closures 1; treatment turns 105 / degraded 32 / rate 0.3048 / closures 1; D51 `improv=0`, `condition_refusal` all zeros both arms). The treatment's zero `INTENT` activations and single-seed/single-provider limitation are stated explicitly as a negative activation, not an improvement claim; mechanism proof is the deterministic suite. Base commit predates A7 keys and its trace shows no intent action/refusal, also stated. |
| **A9 — no regression + mock re-stamp** | PASS | Commands below: ruff check/format clean, strict mypy `Success: no issues found in 53 source files`, unit/contract/e2e `1157 passed`, integration `164 passed`, concurrency `6 passed`. `make audit` in worktree `0 fail, 1 warn, 8 info` (`rc=0`); the sole WARN is the documented TD-010 DOCX checkout-mtime artefact, and the same read-only `tools/audit_repo.py` on `main` reports `0 fail, 0 warn, 8 info` on unchanged content. Both mock CSVs contain 30/30 (main) and 40/40 (ablations) rows stamped `67175fa5adc6d9944bdd85d8a903263035ac7600`, `dirty=False`, degraded totals unchanged (0 and 10); CSV column diff vs `main` changes only `commit`, `wall_s`, `context_tokens_mean`, `context_tokens_max` — no behavioural/consistency/activation/degraded column moved. `make audit` reports both bench rows `INFO bench stamped 67175fa…; only docs/artefacts changed since`. |
| **A10 — scope boundary** | PASS | `git diff --name-status main...HEAD` stays inside the declared `ImplementerWrite` paths (`src/socius_engine/domain`, `src/socius_engine/orchestrator`, `world/demo_v1.json`, `benchmarks/harness`, `benchmarks/results`, `tests/`, `docs/engineering`) plus the necessary `tests/unit/test_context_builder.py` prefix allowlist line; `git diff main...HEAD -- docs/engineering/TASKS.md docs/engineering/BACKLOG.md README.md docs/thesis '*.docx' tools automation Makefile src/socius_engine/cli src/socius_engine/simulation` is empty; `check-role-scope.sh implementer main` OK. No new `EventKind` or typed effect, no D48/D49/D51 semantic change, no D53+ work, no `AUDIT_REPORT.md` edited by the implementer, no digest-contract change (only digest-excluded report fields added). |

### Commands run in the recorded worktree

| Command | Output |
|---|---|
| `automation/workflow/gate-root.sh --status` | `Gate: D52`, `Lifecycle: feature`, `Branch: feature/d52-affordances-intent`, `Contains main: yes`, `Clean: yes` |
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `230 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/d52-audit-mypy .venv/bin/mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference` | `Success: no issues found in 53 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` | `1157 passed in 4.17s` (`rc=0`) |
| `PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/integration -q -o addopts="" -p no:cacheprovider` | `164 passed in 15.10s` (`rc=0`, run sequentially against cleared container `7688`) |
| `PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/concurrency -q -o addopts="" -p no:cacheprovider` | `6 passed in 5.36s` (`rc=0`, run after integration) |
| `UV_CACHE_DIR=$PWD/.venv/.cache/uv make audit` | `audit: 0 fail, 1 warn, 8 info` (`rc=0`); WARN = TD-010 DOCX checkout-mtime artefact; both bench rows INFO stamped `67175fa…` |
| same `tools/audit_repo.py` on `main` | `audit: 0 fail, 0 warn, 8 info` (`rc=0`) — confirms DOCX WARN is checkout-mtime only |
| `.venv/bin/python tools/prompt_manifest.py manifest --s2 --out /tmp/d52-audit-new.json` | sha256 `4cac7b21…2222` equals committed `ab-d52-manifests/new.json` |
| `.venv/bin/python tools/prompt_manifest.py eligibility --base .../base.json --new /tmp/d52-audit-new.json --activation-count 0 --measurement-gate --out /tmp/d52-audit-elig.json` | `diff` vs committed `eligibility.json` empty (`ELIG_MATCH`) |
| `git diff --check` | clean (`rc=0`) |
| `automation/workflow/check-role-scope.sh implementer main` | `check-role-scope: OK (implementer, base=main)` |

Environment note: integration and concurrency both use the host loopback test Neo4j on
`bolt://127.0.0.1:7688` via the environment-only `/private/tmp/d70-shim`; they were run
sequentially with the container cleared first (an initial parallel audit invocation contested the
same database and produced transient stale-version/deadlock failures; the sequential clean run
above is the valid result). No test, repo file or container identifier was changed for the audit.

## Blockers

None.

## Required remediation for this gate

None.

Non-blocking observations for the record (not FAILs, all disclosed in `AUDIT_ANSWERS.md`):

- The recorded 80-tick seed-42 treatment pair had **zero** emitted `INTENT` actions
  (`intent_commits=0`, `intent_unsupported` all zeros); this is correctly reported as a negative
  activation, not a behaviour claim. The deterministic unit/integration tests are the mechanism
  proof. A future measurement gate can use the new `intent_*` keys to detect real activation.
- The demo `daj`/`give` rule requires a visible `$target` reference but resolves onto the existing
  `INTERACT_WITH GIVE` action, which retains D23's deterministic recipient resolution; no D23/D48
  action shape was changed and the limitation is disclosed. The remaining demo verbs bind all
  their documented slots.
- `run_recorded` / `_commit_recorded` replay reports leave `raw_intent`/`resolved_action` empty,
  but the committed original turn records both diagnostics and replay still commits the recorded
  typed decision without invoking the resolver; digest neutrality and the no-re-inference pin pass.
