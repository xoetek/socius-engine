# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D38
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d38
Branch: chore/d38
Branch base: 4f48cd7 (D38 merge ff357ee + merge record; current main)
Cleanup commit: 003645e7520006699df457f06a043ab96e1e5765
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D38** (after the Round-77 feature PASS at `2272eb5`, merge
`ff357ee`). Worktree `.worktrees/chore-d38`, branch `chore/d38`, based on current `main`
(`4f48cd7`, which carries the D38 merge record and opens cleanup-D38).
`automation/workflow/gate-root.sh --status` reports `Gate: D38`, `Lifecycle: cleanup`,
`Branch: chore/d38`, `Worktree: .worktrees/chore-d38`, `Contains main: yes`, `Clean: yes`;
`git merge-base --is-ancestor main HEAD` returns `rc=0` and `git merge main` reports
`Already up to date.` No source, test, benchmark, generated artefact, thesis/DOCX, contract
(`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_ANSWERS.md` or `AUDIT_REPORT.md` file was edited.

The merged D38 diff (`ff357ee^1..ff357ee`, feature audited Round 77 PASS at `2272eb5`,
implementation `21382ca`) implements relationship dynamics and System 2 long-term memory:
context-aware `validated_actions_for` dispatch by proposal kind (`REFLECTION` unchanged,
`RELATIONSHIP_DELTA → change_relation`, typed refusals for `TASK_CREATION`/`GLOBAL_EVENT`/`TRUTH_FACT`/
scope/mismatched agent), relationship-delta payload validation and self/unknown-target guards
(`synthesizer.py`), `affinity_delta` on `RelationshipDelta` (`domain/decision.py`), `T8` hardening
with clamped commutable `SET`, `last_reason`, `version+1`, no Event and self-loop refusal before
write (`writer.py`, `T8_change_relation.cypher`), outgoing-only `KNOWS` `trust`/`aff` rendering in the
S1 prompt (`context_builder.py`), four new D38 test files, the reconciled architecture note, and
four re-stamped mock summary artefacts.

## Clarification / architect decisions

No ambiguous deletion or behavioural refactor was proposed, so no blocking approval-queue question
was raised. Deterministic review found no dead imports, unused new helpers or stale comments
introduced by the merged D38 diff; all new symbols are referenced, and ruff/format/mypy are clean.
Three new non-blocking findings are recorded as `candidate` rather than edited, and three existing
candidate rows were refreshed for D38-shifted line numbers.

| Candidate | Decision | Rationale |
|---|---|---|
| Merged D38 diff (`ff357ee`, feature `21382ca`) | **no cleanup deletion/refactor** | `ruff check` / `ruff format --check` and strict `mypy` clean; `rg`/source inspection confirms every new helper (`_format_relation_value`, `_delta_from_payload`, `_target_from_payload`, `_reason_from_payload`, `_change_relation_params`) is referenced and every new test helper is used; no dead import or stale comment found in the new code. |
| TD-038 `synthesizer.py:421` final `E_UNSUPPORTED_KIND` fallback | **candidate — not changed** | All five `System2Proposal.kind` literals are handled before the final `raise`; it is a defensive fallback for a closed literal (same pattern as TD-033/TD-037), so deleting it is a source/type change deferred to a future code/type gate. |
| TD-039 `synthesizer.py:239` S2 commit comment | **candidate — not changed** | Comment still says “using the S2 reflection action” although D38 dispatches `change_relation` for `RELATIONSHIP_DELTA`; comment-only, but a `src/` edit, so deferred to the next code gate (same treatment as TD-030). |
| TD-040 S2/writer delta-validation duplication | **candidate — not deduplicated** | `synthesizer._delta_from_payload`/`_reason_from_payload` and `writer._change_relation_params` duplicate the finite/range/bool/reason rules; two-layer validation is intentional R7 hardening (writer is also called directly by `conflict_suite`), and sharing a helper would cross the S2/writer boundary and is a refactor. |
| TD-031/TD-034/TD-036 | **candidate — refreshed only** | D38 shifted `_commit_outcome` to `synthesizer.py:336-337`, `_authorised` to `context_builder.py:192-198`, and the belief `learned_tick` fallback to `context_builder.py:220-222`; prior decisions stand. |
| TD-005/TD-008/TD-009/TD-010/TD-011/TD-014/TD-015/TD-016/TD-017/TD-022/TD-030/TD-032/TD-033/TD-035/TD-037 | **unchanged** | Prior decisions stand; none is touched by D38 or by this cleanup. |

## Removed / changed

- `docs/engineering/TECH_DEBT.md`: added TD-038 (`validated_actions_for` unreachable final
  `E_UNSUPPORTED_KIND` fallback), TD-039 (D38-stale S2 commit comment) and TD-040 (duplicated
  S2/writer relationship-delta validation) as `candidate`; refreshed TD-031, TD-034 and TD-036 to
  the D38-shifted line numbers; appended the cleanup-D38 deterministic review record.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the cleanup-D35 handoff with this cleanup-D38
  review and READY evidence.
- **No source, test, benchmark, generated artefact, thesis/DOCX, contract, `README.md` or audit
  file changed.** The cleanup delta is docs-only (`TECH_DEBT.md`, `CLEANUP_ANSWERS.md`).

## Why safe

The cleanup is register/evidence-only: it changes no executable code, tests, Cypher query, schema,
public API, dependency, benchmark artefact, thesis source or DOCX. It cannot change runtime
behaviour or benchmark numbers; the mock stamp `21382ca516d2a0ed60819c3e89fe2df32b7e0217` remains
valid (`make audit` reports both bench rows as
`INFO ... only docs/artefacts changed since`) and no re-stamp or waiver is needed. TD-038/TD-039/
TD-040 record non-blocking findings without touching `src/` or `tests/`.

## Tests / audit

Run in `.worktrees/chore-d38` on the D38 merge base (`4f48cd7`, `main`). `.venv/bin` provides Python
3.11.17, ruff, mypy and pytest.

| Command | Output |
|---|---|
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `184 files already formatted` (`rc=0`) |
| `.venv/bin/mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference` | `Success: no issues found in 48 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit/test_d38_graph.py tests/unit/test_d38_render.py tests/unit/test_d38_s2.py -o addopts="" -q -p no:cacheprovider` | `107 passed` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `1 failed, 557 passed`; sole failure is the pre-existing D25 `test_tracked_table_is_reproducible_and_labels_indistinguishable` generator-string mismatch (`bench/measurement_v2.py` vs `benchmarks/harness/measurement_v2.py`), reproduced identically on `main`/D38 audit (Round 77) |
| `.venv/bin/python tools/audit_repo.py` (the `make audit` check, run in the worktree) | `audit: 0 fail, 1 warn, 8 info` (`rc=0`); WARN is the documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO ... stamped 21382ca516d2a0ed60819c3e89fe2df32b7e0217; only docs/artefacts changed since` |
| `git diff --check` | clean (`rc=0`) |
| `git merge-base --is-ancestor main HEAD` | `rc=0` (`main` `4f48cd7` is the branch base; `git merge main` → `Already up to date.`) |

Environment notes: `vulture`, `deptry` and `pip-audit` are not installed in `.venv`, so they were
not run; `rg` and source inspection of the merged D38 diff found no dead code beyond TD-038/039/040.
No Python code changed, so integration/concurrency were not re-run; the Round-77 feature audit
already ran D38 integration `17 passed` and full integration/concurrency `103 passed` against real
Neo4j 5.26, and CI remains verifier. `make audit` is `0 fail` with only the documented DOCX
checkout-mtime WARN.

## Remaining candidates

- TD-005 — `run_tick(..., deadline_ms)` (rejected: documented interface, parked work).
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
- TD-035 — `turn.py:527` observation key uses random UUID for same-tick tie-break; candidate,
  behavioural prompt-ordering fix deferred.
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

## Handoff

CLEANUP READY — benchmark-neutral docs-only cleanup on `main` (`4f48cd7`; branch `chore/d38`),
cleanup commit `003645e7520006699df457f06a043ab96e1e5765`.
No deletion or behavioural refactor was applied; no source/test/benchmark file changed. TD-038,
TD-039 and TD-040 are recorded as `candidate`; TD-031, TD-034 and TD-036 were refreshed to
D38-shifted line numbers and remain `candidate`; TD-005/TD-008/TD-009/TD-010/TD-011/TD-014/
TD-015/TD-016/TD-017/TD-022/TD-030/TD-032/TD-033/TD-035/TD-037 are unchanged. No waiver or
re-stamp is needed. Auditor can proceed with `/audit-cleanup`.
