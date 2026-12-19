# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D27
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d27
Branch: chore/d27
Cleanup commit: 645c19dbb076d3cd6a94dae7b4e44ed77b3e454f
Main merge: 7eef65b (contains main=yes)
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D27** (after the Round-52 feature PASS at `bfa48f8`, merge `8610093`).
Worktree: `.worktrees/chore-d27`, branch `chore/d27`.
Scope: `docs/engineering/TECH_DEBT.md` and `docs/engineering/CLEANUP_ANSWERS.md` only. No source,
test, benchmark, generated artefact, thesis/DOCX, contract (`TASKS.md`, `BACKLOG.md`), or audit file
was edited.

## Human / architect decisions

No deletion or refactor was requested or applied: the merged D27 diff is clean under deterministic
review (no dead imports, unused private helpers, or stale comments introduced). Existing decisions
stand, and one new pre-existing candidate is recorded for the architect.

| Candidate | Decision | Rationale |
|---|---|---|
| Merged D27 diff (`8610093`, feature `bfa48f8`) | **no cleanup edit** | Shared `create_async_driver` factory, seven migrated driver sites, scoped `neo4j.notifications` silencing, four removed global `logging.disable(WARNING)` lines, new D27 unit tests, and benchmark re-stamp. `ruff`/`rg`/tests show no dead imports/helpers/stale comments; factory and helper are called on import and at factory use. |
| TD-014 `ScriptedAdapter.world_fixture_payload` | **candidate — unchanged** | Prior human decision: keep and hand the architect the proposition to wire it or remove it in an owning feature/API change. |
| TD-015 `ScriptedAdapter._seed` / `_event_cursor` | **candidate — unchanged** | Prior human decision: write-only private state; keep and hand the architect the proposition to implement the incremental drain/seeded-state use or remove it in the owning feature change. |
| TD-017 `src/socius_engine/simulation/scripted.py:121` | **candidate — do not change here** | Pre-existing behavioural defect discovered by fresh strict mypy / direct call: `_get_observations` unpacks 3-tuple script events as 2 values, raising `ValueError` at scripted event ticks (`get_observations(10)`). Fixing it is a behaviour change outside cleanup scope; D27's benchmark path only calls `drain_external_events`, so the re-stamp is unaffected. Hand to the architect for a feature gate with an event-tick observation test. |
| D27-boundary BACKLOG IDs TD-014/TD-015 | **record only — architect housekeeping** | `BACKLOG.md` entries added at D27 boundary (worktree venv provisioning, `check-role-scope.sh`) reuse TD-014/TD-015 IDs already assigned in `TECH_DEBT.md`. `BACKLOG.md` is architect-owned and was not edited by the cleaner. |

## Removed / changed

- `docs/engineering/TECH_DEBT.md`: added TD-017 (pre-existing `ScriptedAdapter` event-tick unpack
  defect), recorded the D27 cleanup review decisions, and noted the BACKLOG/TECH_DEBT ID collision.
  No TD status was changed to `approved` for deletion/refactor; no source was removed or refactored.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the prior cleanup-X2 evidence with this D27 review.

## Why safe

The cleanup diff is documentation-only: it changes no executable code, tests, schema, public API,
dependency, benchmark artefact, thesis source or DOCX. It therefore cannot change runtime behaviour
or benchmark numbers; the D27 stamp at `b15a2d4` remains valid and no re-stamp or waiver is needed.
All recorded candidates remain explicit `candidate`/`rejected` decisions for the architect; nothing
ambiguous was deleted or refactored.

## Tests / audit

Run from `.worktrees/chore-d27` at branch HEAD after merging current `main` (`7eef65b`). The bundled
D27/D23 venv was used (`/mnt/e/.../.worktrees/d23-settleable-debt/.venv/bin`, with
`PYTHONPATH="$PWD/src"` so imports resolve to this worktree).

| Command | Output |
|---|---|
| `ruff check .` | `All checks passed!` |
| `ruff format --check .` | `166 files already formatted` |
| `mypy --strict --no-incremental --cache-dir /tmp/cleanup-d27-mypy src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference` | **1 error**, pre-existing TD-017: `src/socius_engine/simulation/scripted.py:121: error: Too many values to unpack (2 expected, 3 provided) [misc]` (`47 source files` checked; same failure on `main`, not introduced by D27 or this cleanup) |
| `pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `350 passed, 1 skipped in 8.15s` |
| `pytest tests/unit/test_d27_driver_factory.py -o addopts="" -q -p no:cacheprovider` | `6 passed in 1.08s` |
| `pytest tests/integration -o addopts="" -q -p no:cacheprovider` (D27 env connectivity shim, port 7688) | `46 passed in 10.75s` |
| `pytest tests/concurrency -o addopts="" -q -p no:cacheprovider` (D27 env connectivity shim, port 7688) | `6 passed in 12.27s` |
| `uv run --no-sync python tools/audit_repo.py` (`make audit` target command; GNU `make` is not installed in this WSL distro) | **`audit: 0 fail, 1 warn, 8 info`** — the single WARN is the TD-010 DOCX checkout-mtime artefact, identical on `main`; both bench rows are `INFO ... stamped b15a2d4...; only docs/artefacts changed since` |
| `git merge-base --is-ancestor main HEAD` | `rc=0` (`main` `7eef65b` contained) |

Optional tools: `vulture`, `deptry` and `pip-audit` are not installed in the offline venv/cache;
their prior findings remain recorded in TD-006/TD-007/TD-008/TD-011/TD-016 and were not re-run.
Environment note: the local-sandbox bind-mounts `/dev/null` over the worktree `traces` path
(denyWrite), leaving an untracked placeholder visible to `git status`; the local, untracked
`.git/info/exclude` carries `/traces` so the worktree status is clean. No tracked file or trace
artefact was changed.

## Remaining candidates

- TD-005 — `run_tick(..., deadline_ms)` (rejected: documented interface, parked work).
- TD-008 — `pytest` advisory, dev-only; needs a dependency gate.
- TD-009 — `TraceWriter` not closed on the error path in `bench/ab_external.py::_run`.
- TD-011 — P1-5 repeat-dialogue gate (`_repeated_dialogue`, `E_REPEATED_DIALOGUE`) is unwired; needs a
  feature gate.
- TD-014 — `ScriptedAdapter.world_fixture_payload` unwired/stale docstring; keep pending architect
  decision (wire or remove in owning feature/API change).
- TD-015 — `ScriptedAdapter._seed` / `_event_cursor` write-only; keep pending architect decision.
- TD-016 — `vulture` interface noise (protocol methods, `warmup`, Pydantic `model_config`,
  `generate(**kwargs)`); rejected, no change.
- TD-017 — `ScriptedAdapter._get_observations` event-tick unpack bug and strict-mypy failure; needs a
  feature gate (behavioural fix + event-tick observation test).

## Handoff

CLEANUP READY — docs-only benchmark-neutral cleanup; cleanup commit `645c19d` (followed by this
evidence commit). The only open code finding is TD-017, recorded as a candidate for the architect;
no waiver or re-stamp is needed. Auditor can proceed with `/audit-cleanup`.
