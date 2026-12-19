# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D32
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d32
Branch: chore/d32
Branch base: dd80564 (D32 merge fd5535e + merge record)
Cleanup commit: 8aeb6e9abd318973fdae575ee8ade9b1a4cc5ee0
Main merge: none needed — branch based at dd80564 (current main); contains main=yes
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D32** (after the Round-61 feature PASS at `3cf780e`/`3779183`, merge
`fd5535e`). Worktree `.worktrees/chore-d32`, branch `chore/d32`, based on current `main` (`dd80564`,
which carries the D32 merge record and opens cleanup-D32/D33). `automation/workflow/gate-root.sh
--status` reports `Gate: D32`, `Lifecycle: cleanup`, `Branch: chore/d32`, `Contains main: yes`,
`Clean: yes`; `git merge-base --is-ancestor main HEAD` returns `rc=0`. The cleanup delta is
docs-only: `docs/engineering/TECH_DEBT.md` and `docs/engineering/CLEANUP_ANSWERS.md`. No source,
test, benchmark, generated artefact, thesis/DOCX, contract (`TASKS.md`, `BACKLOG.md`), `.pi/**` or
audit file was edited.

The merged D32 diff (`fd5535e^1..fd5535e`, feature audited at `3cf780e`, Round 61) is workflow tooling
and evidence only: `automation/tests/test-workflow.sh` adds the separator-portable `norm` helper for
the D31 `allowUnixSockets` suffix/absolute-path assertions, an unconditional node-only POSIX/Windows
predicate case (with negative cases), and a plain-vs-`unix://` parity assertion for
`sandbox-config.mjs`; `automation/workflow/sandbox-config.mjs` trims and strips a leading `unix://`
in `unixSockets()` `add()`. No `src/**`, `tests/**`, `benchmarks/**`, `world/**`, thesis/DOCX, CI or
contract change; benchmark stamps remain valid.

## Human / architect decisions

No new ambiguous deletion or refactor was proposed in this review, so no blocking approval-queue
question was raised. The merged D32 diff is clean under deterministic review; the only changes are
status/evidence updates recording two resolved items.

| Candidate | Decision | Rationale |
|---|---|---|
| Merged D32 diff (`fd5535e`, feature `3cf780e`) | **no cleanup edit** | Every added helper/variable is used: `norm`, `endsWithSocket` and its negative cases (`test-workflow.sh:302-307`), `norm` and `cfg_sock_plain`/`cfg_sock_unix` (`:359-367`), `trimmed` in `unixSockets()` `add()` (`sandbox-config.mjs:107-111`). No dead imports, unused private helpers or stale comments introduced; the D32 fix does not weaken assertions or skip Windows. |
| TD-024 `.pi/agents/impl-tooling.md:11` | **done — status update only** | Fixed by the architect's housekeeping commit `52ac7cc` when D32 opened: line 11 now lists only `tools/audit_repo.py`, `tools/watch_trace.py`. `rg -n "docker_tcp_relay"` finds historical/register references only (README status row, BACKLOG provenance, AUDIT_ANSWERS/archive, TECH_DEBT history, TASKS). No source edit by the cleaner. |
| TD-025 `automation/workflow/sandbox-config.mjs:104-114` | **done — status update only** | Closed by merged D32 (`fd5535e`): `sandbox-config.mjs:106-112` trims and strips a leading `unix://`; `test-workflow.sh:358-369` asserts the plain and `unix://` forms normalize identically with no `unix:` residue. D32 A3 assigns the `TECH_DEBT.md` status update to this cleanup. |
| TD-005/TD-008/TD-009/TD-010/TD-011/TD-014/TD-015/TD-016/TD-017/TD-022 | **unchanged** | Prior decisions stand; none is touched by D32 or by this cleanup. |

## Removed / changed

- `docs/engineering/TECH_DEBT.md`: marked TD-024 **done** (`52ac7cc`, verified active references
  removed) and TD-025 **done** (merged D32 `fd5535e`, `sandbox-config.mjs:106-112` +
  `test-workflow.sh:358-369`); appended the cleanup-D32 deterministic review record. Remaining
  candidates unchanged.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the cleanup-D31 handoff with this cleanup-D32
  review and READY evidence.
- **No source, test, benchmark, generated artefact, thesis/DOCX, contract or audit file changed.**
  The branch delta above `main` is limited to `docs/engineering/TECH_DEBT.md` and
  `docs/engineering/CLEANUP_ANSWERS.md`.

## Why safe

The cleanup diff is documentation-only: it changes no executable code, tests, schema, public API,
dependency, benchmark artefact, thesis source or DOCX. It cannot change runtime behaviour or
benchmark numbers; the benchmark stamp `b15a2d4` remains valid (`tools/audit_repo.py` reports both
bench rows as `INFO ... only docs/artefacts changed since`) and no re-stamp or waiver is needed.
The cleanup introduces no code deletion or refactor; TD-024 and TD-025 were already fixed by
`52ac7cc` and `fd5535e`, and only their register status is updated.

## Tests / audit

Run in `.worktrees/chore-d32` on `main` (`dd80564`) plus this docs-only cleanup. `.venv/bin` provides
Python 3.11.17, ruff, mypy and pytest.

| Command | Output |
|---|---|
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `166 files already formatted` (`rc=0`) |
| `.venv/bin/mypy --strict src/socius_engine/{domain,graph,orchestrator,inference}` | `Success: no issues found in 47 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `1 failed, 350 passed`; sole failure is the pre-existing D25 `test_tracked_table_is_reproducible_and_labels_indistinguishable` generator-string mismatch (`bench/measurement_v2.py` vs `benchmarks/harness/measurement_v2.py`), reproduced identically on `main`/D32 audit (Round 61) |
| `bash automation/tests/test-workflow.sh` | `All workflow script tests passed.` (`rc=0`), including `PASS  D32 socket suffix predicate portable across POSIX and Windows paths` and `PASS  D32/TD-025: sandbox-config unix:// socket normalizes identically to the plain path` |
| `node automation/tests/test-prompt-consistency.mjs` | `PASS prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)` (`rc=0`) |
| `bash -n automation/workflow/*.sh automation/runtime/*.sh automation/tests/*.sh` | rc=0 |
| `node --check automation/workflow/sandbox-config.mjs` | rc=0 |
| `make audit UV_CACHE_DIR=/tmp/cleanup-d32-uv` / `.venv/bin/python tools/audit_repo.py` | `audit: 0 fail, 1 warn, 8 info` (`rc=0`); WARN is the documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO ... stamped b15a2d4...; only docs/artefacts changed since` |
| `make lint UV_CACHE_DIR=/tmp/cleanup-d32-uv` | `All checks passed!` / `166 files already formatted` (`rc=0`) |
| `make typecheck UV_CACHE_DIR=/tmp/cleanup-d32-uv` | `Success: no issues found in 47 source files` (`rc=0`) |
| `git diff --check` | clean (`rc=0`) |
| `git merge-base --is-ancestor main HEAD` | `rc=0` (`main` `dd80564` is the branch base) |

Environment notes: `vulture`, `deptry`, `pip-audit` and `shellcheck` are not installed in `.venv`,
and the registry/network is denied by the sandbox, so they were not run; manual `rg` inspection of
the merged D32 diff and dead-reference search (`docker_tcp_relay`, `2375`, `relay`) found no
dead imports/helpers/stale comments in the changed code beyond the already-fixed historical
references. Integration/concurrency suites were not run: D32 changes no Python source or tests (only
automation/test tooling and docs) and the Docker daemon socket is not required to verify this
docs-only cleanup. D32's A6 CI run `50524046958` is still 9/10 — `workflow-scripts (windows-latest)`
fails at a later assertion in `test-workflow.sh`; the queued **D33** T0 remediation is separate and
this docs-only cleanup does not fix or mask it.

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
- TD-024, TD-025 — **done** (fixed by `52ac7cc` and merged D32 `fd5535e` respectively; see table).

## Handoff

CLEANUP READY — docs-only benchmark-neutral cleanup on `main` (`dd80564`; branch `chore/d32`),
cleanup commit `8aeb6e9abd318973fdae575ee8ade9b1a4cc5ee0`. No cleanup deletion or refactor was applied; TD-024 and TD-025
are marked done, and TD-005/TD-008/TD-009/TD-010/TD-011/TD-014/TD-015/TD-016/TD-017/TD-022 are
unchanged. No waiver or re-stamp is needed. Auditor can proceed with `/audit-cleanup`.
