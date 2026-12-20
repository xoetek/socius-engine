# AUDIT_REPORT

Gate: D43
Commit: 97c32b5073f51885f2054e60ce240dbd4edeb2cf
Verdict: PASS
Ready for merge: yes
Waiver: none

> Round 83 — independent feature audit of gate **D43** (`memory_proposals` refusals are turn-fatal:
> drop+record, truthful schema, telemetry, commit-rejection report, recorded provider pair) on
> `feature/d43-memory-proposals`. Contract read from `main` (`docs/engineering/TASKS.md`: `Gate: D43`,
> `Worktree: .worktrees/d43-memory-proposals`, `Branch: feature/d43-memory-proposals`,
> `Lifecycle: feature`), resolved with `automation/workflow/gate-root.sh --status`. All evidence was
> read and all commands were run in the recorded worktree, never from `main`'s older `AUDIT_REPORT.md`.
> Read-only audit: only this file was written and committed; no `src/**`, `tests/**`, `benchmarks/**`,
> `world/**`, `automation/**`, `tools/**`, `Makefile`, DOCX, `docs/thesis/**`, `TASKS.md`,
> `BACKLOG.md`, `TECH_DEBT.md`, `AUDIT_ANSWERS.md` or `README.md` was edited; nothing was merged,
> pushed or repaired.

---

## 1. Tree audited

| Field | Value |
|---|---|
| Worktree | `.worktrees/d43-memory-proposals` (matches `TASKS.md`; `gate-root.sh --status` rc=0) |
| Branch | `feature/d43-memory-proposals` (matches `TASKS.md`) |
| Audited commit (branch HEAD before this report) | `97c32b5073f51885f2054e60ce240dbd4edeb2cf` (`D43-R1: record provider pair, re-stamped mock summaries and AUDIT_ANSWERS evidence`) |
| Implementation commit | `6d4ac9058c24714d005164bcfd6d58505958753c` (`D43: drop and record invalid memory_proposals, truthful predicate schema, drop telemetry, complete commit-rejection report`) |
| Contract/base (`main`) | `b26151f3111cbd2203e80569bd77ed66a6cb9807` (branch merge base identical; `git merge-base --is-ancestor main HEAD` rc=0) |
| Worktree state | clean (`git status --porcelain` empty) before and after all audit commands |
| Contract header | `Gate: D43`, `Lifecycle: feature` |
| Waiver | none recorded (no waiver anchor in `TASKS.md` for D43) |
| Benchmark stamp | mock summaries `commit=6d4ac905…`, `dirty=False`; external arms recorded at `b26151f` (base) and `6d4ac90` (treatment), both `dirty=False` |

```text
$ automation/workflow/gate-root.sh --status
Gate: D43
Lifecycle: feature
Branch: feature/d43-memory-proposals
Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d43-memory-proposals
HEAD: 97c32b5
Contains main: yes
Clean: yes
Contract: /Users/marcinnisio/Repos/socius-engine/docs/engineering/TASKS.md
Evidence: /Users/marcinnisio/Repos/socius-engine/.worktrees/d43-memory-proposals

$ git diff --name-status main...HEAD
M	benchmarks/results/ablations/summary.csv
M	benchmarks/results/ablations/summary.json
A	benchmarks/results/external/ab-armB-d43-base/summary.json
A	benchmarks/results/external/ab-armB-d43/summary.json
M	benchmarks/results/summary.csv
M	benchmarks/results/summary.json
M	docs/engineering/AUDIT_ANSWERS.md
M	src/socius_engine/domain/actions.py
M	src/socius_engine/domain/decision.py
M	src/socius_engine/orchestrator/gatekeeper.py
M	src/socius_engine/orchestrator/turn.py
M	src/socius_engine/orchestrator/validators.py
M	tests/integration/test_d35_memory.py
M	tests/unit/test_d35_memory.py
A	tests/unit/test_d43_memory_proposals.py
```

---

## 2. Verification by task / evidence item

| Task | Verdict | Evidence (worktree @ `97c32b5`) |
|---|---|---|
| **A1 / D43-T1 — drop, don't fail the turn** | **PASS** | `SemanticValidator.validate` only refuses `TRUTH_FACT` (`orchestrator/validators.py:327-352`); `to_validated_actions` drops every non-`TRUTH_FACT` rejection, records `(index, code)` and still maps valid proposals (`orchestrator/gatekeeper.py:90-125`); `TransactionGatekeeper.commit_turn` collects drops, resets them on conflict regenerate, and returns them on `TurnResult` (`gatekeeper.py:64-70,302-342,347-370`); `TurnRunner` reads the drops and reports them on the success builder (`orchestrator/turn.py:1130-1137,1170-1171`). Tests fail if the drop path is removed: `tests/unit/test_d43_memory_proposals.py:241` (3 params: `FEELS_ABOUT`, unknown target, unknown evidence; asserts `degraded=False`, committed `["move"]`, `dropped_proposals=1`, typed reason, no `knows_about`), `:257` (one valid + one invalid proposal → `["idle","knows_about"]`, drop `(1, E_REF_UNKNOWN_NODE)`), `tests/unit/test_d35_memory.py:164,241` and `tests/integration/test_d35_memory.py:265,334` (real Neo4j: base action/turn commits, bad proposal writes no `KNOWS_ABOUT`, counters 1 and tick commits both agents). |
| **A2 / D43-T1 — `TRUTH_FACT` remains whole-turn fatal** | **PASS** | Schema-level consistency unchanged (`domain/decision.py:254-257`), semantic refusal still present (`validators.py:330-352`), and `to_validated_actions` still raises `TurnRejected(E_TRUTH_FACT_FORBIDDEN)` for `TRUTH_FACT` (`gatekeeper.py:105-109`). Tests: `tests/unit/test_d43_memory_proposals.py:272` (`attempts == 3`, `degraded=True`, `decision is None`, `E_TRUTH_FACT_FORBIDDEN`, no writes), `tests/unit/test_d35_memory.py:177,258` (grammar typed forbidden; schema-bypassed semantic + gatekeeper refusal), `tests/integration/test_d35_memory.py:281` (real Neo4j: degraded, graph version and edges/facts unchanged). |
| **A3 / D43-T2 — schema tells the truth** | **PASS** | `MemoryProposal.predicate` is now `NonEmpty` with a description naming `"KNOWS_ABOUT"` as the only writable predicate and no `Literal`/enum (`domain/actions.py:105-107`). `memory_proposal_rejection` retains the typed `E_PREDICATE_NOT_ALLOWED` check for any other string (`validators.py:71-77`). The `json_object` hint still says `predicate tylko "KNOWS_ABOUT"` (`orchestrator/turn.py:744-746`). Tests: `tests/unit/test_d43_memory_proposals.py:293` asserts `FEELS_ABOUT` and `WHATEVER` both parse, neither `MemoryProposal` nor nested `AgentDecision` validation schema has enum/const, and the description names `KNOWS_ABOUT` but not `FEELS_ABOUT`; `:319` and `test_d35_memory.py:335` pin the hint. |
| **A4 / D43-T3 — telemetry counters + digest neutrality** | **PASS** | `AgentTurnReport` gains `dropped_proposals: int = Field(0, ge=0)` and `dropped_proposal_reasons: dict[str, int]` (`domain/decision.py:171-174`), both in the nested `agents.__all__` digest exclusion set (`domain/decision.py:350-368`). All five report builders pass both fields (`orchestrator/turn.py:869-870,902-903,1085-1086,1123-1124,1170-1171`). Tests: `tests/unit/test_d43_memory_proposals.py:338` asserts the report values, trace (`model_dump(mode="json")`) serialisation, and identical `TickReport.deterministic_digest()` with counters zeroed (the D41 pattern); the digest test fails if the exclusion entries are removed. Recorded-trace/replay/AB digest tests stay green. |
| **A5 / D43-T4 — commit-time rejection report completeness** | **PASS** | The `except TurnRejected` builder now carries `rejected_attempts`, `events_kept`, `events_dropped` and `transport_cause=last_transport_cause` (`orchestrator/turn.py:1096-1128`), with the last transport cause tracked on generation failure (`turn.py:788,826-827`). Test `tests/unit/test_d43_memory_proposals.py:372` drives attempt 1 transport failure (`RetryableError` HTTP 429) then a schema-valid `GIVE` that fails at commit with `E_REF_UNKNOWN_AGENT`; it asserts all four surfaces are populated and that `events_dropped > 0` with no turn written. |
| **A6 / D43-T5 — recorded provider pair** | **PASS** | Own inspection of both tracked summaries and gitignored traces: base `benchmarks/results/external/ab-armB-d43-base/summary.json` — arm `B_d43_base`, commit `b26151f…` (= branch base), `dirty=False`, 80/80 ticks, seed 42, model `deepseek-flash` / `DeepSeek-V4.1-Flash`, `capture_rejections=True`; treatment `…/ab-armB-d43/summary.json` — arm `B_d43`, commit `6d4ac90…` (= implementation commit), `dirty=False`, same 80/42/model/capture. Metrics match `AUDIT_ANSWERS.md`: turns 23→19, degraded 4→0, attempts 48→23, multi-attempt 18→4, schema repairs 16→3. Trace rejection codes: base has `E_PREDICATE_NOT_ALLOWED` 11 and `E_REF_UNKNOWN_NODE` 4 (both drop-eligible) plus `E_TRUTH_FACT_FORBIDDEN` 1 (recovered), `E_SCHEMA_TYPE` 7, `E_VERB_UNSUPPORTED` 2, `E_TRUNCATED` 1, `E_CYPHER_LEAK` 1; treatment has **zero** `E_PREDICATE_NOT_ALLOWED` / `E_REF_UNKNOWN_NODE` rejections, **zero** degraded turns, and `dropped_proposals=3` (`E_REF_UNKNOWN_NODE` ×3); all 4 treatment multi-attempt turns are `E_VERB_UNSUPPORTED` ×3 + `E_TRUNCATED` ×1, not memory-code caused. Multi-attempt 4 ≤ 18. `TRUTH_FACT` refusal remains covered deterministically by A2 tests; none occurred in the treatment arm. Single seed/single provider caveat is stated in `AUDIT_ANSWERS.md`. |
| **A7 / D43-T6 — no regression** | **PASS** | Independently reproduced: `ruff check .` clean, `ruff format --check .` 196 files clean, `mypy --strict` 49 source files clean, unit+contract+e2e `680 passed`, integration+concurrency `112 passed` against real Neo4j 5.26, `make audit` (via `tools/audit_repo.py`) `0 fail, 1 warn, 8 info`; the sole WARN is the documented fresh-worktree DOCX mtime artefact (same script on `main` reports `0 fail, 0 warn, 8 info`). Mock summaries re-stamped at `6d4ac90`, `dirty=False`: independent field-by-field comparison of `main` vs HEAD JSON rows shows **0 non-stamp diffs** across all 30 matrix + 40 ablation rows; only `commit` and `wall_s` changed (CSV likewise). Re-stamp condition is met and stated: the model-visible `MemoryProposal.predicate` JSON-schema description moved in `domain/actions.py:105-107`. |
| **A8 — scope boundary** | **PASS** | Changed paths are exactly the five allowed source files (`domain/actions.py`, `domain/decision.py`, `orchestrator/{validators,gatekeeper,turn}.py`), `tests/**` (`test_d43_memory_proposals.py` new + rewritten D35 unit/integration tests), the two external `ab-armB-d43*/summary.json`, the conditionally allowed mock summary re-stamp under `benchmarks/results/**` (`ImplementerWrite: benchmarks/results`), and `docs/engineering/AUDIT_ANSWERS.md`. No `automation/**`, `world/**`, `benchmarks/harness/**`, `TASKS.md`, `BACKLOG.md`, `README.md`, `TECH_DEBT.md`, CI/config/dependency, thesis or DOCX change. No parked D43-adjacent item (`FEELS_ABOUT`/`OWNS`/`WITNESSED`/`AT_LOCATION` mapping, `assert_fact`, S2 memory paths, attempt policy) was implemented. |
| **A9 — determinism** | **PASS** | `domain/decision.py:363-365` excludes both new diagnostics from the nested digest; `tests/unit/test_d43_memory_proposals.py:338` pins digest neutrality directly; focused run of `tests/e2e/test_determinism.py`, `tests/unit/test_replay_view.py`, `tests/unit/test_ab_external.py`, `tests/unit/test_d41_decision_contract.py` plus D43/D35 tests is `65 passed`; full unit/contract/e2e `680 passed`. |

### Commands run (in `.worktrees/d43-memory-proposals` @ `97c32b5`)

| Command | Output |
|---|---|
| `RUFF_CACHE_DIR=/tmp/d43-audit-ruff .venv/bin/ruff check .` | `All checks passed!` (rc=0) |
| `RUFF_CACHE_DIR=/tmp/d43-audit-ruff .venv/bin/ruff format --check .` | `196 files already formatted` (rc=0) |
| `MYPY_CACHE_DIR=/tmp/d43-audit-mypy .venv/bin/mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference` | `Success: no issues found in 49 source files` (rc=0) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `680 passed in 3.32s` (rc=0) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit/test_d43_memory_proposals.py tests/unit/test_d35_memory.py tests/e2e/test_determinism.py tests/unit/test_replay_view.py tests/unit/test_ab_external.py tests/unit/test_d41_decision_contract.py -o addopts="" -q -p no:cacheprovider` | `65 passed in 0.25s` (rc=0) |
| `PYTHONPATH=/tmp/d41-shim .venv/bin/python -m pytest tests/integration tests/concurrency -o addopts="" -q -p no:cacheprovider` | `112 passed in 14.57s` (rc=0) against real Neo4j 5.26 on loopback 7688 via the out-of-repo shim (no repo file depends on it) |
| `.venv/bin/python tools/audit_repo.py` (worktree) | `audit: 0 fail, 1 warn, 8 info` (rc=0); WARN is only DOCX older-than-sources (checkout mtime); both bench rows `INFO bench stamped 6d4ac905…; only docs/artefacts changed since` |
| `.worktrees/d43-memory-proposals/.venv/bin/python tools/audit_repo.py` run from `main` root | `audit: 0 fail, 0 warn, 8 info` (rc=0), confirming the worktree DOCX WARN is the documented checkout-mtime artefact, not a finding |
| `git diff --name-status main...HEAD` / `git merge-base --is-ancestor main HEAD` | allowed paths only / rc=0 |
| `git -c core.whitespace=cr-at-eol diff --check main...HEAD` | clean (rc=0) |

---

## 3. Non-blocking observations

- **Provider-summary `capabilities` metadata differs between the two arms.** Base records
  `{"json_schema": false, "json_object": true}` and treatment records
  `{"json_schema": true, "json_object": false}`, because `ab_external.py` calls `probe()` once for
  provenance while `InferenceClient` probes again on first `generate` and caches that result. This is
  not a behavioural confounding of this pair: both gitignored traces show the actual turns ran
  `structured_mode="json_schema"` (base 22 executed turns; one `E_STALE_SNAPSHOT` turn has no provider
  mode; treatment 19/19). The comparison remains single-seed/single-provider as stated in
  `AUDIT_ANSWERS.md`; the harness is outside this gate's allowed paths.
- **`E_UNSUPPORTED_KIND` remains unreachable through the pydantic enum** (`MemoryProposalKind` has only
  `BELIEF`/`OBSERVATION`/`TRUTH_FACT`). `TASKS.md` already documented this starting condition; the
  shared rejection helper still returns the typed code and the mapper drops any non-`TRUTH_FACT`
  rejection it returns. Not a blocker and no scope expansion required.
- **Mock CSV line endings.** The regenerated `benchmarks/results/{,ablations/}summary.csv` keep the
  repository's existing CRLF CSV convention (both files are already CRLF on `main`); plain
  `git diff --check` flags CR as trailing whitespace, while
  `git -c core.whitespace=cr-at-eol diff --check main...HEAD` is clean. Deterministic content is
  unchanged apart from `commit`/`wall_s`.
- **DOCX WARN.** Worktree `make audit` shows the documented fresh-checkout DOCX mtime WARN (TD-010);
  running the same auditor on `main` reports `0 fail, 0 warn`. No thesis/DOCX path changed.

---

## 4. Verdict

**PASS.** D43 implements M1–M6 exactly within the gate's scope: drop-eligible `memory_proposals`
entries are skipped, recorded and counted at mapping time while the base action and all valid
proposals commit normally (`degraded=False`); `TRUTH_FACT` remains a whole-turn
`E_TRUTH_FACT_FORBIDDEN` refusal; `MemoryProposal.predicate` is a permissive non-empty string whose
JSON-schema description (and the unchanged `json_object` hint) names `KNOWS_ABOUT` as the only
writable predicate; `dropped_proposals` / `dropped_proposal_reasons` are reported on every builder,
serialised, and digest-neutral; the commit-time `TurnRejected` report now carries
`rejected_attempts`, `events_kept`/`events_dropped` and `transport_cause`; the tracked provider pair
shows zero treatment degraded turns and zero drop-eligible rejections, with drop counters active and
the honest single-seed/single-provider caveat recorded; lint/format/mypy, `680` unit/contract/e2e,
`112` integration/concurrency and `make audit` (`0 fail`) all pass. The worktree is present, clean
and contains current `main`. Ready for the architect to request human merge approval; this verdict is
not a merge command.

## Blockers

None.

## Required remediation for this gate

None.
