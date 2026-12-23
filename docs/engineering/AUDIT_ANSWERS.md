# AUDIT_ANSWERS

Gate: D84
Round: D84-R1
Status: READY_FOR_AUDIT

Implementer gate: D84 (process diet — docs/tooling-only gates skip the cleanup cycle, dead-ref
evidence-register skip, two policy lessons).
Branch: `feature/d84-process-diet` (worktree `.worktrees/d84-process-diet`).
Baseline: `main` `6422247`; `git merge main --no-edit` before the final test/commit (recorded in A7).
Subagents used: `impl-tooling` (authored `tools/audit_repo.py` and `tests/unit/test_audit_repo.py`
only). The lead authored the `WORKFLOW.md` policy section, reviewed the diff, ran all verification
and evidence commands, and wrote this file.

Gate feature fired count: **dead-ref evidence-register skip fired for 2 registers** (both
`docs/engineering/AUDIT_REPORT.md` and `docs/engineering/AUDIT_ANSWERS.md` excluded from the scan:
`docs` counted 33 → 31 in `make audit`, 0 fail); **D84 is cleanup-skip eligible**: its diff has
**0 files** under `src/`, `benchmarks/`, `world/`, `migrations/`, `scenarios/` (A3), so the
architect skips the cleanup-D84 cycle and folds the register updates into housekeeping. Provider
arms: **0** (negative result — docs/tools/tests-only gate per D84-D5, no provider pair).

## A1. Policy diff (D84-D1, D84-D3)

`docs/engineering/WORKFLOW.md`:

- **Cleanup-skip rule + trade-off**: new section `### Docs/tooling-only gates skip the cleanup cycle (D84-D1/D3)`
  at `docs/engineering/WORKFLOW.md:429-438`: a gate whose merged diff contains no `src/`,
  `benchmarks/`, `world/`, `migrations/`, or `scenarios/` change is docs/tooling-only; after
  auditor PASS + merge the architect folds register updates into housekeeping and opens no cleanup
  worktree/loop; a gate touching those paths keeps the full `cleaner -> auditor` cleanup. The
  trade-off is stated explicitly at `:436-437` (clean-room second look on a small docs/tool diff
  traded for one full cycle; `src/` gates keep it). The worktree-lifecycle step 6 carries the
  matching exception cross-reference at `:334-337`.
- **Cleanup gate header slug lesson**: `docs/engineering/WORKFLOW.md:440-442` — `Gate: <slug>` +
  `Lifecycle: cleanup`, never `Gate: cleanup-<slug>`, because the conductor matches `cleanup-$gate*`
  and would expect `cleanup-cleanup-<slug>` (cost: one wasted auditor run + stopped loop at
  cleanup-D67).
- **`ImplementerWrite` for `src`-adding gates lesson**: `docs/engineering/WORKFLOW.md:444-447` — a
  gate adding executable `src/` lines must declare `benchmarks/results` in its `ImplementerWrite:`
  header so the mock re-stamp is allowed (cost: a BLOCKED handoff at D81).
- **TASKS header guidance**: `TASKS.md` is architect-owned and hard-denied to the implementer; the
  WORKFLOW section records that the `TASKS.md` header guidance carries the same rule and is written
  by the architect at housekeeping (`docs/engineering/WORKFLOW.md:437-438`). Housekeeping handoff
  recorded in A7.

Command / evidence: `git diff -- docs/engineering/WORKFLOW.md` (diff shown in A3's changed-file
list; `nl -ba` line numbers above) and `make audit` 0 fail (A5).

## A2. `check_dead_references` evidence-register skip (D84-D2)

`tools/audit_repo.py`:

- Exact-file skip tuple `DEAD_REF_SKIP_FILES = ("docs/engineering/AUDIT_REPORT.md",
  "docs/engineering/AUDIT_ANSWERS.md")` at `tools/audit_repo.py:219-225` (comment records the
  D78/D80 friction and why it is exact-file, not a prefix).
- Skip applied in `check_dead_references` at `tools/audit_repo.py:253-270`:
  `if rel.startswith(DEAD_REF_SKIP_PREFIXES) or rel in DEAD_REF_SKIP_FILES: continue`
  (`:269`), docstring updated at `:256-262`; existing archive/architecture skips and
  allowlist/placeholder rules unchanged.

Tests in `tests/unit/test_audit_repo.py`:

- `test_dead_reference_skips_evidence_registers` (`tests/unit/test_audit_repo.py:241`) — dead
  synthetic/abbreviated tokens in both registers are skipped (0 FAIL; INFO message pins 0 docs
  scanned for the register-only tree).
- `test_dead_reference_still_fails_in_normal_docs_with_registers_present`
  (`tests/unit/test_audit_repo.py:267`) — with both registers present, dead paths in
  `docs/engineering/WORKFLOW.md` and `README.md` still FAIL.
- `test_dead_reference_fails_in_similarly_prefixed_non_register_doc`
  (`tests/unit/test_audit_repo.py:288`) — `AUDIT_REPORT_EXTRA.md` / `AUDIT_ANSWERS_EXTRA.md` still
  FAIL, proving the skip is exact-file and not a prefix.
- `test_dead_reference_skip_files_are_exact_paths` (`tests/unit/test_audit_repo.py:309`) — pins the
  exact skip constants.

Commands / outputs:

```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit/test_audit_repo.py -q -o addopts="" -p no:cacheprovider
30 passed in 0.16s

$ UV_CACHE_DIR="$PWD/.venv/.cache/uv" make audit
audit: 0 fail, 0 warn, 12 info
INFO dead-ref           1491 path-like tokens checked in 31 docs; 26 allowlisted/historical
INFO bench              stamped f2abae18fafcfbd6e56c732921fa407bd3252024; benchmark-neutral cleanup since (tests/imports/deletions) benchmarks/results/summary.csv
INFO bench              stamped f2abae18fafcfbd6e56c732921fa407bd3252024; benchmark-neutral cleanup since (tests/imports/deletions) benchmarks/results/ablations/summary.csv
INFO gate-status        README gate-status block matches 118 closed gates README.md
```

(The before-skip audit scanned both registers — 33 docs; with the exact-file skip both are excluded,
31 docs, 0 fail.)

## A3. Diff scope proof (cleanup-skip eligibility)

Changed files on the branch (the whole gate; docs/tools/tests only):

```text
$ git diff --name-status main...HEAD
M	docs/engineering/AUDIT_ANSWERS.md
M	docs/engineering/WORKFLOW.md
M	tests/unit/test_audit_repo.py
M	tools/audit_repo.py

$ git diff --name-only main...HEAD -- src benchmarks world migrations scenarios automation Makefile pyproject.toml uv.lock prompts docs/thesis
(empty)

$ git diff --name-only main...HEAD | grep -E '^(src/|benchmarks/|world/|migrations/|scenarios/)'
(empty; rc=1)
```

No `src/`, `benchmarks/`, `world/`, `migrations/`, `scenarios/`, `automation/`, `Makefile`,
dependency, prompt/schema, thesis or DOCX change. The branch diff is eligibly docs/tooling-only
under the D84-D1 rule; cleanup-D84 is skipped.

## A4. Behaviour-neutral / manifest unchanged / zero provider arms

- No `src/`/prompt/schema/dependency/benchmark/Makefile change (`git diff --name-only main...HEAD --
  src benchmarks world migrations scenarios automation Makefile pyproject.toml uv.lock prompts` is
  empty; A3). `tests/coverage_baseline.json` unchanged and `make coverage-ratchet` green (A5).
- Prompt manifest pair (V1) generated at baseline `main` and at the implementation tree:
  - base `/tmp/d84-base-manifest.json` sha256
    `d2c2f51f003586aa8562b10b12d521b1f09155ba70f69302608761695ae5a7e3`
  - new `/tmp/d84-new-manifest.json` sha256
    `d2c2f51f003586aa8562b10b12d521b1f09155ba70f69302608761695ae5a7e3`
  - `prompt_manifest.py eligibility --activation-count 0` → `manifest_pair.hashes_equal: true`,
    `changed_hashes: []`, `changed_fields: []`, `verdict: "pair_required"`, `reasons:
    ["no_prior_activation"]`. Recorded as the negative activation result (0 prior activations) and
    by D84-D5 this docs/tools/tests-only gate runs **zero provider arms** (out of scope by gate
    contract); the manifest itself is byte-identical, so no prompt-affecting surface moved.
- Benchmark rows remain stamped `f2abae18fafcfbd6e56c732921fa407bd3252024` with `benchmark-neutral
  cleanup since` (`make audit`, A2); no re-stamp, no new artefact.

## A5. Suites / lint / typecheck / audit / workflow / prompts / status / coverage / scope

```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider
1950 passed in 8.76s

$ .venv/bin/ruff check . && .venv/bin/ruff format --check .
All checks passed!
322 files already formatted

$ MYPY_CACHE_DIR=/tmp/d84-mypy .venv/bin/mypy --strict src/socius_engine
Success: no issues found in 115 source files
$ MYPY_CACHE_DIR=/tmp/d84-mypy .venv/bin/mypy --strict --follow-imports=silent tests/conftest.py tests/helpers.py
Success: no issues found in 2 source files

$ UV_CACHE_DIR="$PWD/.venv/.cache/uv" make audit
audit: 0 fail, 0 warn, 12 info

$ bash automation/tests/test-workflow.sh
All workflow script tests passed.

$ node automation/tests/test-prompt-consistency.mjs
PASS  prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)

$ .venv/bin/python tools/gate_status.py --check
gate-status: README block matches 118 closed gates

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY UV_CACHE_DIR="$PWD/.venv/.cache/uv" make coverage-ratchet
PASS: all 5 modules at or above recorded baseline

$ bash automation/workflow/check-role-scope.sh implementer main
check-role-scope: OK (implementer, base=main)

$ git diff --check
(clean, rc=0)
```

Note (environment, not a code finding): `tools/` is deliberately excluded from the repo ruff scope
(`pyproject.toml:95`), so a literal per-file
`uv run ruff check tools/audit_repo.py tests/unit/test_audit_repo.py` exits 1 on the baseline's 46
pre-existing findings in that script; project-scope `ruff check .` / `ruff format --check .` are
green and the D84 diff adds zero ruff findings (recorded as candidate D84-C1 in A7).

## A6. Scope boundary

- Gate: D84 only. Edited paths: `docs/engineering/WORKFLOW.md`,
  `tools/audit_repo.py`, `tests/unit/test_audit_repo.py`,
  `docs/engineering/AUDIT_ANSWERS.md`. Nothing else.
- Hard-owned files untouched: `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `TECH_DEBT.md`,
  `README.md`, benchmark artefacts, `world/**`, DOCX/thesis. No `src/` change, no provider run,
  no gate-loop state-machine change, no deletion/cleanup-allowance change.
- Cross-domain: `tools/` + its unit tests were authored by `impl-tooling`; the lead authored the
  workflow policy and evidence. No subagent touched outside its domain.

## A7. Candidates + housekeeping handoff (for the architect's fold)

The implementer did not edit `TECH_DEBT.md` (hard-denied); the post-merge housekeeping fold should
record D84's register updates and skip the cleanup-D84 worktree/loop per D84-D1/D4:

- **Housekeeping — `TASKS.md` header guidance**: fold the D84-D1/D3 rules (cleanup-skip eligibility,
  cleanup header slug `Gate: <slug>` + `Lifecycle: cleanup`, `ImplementerWrite:` must include
  `benchmarks/results` for `src`-adding gates) into the `TASKS.md` header guidance, as required by
  D84-D1/T1; the implementer could not edit `TASKS.md` and recorded the policy copy in
  `docs/engineering/WORKFLOW.md:429-447`.
- **Housekeeping — D84 register updates**: record the D84 review/candidates below; `TASKS.md`
  records `Lifecycle: merged` with the cleanup skip. No cleanup-D84 worktree/loop.
- **D84-C1 (candidate, tooling)**: `tools/` is excluded from the ruff config
  (`pyproject.toml:95`), and `tools/audit_repo.py` carries 46 pre-existing ruff findings and format
  drift; per-file ruff invocation therefore fails on the baseline too. D84 added zero new findings
  and did not reformat the 970-line maintenance script (out of scope / would be an unrelated large
  diff). Candidate for a future tooling cleanup gate if `tools/` is brought into lint scope.
- **D84-C2 (candidate / review note on the fix itself)**: skipping the two evidence registers is an
  exact-file but whole-document exemption: genuinely stale repo paths quoted in
  `AUDIT_REPORT.md`/`AUDIT_ANSWERS.md` will no longer be flagged. This is accepted for D84-D2
  because the registers legitimately quote synthetic/abbreviated commands and outputs (D78/D80
  repairs); a optional future refinement is to scan only prose outside code spans/fenced output or
  allowlist only synthetic tokens rather than the whole file.
- **Open question / architecture note**: none blocking. The `TASKS.md` header-guidance copy remains
  the architect's housekeeping item (A1/A7); everything else in D84 is complete in this branch.
