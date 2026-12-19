# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D34
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d34
Branch: chore/d34
Branch base: b335c18 (D34 merge 749f5ee + merge record; current main)
Cleanup commit: 26739e33144ff9d2d45a39f771bde20da0f26ca3
Main merge: none needed — branch based at b335c18 (current main); contains main=yes
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D34** (after the Round-69 feature PASS at `56d1250`, merge `749f5ee`).
Worktree `.worktrees/chore-d34`, branch `chore/d34`, based on current `main` (`b335c18`, which
carries the D34 merge record and opens cleanup-D34). `automation/workflow/gate-root.sh --status`
reports `Gate: D34`, `Lifecycle: cleanup`, `Branch: chore/d34`, `Contains main: yes`, `Clean: yes`;
`git merge-base --is-ancestor main HEAD` returns `rc=0`. No source, test, benchmark, generated
artefact, thesis/DOCX, contract (`TASKS.md`, `BACKLOG.md`), `README.md` or audit file was edited.

The merged D34 diff (`749f5ee^1..749f5ee`, feature audited at `56d1250`, Round 69) makes System 2
reflection identity and commit accounting real: distinct S2 turn namespace and lease owner
(`gatekeeper.py`), `system2_replayed` plus exclusion of cumulative `system2_*` counters from
`TickReport.deterministic_digest()` (`decision.py`, `tick_engine.py`), replay-aware S2 commit
accounting (`synthesizer.py`), product CLI wiring (`run.py`), `tests/unit/test_d34_s2_reflection.py`
and `tests/integration/test_d34_s2_reflection.py`, four re-stamped mock summary files under
`benchmarks/results/**`, and feature evidence. No prompt/world/migration/thesis/DOCX/`automation/**`/
`tools/**`/`Makefile`/contract/`README.md` change.

## Human / architect decisions

No ambiguous deletion or behavioural refactor was proposed, so no blocking approval-queue question
was raised. Deterministic review found no dead imports, unused private helpers or stale comments
introduced by the merged D34 diff; all new exported constants/helpers and test helpers are referenced
or intentionally public. One unreachable guard inside private `_commit_outcome` was found by direct
inspection and is recorded as a `candidate` rather than edited (no source edit is approved here).

| Candidate | Decision | Rationale |
|---|---|---|
| Merged D34 diff (`749f5ee`, feature `56d1250`) | **no cleanup deletion/refactor** | `ruff check` / `ruff format --check` and strict `mypy` clean; `rg` confirms the new gatekeeper constants, `turn_id_for`, `system2_replayed`, synthesizer outcome fields and D34 test helpers are referenced; no stale comment found in the new code. |
| TD-031 `src/socius_engine/orchestrator/synthesizer.py:316-317` | **candidate — not changed** | The second guard in `_commit_outcome` is unreachable: when `result` is a `WriteOutcome`, `getattr(result, "outcome", None)` is `None`, so `candidate` becomes `result` and `outcome` is already set. Removing it is behaviour-preserving but is a source edit not approved in cleanup-D34; defer to the next code gate or explicit cleanup approval. |
| TD-005/TD-008/TD-009/TD-010/TD-011/TD-014/TD-015/TD-016/TD-017/TD-022/TD-030 | **unchanged** | Prior decisions stand; none is touched by D34 or by this cleanup. |

## Removed / changed

- `docs/engineering/TECH_DEBT.md`: added TD-031 (`synthesizer.py:316-317` unreachable guard in
  `_commit_outcome`, `candidate`) and appended the cleanup-D34 deterministic review record.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the cleanup-D30 handoff with this cleanup-D34
  review and READY evidence.
- **No source, test, benchmark, generated artefact, thesis/DOCX, contract, `README.md` or audit file
  changed.** The cleanup delta is docs-only (`TECH_DEBT.md`, `CLEANUP_ANSWERS.md`).

## Why safe

The cleanup is register/evidence-only: it changes no executable code, tests, schema, public API,
dependency, benchmark artefact, thesis source or DOCX. It cannot change runtime behaviour or
benchmark numbers; the mock stamp `6c296ad7e8227489492c12fe72b6edf1a37c2b06` remains valid (`make
audit` reports both bench rows as `INFO ... only docs/artefacts changed since`) and no re-stamp or
waiver is needed. TD-031 records a provably dead guard without touching `src/`.

## Tests / audit

Run in `.worktrees/chore-d34` on `main` (`b335c18`, D34 merged). `.venv/bin` provides Python
3.11.17, ruff 0.17.1, mypy 1.20.2 and pytest.

| Command | Output |
|---|---|
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `172 files already formatted` (`rc=0`) |
| `.venv/bin/mypy --strict src/socius_engine/{domain,graph,orchestrator,inference}` | `Success: no issues found in 48 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `1 failed, 381 passed`; sole failure is the pre-existing D25 `test_tracked_table_is_reproducible_and_labels_indistinguishable` generator-string mismatch (`bench/measurement_v2.py` vs `benchmarks/harness/measurement_v2.py`), reproduced identically on `main`/D34 audit (Round 69) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit/test_d34_s2_reflection.py tests/unit/test_synthesizer.py tests/unit/test_tick_engine.py tests/unit/test_x2_closeout.py -o addopts="" -q -p no:cacheprovider` | `38 passed` (`rc=0`) — D34 unit coverage green |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/integration/test_d34_s2_reflection.py -o addopts="" -q -p no:cacheprovider` | environment-blocked: `2 errors`, both at testcontainers reaper setup because its random loopback port is denied (`PermissionError: [Errno 1] Operation not permitted`); no D34 code failure. The Round-69 feature audit ran the same tree's 68 integration+concurrency tests green against real Neo4j; CI's integration job remains the default-path verifier |
| `make audit UV_CACHE_DIR=/tmp/cleanup-d34-uv RUFF_CACHE_DIR=/tmp/cleanup-d34-ruff MYPY_CACHE_DIR=/tmp/cleanup-d34-mypy` | `audit: 0 fail, 1 warn, 8 info` (`rc=0`); WARN is the documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO ... stamped 6c296ad...; only docs/artefacts changed since` |
| `git diff --check` | clean (`rc=0`) |
| `git merge-base --is-ancestor main HEAD` | `rc=0` (`main` `b335c18` is the branch base; `git merge main` → `Already up to date.`) |

Environment notes: `vulture`, `deptry` and `pip-audit` are not installed in `.venv`, so they were not
run; `rg` and source inspection of the merged D34 diff found no dead code beyond TD-031. Integration
is blocked by the role sandbox's loopback restriction, not by this docs-only cleanup (no Python code
changed). `make audit` is `0 fail` with only the documented DOCX checkout-mtime WARN.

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
- TD-030 — `gatekeeper.py:169-170` `_current_location` docstring parenthetical incomplete after
  D30's `_give_recipient` call; candidate, left unchanged pending a code gate.
- TD-031 — `synthesizer.py:316-317` unreachable guard in private `_commit_outcome`; candidate, left
  unchanged (behaviour-preserving dead-branch deletion needs an explicit approval or next code gate).

## Handoff

CLEANUP READY — benchmark-neutral docs-only cleanup on `main` (`b335c18`; branch `chore/d34`),
cleanup commit `26739e33144ff9d2d45a39f771bde20da0f26ca3`.
No deletion or behavioural refactor was applied; no source/test/benchmark file changed. TD-031 is
recorded as `candidate`; TD-005/TD-008/TD-009/TD-010/TD-011/TD-014/TD-015/TD-016/TD-017/TD-022/
TD-030 are unchanged. No waiver or re-stamp is needed. Auditor can proceed with `/audit-cleanup`.
