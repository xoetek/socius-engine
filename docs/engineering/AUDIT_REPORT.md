# AUDIT_REPORT

Gate: D30
Commit: a4681aaf8caacc3db0bb120446dafcddda8241b8
Verdict: PASS
Ready for merge: yes
Waiver: none

> Round 67 — independent audit of gate **D30** on `feature/d30-agency` (ship the D23 agency
> capability: payment channel + settlement + handle parity). The contract was read from `main`
> (`docs/engineering/TASKS.md`: `Gate: D30`, `Worktree: .worktrees/d30-agency`,
> `Branch: feature/d30-agency`, `Lifecycle: open`), resolved by
> `automation/workflow/gate-root.sh --status`; all evidence was read from the recorded worktree,
> never from `main`'s older `AUDIT_REPORT.md`/`AUDIT_ANSWERS.md`. Read-only audit: only this file
> was written and committed; no `src/**`, `tests/**`, `benchmarks/**`, `world/**`,
> `automation/**`, `tools/**`, `Makefile`, DOCX, `docs/thesis/**`, `migrations/**`,
> `TASKS.md`, `BACKLOG.md`, `README.md` or `AUDIT_ANSWERS.md` was edited; nothing was merged,
> pushed, repaired, or worktree-created/removed.

---

## 1. Tree audited

| Field | Value |
|---|---|
| Worktree | `.worktrees/d30-agency` (matches `TASKS.md`; resolved by `gate-root.sh --status`) |
| Branch | `feature/d30-agency` (matches `TASKS.md`) |
| Audited commit (branch HEAD) | `a4681aaf8caacc3db0bb120446dafcddda8241b8` |
| Contract commit (`main`) | `52034fee137de23efbbdb86a71345af9151eba5c` |
| Containment | branch HEAD contains `main` (`git merge-base --is-ancestor main HEAD` → rc=0) |
| Worktree state | `git status --short` empty before and after the audit |
| Contract header | `Gate: D30`, `Lifecycle: open` (advisory) |
| Implementer evidence | `AUDIT_ANSWERS.md` `Gate: D30`, `Round: D30-R2`, `Status: READY_FOR_AUDIT` |
| Waiver | none |

```text
$ automation/workflow/gate-root.sh --status
Gate: D30
Lifecycle: open
Branch: feature/d30-agency
Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d30-agency
HEAD: a4681aa
Contains main: yes
Clean: yes
Contract: /Users/marcinnisio/Repos/socius-engine/docs/engineering/TASKS.md
Evidence: /Users/marcinnisio/Repos/socius-engine/.worktrees/d30-agency

$ git -C .worktrees/d30-agency rev-parse HEAD main
a4681aaf8caacc3db0bb120446dafcddda8241b8
52034fee137de23efbbdb86a71345af9151eba5c

$ git -C .worktrees/d30-agency merge-base --is-ancestor main HEAD; echo rc=$?
rc=0

$ git -C .worktrees/d30-agency log --oneline main..HEAD
a4681aa D30-R2: re-stamp the mock benchmark summaries at a4291c9 and record READY evidence
a4291c9 D30-T1: add the i_mieszec coin and the t_seed_debt DEPENDS_ON edge to world/demo_v1.json
11fbeda Merge branch 'main' into feature/d30-agency (conductor sync)
1459e35 architect: clear stale BLOCKED handoff (preserved at fa7fcb3) — D30-R1 triaged in TASKS.md 52034fe
fa7fcb3 D30-R1: record BLOCKED evidence for missing ImplementerWrite header (world fixture + mock re-stamp)
af514b2 D30 (partial, blocked): port D23 settlement predicate, GIVE mapping, handle parity and settlement instrument

$ git -C .worktrees/d30-agency diff main...HEAD --name-status
M	benchmarks/harness/metrics.py
M	benchmarks/results/ablations/summary.csv
M	benchmarks/results/ablations/summary.json
M	benchmarks/results/summary.csv
M	benchmarks/results/summary.json
M	docs/engineering/AUDIT_ANSWERS.md
M	src/socius_engine/domain/__init__.py
A	src/socius_engine/domain/settlement.py
M	src/socius_engine/domain/writes.py
A	src/socius_engine/graph/cypher/write/T10_transfer_item.cypher
A	src/socius_engine/graph/cypher/write/T11_settle_debt.cypher
A	src/socius_engine/graph/cypher/write/T12_task_settled_guard.cypher
M	src/socius_engine/graph/cypher/write/T5_update_task.cypher
M	src/socius_engine/graph/seed.py
M	src/socius_engine/graph/writer.py
M	src/socius_engine/orchestrator/gatekeeper.py
M	src/socius_engine/orchestrator/turn.py
M	src/socius_engine/orchestrator/validators.py
A	tests/integration/test_d23_settlement.py
M	tests/integration/test_migrations.py
A	tests/unit/test_d23_measurement.py
A	tests/unit/test_d23_settlement.py
M	tests/unit/test_d25_measurement.py
M	tests/unit/test_ontology.py
M	tests/unit/test_prompt_fixes.py
M	world/demo_v1.json
```

---

## 2. Acceptance criteria (A1–A11)

| # | Verdict | Evidence |
|---|---|---|
| A1 Payment transfers ownership | PASS | `world/demo_v1.json:41` adds `i_mieszec` (`kind: treasure`, `value: 20`, `owner: barris`); `orchestrator/gatekeeper.py:89` maps `INTERACT_WITH/GIVE` to `transfer_item` + `settle_debt`, recipient resolved at `:150`; `T10_transfer_item.cypher` closes the debtor `OWNS` edge and opens the creditor one. `tests/integration/test_d23_settlement.py:114 test_give_transfers_the_coin_and_the_commit_closes_the_debt` asserts owner `kael`, one open `OWNS`, two total `OWNS`; unit `tests/unit/test_d23_settlement.py:138 test_give_maps_to_transfer_plus_settlement_on_the_existing_schema`; full integration suite 60 passed. |
| A2 Closure is an engine fact | PASS | `T11_settle_debt.cypher` closes the dependent task only when `remaining = 0`, records actual `UPDATES.from_status = previous_status`; `T12_task_settled_guard.cypher` + `graph/writer.py:217-227` reject a model `COMPLETE_TASK SUCCESS` while `f.amount > 0` with `E_TASK_ILLEGAL_TRANSITION`; `gatekeeper.py:130` sets `requires_settled = success`. Integration tests `:203 test_a_complete_task_alone_never_closes_the_debt` (also checks `graph_version` unchanged and `UPDATES` = `["open","done","system"]`), `:380 test_a_success_closure_of_an_unsettled_debt_is_an_illegal_transition`, `:348 test_a_stale_closure_on_a_non_debt_task_is_a_stale_snapshot`; unit `:178 test_complete_task_success_requires_the_settlement_predicate`. |
| A3 Fact/ownership consistency | PASS | `domain/settlement.py:38,43,70,84,103` (pure predicate, `treasure`, settleable statuses, clamped arithmetic, deterministic debt order); `T11` checks `i.kind = 'treasure'`, decrements `f.amount` and `i.value`, updates materialised `` `MA_DŁUG` ``; `graph/seed.py:341-358` closes open `OWNS` and `:375-392` materialises `DEPENDS_ON`. Integration tests `:155` partial payment (20→18, coin value 0, edge 18, task open), `:178` weapon does not pay, `:188` returned coin cannot pay twice, `:411` re-seed leaves one open owner, `:236` payment after failed task still decrements fact, `:337` missing link does not freeze fact; unit `:81 test_settle_clamps_to_the_debt_and_never_goes_negative`, `:295 test_the_cypher_literals_match_the_pure_constants`. |
| A4 Determinism / replayability | PASS | `domain/settlement.py` is pure (no clock/random/IO/model imports; only `collections.abc` + `dataclasses`); `tests/integration/test_d23_settlement.py:256 test_settlement_trace_replays_with_verified_digests` commits a payment and verifies the trace via `replay_trace(verify=True)` (CLI `--verify-checksums` recomputes per-tick digests in `cli/commands/replay.py:54-57`); `:425 test_the_instrument_agrees_with_the_committed_graph` compares instrument replay to committed graph; unit `:108 test_payment_order_is_deterministic_when_two_debts_match`; instrument cases `tests/unit/test_d23_measurement.py:110-302` (10 passed). |
| A5 Contract scope | PASS | `git diff main...HEAD -- src/socius_engine/domain/actions.py src/socius_engine/domain/decision.py` → empty; `domain/writes.py:32` only adds internal `WriteActionKind` `"settle_debt"`; `tests/unit/test_d23_settlement.py:281 test_other_verbs_do_not_gain_a_write_path` passes and verbs `OPEN/READ/USE/DESTROY` still raise `NotImplementedError`. |
| A6 Handle-normalisation parity | PASS | `gatekeeper.py:45-47` strips `a:/l:/i:/t:`; `validators.py:37-41` accepts `t:`/`Task:`; `validators.py:88-95` accepts `i:/t:` value-preservingly (no label restriction for items/tasks, unprefixed still accepted). Unit tests `:211 test_a14_rendered_item_and_task_handles_are_normalised`, `:233 test_a14_unknown_key_is_still_unknown_after_normalisation` (`E_REF_UNKNOWN_NODE` after normalisation), `:252 test_a14_decision_contract_fields_are_unchanged`; instrument mirror `test_d23_measurement.py:302`. |
| A7 Prompt scope | PASS | `git diff main...HEAD -- src/socius_engine/orchestrator/turn.py` shows exactly one changed line (`-` old out-of-scope sentence, `+` `turn.py:108` GIVE clause); `context_builder.py` diff empty; `_structured_hint`/trigger untouched because they share the single-line diff; test `tests/unit/test_prompt_fixes.py:163 test_prompt_declares_the_transfer_channel` passes. |
| A8 D25 record intact | PASS | `git diff main...HEAD -- benchmarks/results/measurement-v2.json` → empty. `benchmarks/harness/metrics.py:802` adds `settlement` only when a task→debt `DEPENDS_ON` exists; `:943 _outcome_legacy` preserves the pre-D23 path (diff review: only equivalent `claims_n` expression; all keys/order unchanged). `tests/unit/test_d25_measurement.py:118 _legacy_world()`, `:641 test_legacy_pre_d23_world_effects_and_outcome_are_byte_identical` (golden strings), `:606 test_scenario_descriptor_matches_the_tracked_fixture`, `:784` tracked-table test. Pre-existing generator-string failure reproduced on untouched `main` (see §3). |
| A9 Mechanical gate and stamps | PASS | `make audit` 0 fail (1 DOCX mtime WARN, confirmed absent on `main` direct run), `make lint` clean (170 files), `make typecheck` clean (48 files), pytest unit/contract/e2e 375 passed + only the excluded pre-existing D25 failure, integration 60 passed, concurrency 6 passed. Summaries re-stamped at `a4291c9` with `dirty=False`, `provider=mock`, `model=scripted-inference`, all 30+40 rows; `git diff --stat` = 4 files, 350 insertions/350 deletions; no external-arm/thesis/DOCX change. |
| A10 Negative result preserved | PASS | `git diff main...HEAD -- docs/engineering/archive/TASKS-HISTORY.md` → empty. `AUDIT_ANSWERS.md` states explicitly “D30 makes no claim that the model chooses to pay” and cites provenance `feature/d23-settleable-debt` @ `fd8879f` (code `7a46d10` + `fd8879f`; both commits resolve in this clone). No D23 experiment artefact (`ab_external.py`, D23 arm plumbing, external results, `measurement-v2-d23.json`, blind-review sheet) is in the diff/tree. |
| A11 Scope boundary | PASS | Diff name-status (above) is limited to the allow-list: settlement domain/cypher/writer/seed/gatekeeper/turn/validators, `world/demo_v1.json`, `benchmarks/harness/metrics.py`, tests, four mock summary files, `docs/engineering/AUDIT_ANSWERS.md`. `git diff main...HEAD --name-only -- automation tools Makefile docs/thesis migrations benchmarks/results/external benchmarks/results/measurement-v2.json README.md docs/engineering/TASKS.md docs/engineering/BACKLOG.md` → empty. No cleanup deletion, no parked D34–D37/D26/D21-a/D22/D18/D24/TD-029 implementation. |

---

## 3. Commands run from the audited worktree

```text
$ make audit
audit: 0 fail, 1 warn, 8 info
WARN thesis  DOCX is older than its sources; rebuild it docs/thesis/praca inzynierska Marcin Nisio.docx
INFO bench   stamped a4291c983edddddb45b9a00ff31384ac6c7b6c28; only docs/artefacts changed since benchmarks/results/summary.csv
INFO bench   stamped a4291c983edddddb45b9a00ff31384ac6c7b6c28; only docs/artefacts changed since benchmarks/results/ablations/summary.csv
rc=0

$ (in main @ 52034fe) .venv/bin/python tools/audit_repo.py
audit: 0 fail, 0 warn, 8 info
rc=0
# The sole worktree WARN is the documented checkout-mtime DOCX artefact (WORKFLOW.md); no
# thesis/DOCX bytes changed in the branch.

$ make lint
All checks passed!
170 files already formatted
rc=0

$ make typecheck
Success: no issues found in 48 source files
rc=0

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider
1 failed, 375 passed in 2.73s
# sole failure: tests/unit/test_d25_measurement.py::test_tracked_table_is_reproducible_and_labels_indistinguishable
# pre-existing on untouched main @ 52034fe (reproduced): expected generator
# "bench/measurement_v2.py" vs current module "benchmarks/harness/measurement_v2.py".
# Excluded by D30 A8/A9; tracked measurement-v2.json was not edited.

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/integration -o addopts="" -q -p no:cacheprovider
60 passed in 10.25s
# run against a real Neo4j 5.26 container reached through the allowed Docker Unix socket on
# bolt://127.0.0.1:7687, via an untracked /tmp sitecustomize shim pinning testcontainers'
# Neo4jContainer to that endpoint (the role sandbox denies random loopback bind). No repo file
# was added or edited; shim removed and container deleted after the run. CI's integration job
# remains the authoritative verifier of the default testcontainers path.

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/concurrency -o addopts="" -q -p no:cacheprovider
6 passed in 12.48s

$ make test-prompts
PASS prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)

$ make test-workflow
All workflow script tests passed.
```

Mock re-stamp verification (implementation commit `a4291c9` is an ancestor of HEAD and no
`src/tests/bench/benchmarks/harness` changed after it):

```text
$ git diff main...HEAD --stat -- benchmarks/results
 benchmarks/results/ablations/summary.csv  |  80 ++++----
 benchmarks/results/ablations/summary.json | 320 ++++++++++++++++---------------
 benchmarks/results/summary.csv            |  60 +++---
 benchmarks/results/summary.json           | 240 ++++++++++++-----------
 4 files changed, 350 insertions(+), 350 deletions(-)

$ CSV stamp scan
benchmarks/results/summary.csv 30 rows; commit {'a4291c98…'}; dirty {'False'}; provider {'mock'}; model {'scripted-inference'}
benchmarks/results/ablations/summary.csv 40 rows; commit {'a4291c98…'}; dirty {'False'}; provider {'mock'}; model {'scripted-inference'}

$ git diff main...HEAD --name-only -- benchmarks/results/external benchmarks/results/measurement-v2.json
(empty)
```

---

## 4. Findings

No blockers. The port matches the D30 contract: the payment channel is expressible only through the
existing `INTERACT_WITH/GIVE`, settlement is an engine fact in the same commit with a read-only
`T12` guard on model `COMPLETE_TASK`, ownership/fact/`` `MA_DŁUG` `` stay consistent (including
returned coin and re-seed), handle parity is value-preserving, the prompt change is exactly one
line, the D25 tracked artefact is untouched, and the mock matrix is validly re-stamped from a clean
tree. No D23 experiment artefact, provider arm, thesis/DOCX, migration, automation, or parked
backlog item slipped in. The D23 negative result is preserved verbatim and D30 asserts no claim
that the model chooses to pay.

Environment notes only: (1) the DOCX `WARN` is the documented fresh-worktree checkout-mtime
artefact, confirmed absent on `main`; (2) the default random-port testcontainers path is blocked by
the role sandbox, so integration/concurrency were executed against a real Neo4j container via an
untracked `/tmp` connection shim and CI's `integration` job verifies the default path; (3) the
single unit failure is the pre-existing, contract-excluded D25 generator-string mismatch,
reproduced identically on `main`.

## Verdict

PASS

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| D30-T1 coin + DEPENDS_ON + seed materialisation/re-seed closure | PASS | `world/demo_v1.json:17,41`; `graph/seed.py:341-358,375-392`; integration `:411 test_reseeding_after_a_payment_leaves_one_open_owner`, `:454 test_seed_keeps_the_debt_link_and_the_coin_consistent`; unit `test_ontology.py:55` (3 items), `test_migrations.py:18` (Item 3) |
| D30-T2 settlement predicate + writer/cypher/gatekeeper wiring | PASS | `domain/settlement.py:38-124`; `T10/T11/T12`; `graph/writer.py:39-75,217-227,266`; `gatekeeper.py:45,89-130,150-184`; integration 60 passed incl. 14 D23 cases; unit 19 passed |
| D30-T3 one-clause prompt change | PASS | `git diff main...HEAD -- turn.py` one `-`/one `+` line at `turn.py:108`; `context_builder.py` diff empty; `test_prompt_fixes.py:163` |
| D30-T4 handle-normalisation parity | PASS | `gatekeeper.py:45`; `validators.py:37,88-95`; unit `test_d23_settlement.py:211,233,252`; `actions.py`/`decision.py` diff empty |
| D30-T5 instrument + D25 legacy pin + fixture assertions | PASS | `metrics.py:802,893,943,1031`; `test_d23_measurement.py` 10 cases passed; `test_d25_measurement.py:118,606,641`; integration `:425` instrument/graph parity |
| D30-T6 deterministic mock re-stamp | PASS | stamps `a4291c9`, `dirty=False`, `mock`/`scripted-inference`, 30+40 rows; `git diff --stat` 4 files 350/350; no external/measurement-v2-d23 change |
| A9 gates | PASS | `make audit` 0 fail (1 known DOCX WARN), `make lint`, `make typecheck`, pytest unit/contract/e2e 375 passed + excluded pre-existing D25 failure, integration 60 passed, concurrency 6 passed |
| A10/A11 negative result + scope | PASS | `docs/engineering/archive/TASKS-HISTORY.md` diff empty; explicit no-payment-claim sentence + `fd8879f` provenance in `AUDIT_ANSWERS.md`; diff limited to A11 allow-list |

## Blockers

None.

## Required remediation for this gate

None. Ready for the architect to request human merge approval; this verdict is not a merge command.
