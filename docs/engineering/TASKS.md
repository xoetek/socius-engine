# TASKS — active work contract

This file is the active work contract. The **architect** owns it and the **auditor** verifies it; the implementer must not edit it. If a requirement is wrong or impossible, say so in `docs/engineering/AUDIT_ANSWERS.md` and the architect will reconcile it. Ownership and the full loop are in [`docs/engineering/WORKFLOW.md`](WORKFLOW.md).

**Evidence format for every task:** claim + `file:line` + test name + the command you ran and its output. "Implemented" without a test that fails if the code is removed is not accepted. One commit per gate that contains the whole gate (code, tests, evidence, thesis); the README milestone/status row is written by the architect in housekeeping with the gate's merge record (D33-T5). History is in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md); do not append per-round narrative here.

Status: **all required gates accepted (M0–M9)**; submission artefact `v1.0-thesis`. P0-2 event injection (Round 31, `4386cac`). X2 (Round 41, merged `5b49a3e`); cleanup-X2 (`79374c5`); **D16** (Round 44, `99ef2b2`) — no measured repair-rate improvement; **D20** (Round 46, `a4c1d2a`) — classes classified, repeat gate wired, degeneracy not improved; **D21** (Round 48, `5e1d837`) — `rationale` advertised once, ambiguity moved not eliminated; **D25** (Round 49, `1bfdbb6`) — the instruments are now honest and they say **no run has ever changed the world**; **D23** (Round 51, unmerged branch) — accepted as an honestly reported **negative result**, **not merged** per A15 (`merge nothing`); **D27** (Round 52, merged `8610093`; cleanup-D27 Round 53, merged `ce06d95`); **D28** (Round 54, merged `96f0d29`; cleanup-D28 Round 55, merged `753f61a`); **D29** (Round 56, merged `da80ce7`; cleanup-D29 Round 57, merged `71d6ef2`) — A7 verified run `50518359301` 10/10; **D31** (Round 58, merged `05e2ed8`; cleanup-D31 Round 59, merged `a2e1f02`) — Seatbelt Unix-socket allowlist, macOS `DOCKER_HOST=unix://…`, relay retired; **D32** (Rounds 60–61, merged `fd5535e`; cleanup-D32 Round 62, merged `fae4efb`) — separator-portable socket assertions + TD-025 `unix://` strip; **D33** (Rounds 63 PARTIAL → 64 FAIL precondition → 65 PASS, merged `f5dbe87`) — Windows `test-workflow.sh` fix; conductor-side `main` sync; role scope delta vs `main`; `merge-gate` accepts `cleanup-<gate>`; offline `make` caches + node-dep warm; README row → architect; headless approval wording; per-branch loop state; **A9 post-merge CI run `50527371115` 10/10 green** (closes D32's A6). **cleanup-D33** (Round 66, merged `3461482`) — docs-only cleanup, benchmark-neutral (TD-028 done). Optional post-submission extension: **X1**. Full records for every closed gate are in `archive/TASKS-HISTORY.md`.

**D30** (ship the D23 agency capability) is **accepted and merged** (`65791a0`, Round 67 PASS); **cleanup-D30** is **accepted and merged** (`182d207`, Round 68 PASS, docs-only, benchmark-neutral). **No active gate.** Round labels for a feature gate are `D<n>-R1`, `D<n>-R2`, … in `AUDIT_ANSWERS.md`; do not reuse the auditor's `Round N` namespace. Parked follow-ups from the 2026-12-19 source survey (D34–D37) and D26/D21-a/D22/D18/D24 sit in `BACKLOG.md`; nothing there is authorized.

Gate: cleanup-D30 (merged)
Worktree: none — merged at `182d207` and removed
Branch: chore/d30
Contract root: main (this file and BACKLOG.md)
Evidence root: main (CLEANUP_ANSWERS.md, TECH_DEBT.md, AUDIT_REPORT.md; the chore worktree was removed after merge)
Lifecycle: merged
Merge commit: 182d207
Closed: 2026-12-19 — cleanup-D30 accepted and merged; no active gate
ImplementerWrite: —
Baseline: main `d369e6e` + contract commits; D30 ported the tested D23 capability from `feature/d23-settleable-debt` @ `fd8879f` (code `7a46d10` + A14 handle normalisation); D30 merged at `65791a0`

---

# D30 (active) — ship the D23 agency capability (payment channel + settlement + handle parity)

**Owner decision (2026-12-19, restated at promotion):** D23 added and tested the ability that should be
implemented anyway — more agency of agents over the simulation — independent of D23's negative measured
outcome on the prompt arm. D23's own contract closed with A15 `merge nothing`; the capability therefore
ships under its own gate. **D30 makes no claim that the model chooses to pay**, and D23's negative
result stays recorded verbatim.

## Where this gate starts (read from the tree, 2026-12-19)

- **The retained branch is 140 commits behind `main` and must be ported, not merged.**
  `feature/d23-settleable-debt` @ `fd8879f` holds the tested code: `7a46d10` = T1 coin `i_mieszec`,
  T2 settlement predicate + `T10`/`T11`/`T12` + validator guard, T3 single prompt clause; `fd8879f` =
  T3a handle normalisation (A14). The branch also carries D23 **experiment** artefacts
  (`bench/ab_external.py`, `bench/trace_lookup.py` `D23_ARM_DIRS`, `bench/measurement_v2.py` arm
  assembly, `benchmarks/results/external/ab-armB-d23*/**`, `measurement-v2-d23.json`, the blind-review
  sheet) that are **not** part of this gate. The SHAs quoted in the archived D23 record
  (`6a0c2ae`, `b74e063`, `f7b2a19`, `3ca01b5`) are **not resolvable in this clone's history** (the D23
  branch history was rewritten before retention); `7a46d10` + `fd8879f` are the real code commits.
- **Current `main` state (surveyed 2026-12-19, `SRC_SURVEY.md`):** `gatekeeper.strip_handle` strips
  only `a:`/`l:` (`src/socius_engine/orchestrator/gatekeeper.py:44-45`); `to_validated_actions` maps
  `INTERACT_WITH/TAKE` and raises `NotImplementedError` for every other verb (`gatekeeper.py:82-102`);
  `writer.TEMPLATE_BY_KIND` has no `transfer_item`/`settle_debt`
  (`src/socius_engine/graph/writer.py:22-33`); `world/demo_v1.json` has two items (`i_noz`, `i_list`)
  and no `DEPENDS_ON` edge (`world/demo_v1.json:12-40`); `graph/seed.py` materialises only
  `LOCATED_IN`/`KNOWS`; `SYSTEM_PROMPT` (`src/socius_engine/orchestrator/turn.py:105`) declares
  transfers out of scope.
- **Benchmark stamp.** `benchmarks/results/summary.csv` and `ablations/summary.csv` are stamped
  `b15a2d4` with current `src/`; any `src/` change re-triggers `check_bench_artifacts`
  (`tools/audit_repo.py:352-389`), so this gate re-stamps the **deterministic mock** matrix (no
  provider calls).
- **D25 record depends on the fixture.** `tests/unit/test_d25_measurement.py` rebuilds the tracked D25
  table from `world/demo_v1.json` and asserts byte equality with
  `benchmarks/results/measurement-v2.json`; adding a coin changes the D25 effect denominators. The D25
  tests must keep using the **pre-D23 fixture** (D23's `_legacy_world()` pattern), so the recorded
  table is untouched.

## D30-T1. Coin in the world (D23-T1)

- `world/demo_v1.json`: add `i_mieszec` (`name` "mieszek z 20 grzywnami", `kind` `"treasure"`,
  `value` 20, `portable: true`, `owner` `"barris"`) and the edge
  `{ "type": "DEPENDS_ON", "from": "t_seed_debt", "to": "f_seed_debt", "since_tick": 0 }`.
- `src/socius_engine/graph/seed.py`: materialise `DEPENDS_ON` (Task → Fact) from the fixture, and
  close every open `OWNS` edge before re-seeding owned items (`MERGE (a)-[r:OWNS {since_tick: 0}]->(i)`)
  so a re-seed after a payment never leaves two open owners.
- **No new item type, no new field, no new verb.** `INTERACT_WITH/GIVE` is the only payment channel.

## D30-T2. Settlement predicate as an engine fact (D23-T2)

Port the D23 code onto current `main`:

1. `src/socius_engine/domain/settlement.py` (`Debt`, `Payment`, `MONEY_ITEM_KIND = "treasure"`,
   `SETTLEABLE_TASK_STATUSES = {"open","in_progress","blocked"}`, `settle`,
   `resolve_give_recipient`, `payment_for`) + `domain/__init__.py` exports.
2. `src/socius_engine/domain/writes.py`: `WriteActionKind` gains `"settle_debt"` — an internal write
   kind, **not** a new action, verb or decision field.
3. Cypher templates `src/socius_engine/graph/cypher/write/T10_transfer_item.cypher`,
   `T11_settle_debt.cypher`, `T12_task_settled_guard.cypher`, plus the `T5_update_task.cypher`
   comment. `T10` is the only channel that moves an owned item and checks co-location against the
   committed graph; `T11` runs in the same transaction, pays `min(item.value, fact.amount)`, decrements
   `fact.amount` **and** `i.value` (so a returned coin cannot pay twice), maintains the materialised
   `` `MA_DŁUG` `` edge, and closes the `DEPENDS_ON` task when the amount reaches zero, recording the
   actual `UPDATES.from_status`; `T12` is the read-only guard for a model `COMPLETE_TASK`.
4. `src/socius_engine/graph/writer.py`: `transfer_item` → `T10`, `settle_debt` → `T11`;
   `transfer_item` in `_VERSION_GUARDED`, `_LEASE_GUARDED` and `_GUARD_BY_KIND` (`("Item",
   "item_key")`); `requires_settled` defaults to `False` in `_params`; in `_apply`, an `update_task`
   with `requires_settled` runs `T12_task_settled_guard` in the same transaction first and raises
   `Conflict(ErrorCode.E_TASK_ILLEGAL_TRANSITION, ConflictPolicy.REJECT)` when it returns a row — so a
   stale task version still surfaces as `E_STALE_SNAPSHOT`.
5. `src/socius_engine/orchestrator/gatekeeper.py`: `InteractWith(GIVE)` maps to the pair
   `transfer_item` + `settle_debt`; the recipient is resolved deterministically from the committed
   slice (`_give_recipient`: co-located **Agent** nodes sharing the actor's open `LOCATED_IN` target;
   an active unpaid `MA_DŁUG` creditor wins, otherwise the single other co-located agent; ambiguous or
   alone → `TurnRejected(E_REF_UNKNOWN_AGENT)` **before any write**); `CompleteTask` sets
   `requires_settled = (outcome == "SUCCESS")`.
6. A model `COMPLETE_TASK` alone **never** closes a debt-linked task while `f.amount > 0`; no negative
   amount is ever written; the predicate is pure (no clock, randomness, IO or model).

## D30-T3. The one prompt clause (D23-T3)

Replace exactly the `SYSTEM_PROMPT` sentence that declares transfers out of scope with the D23 clause
(`src/socius_engine/orchestrator/turn.py:105`: "trzymane przedmioty możesz przekazać współobecnemu
agentowi akcją INTERACT_WITH z verb GIVE."). `git diff main -- src/socius_engine/orchestrator/turn.py`
shows **exactly one changed line**; `_structured_hint`, its trigger and `context_builder.py` are
byte-identical to `main`.

## D30-T4. Handle-normalisation parity (D23-T3a / A14)

- `gatekeeper.strip_handle` strips `i:` and `t:` as well as `a:`/`l:`.
- `validators.strip_task_key` accepts `t:`; `validators.resolve_handle` accepts `i:`/`t:` (no label
  restriction for items/tasks, matching the renderer's `ITEM i:…` / `TASK t:…`).
- Value-preserving only: no invented value, no optional field, an unknown key is still
  `E_REF_UNKNOWN_NODE` **after** normalisation, unprefixed keys still accepted.
- `src/socius_engine/domain/actions.py` and the `AgentDecision` field set are byte-identical to
  `main`.

## D30-T5. Shipped instrument + test alignment on current `main`

- Port `benchmarks/harness/metrics.py` (the module moved there in `d16f425`; `bench/` does not exist
  on current `main`): `scenario_effects` adds the `settlement` block **only** when the fixture
  declares a Task→debt `DEPENDS_ON`, and `outcome_from_reports` replays settlement through the same
  `socius_engine.domain.settlement` helpers; the legacy path for a pre-D23 world stays **byte-identical**
  to `main`'s output (pin it with a test).
- Port the D23 tests that belong to the capability:
  `tests/unit/test_d23_settlement.py`, `tests/integration/test_d23_settlement.py`, and the
  instrument cases of `tests/unit/test_d23_measurement.py` (the D23-arm assembly / blind-review cases
  may be dropped if `bench/measurement_v2.py` and `bench/trace_lookup.py` stay untouched).
- `tests/unit/test_d25_measurement.py`: pin the pre-D23 fixture (`_legacy_world()` pattern) for the
  recorded arms and the tracked table; **`benchmarks/results/measurement-v2.json` stays
  byte-identical**.
- Align the existing assertions the fixture/prompt change touches: `tests/unit/test_ontology.py`
  (3 items), `tests/integration/test_migrations.py` (Item count 3),
  `tests/unit/test_prompt_fixes.py` (the channel clause replaces the "economics out of scope" test).

## D30-T6. Deterministic mock re-stamp

Run `make bench bench-ablations` on the implementation commit with a **clean** tree
(`dirty=false`) so `benchmarks/results/summary.{csv,json}` and `benchmarks/results/ablations/**` are
stamped with the gate commit. Record `git diff --stat` and confirm only mock `ScriptedInference` ran:
no provider calls, no external arms, no `benchmarks/results/external/**` change, no
`measurement-v2-d23.json`.

## Acceptance (binding)

| # | Requirement | Evidence |
|---|---|---|
| A1 | A payment is expressible and transfers ownership (D23 A1) | integration test: `INTERACT_WITH/GIVE` of `i_mieszec` to a co-located creditor changes the open `OWNS` edge to the creditor in the committed graph |
| A2 | Closure is an engine fact (D23 A2) | integration tests: satisfied predicate → `t_seed_debt` closed by the commit with the actual `UPDATES.from_status`; `COMPLETE_TASK` SUCCESS while `f_seed_debt.amount > 0` → `E_TASK_ILLEGAL_TRANSITION`, state unchanged (existing error path, no new code) |
| A3 | Fact and ownership stay consistent (D23 A3) | integration tests: partial payment decrements `f_seed_debt.amount`; a weapon does not pay; a returned coin cannot pay twice; re-seed leaves exactly one open `OWNS`; no negative amount |
| A4 | Determinism and replayability (D23 A4) | `socius replay --verify-checksums` verifies the settlement trace (integration test); the predicate is pure; the instrument's settlement replay agrees with the committed graph |
| A5 | Contract scope (D23 A5) | no new action type, no new verb, no new decision field: `git diff main -- src/socius_engine/domain/actions.py src/socius_engine/domain/decision.py` empty; the only `src/` surfaces touched are the settlement predicate + its writer/seed/gatekeeper/validators wiring and the T3a handle normalisation; `test_other_verbs_do_not_gain_a_write_path` passes |
| A6 | Handle-normalisation parity (D23 A14) | tests: `i:i_mieszec` and `t:t_seed_debt` resolve through the same path as `a:kael`; an unknown key stays `E_REF_UNKNOWN_NODE` **after** normalisation; unprefixed keys still accepted; decision contract byte-identical to `main` |
| A7 | Prompt scope (D23 A9) | `git diff main -- src/socius_engine/orchestrator/turn.py` shows exactly one changed line (the clause); `_structured_hint`, its trigger and `context_builder.py` byte-identical |
| A8 | D25 record intact | `git diff main -- benchmarks/results/measurement-v2.json` empty; a test pins the legacy `scenario_effects`/`outcome_from_reports` output for the pre-D23 fixture; the settlement/legacy oracle cases of `tests/unit/test_d25_measurement.py` pass. **Pre-existing, excluded:** `test_tracked_table_is_reproducible_and_labels_indistinguishable` fails on untouched `main` too because the tracked artefact records `"generator": "bench/measurement_v2.py"` while the module moved to `benchmarks/harness/measurement_v2.py` in `d16f425` — do **not** edit the tracked artefact for it; record the reproduction on `main` in `AUDIT_ANSWERS.md` |
| A9 | Mechanical gate and stamps | `make audit` 0 fail; ruff check+format; strict mypy; unit/contract/e2e + integration + concurrency green **except** the pre-existing D25 tracked-table generator-string failure (reproduced identically on `main`, named in `AUDIT_ANSWERS.md` with its output); mock summaries re-stamped at the implementation commit (`dirty=false`) with `git diff --stat` recorded; no external-arm, thesis or DOCX change |
| A10 | Negative result preserved | `git diff main -- docs/engineering/archive/TASKS-HISTORY.md` empty (D23 record untouched); `AUDIT_ANSWERS.md` states explicitly that D30 makes no claim that the model pays, and cites the retained D23 pair (`feature/d23-settleable-debt` @ `fd8879f`) as provenance |
| A11 | Scope boundary | only `src/socius_engine/domain/{settlement.py,__init__.py,writes.py}`, `src/socius_engine/graph/{writer.py,seed.py,cypher/write/T10_transfer_item.cypher,T11_settle_debt.cypher,T12_task_settled_guard.cypher,T5_update_task.cypher}`, `src/socius_engine/orchestrator/{gatekeeper.py,turn.py,validators.py}`, `world/demo_v1.json`, `benchmarks/harness/metrics.py`, `tests/**`, `benchmarks/results/summary.{csv,json}`, `benchmarks/results/ablations/**`, `docs/engineering/AUDIT_ANSWERS.md`; **no** `automation/**`, `TASKS.md`/`BACKLOG.md`/`README.md`, `docs/thesis/**`, DOCX, `migrations/**`, `benchmarks/results/external/**`, or cleanup deletions |

**BLOCKED, not FAIL, when:** the integration suite cannot reach Neo4j (record the exact error and name
the CI `integration` job as the verifier); no provider credentials are needed — this gate makes **no**
provider calls.

## Architect triage (D30-R1 BLOCKED, 2026-12-19)

The implementer stopped `BLOCKED` (evidence commit `fa7fcb3`, code `af514b2`): the gate header lacked
the machine-readable write allowance, so the generated sandbox denied `world/demo_v1.json` and
`benchmarks/results` even though A11 lists them, and the approval request could not be queued
(`.runtime/approvals` is outside the worktree `allowWrite`). **Resolved in this contract commit:**

1. `ImplementerWrite: world/demo_v1.json, benchmarks/results` added to the gate header (the sandbox
   is regenerated on the next role launch from main's header; `check-role-scope.sh` reads the same
   line).
2. Path correction: the settlement instrument lives at `benchmarks/harness/metrics.py` (moved in
   `d16f425`), not `bench/metrics.py`; T5 and A11 fixed. Everything else in the port stands
   (`measurement_v2.py`, `trace_lookup.py`, `review_sample.py` untouched).
3. A8/A9 reconciled: the D25 tracked-table generator-string failure is **pre-existing on `main`**
   (recorded since the repo split) and is excluded from the green requirement; `measurement-v2.json`
   must not be edited for it. Record the `main` reproduction in `AUDIT_ANSWERS.md`.
4. The stale `BLOCKED` handoff is preserved in the gate branch history (`fa7fcb3`) and cleared so the
   loop can re-run the implementer on the amended contract.

Still to do (unchanged from the R1 handoff): apply the D30-T1 fixture diff (`i_mieszec` +
`DEPENDS_ON`), re-run the fixture-dependent unit/integration tests, run the D30-T6 mock re-stamp on a
clean tree, and write the `READY_FOR_AUDIT` answers.

## Evidence format (binding for D30)

```text
claim
file:line
test name
command + output
```

Plus the mock re-stamp `git diff --stat`, the `measurement-v2.json` unchanged proof, and the explicit
sentence that the D23 negative result stands and no claim is made that the model pays.

## Out of scope (explicit)

- **D23's experiment record** stays on the retained branch: `bench/ab_external.py`, the
  `bench/measurement_v2.py` / `bench/trace_lookup.py` D23-arm plumbing,
  `benchmarks/results/external/ab-armB-d23*/**`, `measurement-v2-d23.json`, the blind-review sheet —
  and **no new provider arm** (owner decision).
- **The rest of the write/action surface (D35):** `INTERACT_WITH` verbs other than `TAKE`/`GIVE`,
  `promote_fact`/`retract_fact`/`create_task` templates, `T3_assert_fact` parameter binding,
  `memory_proposals`/INV-14, moving inline Cypher out of `repository.py`/`writer.py`.
- **Other backlog items:** D34 (S2 turn identity/`replayed`), D36 (tick/context riders), D37 (CLI
  parity + CLI tests), D26 sampling probe, D21-a repeat-gate recalibration, D22 brevity, D18
  off-stage agents, D24 PDF, TD-029.
- **An economy:** no prices, wages, taxes, second debt or trade negotiation; no `DEPENDS_ON`
  salience/hop-map change (D23 decision 3); no new error codes; no relaxation of `rationale`/hoists.
- No change to `make audit`, the replay contract, gate verdict semantics or the merge-authority rules;
  no cleanup deletion or refactor; no thesis/DOCX change.

## Definition of done

A1–A11 hold; the capability is on the feature branch with tests that fail if it is removed; D23's
negative result is untouched and no claim is made that the model pays; `make audit` 0 fail with the
mock summaries re-stamped; the auditor's PASS is the only thing that closes D30.

---

## D30 acceptance and merge record (architect, Round 67)

**Auditor verdict.** `AUDIT_REPORT.md` Round 67 (`Gate: D30`), audited commit
`a4681aaf8caacc3db0bb120446dafcddda8241b8`, branch tip `95274958e4e178b5be51730241a437c7f39e54e9`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`, `Waiver: none`,
`Blockers: none`, `Required remediation: none`. A1–A11 all PASS. Branch contained `main`
(`52034fe`); worktree clean.

**What shipped.** The D23 agency capability, ported (not merged) from
`feature/d23-settleable-debt` @ `fd8879f`: coin `i_mieszec` (`treasure`, value 20) + `DEPENDS_ON`
`t_seed_debt→f_seed_debt` in `world/demo_v1.json` with seed materialisation and re-seed `OWNS`
closure; pure `domain/settlement.py`; `T10_transfer_item` + `T11_settle_debt` + `T12_task_settled_guard`
(+ `T5` comment) wired through `writer.py` (`requires_settled` guard → `E_TASK_ILLEGAL_TRANSITION` before
T5) and `gatekeeper.py` (`GIVE → transfer_item + settle_debt`, deterministic `_give_recipient`, no
write on ambiguity); value-preserving `i:`/`t:` handle parity in `gatekeeper.py`/`validators.py`;
the single `SYSTEM_PROMPT` clause (`turn.py:108`); settlement-aware instrument in
`benchmarks/harness/metrics.py` with the pre-D23 legacy path byte-identical; D25 tracked artefact
untouched (`measurement-v2.json` diff empty); D23's negative result preserved verbatim with the
explicit no-payment-claim statement. 27 files changed; no `automation/**`, thesis/DOCX, `migrations/**`,
external arm or `TASKS.md`/`BACKLOG.md`/`README.md` change in the branch.

**Re-stamp.** Mock summaries (`summary.{csv,json}`, `ablations/summary.{csv,json}`) re-stamped at
`a4291c9`, `dirty=False`, `mock`/`scripted-inference`, 30 + 40 rows; no `benchmarks/results/external/**`
change; `git ls-files benchmarks/results/external benchmarks/evidence` = 17 tracked files (unchanged).

**Excluded pre-existing failure (recorded, not fixed).**
`tests/unit/test_d25_measurement.py::test_tracked_table_is_reproducible_and_labels_indistinguishable`
fails on untouched `main` too: the tracked artefact records `"generator": "bench/measurement_v2.py"`
while the module moved to `benchmarks/harness/measurement_v2.py` in `d16f425`. Per A8/A9 the tracked
artefact was **not** edited; the auditor reproduced the same failure on `main`.

**Human approval.** `approvals.mjs merge-approve` record `M-mxuu2cl2-545c`, approved by **human**,
bound to `feature/d30-agency@95274958e4e178b5be51730241a437c7f39e54e9` ("Y");
`merge-gate.sh --require-human-approval feature/d30-agency` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `65791a0416133451d892d07912869af9bf3947ab`
(`--no-ff` of `feature/d30-agency` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d30-agency^{tree}
0bdd1c52c44d80c7222a73c0fdc707ac1662c79d  (merge tree == branch tree)
0bdd1c52c44d80c7222a73c0fdc707ac1662c79d
$ git diff --stat a4681aa..65791a0
docs/engineering/AUDIT_REPORT.md | 275 +++++-----  (audit artefact only)
$ git ls-files benchmarks/results/external benchmarks/evidence | wc -l
17
$ python3 tools/audit_repo.py
audit: 0 fail, 0 warn, 8 info
```

**Push status (architect sandbox).** `git push origin main` cannot complete from the architect
sandbox: the local-sandbox proxy allowlist is `api.deepseek.com` only, so `github.com` / `api.github.com`
CONNECT is dropped (`curl -m 12 https://github.com` → timeout, no proxy denial entry). The local merge
is final on `main`; the **push must be run on the host** (`git push origin main`, fast-forward
`52034fe..65791a0` + the post-merge records) and the post-merge CI run recorded here when available.

**Post-merge.** `feature/d30-agency` worktree removed and branch deleted; cleanup worktree
`.worktrees/chore-d30` (branch `chore/d30`) created; cleanup-D30 opened. D23's retained branch
`feature/d23-settleable-debt` is untouched.

---

## cleanup-D30 acceptance and merge record (architect, cleanup Round 68)

**Auditor verdict.** `AUDIT_REPORT.md` Round 68 (`Gate: cleanup-cleanup-D30`), audited commit
`ddc54af5485c63559828920d911e8c76d6ad84eb`, branch tip `79ae6c73a3ee90df658c1ae12044aea93f18e322`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`,
`Benchmark: neutral — no re-stamp`, `Waiver: none`, `Blockers: none`, `Required remediation: none`.
Branch based at `2d489df` (current `main`); clean; `contains main=yes`.

**Cleanup scope.** Docs-only: `TECH_DEBT.md` (+TD-030 candidate — `gatekeeper.py:141`
`_current_location` docstring still says "used by the speak template" though D30's `_give_recipient`
also calls it; comment-only, no change applied) and `CLEANUP_ANSWERS.md` (`Verdict: READY`,
`Benchmark: neutral`, `Waiver: none`), plus `AUDIT_REPORT.md`. No `src/**`, `tests/**`,
`benchmarks/**`, `world/**`, `automation/**`, `tools/**`, `Makefile`, `migrations/**`, thesis/DOCX,
`README.md`, `TASKS.md` or `BACKLOG.md` change; no cleanup deletion or refactor.

**Naming note (for the next gate's housekeeping).** `TASKS.md` carried `Gate: cleanup-D30` while
cleanup was open, so `merge-gate`'s `effective_gate=cleanup-<Gate:>` produced the doubled string
`cleanup-cleanup-D30`; cleaner, auditor and approval record all used it consistently and the merge
passed. Keep `Gate: <id>` (e.g. `Gate: D30`) while cleanup is open (as D33 did) so the effective gate
is `cleanup-<id>`.

**Human approval.** `approvals.mjs merge-approve` record `M-mxuuflz9-5a62` (`--gate
cleanup-cleanup-D30`), approved by **human**, bound to `chore/d30@79ae6c73a3ee90df658c1ae12044aea93f18e322`
("y, now you can access github"); `merge-gate.sh --require-human-approval chore/d30` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `182d2076b932284d386cefdef95811ab6240e36e`
(`--no-ff` of `chore/d30` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d30^{tree}
83113605b63f23bcb5e4984d3291e8fd4bad9e4f  (merge tree == branch tree)
83113605b63f23bcb5e4984d3291e8fd4bad9e4f
$ git diff --stat ddc54af..182d207
docs/engineering/AUDIT_REPORT.md | 257 +++++-----  (audit artefact only)
$ git ls-files benchmarks/results/external benchmarks/evidence | wc -l
17
$ python3 tools/audit_repo.py
audit: 0 fail, 0 warn, 8 info
```

**Push and CI (VERIFIED).** `git push origin main` on the host-capable sandbox: `d369e6e..aac3206`
(publishes the D30 merge `65791a0`, its merge record, the cleanup-D30 merge `182d207` and this
record). GitHub Actions run **`50533279616`**
(<https://github.com/xoetek/socius-engine/actions/runs/50533279616>) on `aac3206` — **10/10 jobs
success**: `audit`, `typecheck`, `unit`, `shellcheck`, `lint`, `concurrency`, `integration`, and
`workflow-scripts` on `ubuntu-latest`, `macos-latest`, **`windows-latest`**. The excluded pre-existing
D25 generator-string test skips in CI (raw traces are gitignored), so the `unit` job is clean.

**Post-merge.** `.worktrees/chore-d30` removed; branch `chore/d30` merged and deleted. D30 +
cleanup-D30 closed; **no active gate**. Parked candidates in `BACKLOG.md`: D34–D37 (source survey
2026-12-19), D26, D21-a, D22, D18, D24; `TECH_DEBT.md` holds TD-030 (candidate) plus the older
candidates.

---

## Gate history index

Full text (D33/cleanup-D33, D32/cleanup-D32, D31/cleanup-D31, D29/cleanup-D29, D28/cleanup-D28,
D27/cleanup-D27, D23, D25, D21, D20, D16, the X2/X1 gates, M9–M4) is in
[`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). This table is the index; it is not a contract.

| Gate | Verdict round | Outcome | Where |
|---|---|---|---|
| M4 inference client (API-only) | Round 10 | accepted | archive |
| M5 turn pipeline, S2 endpoint | Round 13 | accepted | archive |
| M6 activation, batching, scale, CI | Round 16 | accepted | archive |
| M7 replay, view, 50-tick evidence | Round 18 | accepted | archive |
| M8 consistency checker, baselines, matrix | Round 23 | accepted | archive |
| M9 submission readiness | Round 25 | accepted | archive |
| X1 external provider pilot | Round 26 | delivered post-submission; archived | archive |
| X2 narrator + repair A/B | Rounds 30–41 | accepted; merged `5b49a3e` | archive |
| cleanup-X2 | cleanup audits 1–2 | accepted; merged `79374c5` | archive |
| D16 decision-envelope normalisation | Round 44 | accepted; merged `99ef2b2` — no measured improvement | archive |
| D20 technical soundness | Round 46 | accepted; merged `a4c1d2a` — classes classified, degeneracy not improved | archive |
| D21 prompt-contract clarity | Round 48 | accepted; merged `5e1d837` — mechanism confirmed, ambiguity moved | archive |
| D25 measurement honesty | Round 49 | accepted; merged `1bfdbb6` — **no run ever changed the world**; A13 review gap | archive |
| D23 settleable debt | Round 51 | accepted as **negative result; not merged** (A15 `merge nothing`) | archive |
| D27 benchmark/test runtime | Round 52 | accepted; merged `8610093` — one-row bench 5.2 s, re-stamp 8.8 min, 0 diffs | archive |
| cleanup-D27 | cleanup Round 53 | accepted; merged `ce06d95` — docs-only, benchmark-neutral | archive |
| D28 CI green + notification hygiene | Round 54 | accepted; merged `96f0d29` — CI 9/10 (Windows `expand` test) | archive |
| cleanup-D28 | cleanup Round 55 | accepted; merged `753f61a` — docs-only, benchmark-neutral | archive |
| D29 CI Windows green + gate-watch hardening | Round 56 | accepted; merged `da80ce7` — A7 verified run `50518359301` 10/10 | archive |
| cleanup-D29 | cleanup Round 57 | accepted; merged `71d6ef2` — docs-only, benchmark-neutral | archive |
| D31 Docker socket without the TCP relay | Round 58 | accepted; merged `05e2ed8` — A8 RED run `50521434284` 9/10 (Windows `test-workflow.sh`) | archive |
| cleanup-D31 | cleanup Round 59 | accepted; merged `a2e1f02` — docs-only, benchmark-neutral | archive |
| D32 D31 A8 remediation | Rounds 60–61 | accepted; merged `fd5535e` — socket assertions + TD-025; A6 RED again (run `50524046958` 9/10, Windows step 8) | archive |
| cleanup-D32 | cleanup Round 62 | accepted; merged `fae4efb` — docs-only (TD-024/TD-025 done), benchmark-neutral | archive |
| D33 workflow ergonomics + Windows `test-workflow.sh` fix | Rounds 63/64/65 | accepted; merged `f5dbe87` — conductor sync, scope delta, cleanup naming, offline caches, README owner, riders; **A9 10/10 green** run `50527371115` (closes D32 A6) | archive |
| cleanup-D33 | cleanup Round 66 | accepted; merged `3461482` — docs-only (TD-028 done), benchmark-neutral | archive |
| D30 D23 agency capability (payment channel + settlement + handle parity) | Round 67 | accepted; merged `65791a0` — coin + `T10`/`T11`/`T12`, `i:`/`t:` handle parity, one prompt clause, mock re-stamp; **no claim the model pays**; pre-existing D25 generator-string test failure excluded | this file |
| cleanup-D30 | Round 68 | accepted; merged `182d207` — docs-only (TD-030 candidate), benchmark-neutral | this file |

Round numbers are not contiguous and the archive is not a substitute for `AUDIT_REPORT.md`; when they
disagree, the audit log wins.
