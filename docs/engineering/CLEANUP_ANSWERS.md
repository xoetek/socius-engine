# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D79
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d79
Branch: chore/d79
Branch base: 2759021 (D79 merge; current main 8c14404)
Cleanup commit: 07ff8975934bcf53119e34415d37961bcfcd142d
Verdict: READY
Benchmark: neutral — no re-stamp (docs/register/archive only)
Waiver: none
```

Gate: **post-merge cleanup of D79** (after the Round-164 feature PASS at `7a4c02b`/`2759021`,
merge `2759021`). Worktree `.worktrees/chore-d79`, branch `chore/d79`, based on current `main`
(`8c14404`, which carries the D79 merge record, README gate-status block -> 109 closed gates,
archived D79 and the cleanup worktree header). `bash automation/workflow/gate-root.sh --status`
names `Gate: D79`, `Lifecycle: cleanup`, `Branch: chore/d79`,
`Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d79`, `Contains main: yes`;
`git merge main` before the final checks reported `Already up to date.`

The merged D79 diff (`2759021^1..2759021`, 17 files) is the S2 social-update contract:
`src/socius_engine/domain/prompts_pl.py` per-kind semantics and evidence-key wording
(`S2_SYSTEM_PROMPT`, `S2_CONTEXT_KINDS_RULE`, `S2_CONTEXT_RELATIONSHIP_TEMPLATE`,
`S2_CONTEXT_EVIDENCE_RULE`); `src/socius_engine/orchestrator/synthesizer.py` `_kind_label`,
`MemorySynthesizer.rejected_by_kind` init/clear and `_reject(..., kind=...)`; the additive
`benchmarks/harness/ab_external.py` `s2.rejected_by_kind` summary map; the updated S2 hash pin in
`tests/unit/test_d63_contract_split.py`; new `tests/unit/test_d79_s2_contract.py` and
`tests/unit/test_d79_ab_s2_diagnostics.py`; the D79 manifest pair, base/treatment summaries and
D79 evidence. No `src/` dependency/lockfile, migration, `world/`, thesis/DOCX or contract
(`TASKS.md`/`BACKLOG.md`/`README.md`) change.

## Clarification / decisions

The approval-queue write is unavailable in this worktree (`test -w .runtime/approvals` -> not
writable; `node automation/workflow/approvals.mjs pending` -> no pending requests for D79), so no
ambiguous deletion or refactor was performed. Deterministic tools (`ruff check`, `ruff format
--check`, `mypy --strict`, `pytest`, `make audit`, `rg`, AST/source inspection) found no dead D79
imports, no unused D79 private helper, no stale D79-introduced comment and no dead D79 test:
`_kind_label` is called from `_reject`; `rejected_by_kind` is written/reset in the synthesizer, read
by `ab_external._summary_result` and pinned by the D79 tests; all new test helpers/imports are used.
No source/test/benchmark edit was needed or made; the two new judgement calls are recorded as
`candidate`.

| TD | Question / intent | Decision | Rationale |
|---|---|---|---|
| D79 additions | Any dead D79 import, helper, comment or test to delete? | **none found — no deletion** | `_kind_label` (`synthesizer.py:72-79`) is used by `_reject` (`:495-499`); `rejected_by_kind` (`:173,219,499`) is read by `ab_external._summary_result` (`:608-614,678`) and pinned by `tests/unit/test_d79_*.py`; D79 test helpers are all referenced; `ruff`/`mypy` clean |
| New / TD-216 | Guard non-object JSON in `MemorySynthesizer.run` (`synthesizer.py:297-308`) | **candidate** — not changed | Reproduced: `MockInference(["[]"])` (also `null`, `42`, `"x"`) raises `AttributeError` out of `run()` and records no rejection or `rejected_by_kind` count; the evidence line was pre-existing and D79 adds the `raw_kind` `.get`. Adding `isinstance(raw, dict)` is a source/behaviour change outside docs/register-only cleanup |
| New / TD-217 | Unify `raw_kind = raw.get("kind") or raw.get("type")` (`synthesizer.py:303`) with `_normalise_aliases` (`:81-90`) | **candidate** — not changed | The D79 pre-validation label extraction duplicates the alias normalisation owned by `_normalise_aliases`, so labels can drift from validated proposal kinds; unifying them is a source refactor outside this cleanup |
| Existing candidates | prior open rows | **candidate (unchanged decisions)** | No new approval; only D79-shifted line refs were refreshed in 19 active rows (TD-065, 066, 068, 097, 154, 161, 163, 167, 168, 169, 172, 173, 176, 177, 179, 180, 181, 190, 196) and TD-176's wording notes D79's added semantics; TD-152/TD-162 prompt refs did not move |

## Removed / changed

- **No `src/`, test, tooling/harness, benchmark, dependency, generated-artefact, fixture, thesis/DOCX,
  contract (`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_REPORT.md` or `AUDIT_ANSWERS.md` change,
  and no deletion/refactor.**
- `docs/engineering/TECH_DEBT.md` (`07ff897`): added new candidate rows **TD-216**
  (`synthesizer.py:297-308`, uncaught non-object JSON `.get` path) and **TD-217**
  (`synthesizer.py:72-79,81-90,303`, `raw_kind` alias duplication with `_normalise_aliases`);
  refreshed D79-shifted line/sed refs in the 19 active candidate rows listed above (each annotated
  with `D79-shifted from ...`); noted in TD-176 that D79 widened the hand-maintained prompt/context
  surface; moved the cleanup-D78 review block verbatim out of the live register and appended the
  cleanup-D79 review section. Live table: **152 rows, all `candidate`, unique IDs, 0
  `done`/`rejected` rows**; archive closed rows remain **59**.
- `docs/engineering/archive/TECH_DEBT-HISTORY.md` (`07ff897`): appended the cleanup-D78 review block
  verbatim (verified byte-identical substring of the previous `HEAD:docs/engineering/TECH_DEBT.md`
  review block) at the end of the cleanup-review history.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the cleanup-D78 handoff with this cleanup-D79
  review and READY evidence.

## Why safe

The diff is docs/register/archive-only: it refreshes line references shifted by merged D79, records
two new `candidate` rows with deterministic evidence, and moves the superseded cleanup-D78 review
block verbatim to the skip-listed archive. No executable source, test, harness, fixture, schema,
prompt, dependency or benchmark artefact changed, so the benchmark stamp remains valid (`make audit`
reports both bench rows as `stamped 139e1dbd...; only docs/artefacts changed since`, 0 fail, 0 warn).
Scripted checks confirmed: the archived D78 block is byte-identical to the previous live block; the
live table is open-only (152 candidate rows, 152 unique IDs); archive closed rows = 59; `git diff
--check` clean. Nothing was deleted or refactored, so no revert test for a deletion is required.

## Tests / audit

Run in `.worktrees/chore-d79` after `git merge main` (`Already up to date.`).

| Command | Output |
|---|---|
| `bash automation/workflow/gate-root.sh --status` | `Gate: D79`, `Lifecycle: cleanup`, `Branch: chore/d79`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d79`, worktree matches, `Contains main: yes`, `Clean: yes` |
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `319 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/chore-d79-mypy .venv/bin/mypy --strict src/socius_engine` | `Success: no issues found in 115 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` | `1756 passed, 1 xfailed in 8.26s` (`rc=0`; xfail = pre-existing strict D64-OBS-1/TD-198) |
| `make audit` (final tree) | `audit: 0 fail, 0 warn, 12 info` (`rc=0`); dead-ref count is text-sensitive as live docs change; both bench rows `stamped 139e1dbd...; only docs/artefacts changed since`; gate-status README block matches 109 closed gates |
| `bash automation/workflow/check-role-scope.sh cleaner main` | cleaner-touched files are `docs/engineering/TECH_DEBT.md`, `docs/engineering/archive/TECH_DEBT-HISTORY.md` and `docs/engineering/CLEANUP_ANSWERS.md`, all cleaner-allowed (auditor-owned `AUDIT_REPORT.md` is from the D79 feature round) |
| `git diff --check` | clean (`rc=0`) |

Environment notes: `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY` is used because the dev environment
exports provider keys (TD-203). `vulture`, `deptry` and `pip-audit` are not installed in `.venv` and
the sandbox blocks pypi, so they were not run; `rg` plus source inspection of every D79-added
symbol/helper was used instead. Integration/concurrency were not re-run because no engine, source,
migration or fixture file changed (the D79 Round-164 feature audit recorded those suites green). The
approval-queue write is denied (`test -w .runtime/approvals` -> not writable).

## Remaining candidates

- New in cleanup-D79 (`candidate`, not changed): TD-216 (uncaught non-object JSON `.get` in
  `MemorySynthesizer.run`), TD-217 (`raw_kind` alias duplication with `_normalise_aliases`).
- Existing candidates unchanged apart from the D79-shifted ref refreshes in TD-065, 066, 068, 097,
  154, 161, 163, 167, 168, 169, 172, 173, 176, 177, 179, 180, 181, 190, 196 (150 prior live rows + 2
  new = 152 live `candidate` rows). No prior candidate received new approval and no TD row was
  closed by D79.

## Handoff

CLEANUP READY — cleanup commit `07ff8975934bcf53119e34415d37961bcfcd142d`, with this answers update
in the commit that carries this file on `chore/d79` above `07ff897`; audit against
`docs/engineering/TECH_DEBT.md`, `docs/engineering/archive/TECH_DEBT-HISTORY.md` and
`docs/engineering/CLEANUP_ANSWERS.md`.
