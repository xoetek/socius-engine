# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D37
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d37
Branch: chore/d37
Branch base: 61118dc (D37 merge 9ba5de9 + merge record; current main)
Cleanup commit: ac76eda10e8116b11509fb6e1d63ad9bfd571de5
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D37** (after the Round-81 feature PASS at `6fb0c7a`, implementation
`d7c4671`, merge `9ba5de9`). Worktree `.worktrees/chore-d37`, branch `chore/d37`, based on current
`main` (`61118dc`, which carries the D37 merge record and opens cleanup-D37).
`automation/workflow/gate-root.sh --status` reports `Gate: D37`, `Lifecycle: cleanup`,
`Branch: chore/d37`, `Worktree: .worktrees/chore-d37`, `Contains main: yes`, `Clean: yes`;
`git merge-base --is-ancestor main HEAD` returns `rc=0` and `git merge main` reports
`Already up to date.` No source, test, benchmark, generated artefact, thesis/DOCX, contract
(`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_ANSWERS.md` or `AUDIT_REPORT.md` file was edited.

The merged D37 diff (`9ba5de9^1..9ba5de9`, feature audited Round 81 PASS at `6fb0c7a`,
implementation `d7c4671`) ships product-CLI parity, batching, loadable `gen-world`, benchmark
honesty, the D25 generator-label fix, test-gap closure and query parity: `--batch-size` and
`--scenario demo|scale|<path>` wired through `BatchCoordinator` (`cli/commands/run.py`,
`cli/commands/common.py`, `AgentMockInference`), aliased `gen-world` JSON with adapter-side fixture
support (`cli/commands/gen_world.py`, `simulation/scripted.py`), honest `bench` (`_dirty`
results/traces-only exclusion, full scenario plan, fixture-derived agents, real
`ConsistencyChecker`, settings budget, `system2.enabled=false` disclosure, model label), the D25
`measurement-v2.json` generator label fix, CLI/telemetry/migration/invariant test additions, and
static Cypher templates for `graph/repository.py` and `graph/writer.py`, plus re-stamped mock
summary artefacts.

## Clarification / architect decisions

No cleanup deletion or behavioural refactor was applied. Deterministic review found no dead
imports, unused new helpers or stale comments introduced by the merged D37 source; all new D37
symbols (`_build_plan`, `_agents_from_fixture`, `_model_label`, `_system2_block`, `_summary_row`,
`_csv_cell`, `AgentMockInference`, the four `scripted.py` fixture helpers, and the new
`read/*.cypher` / `write/*.cypher` templates) are referenced, and `ruff`/format/strict `mypy` are
clean.

`GraphRepository.neighbours_s2` was handed to `TECH_DEBT.md` by D37 (T5/T6) and is a public
repository method coupled to a registered query and `tests/unit/test_queries.py:22`, so deleting it
was not a safe unilateral cleanup edit. Cleanup-D37 attempted the required approval-queue question
(`node automation/workflow/approvals.mjs request --role cleaner --blocking ...`), but the sandbox
denied the queue write (`EPERM: operation not permitted`, `.runtime/approvals/D37.jsonl`). Per the
cleaner rules, the candidate is left `candidate` and not deleted or refactored; no source edit was
made.

| Candidate | Decision | Rationale |
|---|---|---|
| Merged D37 diff (`9ba5de9`, feature `d7c4671`) | **no cleanup deletion/refactor** | `ruff check` / `ruff format --check` and strict `mypy` clean; `rg`/AST inspection confirms every new helper, symbol and Cypher template is referenced and no dead import or stale comment was introduced. |
| TD-043 `repository.py:194-205` `neighbours_s2` + `read/neighbours_s2.cypher` | **candidate — not deleted** | Public repository method + registered query/test coupling; D37 contract left deletion to a later decision, and the approval-queue write is sandbox-blocked (`EPERM`); defer to a future code gate or explicit architect decision. |
| TD-044 inline Cypher in `migrations.py`, `maintenance.py`, `seed.py`, `orchestrator/conflict_suite.py` | **candidate — not migrated** | D37 Q6 explicitly documents these four modules as exceptions; moving them is a future code gate, not a docs-only cleanup edit. |
| TD-017 `scripted.py:121` event-tick unpack bug | **done** | Fixed by merged D37: `scripted.py:198` now unpacks `_t, actor, summary` and `tests/unit/test_scripted_adapter.py::test_scripted_events_fire_on_their_tick` calls `get_observations(10)` and asserts the event percept; strict mypy clean. |
| TD-014 `scripted.py:265-270`, TD-015 `scripted.py:158,161,167,169`, TD-040 `writer.py:236-265` | **refreshed only** | D37 shifted these lines and added one test call to `world_fixture_payload`; prior statuses/decisions stand. |
| TD-005/TD-008/TD-009/TD-010/TD-011/TD-016/TD-022/TD-030/TD-031/TD-032/TD-033/TD-034/TD-035/TD-036/TD-037/TD-038/TD-039/TD-041/TD-042 | **unchanged** | Prior decisions stand; none is touched by D37 or by this cleanup. |

## Removed / changed

- `docs/engineering/TECH_DEBT.md`: added TD-043 (`neighbours_s2` dead reader + query, `candidate`)
  and TD-044 (documented inline-Cypher exceptions in `migrations.py`, `maintenance.py`, `seed.py`,
  `orchestrator/conflict_suite.py`, `candidate`); marked TD-017 **done** via merged D37; refreshed
  TD-014 (`scripted.py:265-270`, note D37 test call), TD-015 (`scripted.py:158,161,167,169`) and
  TD-040 (`writer.py:236-265`) for D37-shifted line numbers; appended the cleanup-D37 deterministic
  review record.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the cleanup-D39 handoff with this cleanup-D37
  review and READY evidence.
- **No source, test, benchmark, generated artefact, thesis/DOCX, contract, `README.md` or audit
  file changed.** The cleanup delta is docs-only (`TECH_DEBT.md`, `CLEANUP_ANSWERS.md`).

## Why safe

The cleanup is register/evidence-only: it changes no executable code, tests, Cypher query, schema,
public API, dependency, benchmark artefact, thesis source or DOCX. It cannot change runtime
behaviour or benchmark numbers; the mock stamp
`d7c4671223906c478c2f4f3c8216e1ae9c1bcbc6` remains valid (`make audit` reports both bench rows as
`INFO ... only docs/artefacts changed since`) and no re-stamp or waiver is needed. TD-043/TD-044
record non-blocking candidates without touching `src/` or `tests/`.

## Tests / audit

Run in `.worktrees/chore-d37` on the D37 merge base (`61118dc`, `main`). `.venv/bin` provides
Python 3.11.17, ruff, mypy and pytest.

| Command | Output |
|---|---|
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `195 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/d37-clean-mypy .venv/bin/mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference` | `Success: no issues found in 49 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `671 passed in 3.97s` (`rc=0`; D25 test now green, no failures/skips) |
| `make audit` | `audit: 0 fail, 1 warn, 8 info` (`rc=0`); WARN is the documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO bench stamped d7c4671223906c478c2f4f3c8216e1ae9c1bcbc6; only docs/artefacts changed since ...` |

Environment notes: `vulture`, `deptry` and `pip-audit` are not installed in `.venv`, so they were
not run; `rg` and AST/source inspection of the merged D37 diff found no dead imports, unused new
helpers or stale comments beyond the recorded candidates. No Python code changed, so
integration/concurrency were not re-run; the Round-81 feature audit already ran the same tree's
integration/concurrency suite green against real Neo4j 5.26 (`112 passed`) and CI remains verifier.
`make audit` is `0 fail` with only the documented DOCX checkout-mtime WARN.

## Remaining candidates

- TD-005 — `tick_engine.py:121` `run_tick(..., deadline_ms)` (rejected: documented interface, parked
  work).
- TD-008 — `pytest` advisory, dev-only; needs a dependency gate.
- TD-009 — `TraceWriter` not closed on the error path in `bench/ab_external.py::_run`.
- TD-010 — DOCX freshness WARN is an mtime check-design limitation (not a repo finding).
- TD-011 — P1-5 repeat-dialogue gate (`_repeated_dialogue`, `E_REPEATED_DIALOGUE`) is unwired; needs a
  feature gate.
- TD-014 — `ScriptedAdapter.world_fixture_payload` (`scripted.py:265-270`) still has no production
  caller/stale docstring; keep pending architect decision.
- TD-015 — `ScriptedAdapter._seed` / `_event_cursor` (`scripted.py:158,161,167,169`) write-only;
  keep pending architect decision.
- TD-016 — `vulture` interface noise (protocol methods, `warmup`, Pydantic `model_config`,
  `generate(**kwargs)`); rejected, no change.
- TD-022 — `gate-watch.ts:178` always-true `action !== "wait"` condition; candidate, left unchanged
  pending architect decision.
- TD-030 — `gatekeeper.py:207-208` `_current_location` docstring parenthetical incomplete after D30's
  `_give_recipient` call; candidate, left unchanged pending a code gate.
- TD-031 — `synthesizer.py:336-337` unreachable guard in private `_commit_outcome`; candidate, left
  unchanged (behaviour-preserving dead-branch deletion needs approval or next code gate).
- TD-032 — `tests/unit/test_d41_decision_contract.py:1-13` module header lists only A1–A4, omits the
  T7/A8 sections in the same file; candidate, test-docstring-only edit deferred.
- TD-033 — `gatekeeper.py:202-204` final `TurnRejected(E_UNSUPPORTED_KIND)` fallback is unreachable
  for validated decisions; candidate, source/type change deferred to a future code gate.
- TD-034 — `context_builder.py:192-198` `_authorised` now test-only after D36; candidate, source/test
  change deferred.
- TD-035 — `turn.py:527` / `tick_engine.py:142` observation key uses random UUID for same-tick
  tie-break; candidate, behavioural prompt-ordering fix deferred.
- TD-036 — `context_builder.py:220-222` missing-`learned_tick` default differs from Cypher;
  candidate, code-gate decision deferred.
- TD-037 — `validators.py:64-69` unreachable secondary kind guard in `memory_proposal_rejection`;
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
  public method + registered query, deletion deferred (approval queue write blocked by sandbox).
- TD-044 — inline Cypher in `migrations.py`, `maintenance.py`, `seed.py`,
  `orchestrator/conflict_suite.py`; candidate, documented D37 exceptions for a future code gate.

## Handoff

CLEANUP READY — benchmark-neutral docs-only cleanup on `main` (`61118dc`; branch `chore/d37`),
cleanup commit `ac76eda10e8116b11509fb6e1d63ad9bfd571de5`.
No deletion or behavioural refactor was applied; no source/test/benchmark file changed. TD-043 and
TD-044 are recorded as `candidate`; TD-017 is `done` via merged D37; TD-014/TD-015/TD-040 were
refreshed to D37-shifted line numbers; all other TD statuses are unchanged. No waiver or re-stamp is
needed. Auditor can proceed with `/audit-cleanup`.
