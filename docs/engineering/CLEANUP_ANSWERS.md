# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D52
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d52
Branch: chore/d52
Branch base: 3037fa1 (D52 merge 735e0f0 + merge record 3037fa1)
Cleanup commit: 1001ef0893e5e8028c823ac1421ecbdc894d6fbd
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D52** (after the Round-106 feature PASS at `3b350e9`/`5891b80`,
implementation `67175fa`, merge `735e0f0`). Worktree `.worktrees/chore-d52`, branch `chore/d52`,
based on current `main` (`3037fa1`, which carries the D52 merge record and opens cleanup-D52).
`automation/workflow/gate-root.sh --status` reports `Gate: D52`, `Lifecycle: cleanup`, `Branch:
chore/d52`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d52`, `Contains
main: yes`, `Clean: yes`; `git merge main` reports `Already up to date.`

The merged D52 diff (`735e0f0^1..735e0f0`, feature audited Round-106 PASS at `3b350e9`/`5891b80`)
implements affordances and intent resolution:

- T1 `DOSTĘPNE` affordance rendering from the authorised snapshot (`orchestrator/context_builder.py`)
  with deterministic item/agent/task slices and `COMPLETE_TASK` gated on the D51 condition.
- T2 structured `INTENT` (`Intent`/`IntentAction` in `domain/actions.py`, `E_INTENT_UNSUPPORTED` in
  `domain/errors.py`), fixture `intent_synonyms` validation (`domain/ontology.py`,
  `world/demo_v1.json`), pure resolver (`domain/intent.py`), fallback table loader
  (`orchestrator/intent_rules.py`), and normal-path resolution/leak/in-transit guards
  (`orchestrator/validators.py`, `orchestrator/gatekeeper.py`).
- T3 replay diagnostics (`raw_intent`/`resolved_action`, digest-excluded in
  `domain/decision.py`) and recorded-decision replay seams (`orchestrator/turn.py`,
  `orchestrator/tick_engine.py`), plus `intent_*` metrics (`benchmarks/harness/metrics.py`,
  `benchmarks/harness/ab_external.py`).
- T4 new D52 unit/integration tests, mock summary re-stamp, manifest pair/eligibility and the
  recorded V3 base + treatment provider pair.

## Clarification / architect decisions

No source, test or benchmark edit is applied in this cleanup; the ambiguous findings are recorded as
`candidate` and were **not** deleted or refactored. Because no deletion or refactor was proposed, no
approval-queue request was needed (same posture as cleanup-D45/D46/D48/D49/D50/D51).

| Candidate | Decision | Rationale |
|---|---|---|
| TD-076 `src/socius_engine/orchestrator/validators.py:309-316,431-437` | **candidate — not removed** | `IntentDecisionResolution.decision` and `.raw_intent` are populated but never read in `src/`, `tests/` or `benchmarks/`; `TurnRunner` reads only `action_type`/`rule_id`/`bound_params` and `SemanticValidator.validate` discards the whole resolution. `ResolvedIntent.raw_intent` is test-pinned (`test_d52_affordances_intent.py:638`) and must stay. Source/API cleanup deferred. |
| TD-077 `src/socius_engine/orchestrator/validators.py:266-275,289-296` | **candidate — not deleted** | D52 added `IntentAction` branches to private `_decision_text`/`_cypher_leak_pointer`, but both are only called after `SemanticValidator.validate` pre-resolves any `IntentAction`, which already leak-checks intent fields and returns a typed action or failure. Defensive branches may be intentional; source change deferred. |
| TD-078 `src/socius_engine/domain/intent.py:100-102,206-210,213-219,236-238` | **candidate — not deleted** | Unreachable/duplicated defensive guards for validated inputs (`model is None`, slot membership re-check, quantity range mirror, blank-reference mirror); public `resolve_intent` may still receive hand-built `IntentRule` models, so deletion needs explicit approval or a code gate. |
| TD-079 `src/socius_engine/orchestrator/turn.py:885-992` | **candidate — not refactored** | `_commit_recorded` duplicates the normal commit/report path and always writes `raw_intent=None`/`resolved_action=None`, dropping replay diagnostics (disclosed audit Round 106). Unifying the path / preserving diagnostics is a code-gate change. |
| TD-005, TD-011, TD-030, TD-033, TD-034, TD-035, TD-036, TD-037, TD-045, TD-046, TD-048, TD-051, TD-052, TD-054, TD-056, TD-057, TD-059, TD-060, TD-062, TD-063, TD-066, TD-067, TD-068, TD-069, TD-074 | **line references refreshed only** | D52 shifted these lines in `turn.py`, `tick_engine.py`, `gatekeeper.py`, `validators.py`, `context_builder.py`, `ontology.py`, `metrics.py` and `ab_external.py`; statuses stand. TD-033 was updated for the nine-member `AgentDecision.action` union and TD-063 for the `IntentAction` predicate copy. |
| TD-008, TD-010, TD-014, TD-015, TD-016, TD-022, TD-031, TD-032, TD-038, TD-041, TD-042, TD-043, TD-049, TD-050, TD-053, TD-064, TD-065, TD-070, TD-071, TD-072, TD-073, TD-075 | **unchanged** | Prior decisions stand; none is touched by D52 or by this cleanup. |

## Removed / changed

- `docs/engineering/TECH_DEBT.md`: added TD-076..TD-079 `candidate` rows; refreshed D52-shifted line
  references for the entries listed above; updated TD-033/TD-063 wording for the D52 union/predicate
  extension; added the cleanup-D52 last-review section.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the stale cleanup-D51 handoff with this
  cleanup-D52 review and READY evidence.
- **No source, test, benchmark, generated artefact, thesis/DOCX, contract (`TASKS.md`,
  `BACKLOG.md`), `README.md` or audit file changed.** The cleanup delta is register/evidence-only.

## Why safe

The cleanup delta is documentation-only: it changes no Python statement, runtime behaviour, test
expectation, schema, public API, dependency, Cypher query or benchmark artefact. `make audit`
reports both bench rows at `INFO bench stamped 67175fa5adc6d9944bdd85d8a903263035ac7600; only
docs/artefacts changed since` (mock stamp stays valid; no re-stamp or waiver). TD-076..TD-079 are
recorded without touching code; existing tests continue to pin the D52 behaviour they describe.

## Tests / audit

Run in `.worktrees/chore-d52` on the cleanup tree. `.venv/bin` provides Python 3.11, ruff and
mypy.

| Command | Output |
|---|---|
| `git merge main` | `Already up to date.` (`rc=0`) |
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `230 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/d52-cleaner-mypy .venv/bin/mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference` | `Success: no issues found in 53 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` | `1157 passed in 4.13s` (`rc=0`) |
| `UV_CACHE_DIR=.venv/.cache/uv make audit` | `audit: 0 fail, 1 warn, 8 info` (`rc=0`); WARN is the documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO bench stamped 67175fa5adc6d9944bdd85d8a903263035ac7600; only docs/artefacts changed since ...` |
| `git diff --check` | clean (`rc=0`) |

Environment notes: `vulture`, `deptry` and `pip-audit` are not installed in `.venv` or globally, so
they were not run; `rg`, AST/source inspection and reading of the merged D52 diff found every new
D52 production symbol/helper referenced outside TD-076..TD-079 and no dead imports or unused new
test helpers. No Python statement changed relative to the audited D52 tree, so integration and
concurrency were not re-run; the Round-106 feature audit ran the same tree's `164 passed`
integration and `6 passed` concurrency suites green against real Neo4j and CI remains verifier.

## Remaining candidates

- TD-008 — `pytest` advisory, dev-only; needs a dependency gate.
- TD-010 — DOCX freshness WARN is an mtime check-design limitation (not a repo finding).
- TD-014 — `ScriptedAdapter.world_fixture_payload` (`scripted.py:265-270`) has no production
  caller/stale docstring; keep pending architect decision.
- TD-015 — `ScriptedAdapter._seed` / `_event_cursor` (`scripted.py:158,161,167,169`) write-only;
  keep pending architect decision.
- TD-022 — `gate-watch.ts:178` always-true `action !== "wait"` condition; candidate.
- TD-030 — `gatekeeper.py:352-353` incomplete `_current_location` docstring; candidate.
- TD-031 — `synthesizer.py:453-454` unreachable guard in private `_commit_outcome`; candidate.
- TD-032 — `tests/unit/test_d41_decision_contract.py:1-13` incomplete module header; candidate.
- TD-033 — `gatekeeper.py:349` unreachable final `E_UNSUPPORTED_KIND` fallback; candidate.
- TD-034 — `context_builder.py:243-249` `_authorised` now test-only; candidate.
- TD-035 — `turn.py:603` / `tick_engine.py:269` observation key uses random UUID tie-break;
  candidate.
- TD-036 — `context_builder.py:271-273` missing-`learned_tick` default differs from Cypher;
  candidate.
- TD-037 — `validators.py:81-86` unreachable secondary kind guard; candidate.
- TD-038 — `synthesizer.py:614` unreachable final `E_UNSUPPORTED_KIND` fallback; candidate.
- TD-040 — `synthesizer.py:470-509` / `writer.py:354-410` duplicated relationship-delta
  validation; candidate.
- TD-041 — `tests/integration/test_d39_character.py:199,314` unused `repo` local + tautological
  assert; candidate.
- TD-042 — `tests/integration/test_d39_character.py:1-7` incomplete module header; candidate.
- TD-043 — `graph/repository.py:225-236` + `read/neighbours_s2.cypher` dead reader; candidate.
- TD-044 — inline Cypher in `migrations.py`, `maintenance.py`, `seed.py` (`:185-461`),
  `orchestrator/conflict_suite.py` (`:93,103,109,119,148,201`); candidate.
- TD-045 — `gatekeeper.py:100,104,121-122` optional `dropped` sink silently discards drops;
  candidate.
- TD-046 — `validators.py:60-119,713-735` stale `E_PREDICATE_NOT_ALLOWED` hint / unused hint
  data; candidate.
- TD-047 — `writer.py:679` unused `"task_id"` optional binding in `_params`; candidate.
- TD-048 — `tick_engine.py:89,1128` / `day_clock.py:51,267` same-name `_OPEN_TASK_STATUSES`;
  candidate.
- TD-049 — `activation.py:235-247` unnamed need-gate/reason-threshold literals; candidate.
- TD-050 — `tests/integration/test_d46_ambient.py:141,154` unused `_repo2` + weak assert;
  candidate.
- TD-051 — `tick_engine.py:794-795` unreachable `gatekeeper is None` guard in `_ambient_beat`;
  candidate.
- TD-052 — `ontology.py:316-326` / `writer.py:412-439` duplicated `AmbientBeat` validation;
  candidate.
- TD-053 — `synthesizer.py:362-363` unreachable-false `fresh is not None` guard; candidate.
- TD-054 — `synthesizer.py:309-335` / `tick_engine.py:1122-1140` duplicated `open_tasks` reader;
  candidate.
- TD-056 — `validators.py:639-640` stale D41-T7 comment; candidate.
- TD-057 — `validators.py:681-710` / `gatekeeper.py:294-324` duplicated `PAY_GOLD` preconditions;
  candidate.
- TD-058 — `executor.py:44,54,87-92` `ActionExecutor._move_routes` never cleared; candidate.
- TD-059 — `tick_engine.py:492-493` unreachable `gatekeeper is None` guard in `_arrival_pass`;
  candidate.
- TD-060 — `tick_engine.py:596-603,851-858,994-1001,1142-1149` four duplicated `_*_gatekeeper`
  helpers; candidate.
- TD-061 — `writer.py:684-687` unreferenced `arrival_tick`/`from_key` optional bindings; candidate.
- TD-062 — `tick_engine.py:561-572` / `writer.py:649` arrival Event `source` defaults to `"llm"`;
  candidate.
- TD-063 — `validators.py:338-355,585-596` / `gatekeeper.py:148-156` duplicated in-transit
  precheck; candidate.
- TD-064 — `tools/prompt_manifest.py:60` `DEFAULT_CONTEXT_BUDGET` duplicates `S1_BUDGET`;
  candidate.
- TD-065 — `benchmarks/harness/ab_external.py:226-285` `_UsageMeter` extra pass-throughs;
  candidate.
- TD-066 — `ab_external.py:1019-1021` / `metrics.py:1894-1896` `_logical_arm_group` duplicates
  `_arm_group`; candidate.
- TD-067 — `metrics.py:1975-1977` `_merge_counts` duplicates `_merge_histogram`; candidate.
- TD-068 — `ab_external.py:1308-1325` `assemble_matrix` unused `retry_attempts`; candidate.
- TD-069 — `metrics.py:1045-1092,1523-1598` duplicated CONNECTS/`travel_ticks` parsing; candidate.
- TD-070 — `tests/unit/test_d50_dialogue.py:136-137` `_ctx` dead non-`barris` branch; candidate.
- TD-071 — `src/socius_engine/simulation/scripted_inference.py:23-24` stale repeat-threshold
  comment; candidate.
- TD-072 — `writer.py:660` unused `"what"` optional binding in `_params`; candidate.
- TD-073 — `conditions.py:202` unreachable final `return None` in `evaluate_condition`; candidate.
- TD-074 — `validators.py:258-305` `_cypher_leak_pointer` dialogue-field mismatch; candidate.
- TD-075 — `read/T21_delivery_guard.cypher` now test-only, retained by the D51 contract;
  candidate.
- TD-076 — `validators.py:309-316,431-437` unused `IntentDecisionResolution.decision`/`.raw_intent`
  fields; candidate.
- TD-077 — `validators.py:266-275,289-296` unreachable `IntentAction` branches in
  `_decision_text`/`_cypher_leak_pointer` after pre-resolution; candidate.
- TD-078 — `domain/intent.py:100-102,206-210,213-219,236-238` unreachable/duplicated defensive
  resolver guards; candidate.
- TD-079 — `turn.py:885-992` `_commit_recorded` duplicates commit/report path and drops replay
  diagnostics; candidate.

## Handoff

CLEANUP READY — commit 1001ef0893e5e8028c823ac1421ecbdc894d6fbd (evidence SHA recorded in the follow-up commit); audit against TECH_DEBT.md and CLEANUP_ANSWERS.md.
