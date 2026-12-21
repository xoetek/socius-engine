# AUDIT_REPORT

Gate: D47
Commit: d334426fb044ae0fcc92c93ee98e881f405f59c3
Verdict: PASS
Ready for merge: yes
Waiver: none

> Round 91 — independent feature audit of **D47** (narrator-authored plans + D11/D15 riders +
> CI cost-hygiene rider), active gate in `docs/engineering/TASKS.md`. Contract read from `main`
> (`Gate: D47`, `Worktree: .worktrees/d47-narrator-plans`, `Branch: feature/d47-narrator-plans`,
> `Lifecycle: feature`), resolved with `automation/workflow/gate-root.sh --status`. All evidence
> was read and all commands were run in the recorded worktree, never from `main`'s older
> `AUDIT_REPORT.md`. Read-only audit: only this file was written and committed; no `src/**`,
> `tests/**`, `benchmarks/**`, `world/**`, `automation/**`, `tools/**`, `Makefile`, DOCX,
> `docs/thesis/**`, `README.md`, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md` or
> `CLEANUP_ANSWERS.md` was edited; nothing was merged or pushed.

---

## 1. Tree audited

| Field | Value |
|---|---|
| Worktree | `/Users/marcinnisio/Repos/socius-engine/.worktrees/d47-narrator-plans` (matches `TASKS.md`) |
| Branch | `feature/d47-narrator-plans` (matches `TASKS.md`) |
| Audited commit (branch HEAD before this report) | `d334426fb044ae0fcc92c93ee98e881f405f59c3` (`D47-R2: complete --s2 provider pair, verify architect D11 wording, READY_FOR_AUDIT`) |
| Implementation commit (code/tests/harness) | `6c26b1190d3da20209e8f25eb287d8f8153e1ecd` (`D47: narrator TASK_CREATION, S2 barrier commits, CI on-demand, metrics aggregation, D11 wording (partial)`) |
| Contract/base (`main`) | `3591f08dc8e04e670fc6a7f885fcb85040e391a8` (`main`; branch merged at `1ef47b1`; `git merge-base --is-ancestor main HEAD` rc=0) |
| Worktree state | clean (`git status --porcelain` empty) before and after audit commands; `gate-root.sh --require-clean --require-main` rc=0 |
| Contract header | `Gate: D47`, `Worktree: .worktrees/d47-narrator-plans`, `Branch: feature/d47-narrator-plans` |
| Waiver | none recorded in `TASKS.md` for D47 |
| Evidence status | `AUDIT_ANSWERS.md`: `Gate: D47`, `Round: D47-R2`, `Status: READY_FOR_AUDIT` |

```text
$ automation/workflow/gate-root.sh --status
Gate: D47
Lifecycle: feature
Branch: feature/d47-narrator-plans
Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d47-narrator-plans
HEAD: d334426
Contains main: yes
Clean: yes
Contract: /Users/marcinnisio/Repos/socius-engine/docs/engineering/TASKS.md
Evidence: /Users/marcinnisio/Repos/socius-engine/.worktrees/d47-narrator-plans
```

```text
$ automation/workflow/gate-root.sh --require-clean --require-main
rc=0

$ git merge-base --is-ancestor main HEAD
rc=0

$ git log --oneline main..HEAD
d334426 D47-R2: complete --s2 provider pair, verify architect D11 wording, READY_FOR_AUDIT
768ae64 D47-R1: architect triage — BLOCKED status superseded (B1 docs applied, B2 base arm produced); re-run implementer for pair + A5/A7 verification
1ef47b1 Merge branch 'main' into feature/d47-narrator-plans
088ae2e D47-R1: record BLOCKED evidence (policy wording files + provider SSL) and green code evidence
16c7277 D47: re-stamp mock benchmark summaries at 6c26b11
6c26b11 D47: narrator TASK_CREATION, S2 barrier commits, CI on-demand, metrics aggregation, D11 wording (partial)
```

The gate diff touches only the D47 surface: `src/socius_engine/{__init__,domain/day_clock,domain/errors,graph/cypher/read/tasks.cypher,orchestrator/synthesizer,orchestrator/tick_engine}`, `benchmarks/harness/ab_external.py` (aggregation helper only), the mock re-stamp and the two tracked `--s2` summaries, three architecture parts, `AUDIT_ANSWERS.md`, `.github/workflows/ci.yml`, and `tests/**`. Forbidden-path check over `automation`, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, `CLEANUP_ANSWERS.md`, `AUDIT_REPORT.md`, `world`, `Makefile`, `tools`, `pyproject.toml`, `uv.lock` was empty. The architect-owned `README.md`/`docs/thesis/{ch3,ch5}.md`/DOCX changes landed on `main` at `3591f08` and were merged into the branch; no milestone/status row was touched by the implementer. No parked D48–D52 work was implemented early.

---

## 2. Task-by-task verification (D47-T1 … D47-T5, A1–A10)

### D47-T1 / A1–A3 — `TASK_CREATION` payload, cap, mapping, integration, truthful hint — PASS

- **Payload validation + exact mapping verified in code:** `S2_CONTRACT_HINT`
  (`src/socius_engine/orchestrator/synthesizer.py:50-61`) advertises only
  `REFLECTION|RELATIONSHIP_DELTA|TASK_CREATION` and documents the `TASK_CREATION` payload;
  `_task_creation_params` (`:510-566`) requires `title`/`assignee`/`priority`/`due_tick`
  (`E_SCHEMA_MISSING_FIELD`), enforces non-empty `title` ≤ 80, non-empty string assignee,
  non-bool int priority 0..10, non-bool int `due_tick` with `tick < due_tick <= tick + 20`,
  agent membership in `ctx.nodes` (`E_REF_UNKNOWN_AGENT`), and maps to
  `ValidatedAction(kind="create_task", params={task_key: "narrator:<tick>:<assignee>", assignee,
  title, priority, due_tick, created_by: "narrator", source: "system"})`. `GLOBAL_EVENT` remains
  `E_UNSUPPORTED_KIND` (`:587-589`). A new typed error `E_TASK_CAP_EXCEEDED` exists at
  `src/socius_engine/domain/errors.py:86`.
- **Cap + stored `created_by`:** `NARRATOR_CREATED_BY="narrator"`, `NARRATOR_MAX_OPEN=1` and
  `is_open_narrator_task`/`is_open_planner_task` share the stored-`created_by` helper
  (`src/socius_engine/domain/day_clock.py:48-49,258-282`); `tasks.cypher` now returns `.created_by`
  (`src/socius_engine/graph/cypher/read/tasks.cypher:4`); `MemorySynthesizer.run` reads the
  assignee's open tasks before validation (`synthesizer.py:268-276,309-335`) and `_task_creation_params`
  refuses when one open narrator task exists, while a read failure is a typed `E_COMMIT_REJECTED`
  refusal rather than a cap bypass.
- **Tests verified (unit suite green):** exact params/mapping, handle normalisation, all refusal
  cases, horizon inclusive bounds, cap use of stored `created_by`, query field, read-failure
  refusal, and truthful hint in `tests/unit/test_d47_narrator_plans.py:97,118,128,141,157,166,174,
  181,201,217,228,249,258,268,345,356`; updated hint pin at
  `tests/unit/test_rejection_diagnostics.py:250-271`.
- **Real-Neo4j integration verified (138 passed):**
  `tests/integration/test_d47_narrator_plans.py:104` asserts a real `Task` node with
  `created_by='narrator'`, `source='system'`, exact key/props, `ASSIGNED_TO` edge, `_TurnAudit`,
  consistency checks `C07`/`C08`, and **no new Event/Fact**; `:162` asserts the one-open-narrator
  cap and another assignee's independent allowance; `:201` asserts the planner's three day-1 plans
  still commit with an open narrator task present.

### D47-T2 / A4, A10 — S2 commits at the tick barrier, skip accounting, race removal, determinism — PASS

- **Staging only in async S2:** `MemorySynthesizer.run` infers/validates and stores `_StagedS2`
  without any graph write (`src/socius_engine/orchestrator/synthesizer.py:118-125,215-307`);
  `commit_staged` (`:337-403`) performs the single gatekeeper commit with
  `strict_graph_version=False` and unchanged `S2_TURN_NAMESPACE`/`S2_LEASE_OWNER`, refreshes the
  snapshot at the barrier, and records refusal/failure without aborting the tick.
  `maybe_spawn` refuses to start a new run while a stage is pending (`:185-188`).
- **Barrier ordering:** `TickEngine.run_tick` calls `_commit_system2_barrier` first, before OBSERVE,
  activation, the day planner (`_daily_plans`, `:766`) and the turn loop
  (`src/socius_engine/orchestrator/tick_engine.py:223-233,430-445`). Missing/unfinished stages
  increment `barrier_skipped` and are folded into `TickReport.system2_skipped` (`:390-401`);
  unexpected barrier errors increment `system2_errors` and do not abort.
- **Tests verified:** rewritten post-hoc-commit integration test at
  `tests/integration/test_d34_s2_reflection.py:194` asserts order `[("s2",0),("s1",1)]`, S2 commit
  first, S1 strict guard green (`barris.degraded is False`), and the per-agent character update;
  replay/idempotency still writes the reflection Event once (`:107`); planner-vs-S2 race regression
  at `tests/integration/test_d47_narrator_plans.py:245` commits S2 at the tick-20 barrier before the
  strict planner commit; unit barrier order/skips and held-inference-later commit at
  `tests/unit/test_d47_narrator_plans.py:386,437`; digest independence with updated barrier semantics
  at `tests/unit/test_d34_s2_reflection.py::test_digest_is_independent_of_s2_task_completion_timing`
  (green). `system2_*` counters remain digest-excluded (unchanged `TickReport` digest code).

### D47-T3 / A5 — D11 wording pass — PASS

Verified every N3 site in the audited tree, including the architect-applied `main` files merged at
`1ef47b1`:

| Site | Verified wording |
|---|---|
| `README.md:3-7,18-22` | deterministic orchestrator given world state, events and seed; sampled agent decisions; reproducible from recorded decision log; byte-identical only in replay/mock profile |
| `docs/thesis/ch3.md:19,63` | Polish contract wording; determinism explicitly not attributed to model output; replay/mock-only byte fidelity |
| `docs/thesis/ch5.md:31` | same contract wording; reproducibility from recorded decision log, not model determinism |
| `docs/engineering/architecture/part2-orchestrator.md:267,593` | orchestrator deterministic given state+events+seed; decisions sampled; recorded decision log; replay/mock-only byte identity |
| `docs/engineering/architecture/part3-inference-ft.md:418,517` | fixed prompt set/backend + replay/mock seed+log; replay determinism over recorded decision log |
| `docs/engineering/architecture/part4-sim-eval.md:160` | replay/mock profile byte-identical checksum; outside it sampled decisions, log-reproducible |
| `src/socius_engine/__init__.py:1-5` | docstring-only wording change, no behaviour change |

A targeted grep over the retired English/Polish claim phrasings found no hits at the N3 sites.
The DOCX was rebuilt by the architect on `main` (`3591f08`) from the edited sources; `make audit`
reports `0 warn`, so the DOCX-freshness check passes on this branch.

### D47-T4 / A6 — CI cost hygiene — PASS

- `.github/workflows/ci.yml:3-8` now has `on: workflow_dispatch:` only and workflow-level
  `concurrency: {group: ci-${{ github.ref }}, cancel-in-progress: true}`; diff shows only those top
  lines changed — all job definitions and the 3-OS `workflow-scripts` matrix are unchanged.
- `docs/engineering/WORKFLOW.md:429-439` records the rule that the architect dispatches one
  `ci.yml` run on `main` after each gate merge and records run id + job count; `make audit` remains
  the local gate.

### D47-T5 / A7 — metrics aggregation + recorded `--s2` provider pair — PASS

- **Aggregation fix verified:** `_summary_metrics`
  (`benchmarks/harness/ab_external.py:127-140`) merges `degraded_reasons` into `metrics.errors`
  with per-code `max`, and is used by `_run`, `_recompute_arm_metrics` and arm-A assembly
  (`:384,468,911`). Unit test
  `tests/unit/test_ab_external.py:95` asserts `E_STALE_SNAPSHOT` reaches `errors` from
  `degraded_reasons` and a code present in both views is counted once (green).
- **Tracked provider artefacts verified:** both summaries are tracked (`git ls-files`) and
  internally consistent with the answer table:

| Field | `ab-armB-d47-base/summary.json` | `ab-armB-d47/summary.json` |
|---|---|---|
| `commit` | `f063a15a87cb6aaaa0c42f6a273676ba76b5996f` (branch base; ancestor of HEAD) | `768ae64e5fb33f5660e165af20c17ace6b190559` (code identical to `6c26b11`; ancestor of HEAD) |
| `dirty` / `reset_verified` | `false` / `true` | `false` / `true` |
| ticks | 80/80 | 80/80 |
| seed / model | 42 / `deepseek-flash` → `DeepSeek-V4.1-Flash` | 42 / `deepseek-flash` → `DeepSeek-V4.1-Flash` |
| flags recorded | `--s2 --capture-rejections` (`s2.enabled=true`, `capture_rejections=true`) | same |
| turns / degraded / multi-attempt / attempts | 65 / 5 / 26 / 97 | 75 / 2 / 19 / 97 |
| S2 rejected / committed / calls (derived) | 8 / 0 / 8 | 8 / 0 / 8 |
| S2 rejection reasons | `E_EVIDENCE_UNRESOLVED:5`, `E_REF_UNKNOWN_AGENT:2`, `InferenceClientError:1` | `E_EVIDENCE_UNRESOLVED:6`, `E_REF_UNKNOWN_AGENT:2` |
| `metrics.errors.E_STALE_SNAPSHOT` | 1 | 1 |
| S2 `committed` list | empty | empty (therefore zero S2 `create_task` actions / zero narrator tasks created in this sample) |

  The answer's caveat is honest: single seed 42, single provider alias/resolved model, one sample;
  the provider sample rejected all 8 S2 proposals, so it did not exercise a successful narrator
  `TASK_CREATION`; deterministic unit/integration tests cover that path. Because S2 committed zero
  actions in both arms, S2-vs-turn staleness in the treatment is zero as targeted (the single
  `E_STALE_SNAPSHOT` is an S1 degraded turn, not an S2 interleaving). The base summary's
  `metrics.errors` includes the merged degraded codes, consistent with the D47 reporting helper
  being applied to both arms (reporting only; no model/simulation behaviour change).

### D47-T5 / A8 — no regression — PASS

Independent commands run from the audited worktree:

```text
$ make audit
audit: 0 fail, 0 warn, 8 info
INFO bench stamped 6c26b1190d3da20209e8f25eb287d8f8153e1ecd; only docs/artefacts changed since benchmarks/results/summary.csv
INFO bench stamped 6c26b1190d3da20209e8f25eb287d8f8153e1ecd; only docs/artefacts changed since benchmarks/results/ablations/summary.csv
[other 6 rows: budget, cli, two compose user-supplied, two pre-existing stubs]

$ make lint
All checks passed!
214 files already formatted

$ make typecheck
Success: no issues found in 50 source files

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider
963 passed in 3.38s

$ PYTHONPATH=/tmp/d41-shim D41_NEO4J_TEST_URL=bolt://127.0.0.1:7688 \
    .venv/bin/python -m pytest tests/integration tests/concurrency \
    -o addopts="" -q -p no:cacheprovider
138 passed in 15.48s

$ git diff --check
(clean, rc=0)
```

The mock benchmark rows are stamped `6c26b11` with `dirty=False`; since that commit the branch
changed only docs/evidence/results (no `src`, `tests`, `bench`, `benchmarks/harness`), so the
existing re-stamp at `16c7277` is valid and no further re-stamp is required. `tests/integration/
test_d39_character.py:88-91` uses a deterministic `uuid5` fixture id (test-only; production
unchanged, TD-035 remains open); this is within the allowed `tests/**` scope.

### A9 — scope boundary — PASS (with non-blocking notes)

- Every changed path maps to the D47 contract surface; no forbidden file changed. The two
  architect-owned `main` commits (`7ab33b4` contract/WORKFLOW CI rule, `3591f08` README/thesis/DOCX
  wording) are merged into the branch; the implementer did not edit those surfaces.
- Non-blocking note 1: `TASKS.md` A9's path enumeration omitted `domain/day_clock.py`, but D47-T1
  explicitly requires extending `is_open_planner_task` and adding the narrator cap helper next to
  it; the diff is limited to the required constants/helpers (`day_clock.py:48-49,258-282`), not
  scope creep.
- Non-blocking note 2: a broad grep still finds the quoted worked-example S1 prompt fragment
  `deterministycznej symulacji` at `docs/engineering/architecture/part3-inference-ft.md:300`,
  which is outside the N3 line-site list (`:418,517`); all N3-listed claim sites are updated. Not a
  D47 blocker; no extra scope is requested.

### A10 — determinism — PASS

S2 turn identity/lease unchanged (`session:s2:<tick>:<agent>`, `s2-worker`), barrier commit uses
`strict_graph_version=False`, replay of the same S2 turn remains a no-op counted in `replayed`
and the reflection Event is written once (integration `test_d34_s2_reflection.py:107` green);
`system2_*` counters (including barrier skips) remain outside `TickReport.deterministic_digest()`
(`tests/unit/test_d34_s2_reflection.py::test_digest_is_independent_of_s2_task_completion_timing`
green with one session committing at the barrier and one held).

---

## Verdict
PASS

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| T1 / A1 payload validation + mapping | PASS | `synthesizer.py:50-61,510-566,569-596`; `errors.py:86`; unit tests in `test_d47_narrator_plans.py:97-224`; unit/contract/e2e `963 passed` |
| T1 / A2 cap + `tasks.cypher` `created_by` | PASS | `day_clock.py:48-49,258-282`; `tasks.cypher:4`; `synthesizer.py:268-276,309-335`; unit tests `:228-268,345-364`; integration tests `:162,201`; integration/concurrency `138 passed` |
| T1–T2 / A3 real-Neo4j integration + truthful hint | PASS | `tests/integration/test_d47_narrator_plans.py:104` (Task, `ASSIGNED_TO`, `created_by`, no Event/Fact, audits, C07/C08); unit hint test `:217`; `test_rejection_diagnostics.py:250-271` |
| T2 / A4 barrier commit order, skips, planner race | PASS | `tick_engine.py:223-233,390-401,430-445`; `synthesizer.py:118-125,215-307,337-403`; rewritten `tests/integration/test_d34_s2_reflection.py:194`; planner-race regression `test_d47_narrator_plans.py:245`; unit barrier tests `:386,437` |
| T3 / A5 D11 wording at all N3 sites | PASS | `README.md:3-7,18-22`; `docs/thesis/ch3.md:19,63`; `ch5.md:31`; architecture parts 2/3/4 at listed lines; `src/socius_engine/__init__.py:1-5`; architect `main` commit `3591f08`; grep pin no hits at N3 sites |
| T4 / A6 CI on-demand + concurrency + WORKFLOW rule | PASS | `.github/workflows/ci.yml:3-8` (`workflow_dispatch` only, concurrency group/cancel); jobs/matrix unchanged; `WORKFLOW.md:429-439` rule present |
| T5 / A7 provider pair + metrics errors fix | PASS | `ab_external.py:127-140,384,468,911`; `test_ab_external.py:95`; tracked `ab-armB-d47-base/summary.json` (base `f063a15`, dirty=false, 80/80, turns 65, degraded 5, multi 26, S2 calls/rejected/committed 8/8/0, `E_STALE_SNAPSHOT` 1) and `ab-armB-d47/summary.json` (treatment `768ae64`, dirty=false, 80/80, turns 75, degraded 2, multi 19, S2 calls/rejected/committed 8/8/0, `E_STALE_SNAPSHOT` 1); caveat recorded honestly |
| T5 / A8 no regression | PASS | `make audit` `0 fail, 0 warn, 8 info`; `make lint` clean (`214 files formatted`); `make typecheck` clean (`50 source files`); unit/contract/e2e `963 passed`; integration/concurrency `138 passed` on real Neo4j 5.26; `git diff --check` rc=0; mock stamp `6c26b11` valid |
| A9 scope boundary / no parked work | PASS | Diff limited to D47 surface; forbidden-path diff empty; architect `main` commits merged; no D48–D52 work; two non-blocking notes only |
| A10 determinism / digest / replay | PASS | S2 identity + lease unchanged; replay no-op counted once; reflection Event once; digest timing test green; `system2_*` digest-excluded |
| Worktree / branch / clean / main containment | PASS | `gate-root.sh --status` and `--require-clean --require-main` rc=0; branch `feature/d47-narrator-plans`; HEAD `d334426`; `main` ancestor |

## Blockers
None.

## Required remediation for this gate
None. Two non-blocking observations are recorded above (A9 enumeration omitted `day_clock.py` even
though T1 requires editing its helper; the quoted worked-example prompt line in
`part3-inference-ft.md:300` is outside the N3 site list). Neither affects behaviour, scope
containment, tests, or the D47 definition of done. No source, test, benchmark, workflow, contract
or roadmap defect was found. This report is committed alone on `feature/d47-narrator-plans`; no
merge or push was performed.
