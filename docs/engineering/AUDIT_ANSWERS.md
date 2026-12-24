# AUDIT_ANSWERS

Gate: D86-b
Round: D86-b-R1
Status: BLOCKED

Implementer gate: **D86-b** (CI enforcement — workflow/docs/tests-only, no `src/` change).
Branch: `feature/d86b-ci-enforcement` (worktree `.worktrees/d86b-ci-enforcement`). Contract:
`main` (`docs/engineering/TASKS.md`, `Gate: D86-b`, `ImplementerWrite: —`). `main` merged into
the branch before the final runs (`git merge main` → `Already up to date`; both at `03bfb79`).

All code, test, docs and green-gate work for D86-b is complete on this branch. The single blocker
is the architect-owned README truth item called out by **D86-b-D7** (recorded below); the
implementer role may not edit `README.md`.

Gate feature firing counts (recorded sample; zero is a negative result):

- **D86-b parity ratchet: 11/11 tests pass** on this branch in
  `tests/unit/test_d86b_ci_parity.py` (docs-only: text-parses the workflow/docs/Makefile, no
  DB/network/LLM, no new dependency).
- **Pre-gate baseline (`main` @ `03bfb79` blobs in `/tmp/d86b-base`): 9 failed, 2 passed.** The
  9 failures are the new-behaviour assertions: `tests/contract` invocation, `tests/e2e`
  invocation, coverage-ratchet path, `coverage-ratchet` job presence, and the 5 WORKFLOW § CI
  suite-listing assertions. The 2 passing-baseline assertions are regression pins for unchanged
  policy (dispatch-only `on:` block; WORKFLOW dispatch rule) — their delete-the-code mutations are
  recorded in A2 (adding `push:` → 1 failed; deleting the architect dispatch rule → 1 failed).
- **Coverage ratchet (clean env, keys unset): 5/5 modules PASS** (`gatekeeper` 84.76 → 87.5,
  others at baseline) via `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY make coverage-ratchet`, rc=0.
- **Provider arms: 0** (negative result — workflow/docs/tests-only; no `src/`, prompt, schema,
  digest, benchmark or dependency change).

Subagents used: **`impl-tooling`** (`agentScope="both"`, `confirmProjectAgents=false`) edited
`.github/workflows/ci.yml` and `docs/engineering/WORKFLOW.md` only. The lead wrote the ratchet
test and this evidence, reviewed the diff, and ran all checks. No `worker`/`tester` dispatched.

---

## BLOCKED — D86-b-D7 README truth (architect-owned)

`README.md` is denied to the implementer (`docs/engineering/WORKFLOW.md:25` — implementer never
writes `README.md`; `automation/workflow/prepare-worktree-sandbox.py:37-45` denies it for the
implementer role; `docs/engineering/TASKS.md` D86-b-D1 boundary excludes `README.md`).

Clean-tree evidence for the D86-b-D7 condition:

- `README.md:48` (M6 row) ends with **"all CI jobs green"** and claims "CI jobs for
  integration/concurrency/audit".
- `rg -n "workflow_dispatch|dispatch-only|CI runs on demand|all CI jobs green" README.md` finds
  no statement that CI is `workflow_dispatch`-only (only the historical D47 rows at `:70` and
  `:264` mention the D47 change). The M6 row therefore reads as always-on CI green.
- The role guard is enforced: `test -w README.md` → rc=1.

Blocking approval request attempted (the queue is outside the role sandbox allow-list; same
EPERM as D86-a-R1):

```text
$ node automation/workflow/approvals.mjs request --role implementer --blocking \
    --question "D86-b-D7: README.md (architect-owned, not writable by implementer) ends M6 with
      'all CI jobs green' and never states CI is workflow_dispatch-only; architect should apply
      the README wording on main per D86-b-D7" \
    --options "architect-applies-readme,defer,revert" --default "defer"
Error: EPERM: operation not permitted, open '/Users/marcinnisio/Repos/socius-engine/.runtime/approvals/D86-b.jsonl'
rc=1
```

- **Affected file / blocked diff:** `README.md` only; `git diff main -- README.md` is empty.
- **Decision needed:** architect applies the README wording on `main` per D86-b-D7 (the
  D86-a-D8 precedent) and restores/re-runs the implementer handoff for audit. Proposed minimal
  wording (architect may adjust): in `README.md:48` replace `; all CI jobs green` with
  `; all CI jobs green (CI is \`workflow_dispatch\`-only — see [\`docs/engineering/WORKFLOW.md\`](docs/engineering/WORKFLOW.md) § "CI runs on demand")`.
  No other README CI claim was found by the grep above.

---

## A1. T1 / D86-b-D3 — `coverage-ratchet` CI job

`.github/workflows/ci.yml`:

- `:3-4` — `on:` remains `workflow_dispatch:` only; no `push:` or `pull_request:` key (D86-b-D2).
- `:44-54` — new job `coverage-ratchet` (`runs-on: ubuntu-latest`, `actions/checkout@v4`,
  `astral-sh/setup-uv@v3` with `python-version: "3.11"`, `uv sync --frozen`, then
  `make coverage-ratchet`), same style as the existing jobs. The Makefile target
  (`Makefile:83-96`) runs `pytest tests/unit tests/contract tests/e2e` with the five
  `--cov` modules, `--cov-branch`, JSON report, then `tests/coverage_ratchet.py` against
  `tests/coverage_baseline.json`, so one job covers contract, e2e and the D64-D3 ratchet.
- Existing jobs intact: `lint` `:14`, `typecheck` `:24`, `unit` `:34` (keeps
  `--cov-fail-under=60`), `integration` `:56`, `concurrency` `:67`, `workflow-scripts` `:77`,
  `shellcheck` `:128`, `audit` `:135` (keeps `fetch-depth: 0`).

No existing job contract or suite was duplicated/removed; no new dependency.

## A2. T2 / D86-b-D4 — `tests/unit/test_d86b_ci_parity.py`

New docs-only ratchet module (190 lines; text parses `ci.yml`, `WORKFLOW.md` and the `Makefile`
`coverage-ratchet` target; no DB/network/LLM; PyYAML not imported). Tests:

- `test_on_block_is_workflow_dispatch_only` (`:129-133`) — `on:` keys are exactly
  `["workflow_dispatch"]` and no `push:`/`pull_request:` key exists anywhere.
- `test_ci_invokes_previously_unenforced_suite[tests/contract|tests/e2e]` (`:136-150`) — each
  suite is invoked directly in a `run:` command, or the workflow runs `make coverage-ratchet`
  and the Makefile target covers that suite.
- `test_ci_runs_coverage_ratchet_path` (`:153-158`) — a `run:` command runs
  `make coverage-ratchet` or `tests/coverage_ratchet.py`.
- `test_existing_jobs_are_preserved_and_coverage_ratchet_job_added` (`:161-166`) — all 8
  existing jobs are present and `coverage-ratchet` is added, with no duplicate job names.
- `test_workflow_doc_records_dispatch_only_trigger_and_architect_dispatch_rule` (`:169-176`) —
  `WORKFLOW.md` § CI records the `workflow_dispatch`-only trigger, no `push`/`pull_request`,
  the verbatim architect-dispatches-one-`ci.yml`-run-on-`main` rule, and the run-id/job-count
  merge-record rule.
- `test_workflow_doc_ci_section_lists_enforced_suites[...]` (`:179-190`, 5 params) — the CI
  section lists `make coverage-ratchet`, `tests/unit`, `tests/contract`, `tests/e2e`,
  `tests/coverage_ratchet.py`.

Current branch:

```text
$ .venv/bin/python -m pytest tests/unit/test_d86b_ci_parity.py -o addopts="" -v
11 passed in 0.42s
```

Pre-gate baseline (`git show main:<path>` blobs extracted to `/tmp/d86b-base`, same test module):

```text
$ .venv/bin/python -m pytest /tmp/d86b-base/tests/unit/test_d86b_ci_parity.py -o addopts="" -q
9 failed, 2 passed in 0.06s
FAILED test_ci_invokes_previously_unenforced_suite[tests/contract]
FAILED test_ci_invokes_previously_unenforced_suite[tests/e2e]
FAILED test_ci_runs_coverage_ratchet_path
FAILED test_existing_jobs_are_preserved_and_coverage_ratchet_job_added
FAILED test_workflow_doc_ci_section_lists_enforced_suites[...] (5 params)
```

Delete-the-code mutation checks (current files copied to `/tmp/d86b-mut-*`, one pin broken each):

```text
add `push:` under on:                1 failed, 10 passed  (test_on_block_is_workflow_dispatch_only)
drop coverage-ratchet job:           4 failed, 7 passed   (2 suite + ratchet path + jobs)
drop shellcheck job:                 1 failed, 10 passed  (test_existing_jobs_are_preserved...)
drop architect dispatch rule from WORKFLOW.md:
                                     1 failed, 10 passed  (test_workflow_doc_records...)
```

The 2 baseline-passing tests are policy/regression pins (the trigger is already dispatch-only
and the WORKFLOW dispatch rule already exists at baseline); every new enforcement shown by T1/T2
fails on the baseline.

## A3. T3 / D86-b-D5 — `docs/engineering/WORKFLOW.md`

- `:509-519` — § "CI runs on demand (D47 N4, 2026-12-20)" keeps the dispatch-only trigger
  statement and the "**After each gate merge the architect dispatches one `ci.yml` run on
  `main`** ... records its run id and job count ..." rule verbatim (D86-b-D2/D5).
- `:521-526` — new paragraph lists the suites/jobs a dispatched run covers: `lint` (ruff),
  `typecheck` (mypy --strict), `unit` (`tests/unit`, `--cov-fail-under=60`), `coverage-ratchet`
  (`make coverage-ratchet` → `tests/unit` + `tests/contract` + `tests/e2e` with the D64-D3
  branch-coverage ratchet in `tests/coverage_ratchet.py`), `integration`, `concurrency`,
  `workflow-scripts` (3-OS matrix), `shellcheck`, `audit` (`fetch-depth: 0`), and states that
  `tests/contract`, `tests/e2e` and `make coverage-ratchet` are now enforced in CI (closes
  TD-238).
- `docs/engineering/ARCHITECTURE.md` untouched: `:431` is a plan/strategy line ("nightly `bench`
  and `scale-smoke`") rather than a current-state CI contract, and D86-b-D5 only permits an
  ARCHITECTURE edit for a contradicted current-state CI line. Recorded as a housekeeping
  candidate in A7.

## A4. Scope proof (D86-b-D1 / D86-b-D6)

After commit the branch diff vs `main` is exactly the 4 allowed paths (D86-b-D1):

- `.github/workflows/ci.yml`
- `docs/engineering/WORKFLOW.md`
- `tests/unit/test_d86b_ci_parity.py` (new)
- `docs/engineering/AUDIT_ANSWERS.md` (this evidence)

No `src/`, `benchmarks/`, `world/`, `migrations/`, `scenarios/`, `Makefile`, `pyproject.toml`,
`uv.lock`, `tools/`, `automation/`, `.pi/`, `README.md`, `TASKS.md`, `BACKLOG.md`,
`TECH_DEBT.md`, `AUDIT_REPORT.md`, thesis or DOCX change; no existing test touched; no new
dependency. `git diff --check main` → rc=0; `bash automation/workflow/check-role-scope.sh
implementer main` → `check-role-scope: OK (implementer, base=main)`. 0 qualifying paths for
D84-D1 cleanup-skip (`src/`, `benchmarks/`, `world/`, `migrations/`, `scenarios/` untouched).
Zero provider arms; `TECH_DEBT.md` untouched.

## A5. T4 / green gates

All run from this worktree (with `LLM_API_KEY`/`LLM_SYSTEM2_API_KEY` unset for test runs unless
stated):

```text
$ make lint
All checks passed!
330 files already formatted                     (rc=0)

$ make typecheck
Success: no issues found in 115 source files
Success: no issues found in 2 source files     (rc=0)

$ make audit
audit: 0 fail, 0 warn, 12 info                  (rc=0)

$ make test-prompts
PASS  prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows) (rc=0)

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -rs
2019 passed, 1 skipped in 15.06s                (rc=0; +11 D86-b tests; the 1 skip is tests/unit/test_d87_demo_bridge.py:729 environment loopback-bind skip)

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY make coverage-ratchet
coverage ratchet (D64-D3) — baseline: tests/coverage_baseline.json
src/socius_engine/graph/budget.py                 100.0                100.0  PASS
src/socius_engine/graph/serializer.py      99.53703703703704  99.53703703703704  PASS
src/socius_engine/graph/writer.py                 100.0                100.0  PASS
src/socius_engine/orchestrator/gatekeeper.py 84.7560975609756              87.5  PASS
src/socius_engine/orchestrator/validators.py 85.4251012145749  85.4251012145749  PASS
PASS: all 5 modules at or above recorded baseline
                                               (rc=0; total coverage 93.69% ≥ 60%)
```

Exported-keys observation (recorded, not fixed — D86-b-D3/D6; the role launcher exports the
developer's `.env` keys, so `Settings(_env_file=None)` reads them from process env):

```text
$ make coverage-ratchet   # with LLM_API_KEY and LLM_SYSTEM2_API_KEY exported
FAILED tests/unit/test_provider_keys.py::test_settings_defaults_to_no_key
AssertionError: assert (SecretStr('**********') is None)
Required test coverage of 60.0% reached. Total coverage: 93.69%
make: *** [coverage-ratchet] Error 1            (make rc=2, pytest rc=1; the ratchet script is not reached)
```

So the CI job (`ci.yml` has no provider keys) runs the clean-env path — green, 5/5 modules PASS;
with both keys exported locally, the pre-existing `test_provider_keys.py` failure is the only
failure, matching the ground truth recorded at gate promotion.

```text
$ bash automation/workflow/preflight.sh   # pre-commit run
preflight: 0 fail, 2 warn
  WARN feature worktree has uncommitted changes       (expected pre-commit)
  WARN 19 headless sandbox network denials recorded in .runtime/sandbox-denials.jsonl  (pre-existing)
```

No `docs/thesis` link FAIL or DOCX WARN appeared here (`make audit` 0 fail, 0 warn).
Integration/concurrency suites were not re-run: this gate changes no `src/`, schema, migration,
fixture or benchmark file, and the new test uses no DB/network/LLM.

## A6. Notes / candidates for architect housekeeping (no `TECH_DEBT.md` edit)

1. **TD-238** — the CI enforcement gap is closed by this gate (new `coverage-ratchet` job +
   parity ratchet); flip TD-238 at housekeeping.
2. **README D86-b-D7** — blocked item above; architect applies the README wording on `main`
   (D86-a-D8 precedent) before the audit round.
3. **ARCHITECTURE.md:431** — plan/strategy CI line still lists historical/nonexistent jobs
   (`unit+contract`, `e2e-mock`, nightly `bench`, `scale-smoke`, Neo4j service); left untouched
   per D86-b-D5 (not a current-state CI line). Consider a later docs pass if it is read as
   current state.
4. **Baseline-passing pins** — `test_on_block_is_workflow_dispatch_only` and
   `test_workflow_doc_records_dispatch_only_trigger_and_architect_dispatch_rule` guard unchanged
   D47 N4 policy rather than new code; they pass on the pre-gate baseline by design and fail
   under the delete-the-code mutations shown in A2.
