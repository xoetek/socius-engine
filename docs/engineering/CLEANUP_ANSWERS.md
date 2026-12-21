# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D49
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d49
Branch: chore/d49
Branch base: 626afb0 (D49 merge 93a2338 + merge record 626afb0)
Cleanup commit: e778060f06694b8630ee5b1d1867df4e368cd82a
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D49** (after the Round-96 feature PASS at `b4af883`/`e24f5de`,
implementation `adb4834`, merge `93a2338`). Worktree `.worktrees/chore-d49`, branch `chore/d49`,
based on current `main` (`626afb0`, which contains the D49 merge record and opens cleanup-D49).
`automation/workflow/gate-root.sh --status` reports `Gate: D49`, `Lifecycle: cleanup`,
`Branch: chore/d49`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d49`,
`Contains main: yes`, `Clean: yes`; `git merge-base --is-ancestor main HEAD` returns `rc=0` and
`git merge main` reports `Already up to date.` No source, test, benchmark, generated artefact,
thesis/DOCX, contract (`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_ANSWERS.md` or
`AUDIT_REPORT.md` file was edited.

The merged D49 diff (`93a2338^1..93a2338`, feature audited Round-96 PASS at `b4af883`/`e24f5de`)
implements movement realism (autonomy roadmap #6):

- `CONNECTS` route fixture validation and seeding (`domain/ontology.py`, `graph/seed.py`),
  static `routes.cypher` and `GraphRepository.routes`, pure `find_route`/`Route`/`RouteEdge`/
  `route_edges_from_graph_edges` (`domain/ontology.py`).
- Journey departure template `T18_move.cypher` replacing `T1_move.cypher` plus
  `Writer._move_params`; `MOVE_TO` route validation in `SemanticValidator` and `gatekeeper`
  (`E_ALREADY_THERE`, `E_IN_TRANSIT`, `E_LOCATION_UNREACHABLE`).
- Deterministic engine arrival pass (`tick_engine._arrival_pass`, `arrivals.cypher`,
  `T19_arrive.cypher`, `Writer._arrive_params`, `TickReport.arrival_errors` digest-excluded,
  `MOVE_LEASE_OWNER`/`MOVE_TURN_NAMESPACE`).
- Transit-state invariant `C05_location_cardinality.cypher`, `activation_signals.cypher`/
  `activation.py` transit exclusion, context exit rendering (`context_builder.py`), prompt/hint
  updates (`turn.py`), `world/demo_v1.json` `CONNECTS` edge, new D49 unit/integration tests,
  re-stamped mock summaries and the recorded `ab-armB-d49-base`/`ab-armB-d49` provider pair.

## Clarification / architect decisions

No source deletion, refactor or behavioural change was proposed or applied for this cleanup: the
merged D49 diff is clean under `ruff check`, `ruff format --check`, strict `mypy`, `rg`
symbol/placeholder inspection and source/AST reading, with every new production helper used
(`find_route`, `route_edges_from_graph_edges`, `_resolve_routes`, `_in_transit`,
`_current_location`, `_exits_by_location`, `_move_params`, `_arrive_params`, `register_move_route`,
`_due_arrivals`, `_move_gatekeeper`, `MOVE_LEASE_OWNER`, `MOVE_TURN_NAMESPACE`) and no dead
imports, unused private helpers or unused new tests. The two audit Round-96 non-blocking
observations (`ActionExecutor._move_routes` never cleared; arrival Event `source` defaults to
`"llm"`) and four further D49 findings are recorded as `candidate` rather than edited; no blocking
approval-queue question was needed because the cleanup delta is register/evidence-only.

| Candidate | Decision | Rationale |
|---|---|---|
| Merged D49 diff (`93a2338`, feature `b4af883`/`e24f5de`) | **no cleanup deletion/refactor** | `ruff check` / `ruff format --check` and strict `mypy` clean; every new production symbol/helper is referenced or test-pinned; no dead imports, unused private helpers or stale comments introduced beyond the recorded candidates. |
| TD-058 `executor.py:42-53,88-90` | **candidate — not changed** | `ActionExecutor._move_routes` is never cleared, so it grows one entry per committed departure for the executor lifetime (audit Round 96 non-blocking; named a cleanup-D49 candidate in `TASKS.md`). Clearing/popping changes executor reuse semantics and is a source/behaviour change outside the docs-only cleanup; defer to the next code gate or explicit approval. |
| TD-059 `tick_engine.py:460-462` | **candidate — not changed** | `if gatekeeper is None: return` in `_arrival_pass` is unreachable: the function already returns on `repository`/`writer is None` (`:451-452`), and `_move_gatekeeper` always returns either the runner gatekeeper or a new `TransactionGatekeeper` (`:565-572`). Same defensive-guard class as TD-051/TD-033/TD-037/TD-038. |
| TD-060 `tick_engine.py:565-572,758-765,901-908,1049-1056` | **candidate — not consolidated** | Four identical private `_*_gatekeeper()` helpers (`_move_gatekeeper` added by D49, plus `_ambient_`/`_character_`/`_planner_`) repeat the same resolver/fallback. Extracting one shared helper is a source refactor outside cleanup scope. |
| TD-061 `writer.py:633-636` | **candidate — not deleted** | D49 added optional bindings `arrival_tick` (`:634`) and `from_key` (`:636`) with no `$arrival_tick`/`$from_key` reference in any Cypher template; `path` (`:633`) is referenced only by `T18_move`, not `T19_arrive`. Same harmless-unused-binding class as TD-047; source deletion needs explicit approval or the next code gate. |
| TD-062 `tick_engine.py:530-541`, `writer.py:599` | **candidate — not changed** | Engine-driven arrival builds the `arrive` action without `source`, so `Writer._params` defaults `$source` to `"llm"` and the arrival Event stores `e.source='llm'` (audit Round 96 non-blocking, cosmetic). Setting `source="system"` changes stored Event data and is a source edit outside docs-only cleanup. |
| TD-063 `validators.py:368-379`, `gatekeeper.py:146-154` | **candidate — not deduplicated** | The D49 in-transit refusal predicate is duplicated in `SemanticValidator.validate` and `gatekeeper._base_actions`; two-layer hardening consistent with TD-057, and direct `to_validated_actions(..., ctx=...)` callers rely on the gatekeeper copy. |
| TD-005, TD-011, TD-030, TD-032, TD-033, TD-034, TD-035, TD-036, TD-037, TD-039, TD-040, TD-043, TD-044, TD-045, TD-046, TD-047, TD-048, TD-049, TD-051, TD-052, TD-053, TD-054, TD-055, TD-056, TD-057 | **line references refreshed only** | D49 shifted lines in `tick_engine.py` (`run_tick` `:230`, transit `uuid4()` `:262`, `_OPEN_TASK_STATUSES` `:88,1035`, `_ambient_beat` guard `:700-701`, `_planner_task_rows` `:1029-1047`, ambient/world comment `:350`), `turn.py` (`obs:` key `:542`, `_repeated_dialogue` `:603-626`/call `:1036-1058`), `gatekeeper.py` (`_current_location` `:334-335`/call `:351`, fallback `:329-331`, `to_validated_actions` `:98,102,113-121`, `commit_turn` drops `:422-431,450-458`, PAY_GOLD `:280-310`), `validators.py` (guard `:69-74`, memory-hint `:75-81`, `KNOWN_ACTION_TYPES` `:137-147`, stale comment `:422-423`/guard `:424-432`, PAY_GOLD `:464-494`, drop loop `:496-521`, `E_UNKNOWN_ACTION` hint `:292`), `context_builder.py` (`_authorised` `:215-221`, learned fallback `:243-245`), `domain/errors.py` (`E_REPEATED_DIALOGUE` `:99`), `writer.py` (`_change_relation_params` `:305-333`, `_ambient_beat_params` `:363-389`, optional tuple `:610-638`/`task_id` `:628`), `repository.py` (`ego_subgraph` `:129-138`, `open_tasks` `:189-200`, `neighbours_s2` `:225-236`), `seed.py` (inline block `:177-455`), `conflict_suite.py` (`:93,103,109,119,148,201`), `ontology.py` (`AmbientBeat` `:302-312`), `activation.py` (`:235-247`), and `tests/unit/test_d41_decision_contract.py` sections `:577,706`; TD-037's stale enum ref corrected to `domain/actions.py:117-120`. Statuses stand. |
| TD-008, TD-009, TD-010, TD-014, TD-015, TD-016, TD-022, TD-031, TD-038, TD-041, TD-042, TD-050 | **unchanged** | Prior decisions stand; none is touched by D49 or by this cleanup. |

## Removed / changed

- `docs/engineering/TECH_DEBT.md`: added TD-058 (`ActionExecutor._move_routes` never cleared),
  TD-059 (unreachable `gatekeeper is None` guard in `_arrival_pass`), TD-060 (four duplicated
  `_*_gatekeeper` helpers), TD-061 (D49-added unreferenced `_params` optional bindings
  `arrival_tick`/`from_key`; `path` unused by `T19_arrive`), TD-062 (engine-driven arrival Event
  `source` defaults to `"llm"`) and TD-063 (duplicated in-transit precheck), all `candidate`;
  refreshed D49-shifted line references for TD-005, TD-011, TD-030, TD-032, TD-033, TD-034,
  TD-035, TD-036, TD-037, TD-039, TD-040, TD-043, TD-044, TD-045, TD-046, TD-047, TD-048, TD-049,
  TD-051, TD-052, TD-053, TD-054, TD-055, TD-056 and TD-057; corrected TD-037's stale enum
  reference; updated TD-047's "only `task_id` unreferenced" claim for the D49 additions; appended
  the cleanup-D49 deterministic review record.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the stale cleanup-D48 handoff with this
  cleanup-D49 review and READY evidence.
- **No source, test, benchmark, generated artefact, thesis/DOCX, contract, `README.md` or audit
  file changed.** The cleanup delta is docs-only (`TECH_DEBT.md`, `CLEANUP_ANSWERS.md`).

## Why safe

The cleanup is register/evidence-only: it changes no executable code, tests, Cypher query, schema,
public API, dependency, benchmark artefact, thesis source or DOCX. It cannot change runtime
behaviour or benchmark numbers; the mock stamp
`adb4834678f4fb1b6b1a637c9074e90d7f429f1d` remains valid (`make audit` reports both bench rows as
`INFO ... only docs/artefacts changed since`) and no re-stamp or waiver is needed. TD-058..TD-063
record non-blocking maintenance candidates without touching `src/` or `tests/`.

## Tests / audit

Run in `.worktrees/chore-d49` on the cleanup tree. `.venv/bin` provides Python 3.11, ruff and
mypy.

| Command | Output |
|---|---|
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `218 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/d49-cleaner-mypy .venv/bin/mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference` | `Success: no issues found in 50 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `1014 passed in 4.95s` (`rc=0`) |
| `make audit` | `audit: 0 fail, 1 warn, 8 info` (`rc=0`); WARN is the documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO bench stamped adb4834678f4fb1b6b1a637c9074e90d7f429f1d; only docs/artefacts changed since ...` |
| `git diff --check` | clean (`rc=0`) |

Environment notes: `vulture`, `deptry` and `pip-audit` are not installed in `.venv` or globally,
so they were not run; `rg`, placeholder scan and AST/source inspection found no dead imports,
unused new helpers or stale comments beyond TD-058..TD-063. No Python code changed, so
integration/concurrency were not re-run; the Round-96 feature audit already ran the same tree's
`155 passed` integration+concurrency suite green against real Neo4j 5.26 and CI remains verifier.

## Remaining candidates

- TD-008 — `pytest` advisory, dev-only; needs a dependency gate.
- TD-009 — `TraceWriter` not closed on the error path in `bench/ab_external.py::_run`.
- TD-010 — DOCX freshness WARN is an mtime check-design limitation (not a repo finding).
- TD-014 — `ScriptedAdapter.world_fixture_payload` (`scripted.py:265-270`) still has no production
  caller/stale docstring; keep pending architect decision.
- TD-015 — `ScriptedAdapter._seed` / `_event_cursor` (`scripted.py:158,161,167,169`) write-only;
  keep pending architect decision.
- TD-022 — `gate-watch.ts:178` always-true `action !== "wait"` condition; candidate, left
  unchanged pending architect decision.
- TD-030 — `gatekeeper.py:334-335` `_current_location` docstring parenthetical incomplete after
  D30's `_give_recipient` call (`:351`); candidate, deferred to the next code gate.
- TD-031 — `synthesizer.py:453-454` unreachable guard in private `_commit_outcome`; candidate,
  left unchanged pending approval or next code gate.
- TD-032 — `tests/unit/test_d41_decision_contract.py:1-13` module header lists only A1–A4, omits
  the T7/A8 sections later in the same file (`:577,706`); candidate, test-docstring-only edit
  deferred.
- TD-033 — `gatekeeper.py:329-331` final `TurnRejected(E_UNSUPPORTED_KIND)` fallback in
  `_base_actions` is unreachable for validated decisions; candidate, source/type change deferred.
- TD-034 — `context_builder.py:215-221` `_authorised` now test-only (`test_context_builder.py:351`);
  candidate, source/test change deferred.
- TD-035 — `turn.py:542` / `tick_engine.py:262` observation key uses random UUID for same-tick
  tie-break; candidate, behavioural prompt-ordering fix deferred.
- TD-036 — `context_builder.py:243-245` missing-`learned_tick` default differs from Cypher;
  candidate, code-gate decision deferred.
- TD-037 — `validators.py:69-74` unreachable secondary kind guard in `memory_proposal_rejection`;
  candidate, left unchanged pending architect decision or code gate.
- TD-038 — `synthesizer.py:614` unreachable final `E_UNSUPPORTED_KIND` fallback in
  `validated_actions_for`; candidate, source/type change deferred to a future code/type gate.
- TD-040 — `synthesizer.py:470-509` / `writer.py:305-333` duplicated relationship-delta
  validation; candidate, intentional two-layer R7 hardening, no refactor applied.
- TD-041 — `tests/integration/test_d39_character.py:199,314` unused `repo` local + tautological
  assert in the T2 test; candidate, test-only cleanup deferred.
- TD-042 — `tests/integration/test_d39_character.py:1-7` test-module header omits the T1 test later
  in the same file; candidate, test-docstring-only edit deferred.
- TD-043 — `graph/repository.py:225-236` + `read/neighbours_s2.cypher` dead reader; candidate,
  public method + registered query, deletion deferred.
- TD-044 — inline Cypher in `migrations.py`, `maintenance.py`, `seed.py` (`:177-455`),
  `orchestrator/conflict_suite.py` (`:93,103,109,119,148,201`); candidate, documented D37
  exceptions for a future code gate.
- TD-045 — `gatekeeper.py:98,102,113-121` `to_validated_actions(..., dropped=None)` silently
  discards drop-eligible proposals when no sink is supplied; candidate, API/behaviour decision
  deferred.
- TD-046 — `validators.py:48-81,496-521` stale `E_PREDICATE_NOT_ALLOWED` repair-hint wording /
  unused hint data on the D43 drop path; candidate, source-string/API refinement deferred.
- TD-047 — `writer.py:628` unused `"task_id"` optional binding in `_params`; candidate, source
  deletion deferred to explicit approval or next code gate.
- TD-048 — `tick_engine.py:88,1035` / `day_clock.py:51,267` misleading same-name
  `_OPEN_TASK_STATUSES` constants; candidate, source rename deferred.
- TD-049 — `activation.py:235-247` unnamed `0.3` need-gate / `0.1` reason-threshold literals;
  candidate, source-only constant extraction deferred to the next code gate.
- TD-050 — `tests/integration/test_d46_ambient.py:141,154` unused `_repo2` binding + weak
  `repo.world_state()` assert; candidate, test-only cleanup deferred.
- TD-051 — `tick_engine.py:700-701` unreachable `gatekeeper is None` guard in `_ambient_beat`;
  candidate, source-only deletion deferred to a future code/type gate or explicit approval.
- TD-052 — `ontology.py:302-312` / `writer.py:363-389` duplicated `AmbientBeat` / writer
  validation that can drift; candidate, shared helper is a refactor for a future code gate.
- TD-053 — `synthesizer.py:362-363` unreachable-false `if fresh is not None` guard in
  `commit_staged`; candidate, source-only deletion deferred.
- TD-054 — `synthesizer.py:309-335` / `tick_engine.py:1029-1047` duplicated `open_tasks` reader
  adaptation; candidate, shared helper is a cross-module refactor deferred.
- TD-055 — `validators.py:292` stale `E_UNKNOWN_ACTION` repair hint omits `PAY_GOLD`; candidate,
  source string deferred to the next code gate / re-stamp.
- TD-056 — `validators.py:422-423` stale D41-T7 comment above the supported-verb guard; candidate,
  comment-only deferred with TD-055.
- TD-057 — `validators.py:464-494` / `gatekeeper.py:280-310` duplicated `PAY_GOLD` snapshot
  preconditions; candidate, two-layer duplication/deferred refactor.
- TD-058 — `executor.py:42-53,88-90` `ActionExecutor._move_routes` never cleared; candidate,
  source/behaviour change deferred.
- TD-059 — `tick_engine.py:460-462` unreachable `gatekeeper is None` guard in `_arrival_pass`;
  candidate, source-only deletion deferred.
- TD-060 — `tick_engine.py:565-572,758-765,901-908,1049-1056` four duplicated `_*_gatekeeper`
  helpers; candidate, source refactor deferred.
- TD-061 — `writer.py:633-636` D49-added `arrival_tick`/`from_key` optional bindings unreferenced
  by any template (`path` unused by `T19_arrive`); candidate, source deletion deferred.
- TD-062 — `tick_engine.py:530-541` / `writer.py:599` engine-driven arrival Event `source`
  defaults to `"llm"`; candidate, observability/source change deferred.
- TD-063 — `validators.py:368-379` / `gatekeeper.py:146-154` duplicated in-transit precheck;
  candidate, two-layer duplication/deferred refactor.

## Handoff

CLEANUP READY — benchmark-neutral docs-only cleanup on `chore/d49` (current `main` `626afb0`
contained; `git merge main` → `Already up to date`). No deletion or behavioural refactor was
applied; no source/test/benchmark file changed. TD-058..TD-063 are recorded as `candidate`;
D49-shifted line references were refreshed for TD-005, TD-011, TD-030, TD-032, TD-033, TD-034,
TD-035, TD-036, TD-037, TD-039, TD-040, TD-043, TD-044, TD-045, TD-046, TD-047, TD-048, TD-049,
TD-051, TD-052, TD-053, TD-054, TD-055, TD-056 and TD-057; all other TD statuses are unchanged.
No waiver or re-stamp is needed. Auditor can proceed with `/audit-cleanup`.
