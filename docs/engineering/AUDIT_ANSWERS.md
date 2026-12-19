Gate: D30
Round: D30-R1
Status: BLOCKED

# D30-R1 — implementation ported; blocked on the missing `ImplementerWrite` header

D30 makes **no claim that the model chooses to pay**. D23's negative result stands verbatim and
`docs/engineering/archive/TASKS-HISTORY.md` is untouched. The tested capability is ported from the
retained pair `feature/d23-settleable-debt` @ `fd8879f` (code commits `7a46d10` + `fd8879f`), not
merged from the D23 experiment branch.

Subagents used (all with `agentScope="both"`, `confirmProjectAgents=false`): **`impl-graph`**,
**`impl-orchestrator`**, **`impl-bench`**. The lead implementer reviewed the combined diff, aligned
`tests/unit/test_ontology.py` and `tests/integration/test_migrations.py`, ran lint/mypy/tests/audit
and wrote this file.

## BLOCKED — missing gate-declared write allowance (contract/header defect)

D30's contract requires editing two paths that the active gate contract itself lists as in scope
(D30-T1 `world/demo_v1.json`, D30-T6 `benchmarks/results/**`, A11 scope boundary), but the active
`TASKS.md` header does **not** include the machine-readable `ImplementerWrite:` line that the
sandbox generator and `check-role-scope.sh` read:

```text
$ grep -n '^Gate:\|^Worktree:\|^Branch:' docs/engineering/TASKS.md
11:Gate: D30
12:Worktree: .worktrees/d30-agency
13:Branch: feature/d30-agency

$ grep -n 'ImplementerWrite' docs/engineering/TASKS.md || echo 'NO ImplementerWrite header'
NO ImplementerWrite header
```

Consequences, all reproduced in this worktree:

1. The generated sandbox policy denies writes to both required paths:

   ```text
   $ grep -n 'world\|benchmarks/results' .pi/local-sandbox.json
   36:      "benchmarks/results",
   38:      "world"

   $ touch world/.write_probe
   touch: world/.write_probe: Operation not permitted
   ```

   The `write`/`edit` tools are refused by the same `denyWrite` policy (layer 2, not only shell).

2. `check-role-scope.sh` would reject those paths even if they could be written, because
   `implementer_path_allowed` returns false without the header. Current branch delta is limited to
   allowed code/tests paths, so the guard currently passes:
   `automation/workflow/check-role-scope.sh implementer main` → `check-role-scope: OK (implementer, base=main)`.

3. The required approval-queue request could not be recorded because `.runtime/approvals` resolves
   to the main checkout and is outside this worktree's `allowWrite`:

   ```text
   $ node automation/workflow/approvals.mjs request --role implementer --blocking --gate D30 \
       --question "Add ImplementerWrite: world/demo_v1.json, benchmarks/results and regenerate the sandbox" \
       --options "amend-header,waive,defer" --default "defer"
   Error: EPERM: operation not permitted, open
     '/Users/marcinnisio/Repos/socius-engine/.runtime/approvals/D30.jsonl'
   ```

### Exact decision needed from the architect

Add this line to the D30 gate header in `docs/engineering/TASKS.md` (the same allowance D23 used,
per `WORKFLOW.md`), then regenerate the worktree sandbox (relaunch/prepare) and resume the
implementer:

```text
ImplementerWrite: world/demo_v1.json, benchmarks/results
```

Also confirm one path discrepancy: D30-T5 / A11 name `bench/metrics.py`, but `bench/` does not exist
on current `main` — the module was moved to `benchmarks/harness/metrics.py` in `d16f425`. The
settlement instrument was ported to the tracked `benchmarks/harness/metrics.py`; `measurement_v2.py`,
`trace_lookup.py` and `review_sample.py` were left untouched as required.

### Blocked work still to do after the header/sandbox is fixed

1. **D30-T1 fixture** — apply exactly this `world/demo_v1.json` diff (from D23 `7a46d10`):
   - add edge `{ "type": "DEPENDS_ON", "from": "t_seed_debt", "to": "f_seed_debt", "since_tick": 0 }`;
   - add item `{ "key": "i_mieszec", "name": "mieszek z 20 grzywnami", "kind": "treasure", "value": 20, "portable": true, "owner": "barris" }`;
   - current state confirmed: `item_count 2`, `has_DEPENDS_ON False`.
2. **Tests** — the 10 fixture-dependent unit failures below disappear with that fixture; then run
   integration `tests/integration/test_d23_settlement.py`, `test_migrations.py`,
   `test_writer.py`, concurrency, and the full unit/contract/e2e suite.
3. **D30-T6 mock re-stamp** — after committing fixture/code/tests on a clean tree, run
   `make bench bench-ablations` (mock `ScriptedInference` only, no provider calls), confirm no
   `benchmarks/results/external/**` or `measurement-v2-d23.json` change, commit the re-stamped
   summaries and record `git diff --stat`.
4. **Final D30-R2 answers** — replace `Status: BLOCKED` with `READY_FOR_AUDIT` and attach the
   integration/A1–A4 evidence, mock re-stamp stat, unchanged `measurement-v2.json` proof, and audit
   output after the re-stamp.

## Implemented on this branch (complete capability code + tests, no provider calls)

Commit `af514b2` on `feature/d30-agency` (contains `main`; `check-role-scope.sh` OK).

### Claims and file:line

- **Pure settlement predicate** — `src/socius_engine/domain/settlement.py:38` (`MONEY_ITEM_KIND`),
  `:43` (`SETTLEABLE_TASK_STATUSES`), `:70` (`settle`), `:84` (`resolve_give_recipient`),
  `:103` (`payment_for`); exported from `src/socius_engine/domain/__init__.py`.
- **Internal write kind only** — `src/socius_engine/domain/writes.py:32` adds `"settle_debt"`;
  no new action/verb/decision field.
- **Cypher templates** — `src/socius_engine/graph/cypher/write/T10_transfer_item.cypher`,
  `T11_settle_debt.cypher`, `T12_task_settled_guard.cypher`, plus `T5_update_task.cypher` comment.
- **Writer wiring** — `src/socius_engine/graph/writer.py:39-40` template map,
  `:217-225` T12 same-transaction guard raising
  `Conflict(E_TASK_ILLEGAL_TRANSITION, ConflictPolicy.REJECT)`, `:266`
  `requires_settled` default.
- **Seed/re-seed** — `src/socius_engine/graph/seed.py:347` closes open `OWNS` before re-seeding;
  `:375-392` materializes `DEPENDS_ON` Task→Fact.
- **Gatekeeper** — `src/socius_engine/orchestrator/gatekeeper.py:45` handle normalisation,
  `:89-115` `GIVE → transfer_item + settle_debt`, `:130` `requires_settled = success`,
  `:150-184` deterministic `_give_recipient` (Agent-only, creditor preference, reject before any
  write on ambiguity).
- **Handle parity** — `src/socius_engine/orchestrator/validators.py:37` `strip_task_key` accepts
  `t:`, `:88-95` `resolve_handle` accepts `a:`/`l:`/`i:`/`t:` value-preservingly.
- **One prompt line** — `src/socius_engine/orchestrator/turn.py:108` is the only changed line vs
  `main` (`git diff main -- src/socius_engine/orchestrator/turn.py` shows exactly one `+`/`-` pair).
- **D25 legacy isolation + settlement instrument** — `benchmarks/harness/metrics.py:349`
  `_strip_handle`, `:802` `scenario_effects` settlement block only when Task→debt `DEPENDS_ON`,
  `:893` dispatch, `:943` `_outcome_legacy` (byte-identical pre-D23 path), `:1031`
  `_outcome_with_settlement` replaying `socius_engine.domain.settlement`.

### Tests added / aligned

- `tests/unit/test_d23_settlement.py` — 14/14 pass (`settle`, `payment_for`, recipient
  resolution, `GIVE` mapping, pre-write rejection, `COMPLETE_TASK` guard flag, A14 handle parity,
  unknown-after-normalisation, unchanged decision fields, other-verbs no write path, Cypher
  literal parity).
- `tests/unit/test_prompt_fixes.py` — channel-clause test passes.
- `tests/unit/test_d23_measurement.py` — instrument replay cases added (8 require the blocked
  fixture; the handle-normalisation test and later-claim case pass now).
- `tests/unit/test_d25_measurement.py` — `_legacy_world()` added at `:118`; legacy oracle uses it;
  new `test_legacy_pre_d23_world_effects_and_outcome_are_byte_identical` at `:641` pins the
  pre-D23 `scenario_effects`/`outcome_from_reports` JSON output **and passes**.
- `tests/integration/test_d23_settlement.py` — full D23 A1–A4 integration suite ported (imports
  adapted to `benchmarks.harness.metrics`); cannot pass until the fixture lands and Neo4j runs.
- `tests/unit/test_ontology.py:55` and `tests/integration/test_migrations.py:18` aligned to 3
  items (currently fail only because the blocked fixture still has 2).

## Commands / outputs (recorded before the fixture-dependent work)

```text
$ .venv/bin/ruff check .
All checks passed!

$ .venv/bin/ruff format --check .
170 files already formatted

$ .venv/bin/mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference
Success: no issues found in 48 source files

$ .venv/bin/python -m pytest tests/unit/test_d23_settlement.py -q -p no:cacheprovider
..............                                                           [100%]
14 passed

$ .venv/bin/python -m pytest tests/unit/test_prompt_fixes.py tests/unit/test_validators.py -q -p no:cacheprovider
..................                                                       [100%]
18 passed

$ .venv/bin/python -m pytest tests/unit/test_d25_measurement.py::test_legacy_pre_d23_world_effects_and_outcome_are_byte_identical -q -p no:cacheprovider
.                                                                        [100%]

$ .venv/bin/python -m pytest tests/unit/test_d23_measurement.py::test_the_instrument_mirrors_the_t3a_handle_normalisation -q -p no:cacheprovider
.                                                                        [100%]

$ git diff main -- src/socius_engine/domain/actions.py src/socius_engine/domain/decision.py
(empty)

$ git diff main -- benchmarks/results/measurement-v2.json
(empty)

$ .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider
11 failed, 365 passed
# 10 failures are the blocked fixture (8 test_d23_measurement, 1 test_d25 descriptor,
# 1 test_ontology items=3); the 11th is the pre-existing main failure:
# test_tracked_table_is_reproducible_and_labels_indistinguishable — the committed
# measurement-v2.json records generator "bench/measurement_v2.py" while the module moved to
# "benchmarks/harness/measurement_v2.py" in d16f425. Reproduced on main before this branch:
#   (same failure on main checkout, untouched tree)
```

Post-commit `make audit` currently fails only the two benchmark-stamp rows because the blocked
re-stamp cannot run yet:

```text
$ .venv/bin/python tools/audit_repo.py
audit: 2 fail, 1 warn, 6 info
FAIL bench              artefacts predate code changes since b15a2d4... (20 files) benchmarks/results/summary.csv
FAIL bench              artefacts predate code changes since b15a2d4... (20 files) benchmarks/results/ablations/summary.csv
WARN thesis             DOCX is older than its sources; rebuild it ...
```

Before the code commit, with HEAD still on `main`'s commit, the same audit was `0 fail, 1 warn, 8
info`; the two bench FAILs are expected until D30-T6 re-stamps at the final implementation commit.

## Open questions

1. Please add `ImplementerWrite: world/demo_v1.json, benchmarks/results` to the D30 header and
   regenerate the worktree sandbox (or tell the implementer how to proceed without those paths).
2. Confirm the instrument port belongs in `benchmarks/harness/metrics.py` (the tracked path on
   current `main`) rather than the non-existent `bench/metrics.py` named in the contract.
