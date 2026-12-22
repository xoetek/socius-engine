# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D53
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d53
Branch: chore/d53
Branch base: 2a0034f (D53 merge 0869471 + merge record 2a0034f)
Cleanup commit: 172cca7a659a9c5f707b66818d75303ef43a8406
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D53** (after the Round-108 feature PASS at `b103bf3`, implementation
`0b1a2f6`, merge `0869471`). Worktree `.worktrees/chore-d53`, branch `chore/d53`, based on current
`main` (`2a0034f`, which carries the D53 merge record and opens cleanup-D53).
`automation/workflow/gate-root.sh --status` reports `Gate: D53`, `Lifecycle: cleanup`, `Branch:
chore/d53`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d53`, `Contains
main: yes`, `Clean: yes`; `git merge main` reports `Already up to date.`

The merged D53 diff (`db9a756..0869471`, feature audited Round-108 PASS at `b103bf3`) implements the
embedding API, adapter loading/handshake, packaging (P1), worker-only compose profile (P4) and DB
role split (P6a):

- T1 public `api/` package (`api/__init__.py`, `api/engine.py` reference host loop + parity,
  `api/mock.py` shared mock backend) and `docs/engineering/API.md`.
- T2 `ADAPTER_PROTOCOL_VERSION` + typed `AdapterProtocolError`/`AdapterProtocolVersionMismatch`
  (`simulation/adapter.py`), the registry/path/entry-point/built-in loader and validation
  (`api/adapter_loading.py`), and the CLI refusal path (`cli/commands/run.py`).
- T3 packaging rider P1 (`LICENSE`, `py.typed`, `pyproject.toml` URLs/dev extra + wheel/sdist
  force-include, `uv.lock`, `graph/resources.py` used by `graph/migrations.py`,
  `cli/commands/common.py`, `orchestrator/tick_engine.py`, `orchestrator/intent_rules.py`, widened
  `Makefile` typecheck).
- T4 worker-only compose profile (`docker-compose.yml`, `api/worker.py`, `.env.example`,
  `Makefile`) and DB role split (`graph/provisioning.py`, `graph/connection.py`
  `RoleConnections`/`open_role_connections`, `config/settings.py` role fields, `graph/repository.py`
  `READ_ACCESS`, CLI/API/bench wiring, updated docstrings/invariant text).
- New D53 unit/integration tests, the D53 manifest pair, re-stamped mock summaries.

## Clarification / architect decisions

The cleaner attempted to ask the architect before deleting anything, using the blocking approval
queue (`node automation/workflow/approvals.mjs request --role cleaner --blocking ...`). The sandbox
denied the write to `.runtime/approvals/D53.jsonl` (`EPERM`, the same constraint recorded in
TD-043/TD-053 for cleanup-D37/D47), so **no answer is recorded** and, per cleaner policy, no
deletion or refactor is applied. Every candidate stays `candidate` in `TECH_DEBT.md`.

| Candidate | Question asked (queue write denied) | Decision | Rationale |
|---|---|---|---|
| TD-080 `src/socius_engine/api/adapter_loading.py:96-98` | delete/keep/defer: remove dead private helper `_registered_adapter_names()` (zero callers repo-wide, not in `__all__`) | **candidate — not deleted** | Unambiguous dead private helper introduced by D53 (`0b1a2f6`); deletion would be benchmark-neutral (TD-013), but no decision could be recorded. |
| TD-081 `src/socius_engine/api/engine.py:168-178` | delete/keep/defer: remove dead private helper `_close_all()` (zero callers repo-wide; `close()` inlines the loop and `_cleanup_setup` uses `_close_resource`) | **candidate — not deleted** | Same as TD-080; no decision recorded. |
| TD-082 `src/socius_engine/cli/commands/common.py:32` (`__all__` `:24`) | delete/keep/defer: `WORLD_DIR` became unused when D53 switched `scenario_path('demo')` to `demo_fixture_path()` | **candidate — not deleted** | It is a public module export (in `__all__`), so removal changes a public API surface and needs an explicit architect decision. |
| TD-083 `adapter_loading.py:287-297,315-323,333-345,351-359`, `api/engine.py:279-287` | (recorded, not asked) duplicated `_read_capabilities` after `validate_adapter`, four repeated resolution branches, `inspect_adapter` rebuild | **candidate — not refactored** | Source refactor that adds executable `src/` lines (not benchmark-neutral, TD-013); next code gate. |
| TD-084 `src/socius_engine/graph/provisioning.py:1-12,79-90` | (recorded, not asked) module/function docstring duplicate the Community RBAC disclosure | **candidate — not changed** | A `src/` docstring edit adds non-`#` lines that trip `_benchmark_neutral` (TD-030 class); next code gate. |
| TD-085 `tests/unit/test_d53_packaging.py:141-142` | (recorded, not asked) single-iteration `for name in ("worker",):` loop | **candidate — not changed** | Test-only redundancy, no coverage effect; batch with the next code/test gate. |
| TD-086 `src/socius_engine/api/mock.py:30-33` | (recorded, not asked) `AgentMockInference._agents` retained attribute read only in `__init__` (moved from `cli/commands/run.py`) | **candidate — not changed** | Source edit outside the docs-only cleanup scope; next code gate. |
| TD-014, TD-043, TD-053, TD-054 | (line references only) | **refreshed** | D53 shifted `cli/commands/common.py` by +6 lines (`scenario_path`/`load_world_fixture`) and `graph/repository.py` by +3 lines (module docstring): TD-014 `:31-68` → `:37-74`, TD-043 `:225-236` → `:228-239`, TD-053 `:129-138` → `:132-141`, TD-054 `:189-200` → `:192-203`. `tick_engine.py` net line count is unchanged (one import removed, one added). |
| TD-005, TD-011, TD-016, TD-030–TD-038, TD-040–TD-042, TD-044–TD-052, TD-056–TD-079 | — | **unchanged** | Prior decisions stand; D53 did not shift their referenced lines. |

## Removed / changed

- `docs/engineering/TECH_DEBT.md`: added TD-080..TD-086 (`candidate` rows); refreshed D53-shifted
  line references for TD-014, TD-043, TD-053 and TD-054; added the cleanup-D53 last-review section.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the cleanup-D52 handoff with this cleanup-D53
  review and READY evidence.
- **No source, test, benchmark, generated artefact, thesis/DOCX, contract (`TASKS.md`,
  `BACKLOG.md`), `README.md` or audit file changed.** The cleanup delta is register/evidence-only.

## Why safe

The cleanup delta is documentation-only: it changes no Python statement, runtime behaviour, test
expectation, schema, public API, dependency, Cypher query or benchmark artefact. `make audit`
reports both bench rows at `INFO bench stamped 0b1a2f6ee322cf6b2b066df223ae145f3cfa4c15; only
docs/artefacts changed since` (mock stamp stays valid; no re-stamp or waiver). TD-080..TD-086 are
recorded without touching code; existing tests continue to pin the D53 behaviour they describe.

## Tests / audit

Run in `.worktrees/chore-d53` on the cleanup tree. `.venv/bin` provides Python 3.11, ruff and mypy.

| Command | Output |
|---|---|
| `automation/workflow/gate-root.sh --status` | `Gate: D53`, `Lifecycle: cleanup`, `Branch: chore/d53`, worktree matches, `Contains main: yes`, `Clean: yes` |
| `git merge main` | `Already up to date.` (`rc=0`) |
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `241 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/d53c-mypy .venv/bin/mypy --strict src/socius_engine` | `Success: no issues found in 87 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` | `1172 passed in 4.12s` (`rc=0`) |
| `.venv/bin/python tools/audit_repo.py` | `audit: 0 fail, 1 warn, 9 info` (`rc=0`); WARN is the documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO bench stamped 0b1a2f6ee322cf6b2b066df223ae145f3cfa4c15; only docs/artefacts changed since ...` |
| `git diff --check` | clean (`rc=0`) |

Environment notes: `vulture`, `deptry` and `pip-audit` are not installed in `.venv` or globally and
the sandbox blocks pypi (D53 approval answer), so they were not run; `rg`, AST unused-local
inspection and reading of the merged D53 diff found every new D53 production symbol/helper
referenced outside TD-080/TD-081/TD-082 and no dead imports or unused new test helpers. No Python
statement changed relative to the audited D53 tree, so integration and concurrency were not re-run;
the Round-108 feature audit ran the same tree's `169 passed` integration and `6 passed` concurrency
suites green against real Neo4j and CI remains verifier.

## Remaining candidates

- TD-008 — `pytest` advisory, dev-only; needs a dependency gate.
- TD-010 — DOCX freshness WARN is an mtime check-design limitation, not a repo finding.
- TD-014 — `ScriptedAdapter.world_fixture_payload` (`scripted.py:265-270`) has no production
  caller/stale docstring; keep pending architect decision.
- TD-015 — `ScriptedAdapter._seed` / `_event_cursor` (`scripted.py:158,161,167,169`) write-only.
- TD-022 — `gate-watch.ts:178` always-true `action !== "wait"` condition.
- TD-030 — `gatekeeper.py:352-353` incomplete `_current_location` docstring.
- TD-031 — `synthesizer.py:453-454` unreachable guard in private `_commit_outcome`.
- TD-032 — `tests/unit/test_d41_decision_contract.py:1-13` incomplete module header.
- TD-033 — `gatekeeper.py:349` unreachable final `E_UNSUPPORTED_KIND` fallback.
- TD-034 — `context_builder.py:243-249` `_authorised` now test-only.
- TD-035 — `turn.py:603` / `tick_engine.py:269` observation key uses random UUID tie-break.
- TD-036 — `context_builder.py:271-273` missing-`learned_tick` default differs from Cypher.
- TD-037 — `validators.py:81-86` unreachable secondary kind guard.
- TD-038 — `synthesizer.py:614` unreachable final `E_UNSUPPORTED_KIND` fallback.
- TD-040 — `synthesizer.py:470-509` / `writer.py:354-410` duplicated relationship-delta validation.
- TD-041 — `tests/integration/test_d39_character.py:199,314` unused `repo` local + tautological
  assert.
- TD-042 — `tests/integration/test_d39_character.py:1-7` incomplete module header.
- TD-043 — `graph/repository.py:228-239` + `read/neighbours_s2.cypher` dead reader.
- TD-044 — inline Cypher in `migrations.py`, `maintenance.py`, `seed.py` (`:185-461`),
  `orchestrator/conflict_suite.py` (`:93,103,109,119,148,201`).
- TD-045 — `gatekeeper.py:100,104,121-122` optional `dropped` sink silently discards drops.
- TD-046 — `validators.py:60-119,713-735` stale `E_PREDICATE_NOT_ALLOWED` hint / unused hint data.
- TD-047 — `writer.py:679` unused `"task_id"` optional binding in `_params`.
- TD-048 — `tick_engine.py:89,1128` / `day_clock.py:51,267` same-name `_OPEN_TASK_STATUSES`.
- TD-049 — `activation.py:235-247` unnamed need-gate/reason-threshold literals.
- TD-050 — `tests/integration/test_d46_ambient.py:141,154` unused `_repo2` + weak assert.
- TD-051 — `tick_engine.py:794-795` unreachable `gatekeeper is None` guard in `_ambient_beat`.
- TD-052 — `ontology.py:316-326` / `writer.py:412-439` duplicated `AmbientBeat` validation.
- TD-053 — `synthesizer.py:362-363` unreachable-false `fresh is not None` guard.
- TD-054 — `synthesizer.py:309-335` / `tick_engine.py:1122-1140` duplicated `open_tasks` reader.
- TD-056 — `validators.py:639-640` stale D41-T7 comment.
- TD-057 — `validators.py:681-710` / `gatekeeper.py:294-324` duplicated `PAY_GOLD` preconditions.
- TD-058 — `executor.py:44,54,87-92` `ActionExecutor._move_routes` never cleared.
- TD-059 — `tick_engine.py:492-493` unreachable `gatekeeper is None` guard in `_arrival_pass`.
- TD-060 — `tick_engine.py:596-603,851-858,994-1001,1142-1149` four duplicated `_*_gatekeeper`
  helpers.
- TD-061 — `writer.py:684-687` unreferenced `arrival_tick`/`from_key` optional bindings.
- TD-062 — `tick_engine.py:561-572` / `writer.py:649` arrival Event `source` defaults to `"llm"`.
- TD-063 — `validators.py:338-355,585-596` / `gatekeeper.py:148-156` duplicated in-transit
  precheck.
- TD-064 — `tools/prompt_manifest.py:60` `DEFAULT_CONTEXT_BUDGET` duplicates `S1_BUDGET`.
- TD-065 — `benchmarks/harness/ab_external.py:226-285` `_UsageMeter` extra pass-throughs.
- TD-066 — `ab_external.py:1019-1021` / `metrics.py:1894-1896` `_logical_arm_group` duplicates
  `_arm_group`.
- TD-067 — `metrics.py:1975-1977` `_merge_counts` duplicates `_merge_histogram`.
- TD-068 — `ab_external.py:1308-1325` `assemble_matrix` unused `retry_attempts`.
- TD-069 — `metrics.py:1045-1092,1523-1598` duplicated CONNECTS/`travel_ticks` parsing.
- TD-070 — `tests/unit/test_d50_dialogue.py:136-137` `_ctx` dead non-`barris` branch.
- TD-071 — `src/socius_engine/simulation/scripted_inference.py:23-24` stale repeat-threshold
  comment.
- TD-072 — `writer.py:660` unused `"what"` optional binding in `_params`.
- TD-073 — `conditions.py:202` unreachable final `return None` in `evaluate_condition`.
- TD-074 — `validators.py:258-305` `_cypher_leak_pointer` dialogue-field mismatch.
- TD-075 — `read/T21_delivery_guard.cypher` test-only, retained by the D51 contract.
- TD-076 — `validators.py:309-316,431-437` unused `IntentDecisionResolution.decision`/`.raw_intent`
  fields.
- TD-077 — `validators.py:266-275,289-296` unreachable `IntentAction` branches in
  `_decision_text`/`_cypher_leak_pointer` after pre-resolution.
- TD-078 — `domain/intent.py:100-102,206-210,213-219,236-238` unreachable/duplicated defensive
  resolver guards.
- TD-079 — `turn.py:885-992` `_commit_recorded` duplicates commit/report path and drops replay
  diagnostics.
- TD-080 — `api/adapter_loading.py:96-98` dead private helper `_registered_adapter_names`.
- TD-081 — `api/engine.py:168-178` dead private helper `_close_all`.
- TD-082 — `cli/commands/common.py:32` public `WORLD_DIR` export now unused.
- TD-083 — `api/adapter_loading.py`/`api/engine.py` duplicated capabilities read and resolution
  branches.
- TD-084 — `graph/provisioning.py:1-12,79-90` duplicated Community RBAC docstring.
- TD-085 — `tests/unit/test_d53_packaging.py:141-142` single-iteration loop.
- TD-086 — `api/mock.py:30-33` `AgentMockInference._agents` retained, read only in `__init__`.

## Handoff

CLEANUP READY — commit 172cca7a659a9c5f707b66818d75303ef43a8406 (evidence SHA recorded in the follow-up commit); audit against TECH_DEBT.md and CLEANUP_ANSWERS.md.
