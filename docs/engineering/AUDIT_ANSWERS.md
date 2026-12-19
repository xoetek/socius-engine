Gate: D30
Round: D30-R2
Status: READY_FOR_AUDIT

# D30-R2 — the D23 agency capability shipped (payment channel + settlement + handle parity)

**D30 makes no claim that the model chooses to pay.** D23's measured negative result stands verbatim
and its record is untouched (`docs/engineering/archive/TASKS-HISTORY.md` is byte-identical to `main`,
A10). The tested capability is ported from the retained pair `feature/d23-settleable-debt` @
`fd8879f` (code commits `7a46d10` + `fd8879f`), not merged from the D23 experiment branch.

Subagents used for D30-R2 (all dispatched with `agentScope="both"`, `confirmProjectAgents=false`):
**`impl-simulation`** (T1 fixture edit to `world/demo_v1.json` only). The code/tests/instrument port
was committed in D30-R1 (`af514b2`, subagents `impl-graph`, `impl-orchestrator`, `impl-bench`) and
reviewed by the lead implementer; the R1 triage (contract commit `52034fe`) left only the fixture,
the fixture-dependent test run, the mock re-stamp and these answers. The lead implementer ran all
tests, lint, mypy, audit, the re-stamp and this evidence file.

## Tree state

| Field | Value |
|---|---|
| Worktree | `.worktrees/d30-agency` |
| Branch | `feature/d30-agency` |
| Contract | `main` @ `52034fe` (`Gate: D30`, `ImplementerWrite: world/demo_v1.json, benchmarks/results`) |
| Contains `main` | yes (`git merge-base --is-ancestor main HEAD` → rc=0; `11fbeda` conductor sync) |
| Implementation commit (re-stamp anchor) | `a4291c9` (T1 fixture; on top of `af514b2` port, `fa7fcb3` R1 BLOCKED evidence) |
| Evidence/re-stamp commit | the commit that adds this file and the four re-stamped summary files |

Branch commits above `main`:

```text
$ git log --oneline main..HEAD
<HEAD> D30-R2: re-stamp the mock benchmark summaries at a4291c9 and record READY evidence
a4291c9 D30-T1: add the i_mieszec coin and the t_seed_debt DEPENDS_ON edge to world/demo_v1.json
11fbeda Merge branch 'main' into feature/d30-agency (conductor sync)
1459e35 architect: clear stale BLOCKED handoff (preserved at fa7fcb3) — D30-R1 triaged in TASKS.md 52034fe
fa7fcb3 D30-R1: record BLOCKED evidence for missing ImplementerWrite header (world fixture + mock re-stamp)
af514b2 D30 (partial, blocked): port D23 settlement predicate, GIVE mapping, handle parity and settlement instrument
```

## Acceptance criteria (A1–A11)

### A1 — A payment is expressible and transfers ownership

- Claim: `INTERACT_WITH/GIVE` of an owned item to a co-located creditor maps to
  `transfer_item` + `settle_debt`; `T10_transfer_item` closes the debtor's open `OWNS` edge and
  opens one for the creditor in the same commit.
- Code: `src/socius_engine/orchestrator/gatekeeper.py:89-115` (GIVE mapping),
  `src/socius_engine/orchestrator/gatekeeper.py:150-184` (`_give_recipient`), `world/demo_v1.json:41`
  (`i_mieszec`, `owner` "barris"), `src/socius_engine/graph/cypher/write/T10_transfer_item.cypher`.
- Tests: `tests/integration/test_d23_settlement.py:114`
  (`test_give_transfers_the_coin_and_the_commit_closes_the_debt`) asserts
  `i_mieszec.owner_key == "kael"`, exactly one open `OWNS` edge (`open_owners == ["kael"]`), two
  total `OWNS` edges (closed debtor edge retained); `tests/unit/test_d23_settlement.py:138`
  (`test_give_maps_to_transfer_plus_settlement_on_the_existing_schema`) pins the pair of
  `ValidatedAction`s and the no-new-action contract.

### A2 — Closure is an engine fact

- Claim: a satisfied predicate closes `t_seed_debt` in the commit with the actual
  `UPDATES.from_status`; a model `COMPLETE_TASK SUCCESS` while `f_seed_debt.amount > 0` is rejected
  with `E_TASK_ILLEGAL_TRANSITION` before any state change.
- Code: `T11_settle_debt.cypher` (closes `t` when `remaining = 0` and `previous_status` is
  settleable, `UPDATES.from_status = previous_status`), `T12_task_settled_guard.cypher`,
  `src/socius_engine/graph/writer.py:217-227` (same-transaction guard raising
  `Conflict(E_TASK_ILLEGAL_TRANSITION, ConflictPolicy.REJECT)`), `gatekeeper.py:130`
  (`requires_settled = success`).
- Tests: `tests/integration/test_d23_settlement.py:380`
  (`test_a_success_closure_of_an_unsettled_debt_is_an_illegal_transition`),
  `:203` (`test_a_complete_task_alone_never_closes_the_debt`, also checks `graph_version` unchanged
  and the `UPDATES` event `["open","done","system"]`),
  `:348` (`test_a_stale_closure_on_a_non_debt_task_is_a_stale_snapshot`),
  unit `test_complete_task_success_requires_the_settlement_predicate`.

### A3 — Fact and ownership stay consistent

- Claim: partial payment decrements `f_seed_debt.amount` and `i.value` and the materialised
  `` `MA_DŁUG` `` edge; only a `kind == "treasure"` item pays; a returned coin (value consumed) cannot
  pay twice; re-seed leaves one open `OWNS`; no negative amount is ever written.
- Code: `src/socius_engine/domain/settlement.py:38` (`MONEY_ITEM_KIND`), `:43`
  (`SETTLEABLE_TASK_STATUSES`), `:70` (`settle`, clamps `min(amount, value)`, rejects negatives),
  `:84` (`resolve_give_recipient`), `:103` (`payment_for`); `T11_settle_debt.cypher`
  (`WHERE i.kind = 'treasure'`, `SET i.value = coalesce(i.value,0) - paid`, materialised edge
  update); `src/socius_engine/graph/seed.py:341-358` (close open `OWNS` before re-seeding) and
  `:375-392` (materialise `DEPENDS_ON`).
- Tests: `tests/integration/test_d23_settlement.py:155`
  (`test_a_partial_payment_decrements_the_fact_without_closing`: 20→18, item value consumed to 0,
  edge amount 18, task open), `:178` (`test_a_weapon_transfer_does_not_pay_the_debt`: `i_noz`
  moves, fact stays 20), `:188` (`test_a_returned_coin_cannot_pay_the_debt_twice`: fact stays 15),
  `:411` (`test_reseeding_after_a_payment_leaves_one_open_owner`),
  `:236` (`test_payment_after_a_failed_task_still_decrements_the_fact`),
  unit `tests/unit/test_d23_settlement.py:81` (`test_settle_clamps_to_the_debt_and_never_goes_negative`),
  `:295` (`test_the_cypher_literals_match_the_pure_constants`).

### A4 — Determinism and replayability

- Claim: the settlement predicate is pure (no clock, randomness, IO or model); a settlement run's
  trace verifies with `socius replay --verify-checksums`; the measurement instrument's settlement
  replay agrees with the committed graph.
- Code: `src/socius_engine/domain/settlement.py` (pure functions only);
  `benchmarks/harness/metrics.py:802` (`scenario_effects`), `:893` (`outcome_from_reports`
  dispatch), `:1031` (`_outcome_with_settlement`, replays `socius_engine.domain.settlement`).
- Tests: `tests/integration/test_d23_settlement.py:256`
  (`test_settlement_trace_replays_with_verified_digests`), `:425`
  (`test_the_instrument_agrees_with_the_committed_graph`), `:454`
  (`test_seed_keeps_the_debt_link_and_the_coin_consistent`), unit
  `tests/unit/test_d23_measurement.py:110-302` (10 instrument cases; deterministic ordering pinned
  by `tests/unit/test_d23_settlement.py:108 test_payment_order_is_deterministic_when_two_debts_match`).

### A5 — Contract scope

- Claim: no new action type, verb or decision field; only the settlement predicate, its
  writer/seed/gatekeeper/validators wiring, the T3a handle normalisation and the settlement
  instrument moved.
- Proof:

```text
$ git diff main -- src/socius_engine/domain/actions.py src/socius_engine/domain/decision.py
(empty — 0 lines)

$ git diff main...HEAD --name-only -- src/socius_engine
src/socius_engine/domain/__init__.py
src/socius_engine/domain/settlement.py
src/socius_engine/domain/writes.py
src/socius_engine/graph/cypher/write/T10_transfer_item.cypher
src/socius_engine/graph/cypher/write/T11_settle_debt.cypher
src/socius_engine/graph/cypher/write/T12_task_settled_guard.cypher
src/socius_engine/graph/cypher/write/T5_update_task.cypher
src/socius_engine/graph/seed.py
src/socius_engine/graph/writer.py
src/socius_engine/orchestrator/gatekeeper.py
src/socius_engine/orchestrator/turn.py
src/socius_engine/orchestrator/validators.py
```

- `writes.py:32` adds `"settle_debt"` to `WriteActionKind` only (internal write kind, not an action).
- Test: `tests/unit/test_d23_settlement.py:281` (`test_other_verbs_do_not_gain_a_write_path`) — passes.

### A6 — Handle-normalisation parity

- Claim: `strip_handle` strips `i:`/`t:` as well as `a:`/`l:`; `strip_task_key` accepts `t:`;
  `resolve_handle` accepts `i:`/`t:` value-preservingly (no label restriction, unknown stays
  unknown, unprefixed still accepted); the decision contract is byte-identical to `main`.
- Code: `src/socius_engine/orchestrator/gatekeeper.py:45-47`,
  `src/socius_engine/orchestrator/validators.py:37-41`, `:88-95`.
- Tests: `tests/unit/test_d23_settlement.py:211`
  (`test_a14_rendered_item_and_task_handles_are_normalised`: `i:i_mieszec` / `t:t_seed_debt`
  resolve like `a:kael`; unprefixed accepted), `:233`
  (`test_a14_unknown_key_is_still_unknown_after_normalisation`), `:252`
  (`test_a14_decision_contract_fields_are_unchanged`), instrument mirror
  `tests/unit/test_d23_measurement.py:302`.

### A7 — Prompt scope

- Claim: exactly one line of `SYSTEM_PROMPT` changed; `_structured_hint`, its trigger and
  `context_builder.py` are byte-identical to `main`.
- Proof:

```text
$ git diff main -- src/socius_engine/orchestrator/turn.py
@@ -105,7 +105,7 @@ SYSTEM_PROMPT = (
-    "nie obiecuj przekazania pieniędzy ani przedmiotów — transakcje są poza zakresem symulacji."
+    "trzymane przedmioty możesz przekazać współobecnemu agentowi akcją INTERACT_WITH z verb GIVE."
 # one '-' and one '+' line

$ git diff main -- src/socius_engine/orchestrator/context_builder.py | wc -l
0
```

- `src/socius_engine/orchestrator/turn.py:108` is the changed line.
- Test: `tests/unit/test_prompt_fixes.py:163`
  (`test_prompt_declares_the_transfer_channel`, replaces the old "economics out of scope" test).

### A8 — D25 record intact

- Claim: `benchmarks/results/measurement-v2.json` is byte-identical to `main`; a test pins the
  legacy `scenario_effects`/`outcome_from_reports` output for the pre-D23 fixture; the D25
  settlement/legacy oracle cases pass. The tracked-table generator-string failure is pre-existing
  on `main` and excluded (reproduced below).
- Proof: `git diff main -- benchmarks/results/measurement-v2.json` → empty (0 lines).
- Code: `benchmarks/harness/metrics.py:802-865` adds `settlement` only when the fixture declares a
  Task→debt `DEPENDS_ON`; `:943` `_outcome_legacy` keeps the pre-D23 path byte-identical.
- Tests: `tests/unit/test_d25_measurement.py:118` (`_legacy_world()`), `:641`
  (`test_legacy_pre_d23_world_effects_and_outcome_are_byte_identical` — golden JSON strings captured
  from pre-port `main`), `:606` (`test_scenario_descriptor_matches_the_tracked_fixture`), `:784`
  (`test_tracked_table_is_reproducible_and_labels_indistinguishable` — the pre-existing failure).

Pre-existing failure reproduced on untouched `main` @ `52034fe`:

```text
$ cd /Users/marcinnisio/Repos/socius-engine && .venv/bin/python -m pytest \
    tests/unit/test_d25_measurement.py::test_tracked_table_is_reproducible_and_labels_indistinguishable \
    -o addopts="" -q -p no:cacheprovider
- r": "bench/measurement_v2.py",
+ r": "benchmarks/harness/measurement_v2.py",
1 failed in 0.16s
```

Same failure with this branch's code: `tests/unit/test_d25_measurement.py:817` (`.venv/bin/python -m
pytest ...` → `1 failed, 375 passed`). The tracked artefact was **not** edited.

### A9 — Mechanical gate and stamps

All commands run from this worktree with the bundled `.venv` (Python 3.11.17).

```text
$ make lint
All checks passed!
170 files already formatted

$ make typecheck
Success: no issues found in 48 source files

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider
1 failed, 375 passed
# sole failure: the pre-existing D25 tracked-table generator-string mismatch (A8)

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/integration -o addopts="" -q -p no:cacheprovider
60 passed

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/integration/test_d23_settlement.py -o addopts="" -q -p no:cacheprovider
14 passed

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/concurrency -o addopts="" -q -p no:cacheprovider
6 passed        # six race scenarios × internal repeat=20

$ make audit
audit: 0 fail, 1 warn, 8 info
WARN thesis  DOCX is older than its sources; rebuild it docs/thesis/praca inzynierska Marcin Nisio.docx
INFO bench   stamped a4291c9…; only docs/artefacts changed since benchmarks/results/summary.csv
INFO bench   stamped a4291c9…; only docs/artefacts changed since benchmarks/results/ablations/summary.csv
```

The single `WARN` is the documented DOCX checkout-mtime artefact; it is **not** a finding — running
the same audit script against the untouched `main` checkout @ `52034fe` reports
`audit: 0 fail, 0 warn, 8 info` (no DOCX mtime skew there, no link failures there because `main`
still carries its own `AUDIT_ANSWERS.md`). The three `link` FAILs that appeared before this file
existed (relative links to `AUDIT_ANSWERS.md` in `docs/README.md`,
`docs/engineering/README.md`, `docs/engineering/WORKFLOW.md`) are worktree artefacts: `main` had
the file, the branch's architect commit `1459e35` cleared it for a fresh handoff, and this file
restores it. No thesis source or DOCX changed (`git diff main -- docs/thesis` empty).

### A10 — Negative result preserved

- `git diff main -- docs/engineering/archive/TASKS-HISTORY.md` → empty (0 lines). The D23 record is
  untouched.
- D30 makes **no claim that the model chooses to pay**. The provenance is the retained branch
  `feature/d23-settleable-debt` @ `fd8879f` (code `7a46d10` + A14 handle normalisation `fd8879f`),
  ported rather than merged; no D23 experiment artefact (`bench/ab_external.py`, the
  `measurement_v2.py` / `trace_lookup.py` D23-arm plumbing, `benchmarks/results/external/ab-armB-d23*/**`,
  `measurement-v2-d23.json`, the blind-review sheet) is part of this gate.

### A11 — Scope boundary

`git diff main...HEAD --name-status` (excluding this evidence file and the four re-stamped summaries
listed under D30-T6):

```text
M  benchmarks/harness/metrics.py
M  src/socius_engine/domain/__init__.py
A  src/socius_engine/domain/settlement.py
M  src/socius_engine/domain/writes.py
A  src/socius_engine/graph/cypher/write/T10_transfer_item.cypher
A  src/socius_engine/graph/cypher/write/T11_settle_debt.cypher
A  src/socius_engine/graph/cypher/write/T12_task_settled_guard.cypher
M  src/socius_engine/graph/cypher/write/T5_update_task.cypher
M  src/socius_engine/graph/seed.py
M  src/socius_engine/graph/writer.py
M  src/socius_engine/orchestrator/gatekeeper.py
M  src/socius_engine/orchestrator/turn.py
M  src/socius_engine/orchestrator/validators.py
M  world/demo_v1.json
A  tests/integration/test_d23_settlement.py
M  tests/integration/test_migrations.py
A  tests/unit/test_d23_measurement.py
A  tests/unit/test_d23_settlement.py
M  tests/unit/test_d25_measurement.py
M  tests/unit/test_ontology.py
M  tests/unit/test_prompt_fixes.py
```

No `automation/**`, `TASKS.md`/`BACKLOG.md`/`README.md`, `docs/thesis/**`, DOCX, `migrations/**`,
`benchmarks/results/external/**`, `bench/measurement_v2.py`, `bench/trace_lookup.py`, or cleanup
deletion is in the diff. `tests/unit/test_ontology.py:55` and
`tests/integration/test_migrations.py:18` are aligned to the 3-item fixture.

## D30-T6 — deterministic mock re-stamp

Run on the **clean** implementation commit `a4291c9` (`git status --porcelain` empty before the
run), mock provider only. The sandbox denies binding arbitrary loopback ports, so testcontainers'
random Neo4j port cannot be reached from the role process (the same restriction documented under
"Integration environment" below); the run used a `/tmp` `sitecustomize.py` shim (outside the repo,
so the tree stayed clean and `dirty=false`) that pins testcontainers' published ports to the
sandbox-allowed loopback ports 7688/7475 and disables Ryuk. It changes only how the harness reaches
Neo4j, not the engine or what is measured.

```text
$ PYTHONPATH=/tmp/d30shim make bench bench-ablations
bench complete 40 runs → benchmarks/results/ablations/summary.csv
# plus the 30-row matrix → benchmarks/results/summary.csv (tail of output shown)

$ git diff --stat -- benchmarks/results
 benchmarks/results/ablations/summary.csv  |  80 ++++----
 benchmarks/results/ablations/summary.json | 320 +++++++++++++++---------------
 benchmarks/results/summary.csv            |  60 +++---
 benchmarks/results/summary.json           | 240 +++++++++++-----------
 4 files changed, 350 insertions(+), 350 deletions(-)
```

Stamp audit (no provider calls, no external arms, no `measurement-v2-d23.json`):

```text
$ python - <<'PY'  (csv.DictReader over both summaries)
benchmarks/results/summary.csv 30 rows; commits: {'a4291c983edddddb45b9a00ff31384ac6c7b6c28'}
  dirty: {'False'} provider: {'mock'} model: {'scripted-inference'}
benchmarks/results/ablations/summary.csv 40 rows; commits: {'a4291c983edddddb45b9a00ff31384ac6c7b6c28'}
  dirty: {'False'} provider: {'mock'} model: {'scripted-inference'}

$ git status --short
 M benchmarks/results/ablations/summary.csv
 M benchmarks/results/ablations/summary.json
 M benchmarks/results/summary.csv
 M benchmarks/results/summary.json
# no benchmarks/results/external/** and no measurement-v2-d23.json change

$ git diff main...HEAD -- benchmarks/results/external benchmarks/results/measurement-v2.json
(empty)
```

The only behavioural difference between `main`'s old summary rows and the re-stamped rows is
`context_tokens_mean` (e.g. graphrag 50 ticks 730.8 → 732.9; vector 931.7 → 936.1; full 1125.0 →
1130.7), because the demo fixture now carries the third item and the `DEPENDS_ON` link; active
turn counts, activation ratio and call counts are unchanged. The tracked CSV keeps the generator's
CRLF endings (pre-existing on `main`), so `git diff --check` flags the generated `summary*.csv`
rows as trailing whitespace — that is the existing `_write_csv` format, not a source edit.

## Integration environment (recorded per contract)

The role sandbox denies direct loopback bind and non-allowlisted loopback connect, so the
repository's default `testcontainers` run (random host port + Ryuk) fails inside the role with
`PermissionError: [Errno 1] Operation not permitted` at `testcontainers/core/container.py:371`.
The integration/concurrency suites were nevertheless exercised against a real Neo4j 5.26 container
started through the allowed Docker Unix socket and published on the sandbox-allowed bolt port 7687
(`docker run -d --name d30-verify-neo4j -p 7687:7687 -p 7474:7474 -e NEO4J_AUTH=neo4j/testpass
neo4j:5.26-community`), with a temporary **untracked** `tests/integration/conftest.py` /
`tests/concurrency/conftest.py` fixture shim pointing `neo4j_container.get_connection_url()` at
`bolt://127.0.0.1:7687`. Both shims were deleted before commit; `git status --short` is clean. The
test files themselves are unchanged from the commit. CI's `integration` job remains the
authoritative verifier of the default testcontainers path.

`make test-workflow` (`All workflow script tests passed.`), `make test-prompts`
(`PASS prompt templates/routing consistent (13 templates …)`) and `git diff main -- automation`
(empty) are also clean; `make test-sandbox` is CI-only on this host per `WORKFLOW.md`.

## Open questions

None. The R1 header/sandbox blocker and the `benchmarks/harness/metrics.py` path discrepancy were
resolved by the contract triage commit `52034fe`; everything else in the port stands unchanged.
