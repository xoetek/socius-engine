# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D33
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d33
Branch: chore/d33
Branch base: 3334bf4 (D33 merge f5dbe87 + merge record; current main)
Cleanup commit: afd6e2abe7d055e4929ad2db9c6541bc0617b47d
Main merge: none needed — branch based at 3334bf4 (current main); contains main=yes
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D33** (after the Round-65 feature PASS at `6be4161`, merge `f5dbe87`).
Worktree `.worktrees/chore-d33`, branch `chore/d33`, based on current `main` (`3334bf4`, which
carries the D33 merge record and opens cleanup-D33). `automation/workflow/gate-root.sh --status`
reports `Gate: D33`, `Lifecycle: cleanup`, `Branch: chore/d33`, `Contains main: yes`, `Clean: yes`;
`git merge-base --is-ancestor main HEAD` returns `rc=0`. No source, test, benchmark, generated
artefact, thesis/DOCX, contract (`TASKS.md`, `BACKLOG.md`), `README.md` or audit file was edited.

The merged D33 diff (`f5dbe87^1..f5dbe87`, feature audited at `6be4161`, Round 65) is workflow/test
tooling and evidence only: Windows-portable `test-workflow.sh` socket assertion (T0),
conductor-side `main` sync in `gate-loop.sh` (T1), main-side blob exclusion in
`check-role-scope.sh` (T2), `cleanup-<gate>` naming in `merge-gate.sh` (T3), offline `make` caches
and node-toolchain warm in `Makefile`/`worktree.sh` plus the WORKFLOW CI-only note (T4), README
ownership alignment in roles/prompts/WORKFLOW/sandbox policy (T5), and riders — `acknowledge|deny`
headless approval options and per-branch loop state in `gate-loop.sh`/`gate-state.mjs`/
`gate-supervisor.mjs` (T6). No `src/**`, `tests/**`, `benchmarks/**`, `world/**`, thesis/DOCX, CI or
contract change; benchmark stamps remain valid.

## Human / architect decisions

No ambiguous deletion or behavioural refactor was proposed, so no blocking approval-queue question
was raised. Deterministic review found no dead imports, unused private helpers or dead functions in
the merged D33 diff (all added helpers/variables are used, verified by `rg` and function-use scans).
Three stale documentation references left or exposed by D33-T5 and the earlier TD-010 link fix were
corrected as comment/doc-only cleanup (explicitly allowed stale-comment/stale-reference maintenance,
no behavioural change).

| Candidate | Decision | Rationale |
|---|---|---|
| Merged D33 diff (`f5dbe87`, feature `6be4161`) | **no cleanup deletion/refactor** | Every added helper/variable is used: `sync_main_before_role`/`state_dir`/`mode_label` (`gate-loop.sh`), `readTasksBranch`/`phaseForBranch`/`worktreeBranch`/`phaseFromOpts`/`legacyStateDir`/`readStatusDir`/`writeStatusDir`/`appendEventDir`/`readEventsDir` (`gate-supervisor.mjs`), `legacyStateDir` (`gate-state.mjs`), `effective_gate`/`approval_gate` (`merge-gate.sh`), `cache_dir` (`Makefile`), `ROLE_DENY_WRITE` README entries (`prepare-worktree-sandbox.py`), node-toolchain warm (`worktree.sh`). Tests pass; no stale comments found in the new code itself. |
| TD-028 `.pi/agents/impl-docs.md:19`, `.pi/roles/auditor.md:67-68`, `automation/workflow/merge-gate.sh:114` | **done — stale reference correction only** | D33-T5 made the README milestone/status row architect-owned in WORKFLOW/roles/WORKFLOW scope tests, but the impl-docs agent prompt still called it auditor-owned and the `merge-gate` post-audit comment still said the auditor commits report/README. D33 also left the auditor role prompt claiming two `FAIL link` entries even though TD-010's link half is resolved (`make audit` now `0 fail`, DOCX WARN only). Text corrected; no control-flow or behaviour change. |
| TD-005/TD-008/TD-009/TD-010/TD-011/TD-014/TD-015/TD-016/TD-017/TD-022 | **unchanged** | Prior decisions stand; none is touched by D33 or by this cleanup. |
| `docs/engineering/BACKLOG.md:552` ("README wording (auditor-owned)") | **not edited — architect-owned** | `BACKLOG.md` is architect-owned and forbidden to the cleaner; recorded in TD-028 for architect housekeeping. |

## Removed / changed

- `.pi/agents/impl-docs.md`: line 19 now says README (status row architect-owned) instead of
  "status rows owned by the auditor".
- `.pi/roles/auditor.md`: lines 67–69 now describe the remaining DOCX checkout-mtime `WARN` (and the
  shallow-clone bench-stamp caveat) instead of the resolved two `FAIL link` entries.
- `automation/workflow/merge-gate.sh`: line 114 comment now states the auditor commits the report
  and the architect may commit README/contract metadata after auditing (comment only).
- `docs/engineering/TECH_DEBT.md`: added TD-028 (**done**) for the three stale references and
  appended the cleanup-D33 deterministic review record. Remaining candidates unchanged.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the cleanup-D32 handoff with this cleanup-D33
  review and READY evidence.
- **No source, test, benchmark, generated artefact, thesis/DOCX, contract, `README.md` or audit file
  changed.** The cleanup delta is limited to the three comment/doc text corrections plus
  `TECH_DEBT.md` and `CLEANUP_ANSWERS.md`.

## Why safe

The cleanup is comment/documentation-only: it changes no executable code, tests, schema, public API,
dependency, benchmark artefact, thesis source or DOCX. It cannot change runtime behaviour or
benchmark numbers; the benchmark stamp `b15a2d4` remains valid (`make audit` reports both bench rows
as `INFO ... only docs/artefacts changed since`) and no re-stamp or waiver is needed. The three
edits align stale text with behaviour already merged in D33-T5 and TD-010; no test is weakened and
no command/scope rule changes.

## Tests / audit

Run in `.worktrees/chore-d33` on `main` (`3334bf4`) plus this cleanup. `.venv/bin` provides Python
3.11.17, ruff 0.17.1, mypy 1.20.2 and pytest.

| Command | Output |
|---|---|
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `166 files already formatted` (`rc=0`) |
| `.venv/bin/mypy --strict src/socius_engine/{domain,graph,orchestrator,inference}` | `Success: no issues found in 47 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `1 failed, 350 passed`; sole failure is the pre-existing D25 `test_tracked_table_is_reproducible_and_labels_indistinguishable` generator-string mismatch (`bench/measurement_v2.py` vs `benchmarks/harness/measurement_v2.py`), reproduced identically on `main`/D33 audit (Round 65) |
| `bash automation/tests/test-workflow.sh` | `All workflow script tests passed.` (`rc=0`), including `PASS  D33-T2 scope delta`, `PASS  D33-T5 README ownership`, the four `D33-T1` sync cases, `PASS  D33-T3 cleanup merge-gate`, and per-branch loop state |
| `node automation/tests/test-prompt-consistency.mjs` | `PASS  prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)` (`rc=0`) |
| `bash -n automation/workflow/*.sh automation/runtime/*.sh automation/tests/*.sh` | rc=0 |
| `node --check automation/workflow/{gate-supervisor,gate-state,approvals,sandbox-config}.mjs` | rc=0 |
| `node --experimental-strip-types --check .pi/extensions/local-sandbox/lib/headless-approvals.ts` and stripped `automation/tests/test-sandbox.ts` | both rc=0 |
| `python3` AST parse of `automation/workflow/prepare-worktree-sandbox.py` | `prepare-worktree-sandbox AST OK` |
| `make audit UV_CACHE_DIR=/tmp/cleanup-d33-uv RUFF_CACHE_DIR=/tmp/cleanup-d33-ruff MYPY_CACHE_DIR=/tmp/cleanup-d33-mypy` | `audit: 0 fail, 1 warn, 8 info` (`rc=0`); WARN is the documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO ... stamped b15a2d4...; only docs/artefacts changed since` |
| `git diff --check` | clean (`rc=0`) |
| `git merge-base --is-ancestor main HEAD` | `rc=0` (`main` `3334bf4` is the branch base) |

Environment notes: `vulture`, `deptry`, `pip-audit` and `shellcheck` are not installed in `.venv`,
so they were not run; `rg` and function-use inspection of the merged D33 diff found no dead code in
the changed files. Integration/concurrency suites were not rerun: D33 and this cleanup change no
Python source or Python tests (workflow/test tooling and docs only), and the Docker daemon socket is
not required to verify this cleanup. `make test-sandbox` needs `tsx`/`typebox`/`typescript` from the
host node toolchain cache and is CI-verified per WORKFLOW `### CI-only verifications`.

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
- TD-028 — **done** in this cleanup (three stale documentation references corrected; `BACKLOG.md:552`
  left for architect housekeeping).

## Handoff

CLEANUP READY — benchmark-neutral cleanup on `main` (`3334bf4`; branch `chore/d33`), cleanup commit
`afd6e2abe7d055e4929ad2db9c6541bc0617b47d`. No deletion or behavioural refactor was applied; three stale documentation
references are corrected (TD-028, done) and TD-005/TD-008/TD-009/TD-010/TD-011/TD-014/TD-015/
TD-016/TD-017/TD-022 are unchanged. No waiver or re-stamp is needed. Auditor can proceed with
`/audit-cleanup`.
