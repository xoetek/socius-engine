# AUDIT_ANSWERS — D81 determinism truth (TD-198 activation dedupe + TD-199 batch_ids digest + TD-200 leftovers)

Gate: D81
Round: D81-R1
Status: BLOCKED

Base: `main` @ `efba44d` (`Contains main: yes`; baseline gate metadata `a30d967` cleanup-D80 merged).
Branch: `feature/d81-determinism`; worktree `.worktrees/d81-determinism`.
Implementation + evidence in one feature-branch commit (this file is the tip commit).

Domain subagents used (`agentScope="both"`, `confirmProjectAgents=false`; no built-in `worker`/`tester`):
- **impl-orchestrator** — `src/socius_engine/orchestrator/activation.py`, `tests/unit/test_d64_properties_orchestrator.py`, `tests/unit/test_d64_gatekeeper_model.py` (TD-198 dedupe + un-xfail + TD-200 `SESSION` delete).
- **impl-graph** — `src/socius_engine/domain/decision.py`, `tests/unit/test_d64_properties_domain.py` (TD-199 `batch_ids` digest exclude + property-test mutation).
The lead implementer reviewed both diffs, updated the golden-trace test/fixture and D54 digest pin, ran the focused/integration/local-Neo4j checks, the full Docker-free suite, lint/mypy/coverage/prompt/workflow/scope checks, generated the manifest pair, and wrote this evidence file.

**Feature firing in this gate (count):** activation dedupe regression test fires for duplicate keys — `activate(["a", "a"], …)` returns `active == ("a",)`, `stats.total == 1` (asserted in `tests/unit/test_d64_properties_orchestrator.py:789-815`); serial vs batched golden trace both fire on 11/11 ticks with identical digests and tick 10 records `("b10-1",)` batched vs `()` serial while digests match (`tests/integration/test_d64_golden_trace.py:238-242`). No provider arm ran (zero arms recorded as the gate's explicit zero result, not a caveat; V6 classified `mock_restamp`).

## A1 — TD-198 activation dedupe (D81-D1)

**Claim.** `ActivationScheduler` now treats the `agents` input as a set of distinct keys and deduplicates deterministically **sorted-then-unique** (`ordered = sorted(set(agents))`) in `activate`, `_default_plan`, and `fail_closed_plan`, so `active`, `deferred`, `state`, `reasons` and every `stats` field (`total`, `ratio_ppm`, active/deferred counts) carry one entry per distinct key. Scoring, thresholds, distinct-agent ordering and signal semantics are unchanged.

Evidence:
- `src/socius_engine/orchestrator/activation.py:15-18` module contract; `:113-115` activate dedupe; `:168-181` state/stats over `ordered`; `:194-206` fail-closed dedupe; `:219-240` default plan dedupe.
- Un-xfailed strict regression test: `tests/unit/test_d64_properties_orchestrator.py:772-815` `test_activation_duplicate_agent_keys_are_deduplicated` (the `@pytest.mark.xfail(strict=True, …)` marker is removed; docstring updated; asserts `active == ("a",)`, `deferred == ()`, one-entry state/reasons, `stats.total == 1` and duplicate-key default/fail-closed plans).
- Module docstring updated to the dedupe contract: `tests/unit/test_d64_properties_orchestrator.py:8-10`.

**Command/output.**
```
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/unit/test_d64_properties_orchestrator.py tests/unit/test_d64_gatekeeper_model.py \
    tests/unit/test_activation.py tests/unit/test_activation_signals.py \
    tests/unit/test_d75_activation_pacing.py -q -o addopts="" -p no:cacheprovider
53 passed in 1.56s
```

## A2 — TD-199 `batch_ids` out of the digest + rg review (D81-D2)

**Claim.** `"batch_ids": True` is in the `deterministic_digest()` exclude set beside `stage_ms`, `conflicts`, `commit_tx_id`; `TickReport.batch_ids` remains a recorded/replayable field. Serial (`--batch-size 1`) and batched (`--batch-size 16`) paths now produce identical digests at every tick including tick 10.

Evidence:
- `src/socius_engine/domain/decision.py:655-656` (`# D81-D2: batch block ids are batch-scheduling observability, not replay state.` / `"batch_ids": True`).
- Property exclusion regression: `tests/unit/test_d64_properties_domain.py:756-792` `test_digest_ignores_wall_clock_trace_and_tick_observability` now mutates `batch_ids` (non-empty tuple vs base `()`) and keeps the digest identical; a temporary removal of the exclusion makes this test fail (revert-check observed by impl-graph: `Draw 11 (batch_ids): ('0',) -> AssertionError`).
- Golden-trace un-xfail: `tests/integration/test_d64_golden_trace.py:231-242` `test_golden_trace_serial_and_batched_digests_are_identical` (xfail marker removed; asserts serial == batched digests and tick-10 `batch_ids` `["b10-1"]` vs `[]`); module docstring `:6-8` and INV-GOLDEN-1 `:190-211` updated to identical serial/batched digests.
- Fixture updated: `tests/fixtures/d64/golden_trace_demo.json:8-33` (serial == batched new digests, 11 ticks).

**`rg -n "batch_ids" src tests tools benchmarks/harness` review:**
- `src/socius_engine/domain/decision.py:588` field; `:656` new exclude.
- `src/socius_engine/orchestrator/tick_engine.py:180,375-389,446,511-522,648` batch id recording/replay override; replay fallback at `:521-522` says "the digest covers `batch_ids`" — this is now stale prose only (behaviour of replay still passes `recorded_batch_ids` and no other digest consumer reads it); recorded as candidate A7 #1 (comment-only update left out to avoid scope creep beyond the fix; no code/digest dependency remains).
- `src/socius_engine/api/engine.py:1318` replay override passes saved `batch_ids`; unaffected by exclude.
- `src/socius_engine/cli/commands/view.py:61-62` display only.
- `benchmarks/harness/scale.py:86,184` counts `len(reports[-1].batch_ids)` as measurement observability; unaffected.
- `tests/integration/test_turn_pipeline.py:402` asserts recorded batch ids begin `b0-`; still satisfied.
- `tests/unit/test_d64_schema_roundtrip.py:195` populates `batch_ids=("b-1",)` and still round-trips (digest preserved across round-trips).
- No place digests or replays `batch_ids` other than the removed digest coverage; replay override remains consistent.

**Serial == batched at tick 10 (and full 11-tick trace) command/output.** Integration `testcontainers` reaper is sandbox-denied here (`PermissionError: [Errno 1] Operation not permitted` at `testcontainers/core/container.py:371`), so the committed test was run in the parent session against the local Neo4j 5.26-community container (`bolt://localhost:7688`) via a temporary (uncommitted, deleted) integration-scope pytest fixture override returning the local connection URL:
```
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/integration/test_d64_golden_trace.py -q -o addopts="" -p no:cacheprovider
2 passed in 1.48s
```
Direct run of the module helpers printed:
```
SERIAL:  ["ae861a21…", …, "f66463bd…"]   (11 ticks)
BATCHED: ["ae861a21…", …, "f66463bd…"]   (11 ticks)
EQUAL: True
SERIAL_BATCH_IDS:  [[], …, []]
BATCHED_BATCH_IDS: [[], …, ["b10-1"]]
```
The unmodified integration module's testcontainers launch in this sandbox produced the documented `PermissionError` before any assertion; the local-container override above ran the exact committed test file and assertions.

## A3 — Pinned-digest move table old -> new (D81-D2/D81-D5)

**Claim.** Removing `batch_ids` from the canonical JSON moves every committed `deterministic_digest()` pin once (it was present as `[]` even on ticks without batches). Reason: `batch_ids` is batch-scheduling observability, not replay state (the same contract class as D62's `conflicts`/`commit_tx_id` disclosure). No prompt/schema/behaviour hash moved.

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
- `rg -n "deterministic_digest" tests`: all other occurrences are equality/inequality relation tests, not literal digest pins; they remain green in the full suite (A6). D62 tick-truth pins are relational (`tests/unit/test_d62_tick_truth.py:269,292,310-312`) and stay green; D56/D57/D43/D37/replay-view tests likewise pass.

## A4 — TD-200 leftovers + D64 sweep (D81-D3)

**Claim.** Deleted unused `SESSION = "d64"` in `tests/unit/test_d64_gatekeeper_model.py` (zero readers in that file; the integration module's `SESSION` is used at `:36,95,349` and stays). Both xfail markers/reasons are gone. Sweep of the nine D64 Python files (`tests/unit/test_d64_{client_cassettes,coverage_ratchet,gatekeeper_model,properties_domain,properties_orchestrator,schema_roundtrip}.py`, `tests/integration/test_d64_{golden_trace,gatekeeper_model_integration}.py`, `tests/coverage_ratchet.py`) found no remaining `xfail`, `D64-OBS`, `AUDIT_ANSWERS` or dead `SESSION` references (counts 0 in all nine; only `strict_graph_version`/strict-replay normal words remain). No other D64 leftovers found.

## A5 — V6 manifest classification + mock re-stamp (D81-D4)

**Claim.** No prompt/manifest hash moved: base manifest is byte-identical to the D80 new manifest and to the current new manifest (`git diff --name-only c1c13f1..main -- src tools world scenarios` empty; manifest method hashes the prompt surface and behaviour knobs, not the digest exclude). Computed manifest pair (working files in `/tmp/d81-manifests`, not committed because the D81 `ImplementerWrite` header omits `benchmarks/results` — see BLOCKED):
- base file sha256 `d2c2f51f003586aa8562b10b12d521b1f09155ba70f69302608761695ae5a7e3` (`benchmarks/results/external/ab-d80-manifests/new.json` baseline equivalent);
- new file sha256 `d2c2f51f003586aa8562b10b12d521b1f09155ba70f69302608761695ae5a7e3`;
- manifest canonical pair sha256 `24544d8859d15fbc3c36f64aacc1394dcaacb6540ed642b4bf99aa2e42d9e91f` both sides; `changed_hashes: []`, `changed_fields: []`; `behaviour_sha256` unchanged.

Eligibility output (`--activation-count 2`, matching D62/D63/D61 precedent; no provider-pair activation in this gate):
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
No provider run (zero arms recorded as a zero result, not a caveat). The test mock fixture `tests/fixtures/d64/golden_trace_demo.json` is re-stamped (A3). The benchmark mock summaries re-stamp is **blocked** by the scope header (BLOCKED section below).

## A6 — Behaviour-neutral + suites/lint/typecheck/audit/prompt-consistency/gate-status

**Claim.** Only the two fixes + test leftovers: no prompt/schema/dependency/migration/Cypher/world/DOCX change. Full Docker-free suite green; lint/format/strict mypy green; coverage ratchet green (unchanged baseline); prompt consistency, workflow scripts and gate_status green; pre-commit `make audit` 0 fail; scope guard OK. Post-commit `make audit` fails only the two bench-stamp rows because D81's `ImplementerWrite` header omits `benchmarks/results` (BLOCKED).

Commands/outputs (from this worktree):
```
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider
1766 passed in 9.58s                                # includes the two un-xfailed D64 tests

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/unit/test_d54_recorded_ingress.py tests/unit/test_d64_properties_domain.py \
    tests/unit/test_d64_properties_orchestrator.py tests/unit/test_d64_schema_roundtrip.py \
    tests/unit/test_d64_gatekeeper_model.py -q -o addopts="" -p no:cacheprovider
62 passed in 1.71s

$ .venv/bin/ruff check . && .venv/bin/ruff format --check .
All checks passed!
320 files already formatted

$ .venv/bin/mypy --strict src/socius_engine && \
  .venv/bin/mypy --strict --follow-imports=silent tests/conftest.py tests/helpers.py
Success: no issues found in 115 source files
Success: no issues found in 2 source files

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY make coverage-ratchet
PASS: all 5 modules at or above recorded baseline   (budget 100.0 / serializer 72.685 / writer 53.237 / gatekeeper 87.5 / validators 85.425; total 72.48 %)

$ node automation/tests/test-prompt-consistency.mjs
PASS  prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)

$ bash automation/tests/test-workflow.sh
All workflow script tests passed.

$ .venv/bin/python tools/gate_status.py --check
gate-status: README block matches 112 closed gates

$ bash automation/workflow/check-role-scope.sh implementer main
check-role-scope: OK (implementer, base=main)
```
`make audit` before the implementation commit (HEAD still main-side) was `audit: 0 fail, 0 warn, 12 info`. After committing this branch, `make audit` gives the exact BLOCKED output below. No prompt/schema/dependency change: `git diff --name-only main..HEAD -- pyproject.toml uv.lock world migrations prompts src/socius_engine/domain/prompts_pl.py` is empty; no `tools/` edit was needed.

## A7 — Scope boundary + candidates (D81-D7)

**Files changed on the branch (vs `main`):**
- Source: `src/socius_engine/domain/decision.py`, `src/socius_engine/orchestrator/activation.py`.
- Tests/fixtures: `tests/unit/test_d64_properties_orchestrator.py`, `tests/unit/test_d64_properties_domain.py`, `tests/unit/test_d64_gatekeeper_model.py`, `tests/unit/test_d54_recorded_ingress.py`, `tests/integration/test_d64_golden_trace.py`, `tests/fixtures/d64/golden_trace_demo.json`.
- Evidence: `docs/engineering/AUDIT_ANSWERS.md`.
- Not edited: `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `TECH_DEBT.md`, README, benchmark artefacts, world, thesis/DOCX, prompts, schema, dependencies.

**Candidates (for architect/cleaner, not edited here):**
1. `src/socius_engine/orchestrator/tick_engine.py:521-522` — replay fallback comment still says "the digest covers `batch_ids`"; now stale after D81-D2 (comment-only; replay still supplies recorded batch ids and the digest excludes them).
2. `tests/unit/test_d64_properties_orchestrator.py` property strategies `_AGENTS` still generate unique agent lists; the duplicate-key contract is pinned by the dedicated INV-ACT-6 regression rather than the property strategy (extending the property generator to duplicate keys would be a test-depth candidate for D83).
3. No new source/measurement candidates found in the D64 sweep beyond TD-200 (no dead D64 constants/imports left after `SESSION` deletion; ruff clean).

## BLOCKED — D81 write-scope header omits `benchmarks/results` (benchmark-stamp rule)

**What is blocked.** D81-D4 requires re-stamping the mock benchmark fixtures per policy and recording the V6 manifest pair, and D81-D6 requires `make audit` 0 fail. `main`'s D81 gate header is:

```
ImplementerWrite: src, tests, tools, docs, docs/engineering
```

`benchmarks/results` is **not** declared. `automation/workflow/check-role-scope.sh` explicitly denies `benchmarks/results/*` for the implementer unless `ImplementerWrite` declares it (`check-role-scope.sh:213-222`). Every prior src-changing gate declared it (D80 `ImplementerWrite: src, tests, tools, benchmarks/results, docs, docs/engineering`; D62/D63 likewise). I did not touch `benchmarks/results`, weaken `tools/audit_repo.py`, or edit any stamp (per the hard rules / blocked-waiver path).

**Exact command + failure output (after committing the implementation on the feature branch):**
```
$ make audit
/Users/marcinnisio/Repos/socius-engine/.runtime/bin/uv run python tools/audit_repo.py
audit: 2 fail, 0 warn, 10 info
FAIL bench              artefacts predate code changes since c1c13f1ec49b2b8106d46837f2f73788c9ef9223 (8 files) benchmarks/results/summary.csv
FAIL bench              artefacts predate code changes since c1c13f1ec49b2b8106d46837f2f73788c9ef9223 (8 files) benchmarks/results/ablations/summary.csv
...
make: *** [audit] Error 1
```
(`tools/audit_repo.py:611-701` `_benchmark_neutral` returns False because the D81 src diff adds executable lines in `activation.py` and `decision.py`; the only accepted fix is to regenerate the mock summaries at the new implementation commit.)

**Affected / missing files (all under the undeclared `benchmarks/results` path):**
- `benchmarks/results/summary.csv` and `benchmarks/results/summary.json` — re-stamp at the final clean implementation commit (`make bench` / local-Neo4j CLI runner as in D80; expected diff: `commit` stamp and `wall_s` timings only; no functional metric change).
- `benchmarks/results/ablations/summary.csv` and `benchmarks/results/ablations/summary.json` — re-stamp at the same commit (`make bench-ablations`; same expected confined diff).
- `benchmarks/results/external/ab-d81-manifests/{base,new,eligibility}.json` — the V6 manifest pair + eligibility (`mock_restamp`, `activation_count: 2`, hashes equal; contents already computed and recorded in A5; base/new byte-identical to `benchmarks/results/external/ab-d80-manifests/new.json`, eligibility JSON as in A5).

**Exact unblock decision needed (architect):** amend D81's `ImplementerWrite:` header on `main` to include `benchmarks/results` (recommended, matches D62/D63/D80) so the implementer can re-stamp the four mock summary files and commit the manifest pair, then re-run `make audit` (expected 0 fail) and rewrite this file `Status: READY_FOR_AUDIT`. Alternative: an architect-authored benchmark re-stamp at the implementation commit. A waiver is not appropriate for a non-external scope-header omission; the branch is otherwise complete and green.

**Approval queue request attempt:** `.runtime/approvals` is not writable from the worktree sandbox (`test -w .runtime/approvals` -> not writable; same D30-R1 condition in `archive/TASKS-HISTORY.md` § "Architect triage (D30-R1 BLOCKED)"). The exact blocking request command was attempted:
```
$ node automation/workflow/approvals.mjs request --role implementer --blocking \
    --question "D81 ImplementerWrite header omits benchmarks/results, blocking the required D81-D4 mock re-stamp and make audit (2 bench stamp FAILs). Add benchmarks/results to D81 ImplementerWrite on main so the implementer can re-stamp summary.{csv,json}, ablations/summary.{csv,json} and commit ab-d81-manifests?" \
    --options "amend-header,defer,revert" --default "defer"
Error: EPERM: operation not permitted, open '/Users/marcinnisio/Repos/socius-engine/.runtime/approvals/D81.jsonl'
approvals_rc=1
```
The failed queue write is itself the recorded D30-R1 sandbox-friction class; the architect is asked to triage this `BLOCKED` handoff directly.

**Missing evidence to produce after unblocking:** the re-stamped four `benchmarks/results` summary files at the final commit, committed `ab-d81-manifests/{base,new,eligibility}.json`, post-commit `make audit` 0 fail output, and the updated `READY_FOR_AUDIT` evidence/commit hash. All other A1–A7 evidence is complete in this commit.
