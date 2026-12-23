# AUDIT_ANSWERS

Gate: D68
Round: D68-R1
Status: READY_FOR_AUDIT

Worktree: `.worktrees/d68-local-loop`
Branch: `feature/d68-local-loop`
Contract base: `main` `363e7bf` (TASKS.md Baseline); `git merge main` before final runs → `Already up to date.` (`main` == branch base `a794182`, zero commits either side at merge time)
Benchmark: neutral — no `src/`, prompt, schema, world or benchmark change; manifest untouched; no re-stamp, no provider pair
Lifecycle: feature — tooling/docs only (Makefile, tools, tests, docs/engineering/WORKFLOW.md, README dev-loop block)

Subagents used (all `agentScope="both"`, `confirmProjectAgents=false`, sequential in this worktree — no parallel writers; no built-in `worker`/`tester` dispatched):
- `impl-tooling` — `Makefile`, `tools/doctor.py`, `tools/audit_repo.py`, `tests/unit/test_audit_repo.py`, `tests/unit/test_d68_local_loop.py`
- Lead implementer — `README.md` local-dev-loop block, `docs/engineering/WORKFLOW.md` banner, final verification runs, this evidence file

Environment notes:
- Unit runs used `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY` because this launcher exports provider keys into the process environment; the pre-existing `tests/unit/test_provider_keys.py::test_settings_defaults_to_no_key` isolates `.env` but not inherited env. A clean checkout has no such keys.
- `make test-fast` proof used `DOCKER_HOST=unix:///tmp/d68-missing-docker.sock NEO4J_URI=bolt://127.0.0.1:1` in addition to the unset provider keys, so neither Docker nor Neo4j was reachable.
- `make test-full` reached the integration suite but testcontainers' mapped loopback port is denied by the role Seatbelt profile (`PermissionError: [Errno 1] Operation not permitted` in `testcontainers/core/container.py:371`), an environment-only restriction; no `src/` or test-harness behaviour was changed. The workflow/prompt script tests in the same target ran green; sandbox script is skipped without local `tsx`.

---

## A1 — `make bootstrap` (D68-D1 / T1)

**Claim.** `Makefile:20-33` adds an idempotent `bootstrap`: offline-first `uv sync --frozen --offline || uv sync --frozen` (`:22`), copies `.env.example` → `.env` only when `.env` is absent, sets mode `600`, never overwrites an existing `.env` (`:23-29`), never echoes `.env` values, prints the next steps (`make doctor`, `make test-fast`, `:30-32`), and runs `make doctor` non-fatally at the end (`:33`). It is listed in `.PHONY` (`:14`).

**Commands/output.**
```text
$ make bootstrap   # existing .env
== bootstrap: syncing runtime/venv (offline first, then online fallback) ==
/Users/marcinnisio/Repos/socius-engine/.runtime/bin/uv sync --frozen --offline || .../uv sync --frozen
Checked 44 packages in 0.59ms
bootstrap: .env already exists — left unchanged
Next steps:
  make doctor
  make test-fast
...
doctor: all prerequisites OK

# .env sha256 before == after: bb5cb3885be2698236ca048a854ecf1a0da36c48

# fresh-checkout path (temporarily moved .env aside, restored afterwards):
bootstrap: created .env from .env.example (gitignored; never commit secrets)
created_mode=600
created .env equals .env.example
# second run: created_sha == rerun_sha, unchanged=yes; original restored sha matches
```

## A2 — `make doctor` (D68-D2 / T1)

**Claim.** `tools/doctor.py` (stdlib only, default root repo root, optional `--root`) prints one line per prerequisite with `OK`/`MISSING`, required/optional marker, and a concrete `fix:` for each MISSING (`tools/doctor.py:38-53`, `:486-509`). Checks: runtime/uv required (`:129-150`), venv synced + core imports required (`:153-182`), `.env` with 8 required keys required and key names only — never values (`:24-33`, `:185-203`), Neo4j optional (`:224-270`, note `not needed for make test-fast or the mock loop`), Docker optional (`:322-346`), Node/npm optional for extension tests (`:349-384`), git worktree/branch required (`:387-461`). Exit is non-zero only for a missing **required** item (`:64-66`). No outbound network is needed; non-local Neo4j probing is skipped (`:251-256`).

**Commands/output (real run — all OK, exit 0).**
```text
$ make doctor
OK      uv/runtime (required): .runtime/bin/uv (uv 0.13.5 ...)
OK      venv synced (required): .venv/bin/python (core imports OK)
OK      .env (required): all 8 required keys present
OK      Neo4j (optional): reachable at localhost:7687 (not needed for make test-fast or the mock loop)
OK      Docker (optional): CLI .../docker; unix endpoint .../docker.sock (not needed for make test-fast)
OK      node toolchain (optional): node v22.23.3; npm 10.9.9
OK      git worktree (required): branch feature/d68-local-loop; 7 uncommitted change(s) — commit or stash before a gate
doctor: all prerequisites OK
exit=0
```

**Deliberate missing prerequisite + optional exit rule + no-secret proof (temp root with `.venv`/`.runtime` symlinks).**
```text
# .env present, NEO4J_URI=bolt://127.0.0.1:1 (unreachable) -> only optional MISSING
MISSING Neo4j (optional): not reachable at 127.0.0.1:1 (not needed for make test-fast or the mock loop) | fix: make up
doctor: all required prerequisites OK; optional missing: Neo4j (not needed for make test-fast)
exit=0

# .env removed -> required MISSING with fix, exit 1
MISSING .env (required): .env not found | fix: cp .env.example .env (or run make bootstrap)
doctor: missing required prerequisite(s): .env
exit=1
no secret values printed   # temp .env held SUPER_SECRET_D68_VALUE / SUPER_SECRET_D68_KEY
```

**Tests.** `tests/unit/test_d68_local_loop.py::test_doctor_missing_env_reports_missing_fix_and_nonzero_exit` (`:52`), `::test_doctor_env_missing_keys_names_keys_without_values` (`:66`), `::test_doctor_never_prints_env_secret_values` (`:87`), `::test_doctor_optional_missing_alone_exits_zero` (`:119`), `::test_doctor_required_missing_makes_main_nonzero` (`:139`).

## A3 — `make test-fast` / `make test-full` + existing targets (D68-D3 / T2)

**Claim.** `test-fast` runs `tests/unit tests/contract tests/e2e` (`Makefile:63-64`); `tests/e2e/test_determinism.py` uses `NullAdapter` only (no Neo4j/testcontainers) and is Docker-free. `test-full` runs the full suites as separate pytest invocations (matching CI and avoiding same-basename module collisions across `tests/unit` and `tests/integration`: `tests/unit` and `tests/integration` both contain e.g. `test_d23_settlement.py`, `test_d35_memory.py`) plus `test-workflow.sh`, `test-prompt-consistency.mjs`, and `test-sandbox.ts` when local `tsx` is installed (`Makefile:65-81`); prerequisites (Docker/testcontainers Neo4j for integration+concurrency, Node 22 for script tests) are documented in the target and README (`README.md:168-177`). Existing `test`, `coverage-ratchet`, `lint`, `typecheck`, `audit` definitions are unchanged (`Makefile:61-62,83-102`).

**Commands/output.**
```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY \
  DOCKER_HOST=unix:///tmp/d68-missing-docker.sock NEO4J_URI=bolt://127.0.0.1:1 \
  make test-fast
... (dots) ...
test_fast_rc=0

# companion count run of the same Docker-free set:
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e \
  -o addopts="" -q -p no:cacheprovider
1711 passed, 1 xfailed in 8.21s

$ bash automation/tests/test-workflow.sh
All workflow script tests passed.   # rc=0
$ node automation/tests/test-prompt-consistency.mjs
PASS  prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)

# make test-full reached integration via separate pytest invocation (collection mismatch fixed),
# then hit the Seatbelt loopback restriction: PermissionError: [Errno 1] Operation not permitted
# at testcontainers/core/container.py:371 (environment-only; no src/test change).
```

## A4 — `.PHONY` completeness + regression check (D68-D4 / T2)

**Claim.** `logs` plus `bootstrap`, `doctor`, `test-fast`, `test-full` are in `.PHONY` (`Makefile:14`). `tools/audit_repo.py:245-306` parses Makefile target declarations (ignoring recipes/comments/assignments/directives) and `.PHONY` continuations, reporting a `FAIL` code `phony` for any target not listed; it is wired into the audit check list (`tools/audit_repo.py:693`).

**Tests.** `tests/unit/test_audit_repo.py::test_makefile_phony_fails_when_target_missing` (`:114`), `::test_makefile_phony_passes_on_complete_makefile` (`:141`), `::test_repo_makefile_phony_is_complete` (`:162`); `tests/unit/test_d68_local_loop.py::test_makefile_local_loop_targets_are_declared_and_phony` (`:150`).

**Command/output.**
```text
$ make audit
...
INFO   phony              34 Makefile targets listed in .PHONY Makefile
audit: 0 fail, 0 warn, 10 info
```

## A5 — README dev-loop block + WORKFLOW banner (D68-D5 / T3)

**Claim.** `README.md:154-183` adds the concise local dev loop (`cp .env.example .env` → `make bootstrap` → `make doctor` → `make test-fast` → `make test-full` → `make audit`), states plainly what needs Docker (test-full integration/concurrency, legacy test/test-race, quick-start `make up`/`init-world`/`run`) and what does not (bootstrap/doctor/test-fast/lint/typecheck/audit), and links the existing run loop in Quick start/`RUN_GUIDE.md` §6 without duplicating it; the README status row was not edited. `docs/engineering/WORKFLOW.md:1-7` adds the optional-for-contributors banner at the top, keeps the file in place, keeps the merge-authority/human-approval rule stated (banner and existing roles/approvals text), and makes no table edits.

**Commands/output.**
```text
$ node automation/tests/test-prompt-consistency.mjs
PASS  prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)
$ make audit   # links valid
audit: 0 fail, 0 warn, 10 info
$ test -f docs/engineering/WORKFLOW.md && echo present
present
```

## A6 — behaviour-neutral (D68-D6 / T4)

**Claim.** No `src/`, migration, prompt, world fixture or benchmark change; `tools/prompt_manifest.py` untouched; no dependency changes; no re-stamp or provider pair.

**Commands/output.**
```text
$ git diff --name-only main -- src migrations world prompts benchmarks/results/external benchmarks/harness tools/prompt_manifest.py
(empty)
$ git diff main -- tools/prompt_manifest.py
(empty)
$ git diff --name-only main   # tracked before commit
Makefile
README.md
docs/engineering/WORKFLOW.md
tests/unit/test_audit_repo.py
tools/audit_repo.py
# plus new: tools/doctor.py, tests/unit/test_d68_local_loop.py
```

## A7 — no-regression suites/gates/pins (D68-D6 / T4)

**Commands/output (final runs).**
```text
$ make audit
audit: 0 fail, 0 warn, 10 info        # rc=0

$ make lint
All checks passed!
317 files already formatted           # rc=0

$ make typecheck
Success: no issues found in 115 source files
Success: no issues found in 2 source files   # rc=0

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider
1711 passed, 1 xfailed in 8.21s       # the xfail is the pre-existing D64-OBS-1

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY make coverage-ratchet
PASS: all 5 modules at or above recorded baseline   # rc=0

$ bash automation/tests/test-workflow.sh
All workflow script tests passed.     # rc=0
$ node automation/tests/test-prompt-consistency.mjs
PASS  prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)
```

## A8 — scope boundary (D68-T4 / A8)

**Claim.** Every changed path is inside the active gate header `ImplementerWrite: Makefile, tools, tests, docs/engineering, README.md` (`docs/engineering/TASKS.md:80`); no D69+/D67 scope, no new dependencies, no edits to `TASKS.md`/`BACKLOG.md`/`AUDIT_REPORT.md`/`TECH_DEBT.md`.

**Contract/tooling discrepancy recorded (not silently worked around).** `automation/workflow/check-role-scope.sh implementer main` reports only `README.md` as out-of-scope because its implementer case hard-codes `README.md` as denied (`automation/workflow/check-role-scope.sh:216-222`) and consults `implementer_path_allowed` only for `benchmarks/results|benchmarks/evidence|world` (`:219-221`), despite `TASKS.md:80` declaring `README.md` in `ImplementerWrite:`. The generated sandbox policy does honour that header for `README.md` (`automation/workflow/prepare-worktree-sandbox.py:119-155`), and D68-D5 requires the README dev-loop block. `automation/**` is outside `ImplementerWrite`, so it was not edited here; the architect should reconcile the scope-checker bug (or add automation to a future tooling gate). All other changed files pass the scope check.
```text
$ automation/workflow/check-role-scope.sh implementer main
check-role-scope: implementer has out-of-scope changes since main:
  README.md
rc=1
```

## A9 — tech-debt observations (not fixed in-gate)

1. `check-role-scope.sh` does not honour `ImplementerWrite: README.md` (see A8); a future workflow/tooling gate should make the implementer case use `implementer_path_allowed` for README and add a workflow-script case, preserving the D33-T5 deny when the header does not include README.
2. Worktree `.env` copies can predate newly added `.env.example` keys (this worktree's inherited `.env` lacks `CAPTURE_REJECTIONS`, `REJECTION_EXCERPT_CHARS`, `INTERACTIVE`, `INTERACTIVE_SYSTEM2_EVERY`, `TICKS_PER_DAY`, `NEO4J_READ_*`, `NEO4J_WRITE_*`); `make bootstrap` deliberately preserves an existing `.env`, and `doctor` checks only core required keys, so optional-key drift stays invisible (candidate future `doctor` informational drift check).
3. The D68 brief pointed at `README.md:128-135` as the harness-free mock loop, but those lines are currently the Quick start block; the README local-dev-loop section therefore links `#quick-start` and `docs/guides/RUN_GUIDE.md#6-run-the-simulation` instead of duplicating run commands.
4. `make test-fast`/`make test-full` inherit the developer environment; with `LLM_API_KEY`/`LLM_SYSTEM2_API_KEY` exported, the pre-existing `tests/unit/test_provider_keys.py::test_settings_defaults_to_no_key` fails (not a D68 regression; unchanged).
5. Integration/concurrency via testcontainers cannot complete inside this role's Seatbelt sandbox because the mapped loopback port is denied; target wiring mirrors CI's per-directory pytest invocations, and the environment limitation is disclosed rather than worked around in tests.

## Open questions / contract reconciliation

- A8 above: `README.md` is explicitly listed in the gate's `ImplementerWrite:` and required by D68-D5, but `check-role-scope.sh` still rejects it; no out-of-scope `automation/` change was made. Architect decision: reconcile the scope checker (or amend the gate header/scope) before merge.
