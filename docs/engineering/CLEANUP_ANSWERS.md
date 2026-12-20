# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D39
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d39
Branch: chore/d39
Branch base: 7039ff7 (D39 merge 692998b + merge record; current main)
Cleanup commit: 50045f1b67b66b5c9288477bd349623b13291c64
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D39** (after the Round-79 feature PASS at `cfb003c`, implementation
`6c8de06`, merge `692998b`). Worktree `.worktrees/chore-d39`, branch `chore/d39`, based on current
`main` (`7039ff7`, which carries the D39 merge record and opens cleanup-D39).
`automation/workflow/gate-root.sh --status` reports `Gate: D39`, `Lifecycle: cleanup`,
`Branch: chore/d39`, `Worktree: .worktrees/chore-d39`, `Contains main: yes`, `Clean: yes`;
`git merge-base --is-ancestor main HEAD` returns `rc=0` and `git merge main` reports
`Already up to date.` No source, test, benchmark, generated artefact, thesis/DOCX, contract
(`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_ANSWERS.md` or `AUDIT_REPORT.md` file was edited.

The merged D39 diff (`692998b^1..692998b`, feature audited Round 79 PASS at `cfb003c`,
implementation `6c8de06`) implements traits in the S1 prompt and deterministic character dynamics:
the pure zero-I/O `character_tick` model (`domain/character.py`), the `T14_character_tick` Cypher
template with writer template/version-guard/typed-param routing (`domain/writes.py`,
`graph/writer.py`), comma-joined `traits=` rendering in the AGENT prompt line after `gold=`
(`context_builder.py`), engine-initiated once-per-tick character commits for all ACTIVE and ASLEEP
agents through the gatekeeper with its own namespace/lease and no direct write (`tick_engine.py`),
four new test modules plus updated integration expectations, and four re-stamped mock summary
artefacts.

## Clarification / architect decisions

No ambiguous deletion or behavioural refactor was proposed, so no blocking approval-queue question
was raised. Deterministic review found no dead imports, unused new helpers or stale comments
introduced by the merged D39 source: `ruff check` / `ruff format --check` and strict `mypy` are
clean, and `rg`/AST inspection confirms every new symbol (`character_tick`, `_round4`, the
`CHARACTER_*` constants, `_character_updates`, `_character_gatekeeper`, `_character_tick_params`,
`character_errors`) is referenced and every new test helper is used. Two new test-only non-blocking
findings are recorded as `candidate` rather than edited, and two existing candidate/rejected row
line references were refreshed for D39-shifted `tick_engine.py` lines.

| Candidate | Decision | Rationale |
|---|---|---|
| Merged D39 diff (`692998b`, feature `6c8de06`) | **no cleanup deletion/refactor** | `ruff check` / `ruff format --check` and strict `mypy` clean; `rg`/source inspection confirms every new helper/constant is referenced and no dead import or stale comment was introduced. |
| TD-041 `tests/integration/test_d39_character.py:196,286` unused `repo` local + tautological `assert repo is not None` | **candidate — not changed** | Test-only dead local/assert with no behavioural effect; editing a test file in an otherwise docs-only cleanup is deferred to the next code gate or explicit cleanup approval (same treatment as TD-032). |
| TD-042 `tests/integration/test_d39_character.py:1-7` incomplete module header | **candidate — not changed** | Header lists T2–T4 and omits the T1 seeded-prompt test at `:178`; the inline section comment at `:175` names T1, so it is incomplete rather than false; test-docstring-only edit deferred (same treatment as TD-032). |
| TD-005 `tick_engine.py:72` → `:121`; TD-035 `tick_engine.py:115` → `:142` | **refreshed only** | D39 added imports/character code near the top of `tick_engine.py`, shifting `run_tick` and the injected-observation `uuid4()`; prior decisions/statuses stand. |
| TD-008/TD-009/TD-010/TD-011/TD-014/TD-015/TD-016/TD-017/TD-022/TD-030/TD-031/TD-032/TD-033/TD-034/TD-036/TD-037/TD-038/TD-039/TD-040 | **unchanged** | Prior decisions stand; none is touched by D39 or by this cleanup. |

## Removed / changed

- `docs/engineering/TECH_DEBT.md`: added TD-041 (`tests/integration/test_d39_character.py` unused
  `repo` local/tautological assert, `candidate`) and TD-042 (incomplete D39 integration test-module
  header, `candidate`); refreshed TD-005 (`tick_engine.py:121`, rejected status unchanged) and
  TD-035 (`tick_engine.py:142`, candidate status unchanged) for D39-shifted line numbers; appended
  the cleanup-D39 deterministic review record.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the cleanup-D38 handoff with this cleanup-D39
  review and READY evidence.
- **No source, test, benchmark, generated artefact, thesis/DOCX, contract, `README.md` or audit
  file changed.** The cleanup delta is docs-only (`TECH_DEBT.md`, `CLEANUP_ANSWERS.md`).

## Why safe

The cleanup is register/evidence-only: it changes no executable code, tests, Cypher query, schema,
public API, dependency, benchmark artefact, thesis source or DOCX. It cannot change runtime
behaviour or benchmark numbers; the mock stamp `6c8de063c685232bc458215fc68ad57a401f94a4` remains
valid (`make audit` reports both bench rows as
`INFO ... only docs/artefacts changed since`) and no re-stamp or waiver is needed. TD-041/TD-042
record non-blocking test-only findings without touching `src/` or `tests/`.

## Tests / audit

Run in `.worktrees/chore-d39` on the D39 merge base (`7039ff7`, `main`). `.venv/bin` provides
Python 3.11.17, ruff, mypy and pytest.

| Command | Output |
|---|---|
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `189 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/d39-clean-mypy .venv/bin/mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference` | `Success: no issues found in 49 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit/test_d39_character.py tests/unit/test_d39_storage.py tests/unit/test_d39_tick.py tests/unit/test_context_builder.py tests/unit/test_queries.py -o addopts="" -q -p no:cacheprovider` | `86 passed` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `1 failed, 614 passed`; sole failure is the pre-existing D25 `test_tracked_table_is_reproducible_and_labels_indistinguishable` generator-string mismatch (`bench/measurement_v2.py` vs `benchmarks/harness/measurement_v2.py`), reproduced identically on `main`/D39 audit (Round 79) |
| `.venv/bin/python tools/audit_repo.py` (the `make audit` check, run in the worktree) | `audit: 0 fail, 1 warn, 8 info` (`rc=0`); WARN is the documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO ... stamped 6c8de063c685232bc458215fc68ad57a401f94a4; only docs/artefacts changed since` |
| `.venv/bin/python tools/audit_repo.py` in the `main` checkout (read-only comparison) | `audit: 0 fail, 0 warn, 8 info` (`rc=0`) — confirms the worktree DOCX WARN is the checkout-mtime artefact |
| `git diff --check` | clean (`rc=0`) |
| `git merge-base --is-ancestor main HEAD` | `rc=0` (`main` `7039ff7` is the branch base; `git merge main` → `Already up to date.`) |

Environment notes: `vulture`, `deptry` and `pip-audit` are not installed in `.venv`, so they were
not run; `rg` and AST/source inspection of the merged D39 diff found no dead code beyond
TD-041/TD-042. No Python code changed, so integration/concurrency were not re-run; the Round-79
feature audit already ran D39 integration `7 passed` and full integration/concurrency `110 passed`
against real Neo4j 5.26, and CI remains verifier. `make audit` is `0 fail` with only the documented
DOCX checkout-mtime WARN.

## Remaining candidates

- TD-005 — `tick_engine.py:121` `run_tick(..., deadline_ms)` (rejected: documented interface, parked
  work).
- TD-008 — `pytest` advisory, dev-only; needs a dependency gate.
- TD-009 — `TraceWriter` not closed on the error path in `bench/ab_external.py::_run`.
- TD-010 — DOCX freshness WARN is an mtime check-design limitation (not a repo finding).
- TD-011 — P1-5 repeat-dialogue gate (`_repeated_dialogue`, `E_REPEATED_DIALOGUE`) is unwired; needs a
  feature gate.
- TD-014 — `ScriptedAdapter.world_fixture_payload` unwired/stale docstring; keep pending architect
  decision (wire or remove in owning feature/API change).
- TD-015 — `ScriptedAdapter._seed` / `_event_cursor` write-only; keep pending architect decision.
- TD-016 — `vulture` interface noise (protocol methods, `warmup`, Pydantic `model_config`,
  `generate(**kwargs)`); rejected, no change.
- TD-017 — `ScriptedAdapter._get_observations` event-tick unpack bug and strict-mypy failure; needs a
  feature gate (behavioural fix + event-tick observation test).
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
- TD-040 — `synthesizer.py:348-385` / `writer.py:243-271` duplicated relationship-delta validation;
  candidate, intentional two-layer R7 hardening, no refactor applied.
- TD-041 — `tests/integration/test_d39_character.py:196,286` unused `repo` local + tautological
  assert in the T2 test; candidate, test-only cleanup deferred.
- TD-042 — `tests/integration/test_d39_character.py:1-7` test-module header omits the T1 test later
  in the same file; candidate, test-docstring-only edit deferred.

## Handoff

CLEANUP READY — benchmark-neutral docs-only cleanup on `main` (`7039ff7`; branch `chore/d39`),
cleanup commit `50045f1b67b66b5c9288477bd349623b13291c64`.
No deletion or behavioural refactor was applied; no source/test/benchmark file changed. TD-041 and
TD-042 are recorded as `candidate`; TD-005 and TD-035 were refreshed to the D39-shifted
`tick_engine.py` line numbers; TD-008/TD-009/TD-010/TD-011/TD-014/TD-015/TD-016/TD-017/TD-022/
TD-030/TD-031/TD-032/TD-033/TD-034/TD-036/TD-037/TD-038/TD-039/TD-040 are unchanged. No waiver or
re-stamp is needed. Auditor can proceed with `/audit-cleanup`.
