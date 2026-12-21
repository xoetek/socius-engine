# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D47
Lifecycle: cleanup-audit (TASKS.md)
Worktree: .worktrees/chore-d47
Branch: chore/d47
Branch base: 1fe4c88 (D47 merge 4b95ba7 + merge record 5beba9a + worktree-header 1fe4c88); synced main 9955c29 (lifecycle cleanup-audit) via merge 7e8a3e2
Cleanup commit: fbb4486931a356f92982583b14b9a7484bb15f88
Remediation commit: 2cddeb9cc78d2cf89499c2e9bbfdf396a062f3f6 (main sync merge 7e8a3e2 + CLEANUP_ANSWERS refresh)
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D47** (after the Round-91 feature PASS at `3e48d3d`/`d334426`,
merge `4b95ba7`). Worktree `.worktrees/chore-d47`, branch `chore/d47`, based on current `main`
(`1fe4c88`, which contains the D47 merge record and opens cleanup-D47).
`automation/workflow/gate-root.sh --status` reports `Gate: D47`, `Lifecycle: cleanup-audit`,
`Branch: chore/d47`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d47`,
`Contains main: yes`, `Clean: yes`; `git merge-base --is-ancestor main HEAD` returns `rc=0` and
`git merge main` reports `Already up to date.` No source, test, benchmark, generated artefact,
thesis/DOCX, contract (`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_ANSWERS.md` or
`AUDIT_REPORT.md` file was edited.

**cleanup-audit Round 92 remediation (main sync).** The Round-92 audit returned FAIL solely because
`main` advanced from `1fe4c88` to `9955c29` (one-line `TASKS.md` lifecycle edit) after the cleaner
handoff, so `chore/d47` did not contain current `main`. Remediation is limited to syncing `main`
into the chore branch: merge commit `7e8a3e2` (`Merge branch 'main' into chore/d47 (conductor sync)`)
contains `9955c29`; `gate-root.sh --status` now reports `Contains main: yes` and `Clean: yes`. No
content defects were found by the audit, and no source, test, register, evidence, benchmark or
contract remediation was required beyond this sync and refreshing this evidence file.

The merged D47 diff (`4b95ba7^1..4b95ba7`, feature audited Round-91 PASS at `3e48d3d`/`d334426`)
implements narrator-authored plans and the D11/D15/CI riders: `TASK_CREATION` payload
validation/mapping and the per-agent narrator cap (`orchestrator/synthesizer.py`
`_task_creation_params`, `domain/day_clock.py` `NARRATOR_CREATED_BY`/`NARRATOR_MAX_OPEN`/
`is_open_narrator_task`, `domain/errors.py` `E_TASK_CAP_EXCEEDED`, `tasks.cypher` returning
`created_by`), the S2 tick barrier (`_StagedS2`, `run` stages / `commit_staged` commits at the
`TickEngine.run_tick` barrier with counted `barrier_skipped` and `_commit_system2_barrier`),
truthful `S2_CONTRACT_HINT`, summary `errors` merging `degraded_reasons` per-code max
(`benchmarks/harness/ab_external.py` `_summary_metrics`), CI `workflow_dispatch` + concurrency,
the D11 wording sites (`src/socius_engine/__init__.py`, architecture parts 2/3/4), new D47
unit/integration tests and updated D34/D38/X2 tests, re-stamped mock summaries and the recorded
`ab-armB-d47-base`/`ab-armB-d47` provider pair.

## Clarification / architect decisions

No source deletion or behavioural refactor was proposed or applied for this cleanup: the merged
D47 diff is clean under `ruff check`, `ruff format --check`, strict `mypy`, `rg`
symbol/placeholder inspection and source reading, with no dead imports, unused private helpers or
stale comments introduced. Two D47 source observations are ambiguous (one defensive guard, one
duplicated reader adapter) and are recorded as `candidate` rather than edited. An approval-queue
question was attempted (`node automation/workflow/approvals.mjs request --role cleaner --gate D47
--blocking ...`), but the sandbox denies writes under `.runtime/approvals/` (`EPERM` on
`.runtime/approvals/D47.jsonl`, the same environment limitation recorded in TD-043); no architect
answer is recorded, so both candidates are left untouched.

| Candidate | Decision | Rationale |
|---|---|---|
| Merged D47 diff (`4b95ba7`, feature `3e48d3d`/`d334426`) | **no cleanup deletion/refactor** | `ruff check` / `ruff format --check` and strict `mypy` clean; every new production symbol/constant (`has_staged`, `barrier_skipped`, `_strip_agent_handle`, `_task_key`, `is_open_narrator_task`, `NARRATOR_CREATED_BY`, `NARRATOR_MAX_OPEN`, `E_TASK_CAP_EXCEEDED`, `_summary_metrics`, `commit_staged`, `_StagedS2`, `_open_tasks_for_task_creation`, `_commit_system2_barrier`) is referenced or test-pinned. No dead imports, unused private helpers or stale comments found. |
| TD-053 `synthesizer.py:362-363` | **candidate — not deleted** | `if fresh is not None:` guards a `GraphRepository.ego_subgraph` result typed `-> GraphContext` (never `None`); unreachable-false defensive guard, same class as TD-051/TD-033/TD-037/TD-038. Approval queue write denied (`EPERM`), so the one-line deletion is deferred. |
| TD-054 `synthesizer.py:309-335` / `tick_engine.py:885-901` | **candidate — not deduplicated** | `open_tasks` reader adaptation (getattr/callable, `TypeError` retry without kwargs for legacy `agent_key`-only stubs, `rows is None` fallback) is duplicated between `MemorySynthesizer._open_tasks_for_task_creation` and `TickEngine._planner_task_rows` with divergent error sinks; a shared helper is a cross-module refactor (same rationale as TD-040/TD-052). Approval queue write denied (`EPERM`), so deferred. |
| TD-039 `synthesizer.py:239` | **done — resolved by merged D47** | D47-T2 replaced the stale “never a direct write” comment above `AgentDecision` with the barrier-staging wording at `synthesizer.py:288-289`; `rg -n 'never a direct write' src` hits only the unrelated ambient/world comment at `tick_engine.py:339`. No cleanup edit needed. |
| TD-031, TD-035, TD-038, TD-040, TD-041, TD-042, TD-048, TD-051 | **line references refreshed only** | D47 shifted `synthesizer.py` (`_commit_outcome` guard `:336-337` → `:453-454`, `validated_actions_for` final fallback `:421` → `:614`, delta/reason helpers `:348-385` → `:470-509`), `tick_engine.py` (`event_id=uuid4()` `:244` → `:251`, `_OPEN_TASK_STATUSES` use `:865` → `:891`, `_ambient_beat` guard `:530-532` → `:557-558`), `day_clock.py` (`_OPEN_TASK_STATUSES` `:44,254` → `:51,267`) and `tests/integration/test_d39_character.py` (`repo` local/assert `:196,311` → `:199,314`, T1 section `:175,178` → `:178,181`); statuses stand. |
| TD-005, TD-008, TD-009, TD-010, TD-014, TD-015, TD-016, TD-022, TD-030, TD-032, TD-033, TD-034, TD-036, TD-037, TD-043, TD-044, TD-045, TD-046, TD-047, TD-049, TD-050, TD-052 | **unchanged** | Prior decisions stand; none is touched by D47 or by this cleanup. |

## Removed / changed

- `docs/engineering/TECH_DEBT.md`: marked TD-039 **done** (resolved by merged D47); added TD-053
  (unreachable-false `fresh is not None` guard in `synthesizer.commit_staged`) and TD-054
  (duplicated `open_tasks` reader adaptation between `synthesizer.py` and `tick_engine.py`), both
  `candidate`; refreshed TD-031, TD-035, TD-038, TD-040, TD-041, TD-042, TD-048 and TD-051 line
  references for D47-shifted lines; appended the cleanup-D47 deterministic review record.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the stale cleanup-D46 handoff with this
  cleanup-D47 review and READY evidence.
- **No source, test, benchmark, generated artefact, thesis/DOCX, contract, `README.md` or audit
  file changed.** The cleanup delta is docs-only (`TECH_DEBT.md`, `CLEANUP_ANSWERS.md`).

## Why safe

The cleanup is register/evidence-only: it changes no executable code, tests, Cypher query, schema,
public API, dependency, benchmark artefact, thesis source or DOCX. It cannot change runtime
behaviour or benchmark numbers; the mock stamp
`6c26b1190d3da20209e8f25eb287d8f8153e1ecd` remains valid (`make audit` reports both bench rows as
`INFO ... only docs/artefacts changed since`) and no re-stamp or waiver is needed. TD-053/TD-054
record non-blocking maintenance candidates without touching `src/` or `tests/`.

## Tests / audit

Run in `.worktrees/chore-d47` on the synced cleanup tree (`main` `9955c29` + merge `7e8a3e2`),
re-run after the Round-92 main-sync remediation. `.venv/bin` provides Python 3.11, ruff and mypy.

| Command | Output |
|---|---|
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `214 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/d47-remediate-mypy .venv/bin/mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference` | `Success: no issues found in 50 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `963 passed in 3.34s` (`rc=0`) |
| `make audit` | `audit: 0 fail, 1 warn, 8 info` (`rc=0`); WARN is the documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO bench stamped 6c26b1190d3da20209e8f25eb287d8f8153e1ecd; only docs/artefacts changed since ...` |
| `automation/workflow/preflight.sh` (from repo root) | `preflight: 0 fail, 1 warn` (`rc=0`); worktree contains main, workflow files match main, audit `0 fail (8 info)`, no pending approvals for D47 |
| `git diff --check` | clean (`rc=0`) |

Environment notes: `vulture`, `deptry` and `pip-audit` are not installed in `.venv` or globally, so
they were not run; `rg`, AST/source inspection and reading of the merged D47 diff found no dead
imports, unused new helpers or stale comments beyond TD-053/TD-054. No Python code changed, so
integration/concurrency were not re-run; the Round-91 feature audit already ran the same tree's
`138 passed` integration+concurrency suite green against real Neo4j 5.26 and CI remains verifier.
`make audit` is `0 fail` with only the documented DOCX checkout-mtime WARN.

## Remaining candidates

- TD-005 — `tick_engine.py:223` `run_tick(..., deadline_ms)` (rejected: documented interface,
  parked work).
- TD-008 — `pytest` advisory, dev-only; needs a dependency gate.
- TD-009 — `TraceWriter` not closed on the error path in `benchmarks/harness/ab_external.py::_run`.
- TD-010 — DOCX freshness WARN is an mtime check-design limitation (not a repo finding).
- TD-014 — `ScriptedAdapter.world_fixture_payload` (`scripted.py:265-270`) still has no production
  caller/stale docstring; keep pending architect decision.
- TD-015 — `ScriptedAdapter._seed` / `_event_cursor` (`scripted.py:158,161,167,169`) write-only;
  keep pending architect decision.
- TD-016 — `vulture` interface noise (protocol methods, `warmup`, Pydantic `model_config`,
  `generate(**kwargs)`); rejected, no change.
- TD-022 — `gate-watch.ts:178` always-true `action !== "wait"` condition; candidate, left unchanged
  pending architect decision.
- TD-030 — `gatekeeper.py:220-221` `_current_location` docstring parenthetical incomplete after
  D30's `_give_recipient` call; candidate, left unchanged pending a code gate.
- TD-031 — `synthesizer.py:453-454` unreachable guard in private `_commit_outcome`; candidate, left
  unchanged (behaviour-preserving dead-branch deletion needs approval or next code gate).
- TD-032 — `tests/unit/test_d41_decision_contract.py:1-13` module header lists only A1–A4, omits the
  T7/A8 sections in the same file; candidate, test-docstring-only edit deferred.
- TD-033 — `gatekeeper.py:215-217` final `TurnRejected(E_UNSUPPORTED_KIND)` fallback in
  `_base_actions` is unreachable for validated decisions; candidate, source/type change deferred to
  a future code gate.
- TD-034 — `context_builder.py:205-211` `_authorised` now test-only (`test_context_builder.py:351`);
  candidate, source/test change deferred.
- TD-035 — `turn.py:527` / `tick_engine.py:251` observation key uses random UUID for same-tick
  tie-break; candidate, behavioural prompt-ordering fix deferred.
- TD-036 — `context_builder.py:233-235` missing-`learned_tick` default differs from Cypher;
  candidate, code-gate decision deferred.
- TD-037 — `validators.py:65-70` unreachable secondary kind guard in `memory_proposal_rejection`;
  candidate, left unchanged pending architect decision or code gate.
- TD-038 — `synthesizer.py:614` unreachable final `E_UNSUPPORTED_KIND` fallback in
  `validated_actions_for`; candidate, source/type change deferred to a future code/type gate.
- TD-040 — `synthesizer.py:470-509` / `writer.py:248-277` duplicated relationship-delta validation;
  candidate, intentional two-layer R7 hardening, no refactor applied.
- TD-041 — `tests/integration/test_d39_character.py:199,314` unused `repo` local + tautological
  assert in the T2 test; candidate, test-only cleanup deferred.
- TD-042 — `tests/integration/test_d39_character.py:1-7` test-module header omits the T1 test later
  in the same file; candidate, test-docstring-only edit deferred.
- TD-043 — `graph/repository.py:204-215` + `read/neighbours_s2.cypher` dead reader; candidate,
  public method + registered query, deletion deferred.
- TD-044 — inline Cypher in `migrations.py`, `maintenance.py`, `seed.py`,
  `orchestrator/conflict_suite.py`; candidate, documented D37 exceptions for a future code gate.
- TD-045 — `gatekeeper.py:94,105-112` `to_validated_actions(..., dropped=None)` silently discards
  drop-eligible proposals when no sink is supplied; candidate, API/behaviour decision deferred.
- TD-046 — `validators.py:44-77,324-336` stale `E_PREDICATE_NOT_ALLOWED` repair-hint wording /
  unused hint data on the D43 drop path; candidate, source-string/API refinement deferred.
- TD-047 — `writer.py:458` unused `"task_id"` optional binding in `_params`; candidate, source
  deletion deferred to explicit approval or next code gate.
- TD-048 — `tick_engine.py:82,891` / `day_clock.py:51,267` misleading same-name
  `_OPEN_TASK_STATUSES` constants; candidate, source rename deferred.
- TD-049 — `activation.py:231-239` unnamed `0.3` need-gate / `0.1` reason-threshold literals;
  candidate, source-only constant extraction deferred to the next code gate.
- TD-050 — `tests/integration/test_d46_ambient.py:141,154` unused `_repo2` binding + weak
  `repo.world_state()` assert; candidate, test-only cleanup deferred.
- TD-051 — `tick_engine.py:557-558` unreachable `gatekeeper is None` guard in `_ambient_beat`;
  candidate, source-only deletion deferred to a future code/type gate or explicit approval.
- TD-052 — `ontology.py:189-204` / `writer.py:307-333` duplicated `AmbientBeat` / writer validation
  that can drift; candidate, shared helper is a refactor for a future code gate.
- TD-053 — `synthesizer.py:362-363` unreachable-false `if fresh is not None` guard in
  `commit_staged`; candidate, source-only deletion deferred (approval-queue write denied `EPERM`).
- TD-054 — `synthesizer.py:309-335` / `tick_engine.py:885-901` duplicated `open_tasks` reader
  adaptation; candidate, shared helper is a cross-module refactor deferred (queue write denied
  `EPERM`).

## Handoff

CLEANUP READY — benchmark-neutral docs-only cleanup on `chore/d47` synced with current `main`
(`9955c29`) via merge `7e8a3e2`; cleanup content commit `fbb4486931a356f92982583b14b9a7484bb15f88`.
Round-92 FAIL blocker (branch did not contain `main`) is resolved; `gate-root.sh --status` reports
`Contains main: yes`, `Clean: yes` and `gate-root.sh --require-clean --require-main` exits `0`.
Remediation commit `2cddeb9cc78d2cf89499c2e9bbfdf396a062f3f6` refreshes this evidence; a final
metadata commit records that SHA.
No deletion or behavioural refactor was applied; no source/test/benchmark file changed. TD-039 is
**done** via merged D47; TD-053 and TD-054 are recorded as `candidate` (approval-queue write was
denied with `EPERM`, no architect answer recorded); TD-031/TD-035/TD-038/TD-040/TD-041/TD-042/
TD-048/TD-051 line references were refreshed; all other TD statuses are unchanged. No waiver or
re-stamp is needed. Auditor can proceed with `/audit-cleanup`.
