# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D91
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d91
Branch: chore/d91
Branch base: 39288d9 (current main synced via merge 4d5df26; cleanup content unchanged from 9bdb141)
Cleanup commit: 9bdb141f353a10129c657319b562ffb8398241bd
Verdict: READY
Benchmark: neutral — no re-stamp (docs/register/archive only)
Waiver: none
```

Gate: **post-merge cleanup of D91** (after the Round D91-R1 feature PASS at `bafa4d3`, merge
`ec79cbd`, merge record `5a4fbae`). Worktree `.worktrees/chore-d91`, branch `chore/d91`, synced with
current `main` (`39288d9`, the D91 push-verification housekeeping record that updates
`archive/TASKS-HISTORY.md`; merged via `4d5df26`, whose only delta is that archive record). The
cleanup base is the D91 merge record/housekeeping `5a4fbae` (README block -> 127 closed gates and the
cleanup-D91 worktree header). `bash automation/workflow/gate-root.sh --status` reports
`Gate: D91`, `Lifecycle: cleanup`, `Branch: chore/d91`,
`Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d91`, `Contains main: yes`.
`git merge main` reported `Already up to date.` (`main` `39288d9` is an ancestor of HEAD `4d5df26`).

The merged D91 diff (`ec79cbd^1..ec79cbd`, 46 files, +45,895/−649) is the engine-truth gate:
deterministic S2 rotation over located agents (`orchestrator/tick_engine.py`,
`orchestrator/synthesizer.py`), one `S2_SUMMARY_MAX_CHARS = 400` reflection bound with explicit `…`
(`domain/prompts_pl.py` + synthesizer commit/observability), temporal `LOCATED_IN` history via a
fresh-stay `CREATE` (`graph/cypher/write/T19_arrive.cypher`), and trust semantics — pinned S1 prompt
clause, `T24_relation_note` acquaintance write (`domain/trust.py`, `domain/writes.py`,
`graph/writer.py`, `orchestrator/gatekeeper.py`), repairable `E_DISTRUST` deal gate
(`domain/errors.py`, `orchestrator/validators.py`, gatekeeper backstop), and `trusted_company`
activation modulation + manifest knob (`graph/cypher/read/activation_signals.cypher`,
`orchestrator/activation.py`, `orchestrator/tick_turns.py`, `tools/prompt_manifest.py`), plus
additive S2 evidence rows in `benchmarks/harness/ab_external.py`, 15 test files, the D91
manifest/pair/mock-restamp artefacts, and the implementer/auditor evidence. No dependency/lockfile,
migration, `world/`, `scenarios/`, `examples/`, thesis/DOCX or contract
(`TASKS.md`/`BACKLOG.md`/`README.md`) change was in the feature diff.

## Clarification / decisions

The deterministic review found no genuinely dead D91-introduced source symbol, import, private
helper, stale comment or dead test: every D91 production addition is live or test-pinned
(`bound_s2_summary`/`S2_SUMMARY_MAX_CHARS` feed prompt, staging, commit and harness rows;
`domain/trust.py` helpers feed gatekeeper and activation; `_active_knows_trust` feeds validator +
gatekeeper; `_s2_located_agents` feeds the engine spawn; `_s2_committed_rows` feeds the harness
summary; every new constant is referenced or test-pinned). No source/test/tooling/harness deletion
or refactor was therefore proposed. The approval-queue write is unavailable in this worktree
(`test -w .runtime/approvals` -> not writable), so no ambiguous deletion/refactor was attempted;
every judgement call is recorded as `candidate` / `closed-by-note` / `done` in `TECH_DEBT.md`.

| TD | Question / intent | Decision | Rationale |
|---|---|---|---|
| TD-249 | `T19_arrive` revisited-stay `valid_from_tick` (`ON MATCH SET`) | **done (resolved by merged D91)** | D91-D4 replaced `MERGE`/`ON MATCH` with close-open-stays + fresh `CREATE` (`T19_arrive.cypher:11-18`); pinned by `tests/integration/test_d91_graph.py::test_return_trip_keeps_three_temporal_stays_and_stale_arrival_conflicts`, `tests/unit/test_d91_graph.py`, and `tests/unit/test_d88_playback.py::test_d91_return_trip_history_reconstruction_finds_t28_to_t30_window`. Row moved verbatim to the archive with `done` evidence. |
| TD-261 | D91-A8 #1 `System2Proposal.agent_id` optional observability gap | **candidate (registered, not changed)** | A valid proposal may omit `agent_id` (`None`), so the additive harness row records `agent_id: null` instead of the concrete rotation target; normalising the staged proposal or recording the selected key is an orchestrator/harness behaviour change for a future code gate or explicit architect approval. |
| TD-262 | D91-A8 #2 `T9_idle` reflection-kind ambiguity | **candidate (registered, not changed)** | S1 `WAIT` (`idle`) and S2 `reflect` share `T9_idle` and `kind='reflection'`; a distinct kind/action marker or key convention changes stored Event data for a future code/graph gate. |
| TD-263 | D91-A8 #3 D91-D6 budget-line wording | **closed-by-note (registered)** | The literal "budget ≤ 1.8 M tokens/arm" line conflicted with the 80-tick scale-20 arm (actual 3.6–3.9 M); the architect reconciled it at `38e0c17` to the D79/D80 `--budget-tokens 12000000` cap with actual counts disclosed and seed 43 not required. Contract wording only, no code/register follow-up. |
| TD-264 | D91-A8 #4 pair trust-graph out-of-chain edge list | **candidate (registered, not changed)** | The summary's `society.trust_graph` block reports only nodes/edges/degree/density; the D91 out-of-chain KNOWS list came from a post-run Neo4j query into `d91-pair/{base,post}/knows.json`. Adding an edge-list field to summary output is a harness/measurement change for a future measurement/code gate or explicit architect approval. |
| Shifted refs | Did D91 move active candidate citations? | **refreshed (mechanical delta)** | 50 active candidate rows updated for D91-shifted `src/`/`tests/`/`tools/`/`benchmarks/harness/` lines (exact old -> new mapping recorded in the cleanup-D91 review section of `TECH_DEBT.md`); no other active row's current ref moved. |
| Existing candidates | prior open rows | **candidate (unchanged decisions)** | Cleanup-D91 provides no new approval for any prior candidate; live table has 169 unique `candidate` rows plus 5 kept explanatory rows, archive has 84 closed rows (`76 done`, `8 rejected`). |

## Removed / changed

- **No `src/`, test, tooling/harness, benchmark, dependency, generated-artefact, fixture,
  thesis/DOCX, contract (`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_REPORT.md` or
  `AUDIT_ANSWERS.md` change, and no source deletion/refactor.**
- `docs/engineering/TECH_DEBT.md` (`9bdb141`): closed **TD-249** as `done` and removed it from the
  live table (moved to the archive); registered **TD-261**, **TD-262**, **TD-264** as `candidate`
  and **TD-263** as `closed-by-note` from the D91-A8 handoff; refreshed D91-shifted line refs in 50
  active candidate rows; appended the cleanup-D91 review section; moved the cleanup-D83 review
  block and D84 architect-fold review block verbatim to the archive.
- `docs/engineering/archive/TECH_DEBT-HISTORY.md` (`9bdb141`): added the **TD-249** closed row with
  `done` evidence in ID order among closed rows; appended the D83 cleanup review and D84
  architect-fold review blocks verbatim after a `---` separator.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the cleanup-D83 handoff with this cleanup-D91
  review and READY evidence (committed in the answers-update commit on `chore/d91` above `9bdb141`).

## Why safe

The cleanup diff is docs/register/archive-only. It records the D91 post-merge review, flips the
existing TD-249 row to `done` because merged D91 already fixed the revisited-stay write (with its
unit/integration/playback tests), registers the four D91-A8 handoff items (three candidates plus
one closed-by-note contract wording item), refreshes only line citations shifted by D91, and moves
the superseded D83/D84 review blocks verbatim to the skip-listed archive. No executable source,
test, harness, fixture, schema, prompt, dependency or benchmark artefact changed, so the D91
benchmark stamp remains valid (`make audit` reports both bench rows as `stamped
9fdd67a978c8a10f85fc4e6cbc45df5454712298; benchmark-neutral cleanup since
(tests/imports/deletions)`, `audit: 0 fail, 0 warn, 12 info`). All 50 shifted-ref updates were
mechanical old -> new line remaps recorded in the review narrative; the live table is open-only plus
kept explanatory rows (169 `candidate`, 3 `closed-by-note`, 2 `done`; 174 unique IDs, no duplicates)
and the archive has 84 unique closed rows. Nothing was deleted or refactored in code, so no revert
test for a deletion is required.

## Tests / audit

Run in `.worktrees/chore-d91` after the conductor sync merge of `main` (`4d5df26`; `git merge main` reports `Already up to date.`).

| Command | Output |
|---|---|
| `bash automation/workflow/gate-root.sh --status` | `Gate: D91`, `Lifecycle: cleanup`, `Branch: chore/d91`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d91`, worktree matches, `Contains main: yes` (clean after the final commit) |
| `git merge main` | `Already up to date.` (`rc=0`; `main` `39288d9` is an ancestor of HEAD `4d5df26`) |
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `335 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/chore-d91-mypy .venv/bin/mypy --strict src/socius_engine` | `Success: no issues found in 116 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` | `2099 passed, 1 skipped in 18.39s` (`rc=0`; skip is the named loopback-bind test) |
| `make audit` (cleanup tree) | `audit: 0 fail, 0 warn, 12 info` (`rc=0`); dead-ref `1615 path-like tokens checked in 33 docs; 26 allowlisted/historical`; both bench rows `stamped 9fdd67a978c8a10f85fc4e6cbc45df5454712298; benchmark-neutral cleanup since (tests/imports/deletions)`; gate-status README block matches 127 closed gates |
| `bash automation/workflow/check-role-scope.sh cleaner main` | `check-role-scope: OK (cleaner, base=main)`; cleaner-touched files are `docs/engineering/TECH_DEBT.md`, `docs/engineering/archive/TECH_DEBT-HISTORY.md` and `docs/engineering/CLEANUP_ANSWERS.md`, all cleaner-allowed |
| `git diff --check` | clean (`rc=0`) |

Environment notes: `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY` is used because the dev environment
exports provider keys (TD-203/TD-260). `vulture`, `deptry` and `pip-audit` are not installed in
`.venv` and the sandbox blocks pypi, so they were not run; `rg` plus source inspection of every
D91-added/changed symbol was used instead. Integration/concurrency were not re-run because no
engine, source, migration or fixture file changed (the D91 Round D91-R1 feature audit recorded them
green: 212 integration + 6 concurrency on `bafa4d3`). The approval-queue write is denied
(`test -w .runtime/approvals` -> not writable), so no ambiguity requiring a decision was raised.

## Remaining candidates

- New in cleanup-D91: **TD-261** (optional `System2Proposal.agent_id` harness observability gap),
  **TD-262** (`T9_idle` shared reflection kind), **TD-264** (trust-graph out-of-chain edge-list
  harness field); **TD-263** is `closed-by-note`.
- Closed by merged D91: **TD-249** `done` (archived).
- Live register: **169 `candidate` rows** (all prior open rows unchanged plus TD-261/262/264; no
  prior candidate received new approval, and none other was closed by this docs/register-only
  cleanup).

## Handoff

CLEANUP READY — cleanup commit `9bdb141f353a10129c657319b562ffb8398241bd`, with this answers update
in the commit that carries this file on `chore/d91` above `9bdb141`; audit against
`docs/engineering/TECH_DEBT.md`, `docs/engineering/archive/TECH_DEBT-HISTORY.md` and
`docs/engineering/CLEANUP_ANSWERS.md`.
