# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D74
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d74
Branch: chore/d74
Branch base: ffc6569 (D74 merge 6935980 + merge record 5a0039a + VS Code default e310f0d + archive/index ffc6569)
Cleanup commit: 22e7f1a5d07dc40ced89bed22a0f677316eb5957
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D74** (after the Round-138 feature PASS at `e39e4f3`/`ed56d0c`,
implementation `12e4358`, merge `6935980`). Worktree `.worktrees/chore-d74`, branch `chore/d74`,
based on current `main` (`ffc6569`, which carries the D74 merge record and opens cleanup-D74).
`bash automation/workflow/gate-root.sh --status` reports `Gate: D74`, `Lifecycle: cleanup`,
`Branch: chore/d74`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d74`,
`Contains main: yes`, `Clean: yes` (at handoff); `git merge main` reports `Already up to date.`

The merged D74 diff (`944036c..6935980`, 21 files) adds the shared question predicate
(`domain/questions.py` + `domain/__init__.py` re-exports), the bounded `PYTANIA` section and
Event-node/caller-row merge in `context_builder.py`, the pinned `QUESTION_ANSWER_CLAUSE` in
`turn.py`, metrics delegation to the shared predicate, the mock question row in
`tools/prompt_manifest.py`, three D74 test files plus manifest/context pins, and the recorded
80-tick pair/manifests/mock re-stamp evidence. No contract, thesis, world, scenario or dependency
files changed.

## Clarification / decisions

Deterministic review with `ruff`, `mypy --strict`, `pytest`, `rg` and AST/source inspection found
**no dead imports, unused D74 private helpers, stale D74-introduced comments or dead D74 tests**.
Every D74-added production symbol/helper is referenced, metrics has no local token copy, and the
new test helpers are used. Three additive tests close untested existing D74-D2 behaviour (TD-158);
every judgement-call observation was left unchanged and recorded as `candidate` (TD-159..TD-164).
The approval queue is not writable in this worktree (`.runtime/approvals` -> `not-writable`), so no
ambiguous deletion or refactor was made and no queue request could be recorded.

| TD | Question / intent | Decision | Rationale |
|---|---|---|---|
| TD-158 | pin D74-D2 merge/target/LOCATION behaviour? | **done** | Added three additive tests in `tests/unit/test_d74_question_followthrough.py` for existing D74 behaviour (Event-node visibility/owner metadata surviving caller-row summary override; `_row_targets` `target`/`targets` fallbacks; LOCATION-visibility eligibility). No source change. |
| TD-159 | fix witness addressing approximation (D74-A9 #1)? | **candidate** | Stimulus/participant read change (D46 payload collapses listener+witness); behaviour change outside cleanup scope. |
| TD-160 | carry graph target metadata for persistence (D74-A9 #2)? | **candidate** | Prompt-path `recent_events` row lacks `target_key`/`targets`; a graph/read-path change belongs to a future code gate. |
| TD-161 | replace lexical question proxy (D74-A9 #3)? | **candidate** | `question_marker`/`answered_lexical` are disclosed lexical proxies; questions denominator fell 43 %, so analysis must report the denominator; metric definition needs a measurement/code gate. |
| TD-162 | add thresholds/clause tuning after degradation drift (D74-A9 #4)? | **candidate** | Prompt clause is not forced; `E_SCHEMA_TYPE` rose 37 -> 60; prompt changes move manifest hashes and need their own recorded pair. |
| TD-163 | dedupe `_strip_agent_handle` across modules? | **candidate** | New `ContextBuilder._strip_agent_handle` duplicates `synthesizer._strip_agent_handle` with a bare-`a:` edge divergence; sharing one helper is a cross-module source refactor. |
| TD-164 | drop redundant `targets` field in `_question_lines` tuples? | **candidate** | Stored after validation and unpacked as `_targets`; internal source-only simplification outside docs/tests-only cleanup scope. |
| Existing candidates | prior open rows | **candidate (refs refreshed only)** | Cleanup-D74 provides no new approval for any prior candidate; D74-shifted line references refreshed for affected active rows. |

## Removed / changed

- **No production `src/`, benchmark/harness, generated artefact, fixture, script, dependency,
  thesis/DOCX, contract (`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_REPORT.md` or
  `AUDIT_ANSWERS.md` change.**
- `tests/unit/test_d74_question_followthrough.py`: added three additive tests —
  `test_targets_sequence_and_single_target_alias_render`,
  `test_location_visibility_is_eligible_for_pytania`, and
  `test_private_event_node_metadata_survives_caller_row_override` (pins the D74-D2 metadata
  preservation when a caller row overrides an Event node's summary; fails if the merge fix is
  reverted to row replacement).
- `docs/engineering/TECH_DEBT.md`: added TD-158 (`done`) and TD-159..TD-164 (`candidate`);
  refreshed D74-shifted line refs for active candidates TD-036, TD-064, TD-066, TD-067, TD-069,
  TD-071, TD-076, TD-079, TD-091, TD-097, TD-108, TD-144, TD-145, TD-146, TD-147, TD-151, TD-152,
  TD-153; appended the cleanup-D74 review section.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the cleanup-D73 handoff with this cleanup-D74
  review and READY evidence.

## Why safe

The only executable-tree change is additive unit tests for existing D74 behaviour; there is no
production source or benchmark change, so no runtime, schema, prompt, fixture, manifest or recorded
benchmark value can move. `tools/audit_repo.py::_benchmark_neutral` classifies the `tests/` +
`docs/engineering/` delta as a benchmark-neutral cleanup, so the existing D74 stamp at
`12e4358` remains valid and no re-stamp/waiver is needed. The new metadata-preservation test fails
if the D74 merge change is reverted; the other two pin existing target/visibility parsing. Nothing
was deleted or refactored, so no approval or revert test for a deletion is required.

## Tests / audit

Run in `.worktrees/chore-d74` after `git merge main` (`Already up to date.`).

| Command | Output |
|---|---|
| `bash automation/workflow/gate-root.sh --status` | `Gate: D74`, `Lifecycle: cleanup`, `Branch: chore/d74`, worktree matches, `Contains main: yes`, `Clean: yes` |
| `git merge main` | `Already up to date.` (`rc=0`) |
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `280 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/chore-d74-mypy .venv/bin/mypy --strict src/socius_engine` | `Success: no issues found in 98 source files` (`rc=0`) |
| `.venv/bin/python -m pytest tests/unit/test_d74_question_followthrough.py -q -o addopts="" -p no:cacheprovider` | `25 passed in 0.07s` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` | `1530 passed in 7.10s` (`rc=0`) |
| `make audit` (pre-commit tree) | `audit: 0 fail, 0 warn, 9 info` (`rc=0`); both bench rows `stamped 12e4358...; only docs/artefacts changed since` |
| `make audit` (post-commit tree) | `audit: 0 fail, 0 warn, 9 info` (`rc=0`); both bench rows `stamped 12e4358...; benchmark-neutral cleanup since (tests/imports/deletions)` |

Environment notes: `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY` is used because the dev environment
exports provider keys and `tests/unit/test_provider_keys.py::test_settings_defaults_to_no_key`
otherwise fails only on that env artefact. `vulture`, `deptry` and `pip-audit` are not installed in
`.venv` and the sandbox blocks pypi, so they were not run; `rg` plus AST/source inspection of every
D74 symbol was used instead. Integration/concurrency were not re-run because no engine/source file
changed (D74's feature audit ran them green, `199 passed`, on the same engine code).

## Remaining candidates

- New in cleanup-D74 (`candidate`, not changed): TD-159 (D74-A9 #1 witness addressing
  approximation), TD-160 (D74-A9 #2 prompt-path persistence depends on missing graph target
  metadata), TD-161 (D74-A9 #3 lexical proxy ceiling / questions denominator fell 43 %), TD-162
  (D74-A9 #4 prompt clause breadth / `E_SCHEMA_TYPE` 37 -> 60 drift), TD-163 (duplicate
  `_strip_agent_handle` with bare-`a:` edge divergence), TD-164 (redundant `targets` field in
  `_question_lines` tuples).
- Existing candidates unchanged apart from D74 line-ref refreshes: TD-008, TD-022, TD-030, TD-032,
  TD-036, TD-045, TD-046, TD-048, TD-049, TD-056, TD-057, TD-058, TD-059, TD-060, TD-061, TD-062,
  TD-063, TD-064, TD-065, TD-066, TD-067, TD-068, TD-069, TD-071, TD-072, TD-073, TD-074, TD-075,
  TD-076, TD-077, TD-078, TD-079, TD-080, TD-081, TD-082, TD-083, TD-084, TD-086, TD-087, TD-088,
  TD-089, TD-090, TD-091, TD-092, TD-093, TD-094, TD-095, TD-096, TD-097, TD-099, TD-100, TD-101,
  TD-102, TD-103, TD-105, TD-106, TD-107, TD-108, TD-109, TD-110, TD-111, TD-112, TD-113, TD-114,
  TD-115, TD-116, TD-117, TD-118, TD-119, TD-120, TD-121, TD-122, TD-123, TD-124, TD-125, TD-126,
  TD-127, TD-128, TD-129, TD-130, TD-131, TD-132, TD-133, TD-134, TD-136, TD-137, TD-138, TD-139,
  TD-140, TD-141, TD-142, TD-144, TD-145, TD-146, TD-147, TD-148, TD-149, TD-150, TD-151, TD-152,
  TD-153, TD-154, TD-155, TD-156.
- `done`/`rejected` rows not re-opened: TD-001..007, TD-009..015, TD-017, TD-020, TD-021, TD-024,
  TD-025, TD-028, TD-031, TD-033..035, TD-037..044, TD-047, TD-050..055, TD-070, TD-085, TD-098,
  TD-104, TD-135, TD-143, TD-157, TD-158.

## Handoff

CLEANUP READY — commit 22e7f1a5d07dc40ced89bed22a0f677316eb5957; audit against TECH_DEBT.md and CLEANUP_ANSWERS.md.
