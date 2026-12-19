# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D41
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d41
Branch: chore/d41
Branch base: 7f0938f (D41 merge e3b646e + merge record 598917d; current main)
Cleanup commit: d91886e1e4a42c98b2e69149e7514e5f222f180f
Main merge: none needed — branch based at 7f0938f (current main); contains main=yes
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D41** (after the Round-71 feature PASS at `1d7d59d`/`eb12b23`, merge
`e3b646e`). Worktree `.worktrees/chore-d41`, branch `chore/d41`, based on current `main`
(`7f0938f`, which carries the D41 merge record and opens cleanup-D41).
`automation/workflow/gate-root.sh --status` reports `Gate: D41`, `Lifecycle: cleanup`,
`Branch: chore/d41`, `Contains main: yes`, `Clean: yes`; `git merge-base --is-ancestor main HEAD`
returns `rc=0`. No source, test, benchmark, generated artefact, thesis/DOCX, contract (`TASKS.md`,
`BACKLOG.md`), `README.md`, `AUDIT_ANSWERS.md` or `AUDIT_REPORT.md` file was edited.

The merged D41 diff (`e3b646e^1..e3b646e`, feature audited at `1d7d59d`, Round 71 PASS) adds
decision-contract robustness in `src/socius_engine/orchestrator/turn.py` (documented alias rename,
unambiguous action-type inference, bounded single-key wrapper unwrap, unknown-`tone` coercion, all
value-preserving with diagnostics-only telemetry), the pulled-forward D41-T7 unsupported
`INTERACT_WITH`-verb guard (`SUPPORTED_INTERACT_VERBS` in `validators.py`, `E_VERB_UNSUPPORTED` in
`domain/errors.py`, defence-in-depth `TurnRejected` in `gatekeeper.py`), telemetry fields plus
digest exclusion in `domain/decision.py`, `tests/unit/test_d41_decision_contract.py` (26 tests) and
the updated `tests/unit/test_d23_settlement.py` verb test, the two tracked provider-pair summaries,
the mock summary re-stamp at `7b50ab3`, and feature evidence.

## Human / architect decisions

No ambiguous deletion or behavioural refactor was proposed, so no blocking approval-queue question
was raised. Deterministic review found no dead imports, unused private helpers or stale comments
introduced by the merged D41 diff; all new constants/helpers (`_action_field_present`,
`_infer_action_type`, `_rename_action_aliases`, `_SPEAK_TONES`, `_TARGET_FIELD_BY_TYPE`,
`_TARGET_ALIAS_KEYS`, `_DIALOGUE_ALIAS_KEYS`, `SUPPORTED_INTERACT_VERBS`, `E_VERB_UNSUPPORTED`)
and every test helper in the new D41 test file are referenced. Two non-blocking findings are
recorded as `candidate` rather than edited.

| Candidate | Decision | Rationale |
|---|---|---|
| Merged D41 diff (`e3b646e`, feature `1d7d59d`/`eb12b23`) | **no cleanup deletion/refactor** | `ruff check` / `ruff format --check` and strict `mypy` clean; `rg` confirms all new symbols and test helpers are referenced; no stale comment found in the new code. |
| TD-032 `tests/unit/test_d41_decision_contract.py:1-13` | **candidate — not changed** | The module header lists only the A1–A4 recovery classes and omits the T7/A8 sections later in the same file; it is incomplete rather than false, and a test-docstring edit would add a `tests/` diff to an otherwise docs-only cleanup. Defer to the next code gate or explicit approval. |
| TD-033 `src/socius_engine/orchestrator/gatekeeper.py:169-171` | **candidate — not changed** | The final `raise NotImplementedError(...)` is unreachable after D41-T7 covered unsupported `InteractWith` verbs and all six action-union members are handled; deleting/replacing a defensive fallback is a source/type change outside approved cleanup scope. |
| TD-005/TD-008/TD-009/TD-010/TD-011/TD-014/TD-015/TD-016/TD-017/TD-022/TD-030/TD-031 | **unchanged** | Prior decisions stand; none is touched by D41 or by this cleanup. |

## Removed / changed

- `docs/engineering/TECH_DEBT.md`: added TD-032 (`test_d41_decision_contract.py` header omits
  T7/A8, `candidate`) and TD-033 (`gatekeeper.py:169-171` unreachable `NotImplementedError`
  fallback, `candidate`) and appended the cleanup-D41 deterministic review record.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the cleanup-D34 handoff with this cleanup-D41
  review and READY evidence.
- **No source, test, benchmark, generated artefact, thesis/DOCX, contract, `README.md` or audit
  file changed.** The cleanup delta is docs-only (`TECH_DEBT.md`, `CLEANUP_ANSWERS.md`).

## Why safe

The cleanup is register/evidence-only: it changes no executable code, tests, schema, public API,
dependency, benchmark artefact, thesis source or DOCX. It cannot change runtime behaviour or
benchmark numbers; the mock stamp `7b50ab349ef910933af77f2b7ea1520bc61c6ed1` remains valid (`make
audit` reports both bench rows as `INFO ... only docs/artefacts changed since`) and no re-stamp or
waiver is needed. TD-032 and TD-033 record non-blocking findings without touching `src/` or `tests/`.

## Tests / audit

Run in `.worktrees/chore-d41` on `main` (`7f0938f`, D41 merged). `.venv/bin` provides Python
3.11.17, ruff 0.17.1, mypy 1.20.2 and pytest.

| Command | Output |
|---|---|
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `173 files already formatted` (`rc=0`) |
| `.venv/bin/mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference` | `Success: no issues found in 48 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `1 failed, 407 passed`; sole failure is the pre-existing D25 `test_tracked_table_is_reproducible_and_labels_indistinguishable` generator-string mismatch (`bench/measurement_v2.py` vs `benchmarks/harness/measurement_v2.py`), reproduced identically on `main`/D41 audit (Round 71) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit/test_d41_decision_contract.py tests/unit/test_d23_settlement.py -o addopts="" -q -p no:cacheprovider` | `40 passed` (`rc=0`) — D41 unit coverage green |
| `make audit UV_CACHE_DIR=/tmp/cleanup-d41-uv RUFF_CACHE_DIR=/tmp/cleanup-d41-ruff MYPY_CACHE_DIR=/tmp/cleanup-d41-mypy` | `audit: 0 fail, 1 warn, 9 info` (`rc=0`); WARN is the documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO ... stamped 7b50ab349ef910933af77f2b7ea1520bc61c6ed1; only docs/artefacts changed since` |
| `git diff --check` | clean (`rc=0`) |
| `git merge-base --is-ancestor main HEAD` | `rc=0` (`main` `7f0938f` is the branch base; `git merge main` → `Already up to date.`) |

Environment notes: `vulture`, `deptry` and `pip-audit` are not installed in `.venv`, so they were
not run; `rg` and source inspection of the merged D41 diff found no dead code beyond TD-032/TD-033.
No Python code changed, so integration/concurrency was not rerun; the Round-71 feature audit ran
the same tree's 68 integration+concurrency tests green against local Neo4j, and CI remains the
verifier. `make audit` is `0 fail` with only the documented DOCX checkout-mtime WARN.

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
- TD-030 — `gatekeeper.py:174-175` `_current_location` docstring parenthetical incomplete after
  D30's `_give_recipient` call; candidate, left unchanged pending a code gate.
- TD-031 — `synthesizer.py:316-317` unreachable guard in private `_commit_outcome`; candidate, left
  unchanged (behaviour-preserving dead-branch deletion needs an explicit approval or next code gate).
- TD-032 — `tests/unit/test_d41_decision_contract.py:1-13` module header lists only A1–A4, omits the
  T7/A8 sections in the same file; candidate, test-docstring-only edit deferred.
- TD-033 — `gatekeeper.py:169-171` final `NotImplementedError` fallback is unreachable after D41-T7;
  candidate, source/type change deferred to a future code gate.

## Handoff

CLEANUP READY — benchmark-neutral docs-only cleanup on `main` (`7f0938f`; branch `chore/d41`), cleanup
commit `d91886e1e4a42c98b2e69149e7514e5f222f180f`.
No deletion or behavioural refactor was applied; no source/test/benchmark file changed. TD-032 and
TD-033 are recorded as `candidate`; TD-005/TD-008/TD-009/TD-010/TD-011/TD-014/TD-015/TD-016/TD-017/
TD-022/TD-030/TD-031 are unchanged. No waiver or re-stamp is needed. Auditor can proceed with
`/audit-cleanup`.
