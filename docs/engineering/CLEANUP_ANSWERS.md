# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D60
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d60
Branch: chore/d60
Branch base: 0e3519e (D60 merge 71ed5ed + merge record 0e3519e)
Cleanup commit: 68f019920e10077c828f81b669893b24fc0d4c6d
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D60** (after the Round-127 feature PASS at `c2e1845`,
implementation `509417e` + mock re-stamp `83abb8b`, branch tip `bcb0ac7`, merge `71ed5ed`). Worktree
`.worktrees/chore-d60`, branch `chore/d60`, based on current `main` (`0e3519e`, which carries the
D60 merge record and opens cleanup-D60). `bash automation/workflow/gate-root.sh --status` reports
`Gate: D60`, `Lifecycle: cleanup`, `Branch: chore/d60`,
`Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d60`, `Contains main: yes`,
`Clean: yes`; `git merge main` reports `Already up to date.`

The merged D60 diff (`71ed5ed^1..71ed5ed`, feature audited Round-127 PASS at `c2e1845`) implements
the optional adapter-owned world-geometry seam:

- A1 capability + conformance: additive frozen
  `AdapterCapabilities.supports_coordinates: bool = False` (`simulation/adapter.py:86-96`) and a
  new `coordinates` conformance check (`testing/conformance.py:215-266,379-384`).
- A2 reference adapter + core purity: `simulation/coordinates.py`
  (`CoordinateReferenceAdapter`, `DEMO_COORDINATES`), exported from `simulation/__init__.py:29,58-59`;
  private coordinates/positions; graph still owns topology/time.
- A3 optional host `target_position` payload seam on `MOVE` (`simulation/coordinates.py:130-154`),
  inert to prompts/digest/graph; `WorldFixture` stays `extra="forbid"`.
- A4 D6 answers recorded in `docs/engineering/API.md:505-579`.
- A5 identical manifest pair (`benchmarks/results/external/ab-d60-manifests/base.json` ==
  `new.json`, `mock_restamp`) and mock summary re-stamp moving only `commit`/`wall_s`.
- A6/A7/A9/A10 green suites, strict mypy, lint, manifest/digest compatibility and honest limits.

## Clarification / architect decisions

The cleaner attempted the required blocking approval-queue request before any source or test edit:

```bash
node automation/workflow/approvals.mjs request --role cleaner --gate cleanup-D60 --id C-1 \
  --blocking --question "Cleanup-D60 candidates: (1) delete unused private test helper _scalar in
  tests/integration/test_d60_world_geometry.py:124-128; (2) keep/defer duplication between
  testing/conformance._coerce_point and simulation/coordinates._coerce_point; (3) keep/defer
  ScriptedAdapter._apply_commands MOVE-prefix/duplication mismatch vs CoordinateReferenceAdapter.
  Approve delete/keep/defer?" --options "delete,keep,defer" --default "defer"
```

The sandbox denied the write to `.runtime/approvals/cleanup-D60.jsonl` (`EPERM`, the same constraint
recorded for cleanup-D37/D47/D53..D59):

```text
Error: EPERM: operation not permitted, open
  '/Users/marcinnisio/Repos/socius-engine/.runtime/approvals/cleanup-D60.jsonl'
```

`node automation/workflow/approvals.mjs pending --gate cleanup-D60` reports no pending approvals for
D60. **No answer is recorded**, so per cleaner policy **no source, test, benchmark or harness
deletion/refactor was applied**. Every new candidate stays `candidate` in `TECH_DEBT.md`.

| Candidate | Question intended for the architect | Decision | Rationale |
|---|---|---|---|
| TD-135 `tests/integration/test_d60_world_geometry.py:124-128` | delete/keep/defer: unused private test helper `_scalar` | **candidate — not removed** | Test-only dead helper; deletion is benchmark-neutral but the required decision could not be recorded (`EPERM`). |
| TD-136 `testing/conformance.py:215-228`, `simulation/coordinates.py:41-59` | dedupe/keep/defer: duplicated `_coerce_point` validation | **candidate — not deduplicated** | Cross-layer helper must preserve `_CheckFailure` vs `ValueError` semantics; source refactor needs approval. |
| TD-137 `simulation/coordinates.py:130-154`, `simulation/scripted.py:212-224` | fix/refactor/keep/defer: duplicated command loop and `l:`-prefix `MOVE` mismatch | **candidate — not changed** | Aligning `ScriptedAdapter` changes public reference-adapter behaviour; needs a code/contract gate (already D60 audit A10). |
| TD-138 `testing/conformance.py:251-265`, `docs/engineering/API.md:562-564` | add/keep/defer: conformance does not verify unknown-point `None` contract | **candidate — not added** | Adding the check changes executable `src/` behaviour; future code/test gate. |

Existing candidates were not changed; cleanup-D60 does not provide new approval for any prior
candidate. TD-088 was refreshed only for D60-shifted line numbers in `testing/conformance.py`.

## Removed / changed

- `docs/engineering/TECH_DEBT.md`: added TD-135..TD-138 (`candidate` rows); refreshed TD-088 to the
  D60-shifted `testing/conformance.py` line references (`:303,318-320,338-340,386`); appended the
  cleanup-D60 review section.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the cleanup-D59 handoff with this cleanup-D60
  review and READY evidence.
- **No source, test, benchmark, harness, generated artefact, scenario fixture, thesis/DOCX, contract
  (`TASKS.md`, `BACKLOG.md`), `README.md`, `API.md` or audit file changed.** The cleanup delta is
  register/evidence-only.

## Why safe

The cleanup delta is documentation-only: it changes no Python statement, runtime behaviour, test
expectation, schema, public API, dependency, Cypher query, scenario fixture or benchmark artefact.
`tools/audit_repo.py` reports both bench rows at
`INFO bench stamped 509417e7c26f2f34ce3c53c1e8aa8d37b91e3fef; only docs/artefacts changed since`
(mock stamp stays valid; no re-stamp or waiver). TD-135..TD-138 are recorded without touching code;
the D60 tests continue to pin capability default-off/frozen, conformance pass/reject paths, the
reference adapter's private mapping/positions and optional `target_position` payload handling,
prompt/digest parity with `ScriptedAdapter`, graph topology authority (`E_LOCATION_UNREACHABLE`),
and absence of coordinate fields/values in fixtures, schemas, trace, reports and graph.
`docs/engineering/TASKS.md`, `BACKLOG.md`, `AUDIT_ANSWERS.md` and `AUDIT_REPORT.md` were not edited
by the cleaner.

## Tests / audit

Run in `.worktrees/chore-d60` on the cleanup tree. `.venv/bin` provides Python 3.11, ruff and mypy.

| Command | Output |
|---|---|
| `bash automation/workflow/gate-root.sh --status` | `Gate: D60`, `Lifecycle: cleanup`, `Branch: chore/d60`, worktree matches, `Contains main: yes`, `Clean: yes` |
| `git merge main` | `Already up to date.` (`rc=0`) |
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `272 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/chore-d60-mypy .venv/bin/mypy --strict src/socius_engine` | `Success: no issues found in 97 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` | `1348 passed in 12.43s` (`rc=0`) |
| `make audit` (`tools/audit_repo.py`) | `audit: 0 fail, 1 warn, 9 info` (`rc=0`); WARN is the documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO bench stamped 509417e7c26f2f34ce3c53c1e8aa8d37b91e3fef; only docs/artefacts changed since ...` |
| `git diff --check` | clean (`rc=0`) |

Environment notes: `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY` is used because the sandbox/dev
environment exports provider keys and `tests/unit/test_provider_keys.py::test_settings_defaults_to_no_key`
otherwise fails only on that env artefact. `vulture`, `deptry` and `pip-audit` are not installed in
`.venv` and the sandbox blocks pypi (same as cleanup-D53..D59), so they were not run; `rg` plus AST
unused-import/local/new-symbol inspection of the D60 source and tests found no dead imports, no
unused new production helpers, and the one unused integration-test helper `_scalar` (TD-135). No
Python statement changed relative to the audited D60 tree, so integration and concurrency were not
re-run; the Round-127 feature audit ran the same tree's integration+concurrency suites green
(`2 D60 integration passed`, `199 integration+concurrency passed`) and CI remains verifier.

## Remaining candidates

- New in cleanup-D60: TD-135 unused private integration-test helper `_scalar`; TD-136 duplicated
  `_coerce_point` validation between `testing/conformance.py` and `simulation/coordinates.py`;
  TD-137 duplicated `_apply_commands` and `ScriptedAdapter` `l:`-prefix `MOVE` mismatch (D60 A10);
  TD-138 conformance checker misses the documented unknown-point `None` contract — all `candidate`,
  queue write denied `EPERM`.
- Existing candidates unchanged: TD-008, TD-010, TD-014, TD-015, TD-022, TD-030, TD-031, TD-032,
  TD-033, TD-034, TD-036, TD-037, TD-038, TD-040, TD-041, TD-042, TD-043, TD-044, TD-045, TD-046,
  TD-047, TD-048, TD-049, TD-050, TD-051, TD-052, TD-053, TD-054, TD-056, TD-057, TD-058, TD-059,
  TD-060, TD-061, TD-062, TD-063, TD-064, TD-065, TD-066, TD-067, TD-068, TD-069, TD-070, TD-071,
  TD-072, TD-073, TD-074, TD-075, TD-076, TD-077, TD-078, TD-079, TD-080, TD-081, TD-082, TD-083,
  TD-084, TD-085, TD-086, TD-087, TD-088, TD-089, TD-090, TD-091, TD-092, TD-093, TD-094, TD-095,
  TD-096, TD-097, TD-098, TD-099, TD-100, TD-101, TD-102, TD-103, TD-104, TD-105, TD-106, TD-107,
  TD-108, TD-109, TD-110, TD-111, TD-112, TD-113, TD-114, TD-115, TD-116, TD-117, TD-118, TD-119,
  TD-120, TD-121, TD-122, TD-123, TD-124, TD-125, TD-126, TD-127, TD-128, TD-129, TD-130, TD-131,
  TD-132, TD-133, TD-134.
- TD-010 remains the documented DOCX checkout-mtime check-design WARN (not a repo finding).

## Handoff

CLEANUP READY — commit 68f019920e10077c828f81b669893b24fc0d4c6d (evidence SHA recorded in the follow-up commit); audit against TECH_DEBT.md and CLEANUP_ANSWERS.md.
