# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D31
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d31
Branch: chore/d31
Branch base: 05e2ed8 (D31 merge)
Cleanup commit: 8a86274c38a48bb2f05f896b1812b0b1412948cf
Main merge: 95820e6 (merged main 9262d0b; contains main=yes)
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D31** (after the Round-58 feature PASS at `e719844`/`fc31930`, merge
`05e2ed8`). Worktree `.worktrees/chore-d31`, branch `chore/d31`. Current `main` (`9262d0b`, which
carries the D31 A8 RED record and the cleanup-D31 blocked-handoff triage) is contained in the branch
via merge commit `95820e6`; `git merge-base --is-ancestor main HEAD` returns `rc=0`
(`gate-root.sh --status`: `Contains main: yes`). The earlier `BLOCKED` handoff (`102e896`/`da92e67`,
cleaner sandbox `denyWrite` on `docs/engineering/TASKS.md`, known TD-023 in `BACKLOG.md`) was
triaged by the architect; `105307e` cleared the stale blocked file and this pass re-verifies the
synced tree, records `Verdict: READY`, and commits the chore branch. The cleanup delta is docs-only:
`docs/engineering/TECH_DEBT.md` and `docs/engineering/CLEANUP_ANSWERS.md`. No source, test,
benchmark, generated artefact, thesis/DOCX, contract (`TASKS.md`, `BACKLOG.md`), `.pi/**` or audit file
was edited.

The merged D31 diff (`05e2ed8^1..05e2ed8`, feature audited at `e719844`, Round 58) deletes
`tools/docker_tcp_relay.py` and changes sandbox/workflow tooling only: Seatbelt Unix-socket
allowlist emission (`seatbelt.ts`, `types.ts`, `index.ts` `allowUnixSockets` + `buildSandboxPolicy()`),
macOS socket `DOCKER_HOST` resolution (`_common.sh`, `role.sh`, `preflight.sh`,
`prepare-worktree-sandbox.py`, `sandbox-config.mjs`), workflow/sandbox tests (`test-workflow.sh`,
`test-sandbox.ts`), and docs/evidence (`README.md` extension, `REPO_MAP.md`, `WORKFLOW.md`,
`AUDIT_ANSWERS.md`/`AUDIT_REPORT.md`). No `src/**`, `tests/**`, `benchmarks/**`, `world/**`,
thesis/DOCX, CI or contract change; benchmark stamps remain valid.

## Human / architect decisions

No new ambiguous deletion or refactor was proposed in this re-verify pass, so no blocking
approval-queue question was raised. The prior cleanup review's decisions stand: the merged D31 diff
is clean under deterministic review, TD-024 and TD-025 are recorded as `candidate`, and nothing was
deleted or refactored.

| Candidate | Decision | Rationale |
|---|---|---|
| Merged D31 diff (`05e2ed8`, feature `e719844`) | **no cleanup edit** | Every added helper/import is used: `resolve_docker_socket`/`wsl_has_docker_socket` (`_common.sh`), `resolve_docker_socket`/`unix_sockets` (`prepare-worktree-sandbox.py`), `expandUnixSocketPath`/`resolveDockerSocket`/`unixSockets` (`sandbox-config.mjs`), `buildSandboxPolicy`/`loadConfig` exports + `piRequire`/`getAgentDir`/`globalConfigPath`/`guardPaths` (`index.ts`), `seenSockets` (`seatbelt.ts`), `skipped`/`errorCode`/`realPath` (`test-sandbox.ts`). No dead imports, unused private helpers or stale comments introduced; relay deletion is complete in active code/config/tests. |
| TD-024 `.pi/agents/impl-tooling.md:11` | **candidate — unchanged** | The subagent tool/scope list still names the D31-deleted `tools/docker_tcp_relay.py`; missed by A6 scope and by the architect's `4d6243e` stale-relay fixes. `.pi/agents/` is a subagent prompt surface outside the merged D31 diff and outside the docs-only re-verify scope; architect to confirm whether the cleaner removes the token or folds it into housekeeping. |
| TD-025 `automation/workflow/sandbox-config.mjs:104-114` | **candidate — unchanged** | `unixSockets()` `add()` does not strip a leading `unix://` from `PI_SANDBOX_ALLOW_UNIX_SOCKETS` entries, unlike `prepare-worktree-sandbox.py:203-208`; a `unix:///tmp/a.sock` value would resolve to a cwd-relative bogus path. Behavioural fix, not cleanup scope; hand to architect for a feature gate or explicit acceptance. |
| TD-023 `main` sync blocked by cleaner `denyWrite` | **resolved by architect** | The architect merged `main` (`9262d0b`) into `chore/d31` at `95820e6`; `contains main=yes`, no content conflict. The stale `BLOCKED` handoff was cleared in `105307e`. |
| TD-005/TD-008/TD-009/TD-010/TD-011/TD-014/TD-015/TD-016/TD-017/TD-022 | **unchanged** | Prior decisions stand; none touched by D31 or by this cleanup. |

## Removed / changed

- `docs/engineering/TECH_DEBT.md`: updated the cleanup-D31 review record to the synced-tree
  `Verdict: READY` state (`Main merge: 95820e6` containing `9262d0b`), recording the deterministic
  results and that no cleanup deletion/refactor was applied; TD-024 and TD-025 remain `candidate`.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the cleared handoff with this synced-tree D31
  cleanup review and READY evidence.
- **No source, test, benchmark, generated artefact, thesis/DOCX, contract or audit file changed.**
  The branch delta above the synced `main` is limited to `docs/engineering/TECH_DEBT.md` and
  `docs/engineering/CLEANUP_ANSWERS.md`.

## Why safe

The cleanup diff is documentation-only: it changes no executable code, tests, schema, public API,
dependency, benchmark artefact, thesis source or DOCX. It cannot change runtime behaviour or
benchmark numbers; the benchmark stamp `b15a2d4` remains valid (`tools/audit_repo.py` reports both
bench rows as `INFO ... only docs/artefacts changed since`) and no re-stamp or waiver is needed.
TD-024 and TD-025 are recorded only, not edited; nothing was deleted or refactored.

## Tests / audit

Run in `.worktrees/chore-d31` on the synced tree (`95820e6` contains `main` `9262d0b`) plus this
docs-only cleanup. `.venv/bin` provides Python 3.11.17, ruff 0.17.1, mypy and pytest. `make audit`
used a temp cache dir (`UV_CACHE_DIR=/tmp/cleanup-d31-uv-reverify`) because the worktree `.runtime`
symlink resolves outside the sandbox `allowWrite`.

| Command | Output |
|---|---|
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `166 files already formatted` (`rc=0`) |
| `.venv/bin/mypy --strict src/socius_engine/{domain,graph,orchestrator,inference}` | `Success: no issues found in 47 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `1 failed, 350 passed`; sole failure is the pre-existing D25 `test_tracked_table_is_reproducible_and_labels_indistinguishable` generator-string mismatch (`bench/measurement_v2.py` vs `benchmarks/harness/measurement_v2.py`), reproduced identically on `main`/D31 audit (Round 58) |
| `bash automation/tests/test-workflow.sh` | `All workflow script tests passed.` (`rc=0`) |
| `node automation/tests/test-prompt-consistency.mjs` | `PASS prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)` (`rc=0`) |
| `bash -n automation/workflow/*.sh automation/runtime/*.sh automation/tests/*.sh` | `bash -n OK` (`rc=0`) |
| `node --check automation/workflow/sandbox-config.mjs` | `node --check OK` (`rc=0`) |
| `NODE_PATH=<pi-release>/node_modules node <pi-release>/node_modules/jiti/lib/jiti-cli.mjs automation/tests/test-sandbox.ts` | `PASS seatbelt: unix-socket allow rules are exact and fail closed`; `PASS policy: config -> SandboxPolicy -> Seatbelt profile resolves ~ and symlinked sockets`; `SKIP seatbelt: ... macOS kernel probe — environment-blocked: nested Seatbelt (listen EPERM: EPERM)`; then the pre-existing proxy suite stops at outer-Seatbelt `listen EPERM: operation not permitted 127.0.0.1` (same as Round-58 audit; repo untouched) |
| `make audit UV_CACHE_DIR=/tmp/cleanup-d31-uv-reverify` | `audit: 0 fail, 1 warn, 8 info` (`rc=0`, after this evidence file exists so `docs/engineering/README.md`'s link resolves); WARN is the documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO ... stamped b15a2d4...; only docs/artefacts changed since` |
| `git diff --check` | clean (`rc=0`) |
| `git merge-base --is-ancestor main HEAD` | `rc=0` (`main` `9262d0b` contained via `95820e6`) |

Environment notes: `vulture`, `deptry`, `pip-audit` and `shellcheck` are not installed in `.venv`,
and the registry/network is denied by the sandbox, so they were not run; manual `rg` inspection of
the merged D31 diff and dead-reference search (`docker_tcp_relay`, `2375`, `relay`) found no dead
imports/helpers/stale comments in the changed code beyond TD-024. Integration/concurrency suites
were not run: D31 changes no Python source or tests and the Docker daemon socket is unreachable in
this outer Seatbelt (`error:EPERM`, recorded by the Round-58 audit). D31's A8 CI run `50521434284`
is red on Windows `test-workflow.sh` (9/10); the queued **D32** remediation is separate and this
docs-only cleanup does not fix or mask it.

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
- TD-024 — `.pi/agents/impl-tooling.md:11` still lists deleted `tools/docker_tcp_relay.py`; candidate
  for architect decision (remove the token or housekeeping).
- TD-025 — `automation/workflow/sandbox-config.mjs` does not strip `unix://` from
  `PI_SANDBOX_ALLOW_UNIX_SOCKETS`; candidate for a feature gate or explicit acceptance.

## Handoff

CLEANUP READY — docs-only benchmark-neutral cleanup on synced `main` (`95820e6` contains `9262d0b`),
cleanup commit `8a86274c38a48bb2f05f896b1812b0b1412948cf` (this evidence update records the SHA). No cleanup deletion or
refactor was applied; TD-024/TD-025 remain candidates, and TD-005/TD-008/TD-009/TD-010/TD-011/TD-014/
TD-015/TD-016/TD-017/TD-022 are unchanged. No waiver or re-stamp is needed. Auditor can proceed with
`/audit-cleanup`.
