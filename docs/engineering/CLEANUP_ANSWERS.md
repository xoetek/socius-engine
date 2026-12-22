# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D72
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d72
Branch: chore/d72
Branch base: bb8d4b0 (D72 merge 1b5bbf9 + merge record a47452a + VS Code default bb8d4b0)
Cleanup commit: pending (recorded in the follow-up evidence commit)
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D72** (after the Round-133 feature PASS at `c31ade4`, implementation
`f262671`, merge `1b5bbf9`). Worktree `.worktrees/chore-d72`, branch `chore/d72`, based on current
`main` (`bb8d4b0`, which carries the D72 merge record and opens cleanup-D72).
`bash automation/workflow/gate-root.sh --status` reports `Gate: D72`, `Lifecycle: cleanup`,
`Branch: chore/d72`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d72`,
`Contains main: yes`, `Clean: yes` (at handoff); `git merge main` reports `Already up to date.`

The merged D72 diff (`620fe18..f262671`) is tooling + tests only: `tools/prompt_manifest.py`
(`MANIFEST_VERSION = 2`, deterministic `behaviour_sha256` over the activation/S2/think-clock knobs
read from their defining modules, Event node + matching `recent_events` row + `KNOWS` edge in
`_mock_context`), `tests/unit/test_prompt_manifest.py` (34 passed in file), the identical manifest
pair `benchmarks/results/external/ab-d72-manifests/{base,new,eligibility}.json` and
`docs/engineering/AUDIT_ANSWERS.md`. No `src/` change, no prompt-text change, no fixture or schema
change, no provider pair.

## Clarification / decisions

Deterministic review found **no dead imports, unused private helpers, stale comments or dead tests
in the D72 diff**. Every new symbol in `tools/prompt_manifest.py` is referenced
(`_signature_default`, `_int_literal`, `_ifexp_tests_speak`, `_gatekeeper_think_every`,
`_behaviour_payload`, `_behaviour_hash`, `_mock_agent_location`, `_mock_event_row`, `MOCK_EVENT_KEY`,
`MOCK_EVENT_SUMMARY`, `MOCK_EVENT_TARGET`), every new test helper is used
(`_signature_with_default`, `_assert_only_behaviour_hash_moved`, `_prepare_mock_turn`), and both new
imports (`ast`, `inspect`) are used. Therefore no deletion or refactor was needed and no
approval-queue question was raised; the cleanup delta is register/evidence-only, and every
judgement-call observation was recorded as `candidate` in `TECH_DEBT.md`.

| TD | Question / intent | Decision | Rationale |
|---|---|---|---|
| TD-146 | dedupe the twice-hashed `cognitive_budget` knob in `_behaviour_payload`? | **candidate** | Both copies are disclosed D72-D1 knobs (activation ctor default + `Settings.model_fields`); deduping changes the `behaviour_sha256` payload/manifest bytes and would require regenerating the D72 manifest pair — future tooling gate. |
| TD-147 | update the tool module/helper docstrings for D72 (`behaviour_sha256`, Event/KRAW coverage, "keyword-only" wording)? | **candidate** | Docs-only wording in `tools/`; deferred to a future tooling/code gate rather than adding a non-register edit to this cleanup. |
| TD-064, TD-108 | D72-shifted `tools/prompt_manifest.py` / `test_prompt_manifest.py` line references | **candidate (refreshed)** | Only line references updated with `D72-shifted` notes; no code changed. |
| Existing candidates | prior open rows | **candidate (unchanged)** | Cleanup-D72 provides no new approval for any prior candidate. |

The D72 auditor's non-blocking observations: (1) pending sandbox approval `A-sbx-mxz8of0r-8f48`
for a read-only `git fetch` — operational, architect to deny, not a cleanup edit; (2)
`AUDIT_ANSWERS.md` A3 line-ref nit — implementer/audit file, forbidden to cleaner; (3) duplicate
settings `cognitive_budget` knob — recorded as TD-146.

## Removed / changed

- **No source, test, benchmark/harness, generated artefact, fixture, script, dependency, thesis/DOCX,
  contract (`TASKS.md`, `BACKLOG.md`), `README.md`, `API.md`, `AUDIT_ANSWERS.md` or `AUDIT_REPORT.md`
  change.**
- `docs/engineering/TECH_DEBT.md`: added TD-146 (duplicate `cognitive_budget` hashing in
  `_behaviour_payload`) and TD-147 (D72 docstring drift in `tools/prompt_manifest.py`), both
  `candidate`; refreshed D72-shifted line refs for active candidates TD-064 and TD-108; appended the
  cleanup-D72 review section.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the cleanup-D71 handoff with this cleanup-D72
  review and READY evidence.

## Why safe

The diff is documentation/evidence only in `docs/engineering/`, so no runtime, prompt, schema,
manifest, benchmark or test behaviour can change. The D72 manifest artefacts were re-verified
read-only: `base.json` and `new.json` share sha256
`afc77448f7588fe64ce2569eff923d2a1893c04c863fe6f45a8cf55f38edd6d7`; `eligibility.json` reports
`activation_count: 2`, `pair_required: false`, `verdict: "mock_restamp"`; and a fresh
`tools/prompt_manifest.py manifest --s2 --ticks 1 --context-budget 1200 --fixture world/demo_v1.json`
run is byte-identical to `new.json`. Nothing was deleted or refactored, so no revert test or
approval is needed; the bench stamp remains valid under benchmark-neutral cleanup.

## Tests / audit

Run in `.worktrees/chore-d72` after `git merge main` (`Already up to date.`).

| Command | Output |
|---|---|
| `bash automation/workflow/gate-root.sh --status` | `Gate: D72`, `Lifecycle: cleanup`, `Branch: chore/d72`, worktree matches, `Contains main: yes`, `Clean: yes` |
| `git merge main` | `Already up to date.` (`rc=0`) |
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `275 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/chore-d72-mypy .venv/bin/mypy --strict src/socius_engine` | `Success: no issues found in 97 source files` (`rc=0`) |
| `.venv/bin/python -m pytest tests/unit/test_prompt_manifest.py -q -o addopts="" -p no:cacheprovider` | `34 passed in 1.34s` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` | `1406 passed in 6.95s` (`rc=0`) |
| `make audit` (post-commit tree) | `audit: 0 fail, 0 warn, 9 info` (`rc=0`); both bench rows `stamped b58261c...; benchmark-neutral cleanup since (tests/imports/deletions)` |
| `bash automation/workflow/check-role-scope.sh cleaner main` | `check-role-scope: OK (cleaner, base=main)` |

Environment notes: `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY` is used because the dev environment
exports provider keys and `tests/unit/test_provider_keys.py::test_settings_defaults_to_no_key`
otherwise fails only on that env artefact. `vulture`, `deptry` and `pip-audit` are not installed in
`.venv` and the sandbox blocks pypi, so they were not run; `rg` plus AST/source inspection of every
new D72 symbol was used instead. Only docs/evidence files changed, with no `src/`, test, bench or
harness statement change, so integration/concurrency were not re-run; the D72 feature audit ran them
green (`199 passed`) on the same engine code.

## Remaining candidates

- New in cleanup-D72 (both `candidate`, not changed): TD-146 duplicate `cognitive_budget` hashing in
  `tools/prompt_manifest.py::_behaviour_payload`; TD-147 D72 docstring drift in
  `tools/prompt_manifest.py` module/helper docstrings.
- Existing candidates unchanged (line refs refreshed for TD-064 and TD-108 only): TD-008 (deferred to
  D69), TD-022, TD-030, TD-032, TD-036, TD-045, TD-046, TD-048, TD-049, TD-056, TD-057, TD-058,
  TD-059, TD-060, TD-061, TD-062, TD-063, TD-064, TD-065, TD-066, TD-067, TD-068, TD-069, TD-071,
  TD-072, TD-073, TD-074, TD-075, TD-076, TD-077, TD-078, TD-079, TD-080, TD-081, TD-082, TD-083,
  TD-084, TD-086, TD-087, TD-088, TD-089, TD-090, TD-091, TD-092, TD-093, TD-094, TD-095, TD-096,
  TD-097, TD-099, TD-100, TD-101, TD-102, TD-103, TD-105, TD-106, TD-107, TD-108, TD-109, TD-110,
  TD-111, TD-112, TD-113, TD-114, TD-115, TD-116, TD-117, TD-118, TD-119, TD-120, TD-121, TD-122,
  TD-123, TD-124, TD-125, TD-126, TD-127, TD-128, TD-129, TD-130, TD-131, TD-132, TD-133, TD-134,
  TD-136, TD-137, TD-138, TD-139, TD-140, TD-141, TD-142, TD-144, TD-145, TD-146, TD-147.
- `done`/`rejected` rows not re-opened: TD-001..007, TD-009, TD-010, TD-011, TD-012, TD-013, TD-014,
  TD-015, TD-017, TD-020, TD-021, TD-024, TD-025, TD-028, TD-031, TD-033, TD-034, TD-035, TD-037,
  TD-038, TD-039, TD-040, TD-041, TD-042, TD-043, TD-044, TD-047, TD-050, TD-051, TD-052, TD-053,
  TD-054, TD-055, TD-070, TD-085, TD-098, TD-104, TD-135, TD-143.

## Handoff

CLEANUP READY — commit pending (recorded in the follow-up evidence commit); audit against TECH_DEBT.md and CLEANUP_ANSWERS.md.
