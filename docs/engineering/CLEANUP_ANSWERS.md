# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D31
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d31
Branch: chore/d31
Branch base: 05e2ed8 (D31 merge; main sync not yet applied)
Cleanup commit: 102e89617e18ed1f8fa83caac4d38a0e871ae129
Main sync: BLOCKED — git merge main failed on sandbox denyWrite docs/engineering/TASKS.md
Verdict: BLOCKED
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D31** (after the Round-58 feature PASS at `e719844`/`fc31930`, merge
`05e2ed8`). Worktree `.worktrees/chore-d31`, branch `chore/d31`. The chore branch is based on the
D31 merge `05e2ed8`; current `main` is `4d6243e` (architect merge record + stale-relay doc fixes),
one commit ahead. **This pass is BLOCKED because the required `main` sync cannot be performed inside
the cleaner sandbox** (known TD-023 in `BACKLOG.md`): `git merge main` fails with
`unable to unlink old 'docs/engineering/TASKS.md': Operation not permitted` (the cleaner policy
`denyWrite` protects the contract files). There is no content conflict. The architect must merge
`main` into `chore/d31`, then the cleaner re-verifies on the synced tree and rewrites this file with
`Verdict: READY`.

The merged D31 diff (`05e2ed8^1..05e2ed8`, feature audited at `e719844`, Round 58) deletes
`tools/docker_tcp_relay.py` and changes sandbox/workflow tooling only: Seatbelt Unix-socket
allowlist emission (`seatbelt.ts`, `types.ts`, `index.ts` `allowUnixSockets` + `buildSandboxPolicy()`),
macOS socket `DOCKER_HOST` resolution (`_common.sh`, `role.sh`, `preflight.sh`,
`prepare-worktree-sandbox.py`, `sandbox-config.mjs`), workflow/sandbox tests (`test-workflow.sh`,
`test-sandbox.ts`), and docs/evidence (`README.md` extension, `REPO_MAP.md`, `WORKFLOW.md`,
`AUDIT_ANSWERS.md`/`AUDIT_REPORT.md`). No `src/**`, `tests/**`, `benchmarks/**`, `world/**`,
thesis/DOCX, CI or contract change; benchmark stamps remain valid.

## Blocked — required `main` sync (TD-023)

Command (run in `.worktrees/chore-d31` on clean `05e2ed8`):

```text
$ git merge main --no-edit
error: unable to unlink old 'docs/engineering/TASKS.md': Operation not permitted
Updating 05e2ed8..4d6243e
$ git merge-base --is-ancestor main HEAD; echo rc=$?
rc=1
$ automation/workflow/gate-root.sh --status
Contains main: no
```

`git diff --name-status HEAD main` (the only incoming delta):

```text
M	.pi/roles/implementer.md
M	README.md
M	docs/engineering/AUTONOMY_PLAN.md
M	docs/engineering/TASKS.md
M	docs/engineering/archive/TASKS-HISTORY.md
M	docs/guides/local-sandbox.example.json
```

Mechanism: `.pi/local-sandbox.json` (generated for the cleaner role) lists
`docs/engineering/TASKS.md`, `docs/engineering/BACKLOG.md`, `docs/engineering/AUDIT_REPORT.md`,
`docs/engineering/AUDIT_ANSWERS.md`, `docs/thesis`, `docs/*.docx`, `benchmarks/results`,
`benchmarks/evidence`, `world`, `traces` under `filesystem.denyWrite`; git updated the other five
incoming files in the worktree but could not replace `TASKS.md`, so the fast-forward could not
complete. The partial worktree updates were discarded with `git checkout -- .`; HEAD remains
`05e2ed8`. **Missing evidence:** a chore branch that contains `main` (`git merge-base --is-ancestor
main HEAD` rc=0) plus the final test/audit run on that synced tree. This is the same blocker as
cleanup-D29 (`TD-023` in `BACKLOG.md`); the cleaner must not bypass the sandbox or edit the
contract files. **Architect action required:** merge `main` into `chore/d31`, then re-run the
cleaner.

## Human / architect decisions

No deletion or refactor was proposed or applied, so no blocking approval-queue question was raised.
The merged D31 diff is clean under deterministic review; the two new findings are recorded as
`candidate` in `docs/engineering/TECH_DEBT.md` and left untouched.

| Candidate | Decision | Rationale |
|---|---|---|
| Merged D31 diff (`05e2ed8`, feature `e719844`) | **no cleanup edit** | Every added helper/import is used: `resolve_docker_socket`/`wsl_has_docker_socket` (`_common.sh`), `resolve_docker_socket`/`unix_sockets` (`prepare-worktree-sandbox.py`), `expandUnixSocketPath`/`resolveDockerSocket`/`unixSockets` (`sandbox-config.mjs`), `buildSandboxPolicy`/`loadConfig` exports + `piRequire`/`getAgentDir`/`globalConfigPath`/`guardPaths` (`index.ts`), `seenSockets` (`seatbelt.ts`), `skipped`/`errorCode`/`realPath` (`test-sandbox.ts`). No dead imports, unused private helpers or stale comments introduced; relay deletion is complete in active code/config/tests. |
| TD-024 `.pi/agents/impl-tooling.md:11` | **candidate — unchanged** | The subagent tool/scope list still names the D31-deleted `tools/docker_tcp_relay.py`; missed by A6 scope and by the architect's `4d6243e` stale-relay fixes. `.pi/agents/` is a subagent prompt surface outside the merged D31 diff; architect to confirm whether the cleaner removes the token or folds it into housekeeping. |
| TD-025 `automation/workflow/sandbox-config.mjs:104-114` | **candidate — unchanged** | `unixSockets()` `add()` does not strip a leading `unix://` from `PI_SANDBOX_ALLOW_UNIX_SOCKETS` entries, unlike `prepare-worktree-sandbox.py:203-208`; a `unix:///tmp/a.sock` value would resolve to a cwd-relative bogus path. Behavioural fix, not cleanup scope; hand to architect for a feature gate or explicit acceptance. |
| TD-023 `main` sync blocked by cleaner `denyWrite` | **blocker — architect sync** | Known process debt (`BACKLOG.md` TD-023; also recorded at cleanup-D29). `git merge main` cannot replace `docs/engineering/TASKS.md` inside the cleaner sandbox. Architect must perform the merge before the cleanup can be re-verified READY. |
| TD-005/TD-008/TD-009/TD-010/TD-011/TD-014/TD-015/TD-016/TD-017/TD-022 | **unchanged** | Prior decisions stand; none touched by D31 or by this cleanup. |

## Removed / changed

- `docs/engineering/TECH_DEBT.md`: added **TD-024** (stale `impl-tooling.md` reference to the deleted
  `tools/docker_tcp_relay.py`) and **TD-025** (`sandbox-config.mjs` missing `unix://` strip for
  `PI_SANDBOX_ALLOW_UNIX_SOCKETS`), both `candidate`; appended the cleanup-D31 review record
  (deterministic results, no cleanup deletion/refactor, BLOCKED on `main` sync via TD-023).
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced with this D31 blocked handoff and evidence.
- **No source, test, benchmark, generated artefact, thesis/DOCX, contract or audit file changed.**
  `git diff --name-status` in this commit is limited to the two docs above.

## Why safe

The cleanup diff is documentation-only: it changes no executable code, tests, schema, public API,
dependency, benchmark artefact, thesis source or DOCX. It cannot change runtime behaviour or
benchmark numbers; the benchmark stamp `b15a2d4` remains valid (`tools/audit_repo.py` reports both
bench rows as `INFO ... only docs/artefacts changed since`) and no re-stamp or waiver is needed.
TD-024 and TD-025 are recorded only, not edited; nothing was deleted or refactored.

## Tests / audit

Run in `.worktrees/chore-d31` at `05e2ed8` (the D31 merge; `main` `4d6243e` could not be merged — see
Blocked). `.venv/bin` provides Python 3.11, ruff 0.17.1, mypy and pytest. `make audit` used a temp
cache dir (`UV_CACHE_DIR=/tmp/cleanup-d31-uv`) because the worktree `.runtime` symlink resolves
outside the sandbox `allowWrite`.

| Command | Output |
|---|---|
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `166 files already formatted` (`rc=0`) |
| `.venv/bin/mypy --strict src/socius_engine/{domain,graph,orchestrator,inference}` | `Success: no issues found in 47 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `1 failed, 350 passed`; sole failure is the pre-existing D25 `test_tracked_table_is_reproducible_and_labels_indistinguishable` generator-string mismatch (`bench/measurement_v2.py` vs `benchmarks/harness/measurement_v2.py`), reproduced identically on `main`/D31 audit (Round 58) |
| same with `-k 'not test_tracked_table_is_reproducible_and_labels_indistinguishable'` | `350 passed, 1 deselected` |
| `bash automation/tests/test-workflow.sh` | `All workflow script tests passed.` |
| `node automation/tests/test-prompt-consistency.mjs` | `PASS prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)` |
| `bash -n automation/workflow/_common.sh automation/workflow/preflight.sh automation/workflow/role.sh automation/tests/test-workflow.sh` | `rc=0` |
| `node --check automation/workflow/sandbox-config.mjs` | `rc=0` |
| `NODE_PATH=<pi-release>/node_modules node <pi-release>/node_modules/jiti/lib/jiti-cli.mjs automation/tests/test-sandbox.ts` | `PASS seatbelt: unix-socket allow rules are exact and fail closed`; `PASS policy: config -> SandboxPolicy -> Seatbelt profile resolves ~ and symlinked sockets`; `SKIP seatbelt: ... macOS kernel probe — environment-blocked: nested Seatbelt (listen EPERM: EPERM)`; then the pre-existing proxy suite stops at outer-Seatbelt `listen EPERM: operation not permitted 127.0.0.1` (same as Round-58 audit; repo untouched) |
| `make audit UV_CACHE_DIR=/tmp/cleanup-d31-uv` | `audit: 0 fail, 1 warn, 8 info` (`rc=0`); WARN is the documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO ... stamped b15a2d4...; only docs/artefacts changed since` |
| `.venv/bin/python tools/audit_repo.py` | `audit: 0 fail, 1 warn, 8 info` (same) |
| `git diff --check` | clean (`rc=0`) |
| `git merge main --no-edit` | failed: `error: unable to unlink old 'docs/engineering/TASKS.md': Operation not permitted` (sandbox `denyWrite`; TD-023) |

Environment notes: `vulture`, `deptry`, `pip-audit` and `shellcheck` are not installed in `.venv`,
and the registry/network is denied by the sandbox, so they were not run; manual `rg` inspection of
the merged D31 diff and dead-reference search (`docker_tcp_relay`, `2375`, `relay`) found no dead
imports/helpers/stale comments in the changed code beyond TD-024. Integration/concurrency suites
were not run: D31 changes no Python source or tests and the Docker daemon socket is unreachable in
this outer Seatbelt (`error:EPERM`, recorded by the Round-58 audit). Post-sync re-run is required
before any READY verdict.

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

CLEANUP BLOCKED — architect decision required. The merged D31 diff is clean and no cleanup deletion
or refactor was approved or applied; the docs-only cleanup commit `102e89617e18ed1f8fa83caac4d38a0e871ae129`
records TD-024/TD-025 as candidates on branch `chore/d31` (base `05e2ed8`; this follow-up commit
records the SHA). The required
`main` sync (`4d6243e`) cannot complete in the cleaner sandbox because `denyWrite` protects
`docs/engineering/TASKS.md` (TD-023 in `BACKLOG.md`; same failure as cleanup-D29). Architect: merge
`main` into `chore/d31`, then re-run the cleaner to re-verify on the synced tree (`contains main=yes`)
and rewrite this handoff with `Verdict: READY`. No waiver or re-stamp is needed.
