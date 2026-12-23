# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D76
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d76
Branch: chore/d76
Branch base: 06d6fbd (D76 merge 32ec76b + merge record cfe7bf0 + VS Code default 06d6fbd)
Cleanup commit: pending (recorded in the follow-up SHA commit)
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D76** (after the Round-142 feature PASS at `82b2287`/`cdb07cb`,
implementation `6daf7cc`, merge `32ec76b`). Worktree `.worktrees/chore-d76`, branch `chore/d76`,
based on current `main` (`06d6fbd`, which carries the D76 merge record and opens cleanup-D76).
`bash automation/workflow/gate-root.sh --status` reports `Gate: D76`, `Lifecycle: cleanup`,
`Branch: chore/d76`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d76`,
`Contains main: yes`, `Clean: yes` (at handoff); `git merge main` reports `Already up to date.`

The merged D76 diff (`8fe8eae..32ec76b`, 16 files) adds the S2 payload/scope/evidence contract block
to the S2 context (`_s2_contract_lines`, `S2_CONTRACT_KEY_CAP`, `_S2_KEY_GROUPS`, S2-only event
`key=` lines), the scope/evidence clauses in `S2_SYSTEM_PROMPT` and `_S2_CONTRACT_HINT_TEMPLATE`,
additive `s2.committed_by_kind`/`committed_count`/`rejected_count` summary diagnostics, D76/D57
tests, and the recorded 80-tick pair, manifest pair and mock re-stamp evidence. No contract, thesis,
world, scenario, dependency or `docs/engineering` contract files changed.

## Clarification / decisions

Deterministic review with `ruff`, `mypy --strict`, `pytest`, `rg` and source inspection found **no
dead imports, unused D76 private helpers, stale D76-introduced comments or dead D76 tests**. Every
D76-added production symbol/helper is referenced (`S2_CONTRACT_KEY_CAP`, `_S2_KEY_GROUPS`,
`_s2_contract_lines`, `_event_lines(include_key=...)`, `s2_mode`, `committed_by_kind`,
`committed_count`, `rejected_count`, `s2_rejected`), and the new test helpers are used. One additive
test closes the untested D76 missing/empty-kind fallback branch (TD-178); every judgement-call
observation from Round 142 A9 was left unchanged and recorded as `candidate` (TD-172, TD-173,
TD-174, TD-176, TD-177) or `rejected` (TD-175). The approval queue is not writable in this worktree
(`test -w .runtime/approvals` -> not writable), so no ambiguous deletion or refactor was made and no
queue request could be recorded.

| TD | Question / intent | Decision | Rationale |
|---|---|---|---|
| TD-172 | normalise `a:` handles in the evidence/target/agent_id validation? | **candidate** | Audit A9 #1; validator behaviour change (exact-key basis pinned) belongs to a future code gate. |
| TD-173 | add a discriminated per-kind S2 payload schema? | **candidate** | Audit A9 #2; a schema change moves `s2_proposal_schema_sha256` and the manifest, so it is a contract/code-gate change. |
| TD-174 | reduce S2-summary inflected id leakage (9/14) in the naming prompt? | **candidate** | Audit A5/A9 #3; disclosed negative, a run-quality/prompt change, and the recorded artefact is never a cleanup target. |
| TD-175 | backfill additive counters into the reused D75 baseline summary? | **rejected** | Audit A9 #4; historical benchmark artefact intentionally untouched by policy (A5 derives the per-kind count). |
| TD-176 | unify the three hand-maintained S2 contract renderings? | **candidate** | Context block, `S2_SYSTEM_PROMPT` and non-schema hint duplicate the prose (hint still shows `a:kael` assignee example; `agent_id` optionality differs); prompt/context text moves manifest hashes, so a future code gate. |
| TD-177 | share the ordered label list between `_S2_KEY_GROUPS` and `_LABEL_RANK`? | **candidate** | Two literals repeat `Agent, Location, Item, Fact, Task, Event`; source-only simplification in prompt-adjacent code for a future code gate. |
| TD-178 | pin `_summary_result`'s `UNKNOWN` kind fallback? | **done** | Added one additive test in `tests/unit/test_d76_ab_s2_diagnostics.py`; no source change. |
| Existing candidates | prior open rows | **candidate (refs refreshed only)** | Cleanup-D76 provides no new approval for any prior candidate; D76-shifted line references refreshed for affected active rows. |

## Removed / changed

- **No production `src/`, benchmark/harness, generated artefact, fixture, script, dependency,
  thesis/DOCX, contract (`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_REPORT.md` or
  `AUDIT_ANSWERS.md` change.**
- `tests/unit/test_d76_ab_s2_diagnostics.py`: added
  `test_summary_s2_unknown_kind_fallback_for_missing_or_empty_kind_entries`, pinning the existing
  D76 `committed_by_kind` fallback that maps missing/empty `kind` entries to `"UNKNOWN"` and sorts
  the keys (`{"REFLECTION": 1, "UNKNOWN": 2}`). Revert by deleting that test.
- `docs/engineering/TECH_DEBT.md`: added TD-178 (`done`), TD-172/TD-173/TD-174/TD-176/TD-177
  (`candidate`) and TD-175 (`rejected`); refreshed D76-shifted line refs for active candidates
  TD-036, TD-064, TD-065, TD-066, TD-068, TD-097, TD-108, TD-153, TD-159, TD-160, TD-163, TD-164,
  TD-167, TD-168, TD-169; appended the cleanup-D76 review section.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the cleanup-D75 handoff with this cleanup-D76
  review and READY evidence.

## Why safe

The only executable-tree change is one additive unit test for existing D76 behaviour; there is no
production source or benchmark change, so no runtime, schema, prompt, fixture, manifest or recorded
benchmark value can move. `tools/audit_repo.py` classifies the `tests/` + `docs/engineering/` delta
as benchmark-neutral, so the existing D76 stamp at `6daf7cc` remains valid and no re-stamp/waiver is
needed. The new test fails if the missing/empty-kind fallback stops mapping to `UNKNOWN` or the
sorted-key order changes. Nothing was deleted or refactored, so no approval or revert test for a
deletion is required.

## Tests / audit

Run in `.worktrees/chore-d76` after `git merge main` (`Already up to date.`).

| Command | Output |
|---|---|
| `bash automation/workflow/gate-root.sh --status` | `Gate: D76`, `Lifecycle: cleanup`, `Branch: chore/d76`, worktree matches, `Contains main: yes`, `Clean: yes` |
| `git merge main` | `Already up to date.` (`rc=0`) |
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `284 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/chore-d76-mypy .venv/bin/mypy --strict src/socius_engine` | `Success: no issues found in 98 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit/test_d76_ab_s2_diagnostics.py tests/unit/test_d76_s2_contract.py tests/unit/test_d57_clock_granularity.py -q -o addopts="" -p no:cacheprovider` | `63 passed in 0.18s` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` | `1587 passed in 6.26s` (`rc=0`) |
| `make audit` (post-commit tree) | `audit: 0 fail, 0 warn, 9 info` (`rc=0`); both bench rows `stamped 6daf7cc...; benchmark-neutral cleanup since (tests/imports/deletions)` |

Environment notes: `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY` is used because the dev environment
exports provider keys and `tests/unit/test_provider_keys.py::test_settings_defaults_to_no_key`
otherwise fails only on that env artefact. `vulture`, `deptry` and `pip-audit` are not installed in
`.venv` and the sandbox blocks pypi, so they were not run; `rg` plus AST/source inspection of every
D76 symbol was used instead. Integration/concurrency were not re-run because no engine/source file
changed (D76's feature audit ran them green, `199 passed`, on the same engine code).

## Remaining candidates

- New in cleanup-D76 (`candidate`, not changed): TD-172 (`a:` handle vs exact-key validation
  asymmetry), TD-173 (free-form `payload` not schema-enforced), TD-174 (S2-summary id leakage 9/14,
  disclosed negative), TD-176 (S2 contract prose duplicated across context block, system prompt and
  hint; `a:kael` assignee example and `agent_id` optionality divergence), TD-177 (`_S2_KEY_GROUPS`
  duplicates `_LABEL_RANK` label order). TD-175 is `rejected` (historical baseline artefact).
- Existing candidates unchanged apart from D76 line-ref refreshes: TD-008, TD-022, TD-030, TD-032,
  TD-036, TD-045, TD-046, TD-048, TD-049, TD-056, TD-057, TD-058, TD-059, TD-060, TD-061, TD-062,
  TD-063, TD-064, TD-065, TD-066, TD-067, TD-068, TD-069, TD-071, TD-072, TD-073, TD-074, TD-075,
  TD-076, TD-077, TD-078, TD-079, TD-080, TD-081, TD-082, TD-083, TD-084, TD-086, TD-087, TD-088,
  TD-089, TD-090, TD-091, TD-092, TD-093, TD-094, TD-095, TD-096, TD-097, TD-099, TD-100, TD-101,
  TD-102, TD-103, TD-105, TD-106, TD-107, TD-108, TD-109, TD-110, TD-111, TD-112, TD-113, TD-114,
  TD-115, TD-116, TD-117, TD-118, TD-119, TD-120, TD-121, TD-122, TD-123, TD-124, TD-125, TD-126,
  TD-127, TD-128, TD-129, TD-130, TD-131, TD-132, TD-133, TD-134, TD-136, TD-137, TD-138, TD-139,
  TD-140, TD-141, TD-142, TD-144, TD-145, TD-146, TD-147, TD-148, TD-149, TD-150, TD-151, TD-152,
  TD-153, TD-154, TD-155, TD-156, TD-159, TD-160, TD-161, TD-162, TD-163, TD-164, TD-166, TD-167,
  TD-168, TD-169, TD-170.
- `done`/`rejected` rows not re-opened: TD-001..007, TD-009..015, TD-016, TD-017, TD-020, TD-021,
  TD-024, TD-025, TD-028, TD-031, TD-033..035, TD-037..044, TD-047, TD-050..055, TD-070, TD-085,
  TD-098, TD-104, TD-135, TD-143, TD-157, TD-158, TD-165, TD-171, TD-175, TD-178.

## Handoff

CLEANUP READY — commit pending (recorded in the follow-up SHA commit); audit against TECH_DEBT.md and CLEANUP_ANSWERS.md.
