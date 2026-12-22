# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D57
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d57
Branch: chore/d57
Branch base: cd43582 (D57 merge 617e030 + merge record cd43582)
Cleanup commit: 17489acf45d062ed54fee618fe0e45dd6500f6cc
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D57** (after the Round-120 feature PASS at `a24afc2`, implementation
`d59f8f5` + evidence `a24afc2`, branch tip `30d0976`, merge `617e030`). Worktree
`.worktrees/chore-d57`, branch `chore/d57`, based on current `main` (`cd43582`, which carries the
D57 merge record and opens cleanup-D57). `bash automation/workflow/gate-root.sh --status` reports
`Gate: D57`, `Lifecycle: cleanup`, `Branch: chore/d57`,
`Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d57`, `Contains main: yes`;
`git merge main` reports `Already up to date.`

The merged D57 diff (`617e030^1..617e030^2`, feature audited Round-120 PASS at `a24afc2`) implements
clock granularity for dual mode:

- T1/D1 config: `Settings.ticks_per_day = 20` (env `TICKS_PER_DAY`), one validator
  `validate_ticks_per_day` (`4..240`, divisible by 4, bool/non-int/out-of-range refused), fail-closed
  `create_engine(ticks_per_day=None)` and `socius run --ticks-per-day`.
- T2/D2 derived clock: `PHASE_LENGTH = TICKS_PER_DAY // len(PHASES)`, keyword-only `ticks_per_day`
  on `day_for`/`phase_for`/`phase_window`/`plan_daily_task`, index-safe `phase_for`, `day_end_tick`.
- T3/D3 consumers: `DZIEN` render in both S1/S2 builders, planner boundary/due tick and keys,
  S2 horizon + formatted contract hint, derived ambient cadence, D56 society throughput divides by
  the run clock, digest-excluded `TickReport.ticks_per_day`, session `profile.ticks_per_day` with
  pre-reset `rewind` refusal.
- T4/D4 default-preserving evidence: byte-identical default-20 manifest pair, `mock_restamp`
  eligibility, re-stamped mock summaries (`commit`/`wall_s` only), new D57 unit/integration tests
  and `docs/engineering/API.md`.

## Clarification / architect decisions

The cleaner attempted a blocking approval-queue request for the D57 candidates before any source or
test edit:

```bash
node automation/workflow/approvals.mjs request --role cleaner --gate cleanup-D57 --id C-1 \
  --blocking --question "TD-103: tick_engine.py:92 AMBIENT_CADENCE = 5 is now unreferenced after
  D57 derives ambient cadence from ticks_per_day ... Delete the constant, keep it, or defer?" \
  --options "delete,keep,defer" --default "defer"
```

The sandbox denied the write to `.runtime/approvals/cleanup-D57.jsonl` (`EPERM`, the same constraint
recorded for cleanup-D37/D47/D53/D54/D55/D56); the intended C-2..C-7 requests for TD-104..TD-109
could not be written under the same read-only approvals directory. **No answer is recorded**, so
per cleaner policy **no source, test, benchmark or harness deletion/refactor was applied**. Every
new candidate stays `candidate` in `TECH_DEBT.md`.

| Candidate | Question intended in the queue (write denied, `EPERM`) | Decision | Rationale |
|---|---|---|---|
| TD-103 `src/socius_engine/orchestrator/tick_engine.py:92` | C-1 delete/keep/defer: `AMBIENT_CADENCE = 5` is now dead after D57 derives the cadence | **candidate — not deleted** | Only remaining `src/` hit is the definition; docs hits are historical. Safe benchmark-neutral deletion, but needs a recorded decision. |
| TD-104 `tests/unit/test_d57_clock_granularity.py:276,285` | C-2 delete/keep/defer: `_FakeRoles.closed` write-only test-double attribute | **candidate — not removed** | Test-only dead attribute, same class as TD-086/TD-087/TD-098. |
| TD-105 `src/socius_engine/config/settings.py:26-101,177-201` | C-3 refactor/keep/defer: duplicated `_TicksPerDayEnvSource`/`_TicksPerDayDotEnvSource` + private `_init_state` forwarding (audit A10 #2) | **candidate — not refactored** | A source refactor touching a private `pydantic-settings` hook; needs explicit approval. |
| TD-106 `src/socius_engine/orchestrator/tick_engine.py:93,1161-1162` | C-4 change/keep/defer: fixed `AMBIENT_OFFSET = 2` suppresses all ambient beats at `ticks_per_day` 4/8 (audit A10 #1) | **candidate — not changed** | Behavioural choice for a future code gate, not a docs-only cleanup. |
| TD-107 clock threading (`domain/day_clock.py` + constructors + API/CLI) | C-5 refactor/keep/defer: keyword `ticks_per_day` threading vs a central `Clock` object (audit A10 #3) | **candidate — not refactored** | Cross-module refactor; one source of truth already holds at wiring. |
| TD-108 `tools/prompt_manifest.py` default 1-tick mock, `context_builder.py:159-165` | C-6 change/keep/defer: 1-tick manifest blindness to non-default `DZIEN` text (audit A7/A10 #4) | **candidate — not changed** | Tooling/prompt-manifest gate decision; D57 deliberately left `CONFIG_FIELDS` untouched. |
| TD-109 `cli/commands/bench.py` CSV writer, `benchmarks/results/**` CSVs | C-7 change/keep/defer: bench CSV CRLF line endings trip `git diff --check` on re-stamp (audit A10 #5) | **candidate — not changed** | Pre-existing generated-artefact behaviour; needs a code gate and re-stamp. |
| TD-095 (existing) | line refresh only | **candidate — unchanged** | `_routine_records` now at `:1235-1253`; prior delete/keep decision still unrecorded. |

All prior decisions for existing candidates stand; D57 did not provide new approval to change them.

## Removed / changed

- `docs/engineering/TECH_DEBT.md`: added TD-103..TD-109 (`candidate` rows); refreshed D57-shifted
  line references for TD-005, TD-006, TD-031, TD-034, TD-035, TD-036, TD-038, TD-039, TD-040,
  TD-048, TD-051, TD-053, TD-054, TD-059, TD-060, TD-062, TD-064, TD-066, TD-067, TD-081, TD-083,
  TD-089, TD-090, TD-093, TD-094 and TD-095; appended the cleanup-D57 review section.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the cleanup-D56 handoff with this cleanup-D57
  review and READY evidence.
- **No source, test, benchmark, harness, generated artefact, scenario fixture, thesis/DOCX, contract
  (`TASKS.md`, `BACKLOG.md`), `README.md` or audit file changed.** The cleanup delta is
  register/evidence-only.

## Why safe

The cleanup delta is documentation-only: it changes no Python statement, runtime behaviour, test
expectation, schema, public API, dependency, Cypher query, scenario fixture or benchmark artefact.
`tools/audit_repo.py` reports both bench rows at
`INFO bench stamped d59f8f5409e4a78afb89aba19694fad4d6677309; only docs/artefacts changed since`
(mock stamp stays valid; no re-stamp or waiver). TD-103..TD-109 are recorded without touching code;
the D57 tests continue to pin the validated default-20 clock, parameterised derived clock, wired
consumers, digest exclusion and pre-reset session rewind refusal. `docs/engineering/TASKS.md`,
`BACKLOG.md`, `AUDIT_REPORT.md` and `AUDIT_ANSWERS.md` were not edited by the cleaner.

## Tests / audit

Run in `.worktrees/chore-d57` on the cleanup tree. `.venv/bin` provides Python 3.11, ruff and mypy.

| Command | Output |
|---|---|
| `bash automation/workflow/gate-root.sh --status` | `Gate: D57`, `Lifecycle: cleanup`, `Branch: chore/d57`, worktree matches, `Contains main: yes` |
| `git merge main` | `Already up to date.` (`rc=0`) |
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `262 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/chore-d57-mypy .venv/bin/mypy --strict src/socius_engine` | `Success: no issues found in 93 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` | `1312 passed in 6.30s` (`rc=0`) |
| `make audit` (`tools/audit_repo.py`) | `audit: 0 fail, 1 warn, 9 info` (`rc=0`); WARN is the documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO bench stamped d59f8f5409e4a78afb89aba19694fad4d6677309; only docs/artefacts changed since ...` |
| `git diff --check` | clean (`rc=0`) |

Environment notes: `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY` is used because the sandbox/dev
environment exports provider keys and `tests/unit/test_provider_keys.py::test_settings_defaults_to_no_key`
otherwise fails only on that env artefact. `vulture`, `deptry` and `pip-audit` are not installed in
`.venv` and the sandbox blocks pypi (same as cleanup-D53/D54/D55/D56), so they were not run; `rg`
plus AST unused-import/local/symbol inspection found every new D57 production symbol/helper
referenced except `AMBIENT_CADENCE` (TD-103), and no dead imports or unused new test helpers beyond
`_FakeRoles.closed` (TD-104). No Python statement changed relative to the audited D57 tree, so
integration and concurrency were not re-run; the Round-120 feature audit ran the same tree's
integration+concurrency suite green (`183 passed`) and CI remains verifier.

## Remaining candidates

- New in cleanup-D57: TD-103 `AMBIENT_CADENCE` dead constant; TD-104 `_FakeRoles.closed` write-only
  test state; TD-105 duplicated pydantic env/`.env` source subclasses + private `_init_state`
  forwarding; TD-106 ambient offset suppresses beats at `ticks_per_day` 4/8; TD-107 keyword clock
  threading vs a `Clock` object; TD-108 1-tick manifest blindness to non-default `DZIEN`; TD-109
  bench CSV CRLF line endings (all `candidate`, queue write denied).
- Existing candidates unchanged: TD-008, TD-014, TD-015, TD-022, TD-030, TD-031, TD-032, TD-033,
  TD-034, TD-036, TD-037, TD-038, TD-040, TD-041, TD-042, TD-043, TD-044, TD-045, TD-046, TD-047,
  TD-048, TD-049, TD-050, TD-051, TD-052, TD-053, TD-054, TD-056, TD-057, TD-058, TD-059, TD-060,
  TD-061, TD-062, TD-063, TD-064, TD-065, TD-066, TD-067, TD-068, TD-069, TD-070, TD-071, TD-072,
  TD-073, TD-074, TD-075, TD-076, TD-077, TD-078, TD-079, TD-080, TD-081, TD-082, TD-083, TD-084,
  TD-085, TD-086, TD-087, TD-088, TD-089, TD-090, TD-091, TD-092, TD-093, TD-094, TD-095, TD-096,
  TD-097, TD-098, TD-099, TD-100, TD-101, TD-102.
- TD-010 remains the documented DOCX checkout-mtime check-design WARN (not a repo finding).

## Handoff

CLEANUP READY — commit 17489acf45d062ed54fee618fe0e45dd6500f6cc (evidence SHA recorded in the follow-up commit); audit against TECH_DEBT.md and CLEANUP_ANSWERS.md.
