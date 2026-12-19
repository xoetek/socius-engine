# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-cleanup-D30
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d30
Branch: chore/d30
Branch base: 2d489df (D30 merge 65791a0 + merge record; current main)
Cleanup commit: 3ddc5050e6b0206898f5f3477d2d016f9a8298b5
Main merge: none needed — branch based at 2d489df (current main); contains main=yes
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D30** (after the Round-67 feature PASS at `a4681aa`, merge `65791a0`).
Worktree `.worktrees/chore-d30`, branch `chore/d30`, based on current `main` (`2d489df`, which
carries the D30 merge record and opens cleanup-D30). `automation/workflow/gate-root.sh --status`
reports `Gate: cleanup-D30`, `Lifecycle: cleanup`, `Branch: chore/d30`, `Contains main: yes`,
`Clean: yes`; `git merge-base --is-ancestor main HEAD` returns `rc=0`. No source, test, benchmark,
generated artefact, thesis/DOCX, contract (`TASKS.md`, `BACKLOG.md`), `README.md` or audit file was
edited.

The merged D30 diff (`65791a0^1..65791a0`, feature audited at `a4681aa`, Round 67) ships the D23
agency capability: pure `domain/settlement.py`, `T10_transfer_item`/`T11_settle_debt`/
`T12_task_settled_guard` (+ T5 comment), seed `OWNS`/`DEPENDS_ON` handling, writer/gatekeeper wiring
(`transfer_item`, `settle_debt`, `requires_settled`, `_give_recipient`), value-preserving `i:`/`t:`
handle parity, the one-line `SYSTEM_PROMPT` change, the settlement-aware measurement instrument
with the D25 legacy path pinned, `world/demo_v1.json` coin + debt link, new unit/integration tests,
mock summary re-stamps and feature evidence. No `automation/**`, `tools/**`, `Makefile`,
`migrations/**`, thesis/DOCX, external-arm or contract/README change.

## Human / architect decisions

No ambiguous deletion or behavioural refactor was proposed, so no blocking approval-queue question
was raised. Deterministic review found no dead imports, unused private helpers, unused new
functions, or stale comments introduced by the merged D30 diff. New settlement symbols are either
referenced (`MONEY_ITEM_KIND`, `SETTLEABLE_TASK_STATUSES`, `Debt`, `Payment`, `payment_for`,
`resolve_give_recipient`, `settle`) or part of the pure public module/`__all__`; new test helpers are
all used. No cleanup deletion or refactor was approved or applied.

| Candidate | Decision | Rationale |
|---|---|---|
| Merged D30 diff (`65791a0`, feature `a4681aa`) | **no cleanup deletion/refactor** | Every added private helper (`_give_recipient`, `_co_located`, `_outcome_legacy`, `_outcome_with_settlement`, `_initial_debts`, `_HANDLE_PREFIXES`, `_HANDLE_LABELS`) is referenced; public settlement symbols are exported/tested; `ruff`/strict `mypy` clean; no stale comment found in the new code. |
| TD-030 `src/socius_engine/orchestrator/gatekeeper.py:141` | **candidate — not changed** | `_current_location`'s docstring parenthetical says "used by the speak template" while D30 also calls it from `_give_recipient` (`:157`); it is incomplete rather than false, and a comment-only `src/` edit adds a non-comment diff line that trips `tools/audit_repo.py::_benchmark_neutral` (bench-stamp FAIL). Defer the docstring touch to the next code gate. |
| TD-005/TD-008/TD-009/TD-010/TD-011/TD-014/TD-015/TD-016/TD-017/TD-022 | **unchanged** | Prior decisions stand; none is touched by D30 or by this cleanup. |

## Removed / changed

- `docs/engineering/TECH_DEBT.md`: added TD-030 (candidate, incomplete `_current_location` docstring
  parenthetical) and appended the cleanup-D30 deterministic review record. Remaining candidates
  unchanged.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the cleanup-D33 handoff with this cleanup-D30
  review and READY evidence.
- **No source, test, benchmark, generated artefact, thesis/DOCX, contract, `README.md` or audit file
  changed.** The cleanup delta is docs-only (`TECH_DEBT.md`, `CLEANUP_ANSWERS.md`).

## Why safe

The cleanup is register/evidence-only: it changes no executable code, tests, schema, public API,
dependency, benchmark artefact, thesis source or DOCX. It cannot change runtime behaviour or
benchmark numbers; the mock stamp `a4291c9` remains valid (`make audit` reports both bench rows as
`INFO ... only docs/artefacts changed since`) and no re-stamp or waiver is needed. TD-030 records a
trivial docstring observation without touching `src/`.

## Tests / audit

Run in `.worktrees/chore-d30` on `main` (`2d489df`, D30 merged). `.venv/bin` provides Python 3.11.17,
ruff 0.17.1, mypy 1.20.2 and pytest.

| Command | Output |
|---|---|
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `170 files already formatted` (`rc=0`) |
| `.venv/bin/mypy --strict src/socius_engine/{domain,graph,orchestrator,inference}` | `Success: no issues found in 48 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `1 failed, 375 passed`; sole failure is the pre-existing D25 `test_tracked_table_is_reproducible_and_labels_indistinguishable` generator-string mismatch (`bench/measurement_v2.py` vs `benchmarks/harness/measurement_v2.py`), reproduced identically on `main`/D30 audit (Round 67) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit/test_d23_settlement.py tests/unit/test_d23_measurement.py tests/unit/test_d25_measurement.py -k 'not tracked_table_is_reproducible' -o addopts="" -q -p no:cacheprovider` | `42 passed, 1 deselected` (`rc=0`) — D23 settlement/measurement unit coverage green |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/integration -o addopts="" -q -p no:cacheprovider` | environment-blocked: `1 passed, 59 errors`, all errors at session fixture setup because testcontainers' reaper cannot connect to its random loopback port (`PermissionError: [Errno 1] Operation not permitted`); no D30 code failure. The Round-67 feature audit ran the same tree's 60 integration tests green; CI's integration job remains the default-path verifier |
| `make audit UV_CACHE_DIR=/tmp/cleanup-d30-uv RUFF_CACHE_DIR=/tmp/cleanup-d30-ruff MYPY_CACHE_DIR=/tmp/cleanup-d30-mypy` | `audit: 0 fail, 1 warn, 8 info` (`rc=0`); WARN is the documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO ... stamped a4291c9...; only docs/artefacts changed since` |
| `git diff --check` | clean (`rc=0`) |
| `git merge-base --is-ancestor main HEAD` | `rc=0` (`main` `2d489df` is the branch base) |

Environment notes: `vulture`, `deptry` and `pip-audit` are not installed in `.venv`, so they were not
run; `rg` and function-use inspection of the merged D30 diff found no dead code. Integration is
blocked by the role sandbox's loopback restriction, not by this docs-only cleanup (no Python code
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
- TD-030 — `gatekeeper.py:141` `_current_location` docstring parenthetical incomplete after D30's new
  `_give_recipient` call; candidate, left unchanged because a comment-only `src/` edit trips the
  bench-stamp neutrality check.

## Handoff

CLEANUP READY — benchmark-neutral cleanup on `main` (`2d489df`; branch `chore/d30`), cleanup commit
`3ddc5050e6b0206898f5f3477d2d016f9a8298b5`. No deletion or behavioural refactor was applied; no source/test/benchmark
file changed. TD-030 is recorded as `candidate`; TD-005/TD-008/TD-009/TD-010/TD-011/TD-014/TD-015/
TD-016/TD-017/TD-022 are unchanged. No waiver or re-stamp is needed. Auditor can proceed with
`/audit-cleanup`.
