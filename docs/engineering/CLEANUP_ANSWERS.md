# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D43
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d43
Branch: chore/d43
Branch base: 8016eaf (D43 merge 6c1faee + merge record 420bd64 + main update; current main)
Cleanup commit: 8c45e2f3b7008dd36e8ba8a83eeeebd3effd00d5
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D43** (after the Round-83 feature PASS at `97c32b5`/`b8bae56`,
implementation `6d4ac90`, merge `6c1faee`). Worktree `.worktrees/chore-d43`, branch `chore/d43`,
based on current `main` (`8016eaf`, which contains the D43 merge record `420bd64` and opens
cleanup-D43). `automation/workflow/gate-root.sh --status` reports `Gate: D43`,
`Lifecycle: cleanup`, `Branch: chore/d43`, `Worktree: .worktrees/chore-d43`,
`Contains main: yes`, `Clean: yes`; `git merge-base --is-ancestor main HEAD` returns `rc=0` and
`git merge main` reports `Already up to date.` No source, test, benchmark, generated artefact,
thesis/DOCX, contract (`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_ANSWERS.md` or
`AUDIT_REPORT.md` file was edited.

The merged D43 diff (`6c1faee^1..6c1faee`, feature audited Round-83 PASS at `97c32b5`/`b8bae56`,
implementation `6d4ac90`) makes invalid `memory_proposals` drop+record at mapping time
(`orchestrator/validators.py`, `orchestrator/gatekeeper.py`), keeps `TRUTH_FACT` a whole-turn
`E_TRUTH_FACT_FORBIDDEN` refusal, makes `MemoryProposal.predicate` a permissive `NonEmpty` schema
field whose description names `KNOWS_ABOUT` as the only writable predicate (`domain/actions.py`),
adds digest-neutral `dropped_proposals`/`dropped_proposal_reasons` telemetry (`domain/decision.py`,
`orchestrator/turn.py`), completes the commit-time `TurnRejected` report (`rejected_attempts`,
`events_kept`/`events_dropped`, `transport_cause`), rewrites the D35 memory tests, adds
`tests/unit/test_d43_memory_proposals.py`, re-stamps the mock summaries and records the
`ab-armB-d43-base`/`ab-armB-d43` provider pair.

## Clarification / architect decisions

No source deletion or behavioural refactor was proposed for this cleanup: the merged D43 diff is
clean under `ruff check`, `ruff format --check`, strict `mypy`, `rg` symbol inspection and source
reading, with no dead imports, unused new helpers or stale comments introduced. Existing candidates
whose prior decisions stand were not re-opened, and the two new D43-adjacent observations are
recorded as `candidate` rather than edited (the approval queue was not required because no
delete/refactor action was requested).

| Candidate | Decision | Rationale |
|---|---|---|
| Merged D43 diff (`6c1faee`, feature `6d4ac90`) | **no cleanup deletion/refactor** | `ruff check` / `ruff format --check` and strict `mypy` clean; every new symbol (`dropped_proposals`, `dropped_proposal_reasons`, `last_transport_cause`, `dropped` sink) is referenced or test-pinned; no dead import/helper or stale comment introduced. |
| TD-011 repeat-dialogue gate (`_repeated_dialogue` / `_last_said`) | **done** | The register said it was unwired, but merged D20 (`dd95c2e`, ancestor of `main`) wired it at `turn.py:1000-1013`; `E_REPEATED_DIALOGUE` is produced and `repetitions_blocked` incremented, covered by `tests/unit/test_d20_repair.py:403-426`. Cleanup-D43 verified the live call with `rg`. |
| TD-045 `to_validated_actions(..., dropped=None)` optional sink | **candidate — not changed** | `to_validated_actions` silently discards drop-eligible proposals when no sink is supplied; only `TransactionGatekeeper.commit_turn` passes one. Changing the signature/default is an API/behaviour decision for a code gate. |
| TD-046 stale `E_PREDICATE_NOT_ALLOWED` repair-hint wording / return shape | **candidate — not changed** | D43 made non-`TRUTH_FACT` proposals drop-eligible, but the hint still says other predicates "are refused", and the `(code, pointer, hint)` tuple is only used for its `code` on the drop path. Source-string/API refinement belongs in a code gate. |
| TD-030, TD-033, TD-034, TD-037 line references | **refreshed only** | Current lines differ (`gatekeeper.py:220-221`, `gatekeeper.py:215-217`, `tests/unit/test_context_builder.py:278`, `validators.py:65-70`); prior statuses and decisions stand. |
| TD-005/TD-008/TD-009/TD-010/TD-014/TD-015/TD-016/TD-022/TD-031/TD-032/TD-035/TD-036/TD-038/TD-039/TD-040/TD-041/TD-042/TD-043/TD-044 | **unchanged** | Prior decisions stand; none is touched by D43 or by this cleanup. |

## Removed / changed

- `docs/engineering/TECH_DEBT.md`: added TD-045 (optional `dropped` sink in
  `to_validated_actions`) and TD-046 (stale `E_PREDICATE_NOT_ALLOWED` repair-hint wording /
  helper return shape), both `candidate`; marked TD-011 **done** via merged D20 (`dd95c2e`);
  refreshed TD-030, TD-033, TD-034 and TD-037 line references and TD-037 D43-audit evidence;
  appended the cleanup-D43 deterministic review record.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the stale cleanup-D37 handoff with this
  cleanup-D43 review and READY evidence.
- **No source, test, benchmark, generated artefact, thesis/DOCX, contract, `README.md` or audit
  file changed.** The cleanup delta is docs-only (`TECH_DEBT.md`, `CLEANUP_ANSWERS.md`).

## Why safe

The cleanup is register/evidence-only: it changes no executable code, tests, Cypher query, schema,
public API, dependency, benchmark artefact, thesis source or DOCX. It cannot change runtime
behaviour or benchmark numbers; the mock stamp
`6d4ac9058c24714d005164bcfd6d58505958753c` remains valid (`make audit` reports both bench rows as
`INFO ... only docs/artefacts changed since`) and no re-stamp or waiver is needed. TD-045/TD-046
record non-blocking candidates without touching `src/` or `tests/`.

## Tests / audit

Run in `.worktrees/chore-d43` on the D43 merge base (`8016eaf`, `main`). `.venv/bin` provides
Python 3.11.17, ruff, mypy and pytest.

| Command | Output |
|---|---|
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `196 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/d43-clean-mypy .venv/bin/mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference` | `Success: no issues found in 49 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `680 passed in 4.24s` (`rc=0`) |
| `make audit` | `audit: 0 fail, 1 warn, 8 info` (`rc=0`); WARN is the documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO bench stamped 6d4ac9058c24714d005164bcfd6d58505958753c; only docs/artefacts changed since ...` |
| `git -c core.whitespace=cr-at-eol diff --check 6c1faee^1 6c1faee` | clean (`rc=0`; the CSV files keep the repository's existing CRLF convention) |

Environment notes: `vulture`, `deptry` and `pip-audit` are not installed in `.venv`, so they were
not run; `rg`, `git log`/`git blame` and source inspection of the merged D43 diff found no dead
imports, unused new helpers or stale comments beyond the recorded candidates. No Python code
changed, so integration/concurrency were not re-run; the Round-83 feature audit already ran the
same tree's `112 passed` integration+concurrency suite green against real Neo4j 5.26 and CI remains
verifier. `make audit` is `0 fail` with only the documented DOCX checkout-mtime WARN.

## Remaining candidates

- TD-005 — `tick_engine.py:121` `run_tick(..., deadline_ms)` (rejected: documented interface, parked
  work).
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
- TD-031 — `synthesizer.py:336-337` unreachable guard in private `_commit_outcome`; candidate, left
  unchanged (behaviour-preserving dead-branch deletion needs approval or next code gate).
- TD-032 — `tests/unit/test_d41_decision_contract.py:1-13` module header lists only A1–A4, omits the
  T7/A8 sections in the same file; candidate, test-docstring-only edit deferred.
- TD-033 — `gatekeeper.py:215-217` final `TurnRejected(E_UNSUPPORTED_KIND)` fallback in
  `_base_actions` is unreachable for validated decisions; candidate, source/type change deferred to
  a future code gate.
- TD-034 — `context_builder.py:192-198` `_authorised` now test-only after D36; candidate,
  source/test change deferred.
- TD-035 — `turn.py:527` / `tick_engine.py:142` observation key uses random UUID for same-tick
  tie-break; candidate, behavioural prompt-ordering fix deferred.
- TD-036 — `context_builder.py:220-222` missing-`learned_tick` default differs from Cypher;
  candidate, code-gate decision deferred.
- TD-037 — `validators.py:65-70` unreachable secondary kind guard in `memory_proposal_rejection`;
  candidate, left unchanged pending architect decision or code gate.
- TD-038 — `synthesizer.py:421` unreachable final `E_UNSUPPORTED_KIND` fallback in
  `validated_actions_for`; candidate, source/type change deferred to a future code/type gate.
- TD-039 — `synthesizer.py:239` slightly stale S2 commit comment after D38 kind dispatch; candidate,
  comment-only `src/` edit deferred to the next code gate.
- TD-040 — `synthesizer.py:348-385` / `writer.py:236-265` duplicated relationship-delta validation;
  candidate, intentional two-layer R7 hardening, no refactor applied.
- TD-041 — `tests/integration/test_d39_character.py:196,286` unused `repo` local + tautological
  assert in the T2 test; candidate, test-only cleanup deferred.
- TD-042 — `tests/integration/test_d39_character.py:1-7` test-module header omits the T1 test later
  in the same file; candidate, test-docstring-only edit deferred.
- TD-043 — `graph/repository.py:194-205` + `read/neighbours_s2.cypher` dead reader; candidate,
  public method + registered query, deletion deferred.
- TD-044 — inline Cypher in `migrations.py`, `maintenance.py`, `seed.py`,
  `orchestrator/conflict_suite.py`; candidate, documented D37 exceptions for a future code gate.
- TD-045 — `gatekeeper.py:94,105-112` `to_validated_actions(..., dropped=None)` silently discards
  drop-eligible proposals when no sink is supplied; candidate, API/behaviour decision deferred.
- TD-046 — `validators.py:44-77,324-336` stale `E_PREDICATE_NOT_ALLOWED` repair-hint wording /
  unused hint data on the D43 drop path; candidate, source-string/API refinement deferred.

## Handoff

CLEANUP READY — benchmark-neutral docs-only cleanup on `main` (`8016eaf`; branch `chore/d43`),
cleanup commit `8c45e2f3b7008dd36e8ba8a83eeeebd3effd00d5`.
No deletion or behavioural refactor was applied; no source/test/benchmark file changed. TD-011 is
`done` via merged D20; TD-045 and TD-046 are recorded as `candidate`; TD-030/TD-033/TD-034/TD-037
line references were refreshed; all other TD statuses are unchanged. No waiver or re-stamp is
needed. Auditor can proceed with `/audit-cleanup`.
