# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D48
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d48
Branch: chore/d48
Branch base: d3ac840 (D48 merge b61f5b0 + merge record 291919f + worktree-header d3ac840)
Cleanup commit: pending (recorded in the follow-up evidence commit)
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D48** (after the Round-94 feature PASS at `142f332`/`e072d48`,
merge `b61f5b0`). Worktree `.worktrees/chore-d48`, branch `chore/d48`, based on current `main`
(`d3ac840`, which contains the D48 merge record and opens cleanup-D48).
`automation/workflow/gate-root.sh --status` reports `Gate: D48`, `Lifecycle: cleanup`,
`Branch: chore/d48`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d48`,
`Contains main: yes`, `Clean: yes`; `git merge-base --is-ancestor main HEAD` returns `rc=0` and
`git merge main` reports `Already up to date.` No source, test, benchmark, generated artefact,
thesis/DOCX, contract (`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_ANSWERS.md` or
`AUDIT_REPORT.md` file was edited.

The merged D48 diff (`b61f5b0^1..b61f5b0`, feature audited Round-94 PASS at `142f332`/`e072d48`)
implements typed world effects (autonomy roadmap #5): `DROP`/`USE`/`PAY_GOLD` in the action
contract and mapping (`domain/actions.py`, `domain/writes.py`, `domain/errors.py`,
`orchestrator/{validators,gatekeeper,turn,executor}.py`), co-location-aware `T7_item_claim`,
static write templates `T18_drop_item`/`T19_use_item`/`T20_transfer_gold`, read-only
`T21_delivery_guard`, delivery-requirement fixture validation and render
(`domain/{ontology,models}.py`, `graph/{seed,writer}.py`, `graph/cypher/read/tasks.cypher`,
`orchestrator/context_builder.py`), `world/demo_v1.json` scenario fix, new D48 unit/integration
tests, re-stamped mock summaries and the recorded `ab-armB-d48-base`/`ab-armB-d48` provider pair.

## Clarification / architect decisions

No source deletion, refactor or behavioural change was proposed or applied for this cleanup: the
merged D48 diff is clean under `ruff check`, `ruff format --check`, strict `mypy`, `rg`
symbol/placeholder inspection and source/AST reading, with every new production helper used
(`_active_edge`, `_location_of`, `_item_placement`, `_bump_keys`, `_transfer_gold_params`) and no
dead imports, unused private helpers or unused new tests. The two D48 audit non-blocking
observations and one duplication found during inspection are recorded as `candidate` rather than
edited; no blocking approval-queue question was needed because the cleanup delta is
register/evidence-only.

| Candidate | Decision | Rationale |
|---|---|---|
| Merged D48 diff (`b61f5b0`, feature `142f332`/`e072d48`) | **no cleanup deletion/refactor** | `ruff check` / `ruff format --check` and strict `mypy` clean; every new production symbol/helper is referenced or test-pinned; no dead imports, unused private helpers or stale comments introduced beyond the recorded TD-055/TD-056 candidates. |
| TD-055 `validators.py:272` | **candidate — not changed** | `E_UNKNOWN_ACTION` repair hint still lists only the pre-D48 six action types and omits `PAY_GOLD` (audit Round 94 §4). It is a `src/` string literal, so editing it is a non-comment executable diff that would trip `tools/audit_repo.py::_benchmark_neutral`; batch into the next code gate for a re-stamp. |
| TD-056 `validators.py:384-385` | **candidate — not changed** | The D41-T7 comment above the supported-verb guard still says only `TAKE/GIVE` have a write mapping and still lists `USE` among unsupported verbs; after D48 the supported set is `TAKE/GIVE/USE/DROP` and the adjacent comment is already updated. Comment-only, deferred to the next code gate together with TD-055 so the model-facing hint and comment land in one source change. |
| TD-057 `validators.py:397-427` / `gatekeeper.py:239-269` | **candidate — not deduplicated** | `PAY_GOLD` snapshot preconditions (self-target, unknown-agent, co-location, gold balance) are implemented in both `SemanticValidator.validate` and `gatekeeper._base_actions`; two-layer hardening consistent with TD-040/TD-052, and deduplicating crosses the validator→mapper boundary (direct `to_validated_actions(..., ctx=...)` callers rely on the gatekeeper copy). |
| TD-011, TD-030, TD-032, TD-033, TD-035, TD-037, TD-040, TD-044, TD-045, TD-046, TD-047, TD-052 | **line references refreshed only** | D48 shifted `turn.py` (repeat-dialogue `_repeated_dialogue`/call `:592-615,1019-1033`, obs key `:538`), `gatekeeper.py` (`_current_location` `:293-294`/call `:310`, fallback `:288-290`, `to_validated_actions` `:100,111-118`, `commit_turn` drops `:377-385,404-411`), `validators.py` (memory-proposal guard `:66-71`, drop loop `:45-78,429-454`, gatekeeper helper `:111-118`), `writer.py` (`_change_relation_params` `:299-327`, `task_id` `:551`, `_ambient_beat_params` `:357-383`), `ontology.py` (`AmbientBeat` `:190-200`), `seed.py` (inline block `:178-428`) and `domain/actions.py` (enum/predicate `:117-120,128-130`, action union `:60-63,111-114`); TD-032's section comments corrected from `:570,699` to `:571,700`; TD-033's closed-union wording updated for `PayGold` and the four-verb supported set. Statuses stand. |
| TD-005, TD-008, TD-009, TD-010, TD-014, TD-015, TD-016, TD-022, TD-031, TD-034, TD-036, TD-038, TD-041, TD-042, TD-043, TD-049, TD-050, TD-051, TD-053, TD-054 | **unchanged** | Prior decisions stand; none is touched by D48 or by this cleanup. |

## Removed / changed

- `docs/engineering/TECH_DEBT.md`: added TD-055 (stale `E_UNKNOWN_ACTION` repair hint omitting
  `PAY_GOLD`), TD-056 (stale D41-T7 comment above the supported-verb guard) and TD-057 (duplicated
  `PAY_GOLD` snapshot preconditions between `SemanticValidator` and `gatekeeper._base_actions`),
  all `candidate`; refreshed D48-shifted line references for TD-011, TD-030, TD-032, TD-033,
  TD-035, TD-037, TD-040, TD-044, TD-045, TD-046, TD-047 and TD-052; updated TD-033's closed-union
  wording for `PayGold` and `TAKE/GIVE/USE/DROP`; appended the cleanup-D48 deterministic review
  record.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the stale cleanup-D47 handoff with this
  cleanup-D48 review and READY evidence.
- **No source, test, benchmark, generated artefact, thesis/DOCX, contract, `README.md` or audit
  file changed.** The cleanup delta is docs-only (`TECH_DEBT.md`, `CLEANUP_ANSWERS.md`).

## Why safe

The cleanup is register/evidence-only: it changes no executable code, tests, Cypher query, schema,
public API, dependency, benchmark artefact, thesis source or DOCX. It cannot change runtime
behaviour or benchmark numbers; the mock stamp
`e43bca08d4148883cbd399ba2db79907a0c8d8e7` remains valid (`make audit` reports both bench rows as
`INFO ... only docs/artefacts changed since`) and no re-stamp or waiver is needed. TD-055/TD-056/
TD-057 record non-blocking maintenance candidates without touching `src/` or `tests/`.

## Tests / audit

Run in `.worktrees/chore-d48` on the cleanup tree. `.venv/bin` provides Python 3.11, ruff and
mypy.

| Command | Output |
|---|---|
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `216 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/d48-cleaner-mypy .venv/bin/mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference` | `Success: no issues found in 50 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `979 passed in 4.50s` (`rc=0`) |
| `make audit` | `audit: 0 fail, 1 warn, 8 info` (`rc=0`); WARN is the documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO bench stamped e43bca08d4148883cbd399ba2db79907a0c8d8e7; only docs/artefacts changed since ...` |
| `git diff --check` | clean (`rc=0`) |

Environment notes: `vulture`, `deptry` and `pip-audit` are not installed in `.venv` or globally,
so they were not run; `rg`, AST/source inspection and reading the merged D48 diff found no dead
imports, unused new helpers or stale comments beyond TD-055/TD-056. No Python code changed, so
integration/concurrency were not re-run; the Round-94 feature audit already ran the same tree's
`149 passed` integration+concurrency suite green against real Neo4j 5.26 and CI remains verifier.

## Remaining candidates

- TD-005 — `tick_engine.py:223` `run_tick(..., deadline_ms)` (rejected: documented interface,
  parked work).
- TD-008 — `pytest` advisory, dev-only; needs a dependency gate.
- TD-009 — `TraceWriter` not closed on the error path in `bench/ab_external.py::_run`.
- TD-010 — DOCX freshness WARN is an mtime check-design limitation (not a repo finding).
- TD-014 — `ScriptedAdapter.world_fixture_payload` (`scripted.py:265-270`) still has no production
  caller/stale docstring; keep pending architect decision.
- TD-015 — `ScriptedAdapter._seed` / `_event_cursor` (`scripted.py:158,161,167,169`) write-only;
  keep pending architect decision.
- TD-016 — `vulture` interface noise (protocol methods, `warmup`, Pydantic `model_config`,
  `generate(**kwargs)`); rejected, no change.
- TD-022 — `gate-watch.ts:178` always-true `action !== "wait"` condition; candidate, left
  unchanged pending architect decision.
- TD-030 — `gatekeeper.py:293-294` `_current_location` docstring parenthetical incomplete after
  D30's `_give_recipient` call (`:310`); candidate, left unchanged pending a code gate.
- TD-031 — `synthesizer.py:453-454` unreachable guard in private `_commit_outcome`; candidate, left
  unchanged (behaviour-preserving dead-branch deletion needs approval or next code gate).
- TD-032 — `tests/unit/test_d41_decision_contract.py:1-13` module header lists only A1–A4, omits
  the T7/A8 sections later in the same file (`:571,700`); candidate, test-docstring-only edit
  deferred.
- TD-033 — `gatekeeper.py:288-290` final `TurnRejected(E_UNSUPPORTED_KIND)` fallback in
  `_base_actions` is unreachable for validated decisions (now seven handled union members
  including `PayGold`); candidate, source/type change deferred to a future code gate.
- TD-034 — `context_builder.py:205-211` `_authorised` now test-only (`test_context_builder.py:351`);
  candidate, source/test change deferred.
- TD-035 — `turn.py:538` / `tick_engine.py:251` observation key uses random UUID for same-tick
  tie-break; candidate, behavioural prompt-ordering fix deferred.
- TD-036 — `context_builder.py:233-235` missing-`learned_tick` default differs from Cypher;
  candidate, code-gate decision deferred.
- TD-037 — `validators.py:66-71` unreachable secondary kind guard in `memory_proposal_rejection`;
  candidate, left unchanged pending architect decision or code gate.
- TD-038 — `synthesizer.py:614` unreachable final `E_UNSUPPORTED_KIND` fallback in
  `validated_actions_for`; candidate, source/type change deferred to a future code/type gate.
- TD-040 — `synthesizer.py:470-509` / `writer.py:299-327` duplicated relationship-delta
  validation; candidate, intentional two-layer R7 hardening, no refactor applied.
- TD-041 — `tests/integration/test_d39_character.py:199,314` unused `repo` local + tautological
  assert in the T2 test; candidate, test-only cleanup deferred.
- TD-042 — `tests/integration/test_d39_character.py:1-7` test-module header omits the T1 test later
  in the same file; candidate, test-docstring-only edit deferred.
- TD-043 — `graph/repository.py:204-215` + `read/neighbours_s2.cypher` dead reader; candidate,
  public method + registered query, deletion deferred.
- TD-044 — inline Cypher in `migrations.py`, `maintenance.py`, `seed.py` (`:178-428`),
  `orchestrator/conflict_suite.py`; candidate, documented D37 exceptions for a future code gate.
- TD-045 — `gatekeeper.py:100,111-118` `to_validated_actions(..., dropped=None)` silently discards
  drop-eligible proposals when no sink is supplied; candidate, API/behaviour decision deferred.
- TD-046 — `validators.py:45-78,429-454` stale `E_PREDICATE_NOT_ALLOWED` repair-hint wording /
  unused hint data on the D43 drop path; candidate, source-string/API refinement deferred.
- TD-047 — `writer.py:551` unused `"task_id"` optional binding in `_params`; candidate, source
  deletion deferred to explicit approval or next code gate.
- TD-048 — `tick_engine.py:82,891` / `day_clock.py:51,267` misleading same-name
  `_OPEN_TASK_STATUSES` constants; candidate, source rename deferred.
- TD-049 — `activation.py:231-239` unnamed `0.3` need-gate / `0.1` reason-threshold literals;
  candidate, source-only constant extraction deferred to the next code gate.
- TD-050 — `tests/integration/test_d46_ambient.py:141,154` unused `_repo2` binding + weak
  `repo.world_state()` assert; candidate, test-only cleanup deferred.
- TD-051 — `tick_engine.py:557-558` unreachable `gatekeeper is None` guard in `_ambient_beat`;
  candidate, source-only deletion deferred to a future code/type gate or explicit approval.
- TD-052 — `ontology.py:190-200` / `writer.py:357-383` duplicated `AmbientBeat` / writer
  validation that can drift; candidate, shared helper is a refactor for a future code gate.
- TD-053 — `synthesizer.py:362-363` unreachable-false `if fresh is not None` guard in
  `commit_staged`; candidate, source-only deletion deferred (approval-queue write denied `EPERM`
  in cleanup-D47).
- TD-054 — `synthesizer.py:309-335` / `tick_engine.py:885-901` duplicated `open_tasks` reader
  adaptation; candidate, shared helper is a cross-module refactor deferred (queue write denied
  `EPERM` in cleanup-D47).
- TD-055 — `validators.py:272` stale `E_UNKNOWN_ACTION` repair hint omits `PAY_GOLD`; candidate,
  source string deferred to the next code gate / re-stamp.
- TD-056 — `validators.py:384-385` stale D41-T7 comment above the supported-verb guard; candidate,
  comment-only deferred with TD-055.
- TD-057 — `validators.py:397-427` / `gatekeeper.py:239-269` duplicated `PAY_GOLD` snapshot
  preconditions; candidate, two-layer duplication/deferred refactor.

## Handoff

CLEANUP READY — benchmark-neutral docs-only cleanup on `chore/d48` (current `main` `d3ac840`
contained; `git merge main` → `Already up to date`). No deletion or behavioural refactor was
applied; no source/test/benchmark file changed. TD-055/TD-056/TD-057 are recorded as `candidate`;
D48-shifted line references were refreshed for TD-011, TD-030, TD-032, TD-033, TD-035, TD-037,
TD-040, TD-044, TD-045, TD-046, TD-047 and TD-052; all other TD statuses are unchanged. No waiver
or re-stamp is needed. Auditor can proceed with `/audit-cleanup`.
