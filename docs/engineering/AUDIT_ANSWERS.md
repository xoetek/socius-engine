# AUDIT_ANSWERS — D81 determinism truth (TD-198 activation dedupe + TD-199 batch_ids digest + TD-200 leftovers)

Gate: D81
Round: D81-R2
Status: READY_FOR_AUDIT

Base: `main` @ `093eeb0` (baseline `a30d967` cleanup-D80 merged; header amended on `main` by the architect
triage commit `093eeb0` to declare `benchmarks/results`).
Branch: `feature/d81-determinism`; worktree `.worktrees/d81-determinism`.
Implementation commit: `e0b6c085c2d0cb4a18cfa37e38d37dd822991cb2` (`D81-T1/T2/T3: activation dedupe, batch_ids out
of digest, un-xfail D64 tests`), kept unchanged from the blocked D81-R1 handoff per the architect triage.
Benchmark re-stamp + V6 manifests commit: `7c2287e` (`D81: re-stamp mock benchmark summaries and commit V6
manifest pair (mock_restamp)`).
Evidence commit: the branch tip containing this file (a docs-only commit after `7c2287e`).

**D81-R1 → R2 resolution.** D81-R1 reported `BLOCKED` only because the `ImplementerWrite:` header omitted
`benchmarks/results` (bench-stamp rule). The architect triaged it as a contract error at `093eeb0`, amended the
header on `main` to `src, tests, tools, benchmarks/results, docs, docs/engineering`, and re-ran the implementer.
No waiver was used. This round keeps `e0b6c08`'s code unchanged, re-stamps the four mock benchmark summaries at
clean commit `13b0c4a`, commits the `ab-d81-manifests` V6 pair, re-runs the suites and `make audit` to 0 fail, and
rewrites this evidence file.

Domain subagents used (`agentScope="both"`, `confirmProjectAgents=false`; no built-in `worker`/`tester`):
- **impl-orchestrator** (D81-R1) — `src/socius_engine/orchestrator/activation.py`,
  `tests/unit/test_d64_properties_orchestrator.py`, `tests/unit/test_d64_gatekeeper_model.py` (TD-198 dedupe +
  un-xfail + TD-200 `SESSION` delete).
- **impl-graph** (D81-R1) — `src/socius_engine/domain/decision.py`, `tests/unit/test_d64_properties_domain.py`
  (TD-199 `batch_ids` digest exclude + property-test mutation).
- **No subagents dispatched in D81-R2**: the remaining work was the benchmark re-stamp, manifest pair, suite runs
  and evidence rewrite, run by the lead implementer directly.

**Feature firing in this gate (count):** activation dedupe regression test fires for duplicate keys —
`activate(["a", "a"], …)` returns `active == ("a",)` and `stats.total == 1` (`tests/unit/test_d64_properties_orchestrator.py:772-815`);
serial vs batched golden trace both fire on **11/11 ticks** with identical digests, and tick 10 records
`["b10-1"]` batched vs `[]` serial while digests match (`tests/integration/test_d64_golden_trace.py:231-242`).
No provider arm ran (zero arms recorded as the gate's explicit zero result, not a caveat; V6 classified
`mock_restamp`).

## A1 — TD-198 activation dedupe (D81-D1)

**Claim.** `ActivationScheduler` treats the `agents` input as a set of distinct keys and deduplicates
deterministically **sorted-then-unique** (`ordered = sorted(set(agents))`) in `activate`, `_default_plan`, and
`fail_closed_plan`, so `active`, `deferred`, `state`, `reasons` and every `stats` field (`total`, `ratio_ppm`,
active/deferred counts) carry one entry per distinct key. Scoring, thresholds, distinct-agent ordering and signal
semantics are unchanged.

Evidence:
- `src/socius_engine/orchestrator/activation.py:15-18` module contract; `:113-115` activate dedupe;
  `:167-181` state/stats over `ordered`; `:194-206` fail-closed dedupe; `:219-240` default-plan dedupe.
- Un-xfailed strict regression test: `tests/unit/test_d64_properties_orchestrator.py:772-815`
  `test_activation_duplicate_agent_keys_are_deduplicated` (the `@pytest.mark.xfail(strict=True, …)` marker is
  removed; docstring updated; asserts `active == ("a",)`, `deferred == ()`, one-entry state/reasons,
  `stats.total == 1` and duplicate-key default/fail-closed plans).
- Module docstring updated to the dedupe contract: `tests/unit/test_d64_properties_orchestrator.py:8-10`.

**Command/output (duplicate-keys direct check).**
```
$ .venv/bin/python - <<'PY'
from socius_engine.orchestrator.activation import ActivationScheduler, AgentSignals
from socius_engine.domain import ObservationEvent
from datetime import UTC, datetime
s = ActivationScheduler(cognitive_budget=4)
e = ObservationEvent(event_id="00000000-0000-4000-8000-000000000001", session_id="s", tick_id=0,
                     occurred_at=datetime.now(UTC), kind="AGENT_SPEECH", source="adapter", actor_id="a")
p = s.activate(["a","a"], None, [e], 0, {"a": AgentSignals()})
print("active=", p.active, "total=", p.stats["total"], "state=", list(p.state), "reasons=", list(p.reasons))
PY
active= ('a',) total= 1 state= ['a'] reasons= ['a']
```

**Command/output (focused + property tests).**
```
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/unit/test_d64_properties_orchestrator.py tests/unit/test_d64_gatekeeper_model.py \
    tests/unit/test_d64_properties_domain.py tests/unit/test_d54_recorded_ingress.py \
    -q -o addopts="" -p no:cacheprovider
59 passed in 1.63s
```

## A2 — TD-199 `batch_ids` out of the digest + rg review (D81-D2)

**Claim.** `"batch_ids": True` is in the `deterministic_digest()` exclude set beside `stage_ms`, `conflicts`,
`commit_tx_id`; `TickReport.batch_ids` remains a recorded/replayable observation field. Serial (`--batch-size 1`)
and batched (`--batch-size 16`) paths now produce identical digests at every tick including tick 10.

Evidence:
- `src/socius_engine/domain/decision.py:588` field; `:655-656` (`# D81-D2: batch block ids are batch-scheduling
  observability, not replay state.` / `"batch_ids": True`).
- Property exclusion regression: `tests/unit/test_d64_properties_domain.py:756-792`
  `test_digest_ignores_wall_clock_trace_and_tick_observability` now mutates `batch_ids` (non-empty tuple vs base
  `()`) and keeps the digest identical; removing the exclusion fails this test.
- Golden-trace un-xfail: `tests/integration/test_d64_golden_trace.py:231-242`
  `test_golden_trace_serial_and_batched_digests_are_identical` (xfail marker removed; asserts serial == batched
  digests and tick-10 `batch_ids` `["b10-1"]` vs `[]`); module docstring `:6-8` and INV-GOLDEN-1 `:190-211`
  updated to identical serial/batched digests.
- Fixture updated: `tests/fixtures/d64/golden_trace_demo.json:8-33` (serial == batched new digests, 11 ticks).

**`rg -n "batch_ids" src tests tools benchmarks/harness` review:**
- `src/socius_engine/domain/decision.py:588` field; `:656` new exclude.
- `src/socius_engine/orchestrator/tick_engine.py:180,375-389,446,511-522,648` batch id recording/replay override;
  replay fallback at `:521-522` still says "the digest covers `batch_ids`" — this is now **stale prose only**
  (behaviour of replay still passes `recorded_batch_ids` and no other digest consumer reads it); recorded as
  candidate A7 #1 (comment-only update left out to avoid changing code beyond the triaged `e0b6c08` fix; no
  code/digest dependency remains).
- `src/socius_engine/api/engine.py:1318` replay override passes saved `batch_ids`; unaffected by exclude.
- `src/socius_engine/cli/commands/view.py:61-62` display only.
- `benchmarks/harness/scale.py:86,184` counts `len(reports[-1].batch_ids)` as measurement observability;
  unaffected.
- `tests/integration/test_turn_pipeline.py:402` asserts recorded batch ids begin `b0-`; still satisfied.
- `tests/unit/test_d64_schema_roundtrip.py:195` populates `batch_ids=("b-1",)` and still round-trips (digest
  preserved across round-trips).
- No place digests or replays `batch_ids` other than the removed digest coverage; replay override remains
  consistent.

**Serial == batched at tick 10 (and full 11-tick trace) command/output.** The committed golden-trace integration
module requires Neo4j via testcontainers; in this sandbox the testcontainers Ryuk reaper uses a random loopback
port outside the allowlist (`allowLoopbackPorts: [7474, 7687, 7688]`), producing `Operation not permitted` on
connect before assertions. The exact committed test file was therefore run against a local Neo4j 5.26-community
container on the allowlisted `bolt://localhost:7688` using a temporary `/tmp` pytest plugin that only returns that
URL from the `Neo4jContainer` stand-in (no source/conftest/plugin change committed):
```
$ PYTHONPATH=/tmp env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    -p d81_pytest_plugin tests/integration/test_d64_golden_trace.py \
    tests/integration/test_d64_gatekeeper_model_integration.py -q -o addopts="" -p no:cacheprovider
3 passed in 1.49s
```
Committed fixture values at tick 10:
```
tick10 serial  = f66463bdf98f8a702c5221af388cece8dbdeae967224a17f18e1552c1fe71ce4
tick10 batched = f66463bdf98f8a702c5221af388cece8dbdeae967224a17f18e1552c1fe71ce4
serial_digests == batched_digests: True  (all 11 ticks)
```

## A3 — Pinned-digest move table old -> new (D81-D2/D81-D5)

**Claim.** Removing `batch_ids` from the canonical JSON moves every committed `deterministic_digest()` pin once
(it was present as `[]` even on ticks without batches). Reason: `batch_ids` is batch-scheduling observability, not
replay state — the recorded correction of the digest contract, same class as D62's `conflicts`/`commit_tx_id`
disclosure. No prompt/schema/behaviour hash moved.

| Pin | Old digest | New digest |
|---|---|---|
| golden tick 0 (serial=batched) | `d77fa718cfbdb5a270b68aaf297d0abe822a11305f798deddc627a9ca9b97989` | `ae861a2161ad26d00b33cc3fbed305e6f989757e070962873ccc9147f22c96cd` |
| golden tick 1 (serial=batched) | `d5ccc88645e38fda586c43c5d59c9d6158385a4e8a38ba34003985f2beaf082c` | `279406b6bdf17cdf6b0eaa99d95733a9cf49798ce2b2803f4b82151f491a7d9b` |
| golden tick 2 (serial=batched) | `a04d37e8740abbb233136dc0e2d924dca7c2b5fa3d4c73d3c07d9102d711968c` | `2a683cf4b4a596e7daaddd93240f86d4f354fec2687132fa43d778a90925c394` |
| golden tick 3 (serial=batched) | `8ad013ce9f5e0f0fcfdac7530b947561424c9527530a643895495b455be695de` | `420fba7c37b2e073af94a08d1326639d0d73c1ff8ebc9b93ac1b8c13f0f13069` |
| golden tick 4 (serial=batched) | `86e12b3b5fac9635ff1500795172008bde45b2f06d0b14b0768a56e7483686f9` | `fecc93544485c09608f9fb33f0f09781eb23d5971149feeb676d8c13b00eb3b9` |
| golden tick 5 (serial=batched) | `628c4163e0c30dd4bfa5206352dbf64193c42803983d133de0f2f6734b1bb0a9` | `1dd16e8ac3e7831ecd262088171c40090c08d1162d536c8cd4179a3be3bc472d` |
| golden tick 6 (serial=batched) | `92e57f65e3c67ea15d193a9e20d9875a3a20e63364090298fc44d5484a0024ae` | `1fe90b756ebea7893dcdb019285d06347fa367360df4c1ad5f4e1e541be104cb` |
| golden tick 7 (serial=batched) | `68e49185f4a80d9568397cf4264e997c8a6b3aa0fcc806217c29d44fe8c0ab66` | `81a575ec3d61fb0f8b297af5fc7f704d7391cb17792a11fa53df80f267ddf856` |
| golden tick 8 (serial=batched) | `d9dc51c38c00e4da01944e5e06e79fc4d752d0207ae3e21e262e3339150e1e22` | `6d4d5c4bdc06cd8b286f7bec17525575b16fcf617b1836ef237254da09ca59fd` |
| golden tick 9 (serial=batched) | `dcb9c4c264697c2a0c1b8c7fa1fdfa0ec3883a0735e4acc1d2bbf66b52be4cde` | `561bcccb49dcd6ac0a4eda387a94ae7a56d871cc0e185d70f5654d34cf88e9d8` |
| golden tick 10 serial | `c9f1e6a171bfcad97b3a33b308c6ce3f8ea68af6ef8550eab11a525647073a82` | `f66463bdf98f8a702c5221af388cece8dbdeae967224a17f18e1552c1fe71ce4` |
| golden tick 10 batched | `e8f65dbbb6a8a11fada26996e3b97a972f21a177d1943bf3c956ab27923bc51b` | `f66463bdf98f8a702c5221af388cece8dbdeae967224a17f18e1552c1fe71ce4` |
| D54 `test_existing_tick_digest_is_unchanged` | `21fdb41df7ef4e6addf7a8ddca9058e6da0ee2442e1f654dcbc261a7842739c1` | `103dc4600e8bec588e7d7e0b3b30b94196188f36e077a3f3f5aed345f139ad60` |

- Golden fixture: `tests/fixtures/d64/golden_trace_demo.json:8-33`.
- D54 recomputed pin: `tests/unit/test_d54_recorded_ingress.py:381-385` (old -> new recorded in comment).
- `rg -n "deterministic_digest" tests`: all other occurrences are equality/inequality relation tests, not literal
  digest pins; they remain green in the full suite (A6). D62 tick-truth pins are relational
  (`tests/unit/test_d62_tick_truth.py:269,292,310-312`) and stay green; D56/D57/D43/D37/replay-view tests likewise
  pass.

## A4 — TD-200 leftovers + D64 sweep (D81-D3)

**Claim.** Deleted the unused module-level `SESSION = "d64"` in `tests/unit/test_d64_gatekeeper_model.py`
(zero `SESSION` occurrences remain; the integration module's `SESSION` is used at `:31,36,95,349` and stays).
Both xfail markers/reasons are gone. Sweep of the nine D64 Python files
(`tests/unit/test_d64_{client_cassettes,coverage_ratchet,gatekeeper_model,properties_domain,properties_orchestrator,schema_roundtrip}.py`,
`tests/integration/test_d64_{golden_trace,gatekeeper_model_integration}.py`, `tests/coverage_ratchet.py`) found
`xfail`=0, `D64-OBS`=0 and `AUDIT_ANSWERS`=0 in all nine; `SESSION` occurs only in the integration module (4 used
references, lines above). No other D64 leftovers found.

**Command/output.**
```
$ for f in <nine D64 files>; do printf '%s: xfail=%s D64-OBS=%s SESSION=%s AUDIT_ANSWERS=%s\n' ...; done
tests/unit/test_d64_client_cassettes.py: xfail= D64-OBS= SESSION= AUDIT_ANSWERS=
tests/unit/test_d64_coverage_ratchet.py: xfail= D64-OBS= SESSION= AUDIT_ANSWERS=
tests/unit/test_d64_gatekeeper_model.py: xfail= D64-OBS= SESSION= AUDIT_ANSWERS=
tests/unit/test_d64_properties_domain.py: xfail= D64-OBS= SESSION= AUDIT_ANSWERS=
tests/unit/test_d64_properties_orchestrator.py: xfail= D64-OBS= SESSION= AUDIT_ANSWERS=
tests/unit/test_d64_schema_roundtrip.py: xfail= D64-OBS= SESSION= AUDIT_ANSWERS=
tests/integration/test_d64_golden_trace.py: xfail= D64-OBS= SESSION= AUDIT_ANSWERS=
tests/integration/test_d64_gatekeeper_model_integration.py: xfail= D64-OBS= SESSION=4 AUDIT_ANSWERS=
tests/coverage_ratchet.py: xfail= D64-OBS= SESSION= AUDIT_ANSWERS=
$ rg -n 'SESSION' tests/unit/test_d64_gatekeeper_model.py
(no output)
```

## A5 — V6 manifest classification + mock re-stamp (D81-D4)

**Claim.** No prompt/manifest hash moved. Committed manifest pair
`benchmarks/results/external/ab-d81-manifests/{base,new,eligibility}.json`:
- `base.json` copied from the recorded D80 new manifest (baseline `a30d967`; D81 touches no prompt surface);
- `new.json` generated at this tree with `tools/prompt_manifest.py manifest --s2`;
- both files byte-identical, file sha256
  `d2c2f51f003586aa8562b10b12d521b1f09155ba70f69302608761695ae5a7e3`;
- canonical manifest pair sha256
  `24544d8859d15fbc3c36f64aacc1394dcaacb6540ed642b4bf99aa2e42d9e91f` on both sides;
  `changed_hashes: []`, `changed_fields: []`, `behaviour_sha256` unchanged.

`eligibility.json` (`--activation-count 2`, matching D62/D63/D61 precedent; no provider-pair activation in this
gate):
```json
{
  "activation_count": 2,
  "changed_fields": [],
  "changed_hashes": [],
  "digest_changed": false,
  "dispatch_changed": false,
  "manifest_pair": {
    "base_manifest_sha256": "24544d8859d15fbc3c36f64aacc1394dcaacb6540ed642b4bf99aa2e42d9e91f",
    "hashes_equal": true,
    "new_manifest_sha256": "24544d8859d15fbc3c36f64aacc1394dcaacb6540ed642b4bf99aa2e42d9e91f"
  },
  "measurement_gate": false,
  "pair_required": false,
  "reasons": [],
  "verdict": "mock_restamp"
}
```
**No provider run** (zero arms recorded as the gate's explicit zero result, not a caveat).

**Mock re-stamp at clean commit `13b0c4abd0455bc5db944a2edf4d78cd40a43301`** (commit `7c2287e`):
`benchmarks/results/summary.{csv,json}` (30 rows) and `benchmarks/results/ablations/summary.{csv,json}` (40 rows)
regenerated with the mock provider (`dirty=False` on every row; commit stamp `13b0c4a…`). Compared with the
previous summaries, all non-stamp fields are identical; only `commit` and `wall_s` changed:
```
$ .venv/bin/python <compare script>
benchmarks/results/summary.csv rows 30 30 -> non-stamp diffs: 0; commits {'13b0c4a…'}; dirty {'False'}
benchmarks/results/ablations/summary.csv rows 40 40 -> non-stamp diffs: 0; commits {'13b0c4a…'}; dirty {'False'}
benchmarks/results/summary.json rows 30 30 -> non-stamp diffs: 0
benchmarks/results/ablations/summary.json rows 40 40 -> non-stamp diffs: 0
```
The runs used a local Neo4j 5.26-community container on the allowlisted `bolt://localhost:7688` via the same
`/tmp` stand-in for `Neo4jContainer` (testcontainers Ryuk random loopback port is sandbox-denied; no repo file
changed, tree clean except `benchmarks/results/*` which is excluded by `_dirty()`).

## A6 — Behaviour-neutral + suites/lint/typecheck/audit/prompt-consistency/gate-status

**Claim.** Only the two fixes + test leftovers + declared benchmark re-stamp/manifest pair: no prompt, schema,
dependency, migration, Cypher, world, thesis or DOCX change. Commands run from this worktree after merging `main`
(`git merge main` → `Already up to date.`), before the evidence commit; post-commit `make audit` after `7c2287e`
shown below.

```
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider
1766 passed in 8.44s                                # both un-xfailed D64 tests included, 0 xfailed

$ PYTHONPATH=/tmp env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    -p d81_pytest_plugin tests/integration/test_d64_golden_trace.py \
    tests/integration/test_d64_gatekeeper_model_integration.py -q -o addopts="" -p no:cacheprovider
3 passed in 1.49s

$ .venv/bin/ruff check . && .venv/bin/ruff format --check .
All checks passed!
320 files already formatted

$ MYPY_CACHE_DIR=/tmp/d81-mypy .venv/bin/mypy --strict src/socius_engine
Success: no issues found in 115 source files
$ MYPY_CACHE_DIR=/tmp/d81-mypy .venv/bin/mypy --strict --follow-imports=silent tests/conftest.py tests/helpers.py
Success: no issues found in 2 source files

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY make coverage-ratchet
PASS: all 5 modules at or above recorded baseline
(budget 100.0 / serializer 72.685 / writer 53.237 / gatekeeper 87.5 / validators 85.425; total 72.48 %)

$ node automation/tests/test-prompt-consistency.mjs
PASS  prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)

$ bash automation/tests/test-workflow.sh
All workflow script tests passed.

$ .venv/bin/python tools/gate_status.py --check
gate-status: README block matches 112 closed gates

$ bash automation/workflow/check-role-scope.sh implementer main
check-role-scope: OK (implementer, base=main)

$ make audit                     # post-commit at 7c2287e
audit: 0 fail, 0 warn, 12 info
INFO bench  stamped 13b0c4abd0455bc5db944a2edf4d78cd40a43301; only docs/artefacts changed since benchmarks/results/summary.csv
INFO bench  stamped 13b0c4abd0455bc5db944a2edf4d78cd40a43301; only docs/artefacts changed since benchmarks/results/ablations/summary.csv
... (budget, cli, compose, dead-ref 1677 tokens/26 allowlisted, gate-status 112 closed, phony 34, 3 stubs)
```
No prompt/schema/dependency change: `git diff --name-only main...HEAD -- pyproject.toml uv.lock world scenarios
docs/thesis docs/*.docx src/socius_engine/domain/prompts_pl.py` is empty; no `tools/` edit.

## A7 — Scope boundary + candidates (D81-D7)

**Files changed on the branch (vs `main`, through `7c2287e`):**
- Source: `src/socius_engine/domain/decision.py`, `src/socius_engine/orchestrator/activation.py`.
- Tests/fixtures: `tests/unit/test_d64_properties_orchestrator.py`, `tests/unit/test_d64_properties_domain.py`,
  `tests/unit/test_d64_gatekeeper_model.py`, `tests/unit/test_d54_recorded_ingress.py`,
  `tests/integration/test_d64_golden_trace.py`, `tests/fixtures/d64/golden_trace_demo.json`.
- Declared benchmark re-stamp + V6 manifests: `benchmarks/results/summary.csv`, `benchmarks/results/summary.json`,
  `benchmarks/results/ablations/summary.csv`, `benchmarks/results/ablations/summary.json`,
  `benchmarks/results/external/ab-d81-manifests/{base,new,eligibility}.json`.
- Evidence: `docs/engineering/AUDIT_ANSWERS.md`.
- Not edited: `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `TECH_DEBT.md`, README, world, thesis/DOCX, prompts,
  schema, dependencies, `tools/`, `automation/`, `Makefile`.

**Candidates (for architect/cleaner, not edited here):**
1. `src/socius_engine/orchestrator/tick_engine.py:521-522` — replay fallback comment still says "the digest
   covers `batch_ids`"; now stale prose after D81-D2 (replay still supplies recorded batch ids for observability
   and the digest excludes them). Left untouched to keep the D81-R2 diff exactly within the triaged scope.
2. `tests/unit/test_d64_properties_orchestrator.py` property strategies `_AGENTS` still generate unique agent
   lists; the duplicate-key contract is pinned by the dedicated INV-ACT-6 regression rather than the property
   strategy (extending the property generator to duplicate keys is a test-depth candidate for D83).
3. No new source/measurement candidates found in the D64 sweep beyond TD-200 (no dead D64 constants/imports
   left after `SESSION` deletion; ruff clean).
