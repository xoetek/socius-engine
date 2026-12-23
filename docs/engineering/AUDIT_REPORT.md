# AUDIT_REPORT

Gate: D64
Commit: 72886b0ef1c3c31f171686b999dc99a3080b7375
Verdict: PASS
Ready for merge: yes
Waiver: none
Benchmark: neutral — no re-stamp

> Round 154 — independent feature-gate audit of **D64 (testing depth)**. Contract read from
> `main` (`docs/engineering/TASKS.md`: `Gate: D64`, `Worktree: .worktrees/d64-testing-depth`,
> `Branch: feature/d64-testing-depth`, `Lifecycle: feature`, no `Waiver:` header), resolved with
> `automation/workflow/gate-root.sh --status` → `Gate: D64`, `Lifecycle: feature`,
> `Branch: feature/d64-testing-depth`,
> `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d64-testing-depth`,
> `HEAD: 72886b0`, `Contains main: yes`, `Clean: yes`. All claims and evidence were read and
> re-tested from that worktree; `main`'s older `AUDIT_REPORT.md` and `AUDIT_ANSWERS.md` were not
> audited or reused. `docs/engineering/AUDIT_ANSWERS.md` is at `Gate: D64`, `Round: D64-R1`,
> `Status: READY_FOR_AUDIT`.
>
> Audited branch HEAD `72886b0ef1c3c31f171686b999dc99a3080b7375` is the single D64 implementation
> + evidence commit (`D64: testing depth (properties, client cassettes, coverage ratchet, golden
> trace, gatekeeper model)`); the branch is `0 1` ahead of `main`
> `71e0f556b76abac85012597a55e71495368cb48b` (merge-base `71e0f556`), contains `main`, and the
> worktree was clean at audit start and after all runs. Read-only audit: only this report was
> written and committed; no source, test, fixture, benchmark, Makefile, DOCX, thesis, README,
> TASKS, BACKLOG, TECH_DEBT, AUDIT_ANSWERS, automation or tools file was edited; nothing was
> merged or pushed.

---

## Verdict
PASS

D64 delivers all five requested testing-depth pieces inside the gate's declared write scope and
without any production change:

- **D64-D1/T1** — deterministic, derandomized Hypothesis property suites with named invariants
  for all six targets (`settlement`, `character`, `day_clock`, `activation`,
  `normalise_action_envelope`, `deterministic_digest`).
- **D64-D2/T2** — 14 committed JSON cassettes driving the real `InferenceClient` through
  `httpx.MockTransport` only (loopback loader enforcement, deterministic injected clock/sleep,
  strict request matching), covering SSE streaming + tail usage + `finish_reason=length`,
  retries/backoff/shared deadline/transport errors, empty-response retry/exhaustion, the
  `json_schema → json_object → none` + grammar negotiation, the three canary probes, and
  `resolve_model_id`.
- **D64-D3/T3** — a `coverage-ratchet` Makefile target + `tests/coverage_ratchet.py` check over
  five modules. The recorded baseline is the exact pre-gate coverage (independently reproduced by
  running the 1,641 non-D64 tests), passes at HEAD, and fails when a module is raised/dropped
  below baseline. Existing `test`/`lint`/`typecheck`/`audit` targets are untouched.
- **D64-D4/T4** — a committed golden demo-trace fixture pinning the 11 serial and batched digests
  plus serial/batched decision and command parity, and full `model_validate(model_dump())` /
  JSON round-trip tests for `TickReport`, `AgentTurnReport` (flat 18-field `TurnDiagnostics`
  compat surface), and `AgentDecision`.
- **D64-D5/T4** — a Hypothesis `RuleBasedStateMachine` over the real `TransactionGatekeeper`
  against a model-matched `FakeWriter` (valid commits, G3/G4, lease, node CAS, replays, stale
  contexts) plus a real `Writer`/Neo4j integration sequence asserting the structured
  `(guard, node, expected, actual[, holder])` conflict tuples, no lost writes, and replayed
  identity.

Two genuine pre-existing discrepancies were found by the new tests and routed per D64-D6 without
silently changing behaviour: **D64-OBS-1** (duplicate agent keys are not deduplicated by
`ActivationScheduler.activate`) and **D64-OBS-2** (serial vs batched `TickReport` digests differ at
tick 10 because `batch_ids` is digest-covered). Both are held as documented strict `xfail`s; I
confirmed with `--runxfail` that each fails for exactly the stated reason. No `src/` file moved,
no dependency was added, and the manifest is byte-identical to D63 (`mock_restamp`, no re-stamp,
no provider pair).

## Tree audited

| Field | Value |
|---|---|
| Worktree | `/Users/marcinnisio/Repos/socius-engine/.worktrees/d64-testing-depth` (matches `TASKS.md`) |
| Branch | `feature/d64-testing-depth` |
| HEAD (audited) | `72886b0ef1c3c31f171686b999dc99a3080b7375` |
| `main` | `71e0f556b76abac85012597a55e71495368cb48b` (merge-base `71e0f556`, contains main) |
| Worktree status | clean at audit start and end (`git status --porcelain` empty) |
| Diff vs `main` | 27 files: `Makefile` (additive `coverage-ratchet` target), `docs/engineering/AUDIT_ANSWERS.md`, and 25 new files under `tests/` (6 test modules, 2 integration test modules, coverage tooling/baseline, 14 cassette fixtures, 1 golden fixture). No `src/`, `world/`, `benchmarks/`, `pyproject.toml`, `uv.lock`, `tools/`, `automation/`, README, DOCX or contract/register change. |
| Waiver | none |
| Benchmark | neutral — no re-stamp; manifest identical to D63 (`d2281d67…`); `make audit` confirms both bench rows remain stamped at `33ddb0f` with only docs/artefacts changed |

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| Contract/worktree resolution | PASS | `automation/workflow/gate-root.sh --status` → `Gate: D64`, `Lifecycle: feature`, `Branch: feature/d64-testing-depth`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d64-testing-depth`, `HEAD: 72886b0`, `Contains main: yes`, `Clean: yes`. `git rev-list --left-right --count main...HEAD` → `0 1`. |
| Diff scope / forbidden paths | PASS | `git diff --name-status main...HEAD` lists only `M Makefile`, `M docs/engineering/AUDIT_ANSWERS.md`, and `A tests/**` (25 files). `git diff --name-only main -- src world pyproject.toml uv.lock benchmarks/results` is empty. `automation/workflow/check-role-scope.sh implementer` → `check-role-scope: OK (implementer, base=main)` (rc 0). No D68/D69/D67 scope and no new dependency (`hypothesis`/`pytest-cov` already declared in `pyproject.toml`, unchanged). |
| D64-T1 / D1 property tests | PASS | `tests/unit/test_d64_properties_domain.py` and `tests/unit/test_d64_properties_orchestrator.py` import and exercise the six targets: `settlement.py` (INV-SETTLE-1/2, INV-PAY-1, INV-GIVE-1), `character.py` (INV-CHAR-1/2), `day_clock.py` (INV-CLOCK-1/2/3/4a-c, INV-PLAN-1/2), `TickReport.deterministic_digest()` (INV-DIGEST-1..7), `activation.py` (INV-ACT-1..5), `turn_envelope.normalise_action_envelope` (INV-ENV-1..5). All `@settings(derandomize=True, database=None, deadline=None, max_examples=30–100)`; no network/I/O/wall-clock. Full run `1702 passed, 1 xfailed in 8.07s` (only xfail = documented D64-OBS-1). |
| D64-T2 / D2 client cassettes | PASS | `tests/unit/test_d64_client_cassettes.py` drives the real `InferenceClient` via `httpx.MockTransport(replay.handle)` with 14 committed JSON cassettes under `tests/fixtures/d64/cassettes/` (all `base_url` loopback `http://localhost:8080`; loader rejects non-loopback at `:235-238`), injected `RecordingSleep` and deterministic clock (no real sleep/network), strict request/method/body matching and unconsumed/mismatch rejection. Tests cover SSE streaming/tail usage/`finish_reason=length` (`:493`), 503 retry/backoff (`:524`), shared deadline (`:540`), transport-error retry (`:568`), empty-response retry/exhaustion (`:591,:608`), negotiation `json_schema → json_object → none` + grammar (`:631,:645,:657,:669`), canary probes (`:683,:708`), `resolve_model_id` (`:734,:751`), malformed fixtures and strict replay negatives (`:789,:815`). Independent `--count=3` run of the D64 unit files: `183 passed, 3 xfailed in 4.07s`. |
| D64-T3 / D3 coverage ratchet | PASS | `tests/coverage_baseline.json` records the five module baselines (budget `100.0`, serializer `72.68518518518519`, writer `53.23741007194245`, gatekeeper `84.7560975609756`, validators `85.4251012145749`); `tests/coverage_ratchet.py` fails on missing/below-baseline values; `Makefile` adds only the `coverage-ratchet` target + `.PHONY` entry, leaving `test`/`lint`/`typecheck`/`audit` unchanged. Baseline verified against the pre-gate test set by running the 1,641 non-D64 tests with identical `--cov-branch` flags: all five actuals equal the recorded values exactly (`1641 passed`, ratchet PASS). At HEAD `make coverage-ratchet` → all five PASS (gatekeeper now `87.5` from the new model tests; baseline left at recorded pre-gate value). Drop demonstration with writer baseline raised to `99.0` → `writer.py 99.0 53.237... FAIL`, rc 1. Checker/wiring unit tests in `test_d64_coverage_ratchet.py:81,94,107,118,148` pass. |
| D64-T4 / D4 golden fixture + round-trip | PASS | `tests/fixtures/d64/golden_trace_demo.json` pins 11 serial and 11 batched per-tick digests; `tests/integration/test_d64_golden_trace.py:189` reproduces both lists, asserts every tick `COMMIT`, and asserts identical decision rows and command rows (excluding `issued_at`) serial vs batched. `tests/unit/test_d64_schema_roundtrip.py:228,269,322` prove Python + JSON round-trips for `TickReport` with populated `AgentTurnReport`/`TurnDiagnostics`, `AgentTurnReport` flat 18-field compat surface (no nested `diagnostics` key, legacy flat kwargs, `model_copy`), and `AgentDecision` with `SPEAK_TO`/memory proposals, preserving `deterministic_digest()`. |
| D64-T4 / D5 gatekeeper conflict model | PASS | `tests/unit/test_d64_gatekeeper_model.py:292` defines `GatekeeperConflictModel(RuleBasedStateMachine)` against the real `TransactionGatekeeper` + model-matched `FakeWriter` (valid 1/2-action commits, G3/G4 stale versions, stale node CAS, external/wrong-owner lease, replay with stale ctx/lease); invariants INV-GK-1..3 assert no lost writes/audit identity, exact node version history, and known guards only. Focused tests cover all four structured `(guard,node,expected,actual[,holder])` tuples + `describe()` (:808), one REGENERATE retry with fresh ctx (:906), retry cap/raised tuple (:956), REJECT non-retry (:1064), in-turn prior bump (:1010). `tests/integration/test_d64_gatekeeper_model_integration.py` exercises the real `Writer`/Neo4j guard order and asserts tuples, rollback, replay `replayed=True` with unchanged graph_version, and no-lost-writes. Integration+concurrency run: `214 passed, 1 xfailed in 30.79s`; new D64 integration files repeated twice: `2 passed, 1 xfailed` both times (`0.83s`, `0.85s`). |
| D64-T5 / D6 behaviour-neutral + findings | PASS | No `src/`, prompt, world or dependency change; manifest regenerated with `uv run --no-sync python tools/prompt_manifest.py manifest --s2` is byte-identical to `benchmarks/results/external/ab-d63-manifests/new.json` (both sha256 `d2281d675ed23a31de81e041e6d42cece3ea1dacd043f4b9568a11e40399c130`). Both new findings are recorded in `AUDIT_ANSWERS.md` A9 with strict `xfail`s citing the observation ids; independent `--runxfail` reproduces `('a', 'a') != ('a',)` for D64-OBS-1 and the tick-10 digest divergence (`c9f1e6…` vs `e8f65d…`) for D64-OBS-2. The implementer role is forbidden to edit `BACKLOG.md`/`TECH_DEBT.md`, so recording them in A9 is the correct route; registration for architect/cleaner is noted below. |
| D64-T5 / A7 suites, lint, mypy, audit | PASS | From the worktree at HEAD: unit+contract+e2e `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY uv run --no-sync pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider -rx` → `1702 passed, 1 xfailed in 8.07s`; integration+concurrency (documented `/private/tmp/d70-shim` env-only Neo4j shim) → `214 passed, 1 xfailed in 30.79s`; D64 unit files `--count=3` → `183 passed, 3 xfailed in 4.07s`; D64 integration files repeated twice → green with 1 xfail each. `make lint` → `All checks passed!` + `316 files already formatted`; `make typecheck` → `Success: no issues found in 115 source files` + `Success: no issues found in 2 source files`; `make audit` → `audit: 0 fail, 0 warn, 9 info` (both bench rows neutral `only docs/artefacts changed since …`). No digest pin moved; all pinned tests are in the green runs. |
| D64-T5 / A8–A9 answers completeness | PASS | `AUDIT_ANSWERS.md` contains A1–A9 with per-invariant source/test references, commands and outputs, scope boundary result, and explicit tech-debt observations (D64-OBS-1, D64-OBS-2, plus the G6 in-transaction `actual` note). Claims independently reproduced above; no overclaim found. |

## Blockers

None.

## Required remediation for this gate

None. This gate can be accepted and merged by the architect after approval.

## Follow-ups for housekeeping/cleanup (not blockers)

- Register the two documented observations from `AUDIT_ANSWERS.md` A9 in `TECH_DEBT.md`
  (or `BACKLOG.md` where appropriate) so the strict `xfail`s cite a tracked entry:
  **D64-OBS-1** (`ActivationScheduler.activate` duplicate agent keys) and **D64-OBS-2**
  (`TickReport.batch_ids` is digest-covered, making serial vs batched digests differ at tick 10).
  Both require a `src/` / digest-contract decision and re-stamp if changed; neither was or should
  be fixed in this behaviour-neutral gate.
- The README milestone/status row remains architect-owned and was not edited by the auditor.
