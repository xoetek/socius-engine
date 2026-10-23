# AUDIT_REPORT

Gate: X2 — narrator wired, repair measured, 80-tick A/B (X2-T1…T5 close-out)
Commit: 0c55ea649f0fd2a33e062d6b4fe7278c35672028
Verdict: FAIL
Ready for merge: no

> Round 32 (auditor) — independent verification of `AUDIT_ANSWERS.md` rounds 30–33 and of X2-T5.
> Read-only audit: no `src/**`, `tests/**`, `benchmarks/**`, `world/**`, `scripts/**`, `Makefile`,
> DOCX, `TASKS.md` or `BACKLOG.md` were touched. README was deliberately **not** updated because the
> gate did not pass. The historical text below stops at Round 31 and is retained for provenance.
>
> **Which tree was audited.** The implementation is **not on `main`**. It is the clean worktree
> `.worktrees/x2-s2-contract` on branch `feature/x2-s2-contract`, HEAD
> `0c55ea649f0fd2a33e062d6b4fe7278c35672028`, base `a32898a`. `main` advanced to `4df51f5` during this
> audit and **is not an ancestor of the branch**. `TASKS.md` (root) has no `Worktree:`/`Branch:`
> header and the branch's own `TASKS.md` does not contain X2-T5 (`grep -c X2-T5` → 0). The root
> `TASKS.md`/`BACKLOG.md` are uncommitted architect edits. This metadata is part of the FAIL (see §6)
> but did not prevent the code audit: the branch was verified directly.

---

## 1. Commands run (exact)

Run in `.worktrees/x2-s2-contract`; Docker only via the host relay
(`DOCKER_HOST=tcp://localhost:2375 TESTCONTAINERS_HOST_OVERRIDE=localhost`).

| Command | Output |
|---|---|
| `uv run pytest tests/unit tests/contract tests/e2e -o addopts="" -q` | `245 passed in 2.67s` |
| `uv run pytest tests/integration -o addopts="" -q` | `45 passed in 14.46s` |
| `uv run pytest tests/concurrency -o addopts="" -q` | `6 passed in 25.21s` |
| `ruff check .` | `All checks passed!` |
| `ruff format --check .` | `133 files already formatted` |
| `mypy --strict src/socius_engine/{domain,graph,orchestrator,inference}` | `Success: no issues found in 47 source files` |
| `python3 tools/audit_repo.py` | `audit: 0 fail, 0 warn, 8 info` (ANSWERS says 6 info — inaccurate, harmless) |
| `socius replay …/ab-armB-final/trace.jsonl --verify-checksums` | `replay ok 80 ticks (80 COMMIT, 0 degraded), digests verified` |
| `git status --short` (worktree) | clean |
| `git merge-base --is-ancestor main HEAD` | **false** (`main` = `4df51f5`, base = `a32898a`) |

Mechanical gate: **pass**. This FAIL is substantive (acceptance criteria), not a broken test suite.

---

## 2. Evidence by task

| Task | Verdict | Evidence |
|---|---|---|
| **T1** S2 live | **PASS** | `inference/factory.py` per-role factory; `cli/commands/run.py:80-115` constructs `MemorySynthesizer` with `S2_BUDGET` 3 200 and copies counters; `tick_engine.py:201-226` never awaits `maybe_spawn`. `tests/unit/test_provider_roles.py` (3), `test_synthesizer.py` (truth-fact refusal, non-blocking spawn, S2 budget) pass. The final B+S2 trace has `system2_calls=8 skipped=72 committed=8 rejected=0 errors=0`, `system2_last_committed` populated (tick 70: `a3f1c9d2-… kind=REFLECTION summary=Kael wciąż nosi…`), and tick duration B+S2 1 461.3/14 312 ms mean/max vs B 2 078.5/28 565 ms. |
| **T2.1** server-owned identity | **PASS** | `turn.py:83-99`; `tests/unit/test_x2_closeout.py:135` `test_model_supplied_identity_is_overwritten` (bogus `decision_id`, wrong `tick_id`, impostor agent, missing `context_id` → 1 attempt, no rejection, authoritative ids). Mutation: `setdefault` for all six fields → **3 unit failures** including the named test. |
| **T2.2** full action contract | **PASS** | `turn.py` hint; `test_x2_closeout.py:193` asserts all six actions, `tone`/`verb`/`outcome` literals, “bez dodatkowych pól”, `BEGIN_TASK` rule, compactness. Mutation removing `INTERACT_WITH` → **1 failure**. |
| **T2.3** actionable tasks | **PASS** | `context_builder.py:296-317`; `test_in_progress_task_is_not_startable_in_the_prompt` (`startable=no` + rule) and `test_begin_task_on_in_progress_is_rejected_without_a_write` (validator `E_TASK_ILLEGAL_TRANSITION`, `gate.calls == 0`). Mutation forcing `startable=yes` → **1 failure**. |
| **T2.4** readable events | **PASS** | `test_event_line_has_actor_and_target_and_legend` asserts `ZDARZ t=7 kael->barris: "Oddaj dług."` and both `LEGENDA` lines; `context_builder.py:268-296` `_location_line`; 3 location tests (`test_current_location_and_co_located_agents`, `test_location_line_is_deterministic`, `test_unknown_location_is_explicit`) and `test_location_line_does_not_evict_events` (12/12 events kept at 1 200 tokens). Mutations of `->target` and the location line fail 1 and 3 tests respectively. |
| **T2b** rejection diagnostics | **FAIL** | Capture/redaction/bounds pass; `test_trace_round_trips_nested_diagnostics` passes; `socius bench` is wired (`cli/commands/bench.py:140-145,207-208`). **Acceptance breach:** nested diagnostics still change the replay digest — see §3. The historical `E_COMMIT_REJECTED` is honestly reported as unrecoverable (no payload stored, no guess); the rerun has 0 S2 rejections, which is acceptable under T5.3. |
| **T2c** S2 contract | **PASS** | `S2_CONTRACT_HINT` only for `json_object`; `ACTION_PROPOSAL`/`TRUTH_FACT` refused, aliases only; 4 tests. Accepted proposals are now in the trace (`system2_last_committed`), including `RELATIONSHIP_DELTA` at ticks 30/40. |
| **T2d** truncation / dedup | **PASS** | `test_truncated_response_retries_with_a_larger_budget` (budgets 1 600 → 3 200, one `E_TRUNCATED`, no `E_SCHEMA_*`), `test_all_truncated_attempts_record_one_rejection_each_and_no_parse_error`, `test_full_length_dialogue_stays_inside_the_decision_budget` (1 200-char dialogue + rationale, boundary schema failure), `test_payload_source_distinguishes_raw_from_normalised`, `test_validation_rejection_is_marked_normalised`, and the dedup test. Mutations disabling the retry / `normalised` label fail 2/1 tests. |
| **T3** 80-tick A/B | **PARTIAL** | B is 80/80 ticks, 0 degraded, 5 repairs (22.7 %), 1 task closed; A is 17/38 (44.7 %), 16 degraded. Metrics reproduce from the final traces; B beats A; the residual is named in `ab-summary.residual_missing_field` and explained (top-level `rationale`; D16). **But arm A has no command/reset/trace and only the 7-char `4386cac`**, so the “exact command per arm” part is not met. |
| **T4** housekeeping | **PARTIAL** | `summary.csv`/`ablations` stamped `ebbebbff…,False`; `scale.json` stamped at `0c55ea6`; audit says only artefacts changed since; ch. 4/5 updated; DOCX mtime 16:43 > ch5 16:42. No literal one close-out commit (four T5 commits plus the `c0cf5d8` chore) and no README row (README is auditor-owned; see T5.6). |
| **T5.1** accepted S2 proposal | **PARTIAL** | `TickReport.system2_last_committed` (`decision.py:285`), excluded from the digest (`:321`), filled by `synthesizer.py:240`, copied by `tick_engine.py:225`; `test_system2_last_committed_is_not_replay_state`, `test_accepted_proposal_is_recorded_for_the_trace`, `test_cadence_skip_is_not_a_call`, `test_trace_round_trips_nested_diagnostics`. **Gaps:** removing the `tick_engine.py:225` copy leaves **232 unit tests green**, and removing `redact()` from the producer leaves **232 unit tests green** — the producer path and the “redacted” part are untested. |
| **T5.2** required T2 tests | **PASS** | All named tests exist (`test_x2_closeout.py`, `test_context_builder.py`) and fail under the relevant mutations (§5). Co-location line implemented and budget-tested. |
| **T5.3** round-trip / bench / last rejection | **PASS** | `test_trace_round_trips_nested_diagnostics` (excerpt redacted/truncated, byte count of raw, read-back equality); `bench.py` passes `capture_rejections`/`rejection_excerpt_chars`; the historical rejection is reported as not answerable, with no guess. Bench wiring has no test, but the requirement was wiring and the code is present. |
| **T5.4** truncation / payload-source tests | **PASS** | See T2d; all four required behaviours have tests and fail when removed. |
| **T5.5** A/B rerun + provenance | **FAIL** | B and B+S2 are complete 80-tick runs with full 40-char commit `c0cf5d8…`, `dirty=false`, `command`, `ticks_completed=80`, `reset_verified=true`, `trace`, metrics and dialogue. **Arm A is incomplete:** `A_baseline` has only `arm, commit, resampled, note, ticks_completed, metrics`; `commit` is `4386cac` (7 chars), no `dirty`, `command`, `reset_verified` or trace. The residual field is named in `residual_missing_field` (`rationale`) but **not in `error_detail`** (still `"Field required"`), so the required `rejected_attempts (error_detail)` path does not name it. |
| **T5.6** thesis / README / artefacts | **PARTIAL** | Thesis §5.7/Table 5.1 now carries the 80-tick A/B (44.7 → 22.7 %, “not <10 %”, S2 excluded), S2 counters and the caveats; ch. 4 and DOCX updated; artefacts stamped and audit 0/0; full suite green. **Missing:** README X2 row and the stale M5 row (“synthesizer … not wired”, `README.md:37`); one close-out commit (five T5 commits); after the digest fix the A/B traces will need regenerating (§4). |

---

## 3. Hard finding: nested diagnostics still change the replay digest (T2b)

X2-T2b requires “diagnostic fields excluded from `deterministic_digest()`”. The branch excludes only
top-level `system2_*` fields (`domain/decision.py:295-322`); `rejected_attempts` is nested under
`agents[]` (`domain/decision.py:145`) and is **not** excluded. Reproduction on the branch (no repo
change):

```python
from datetime import datetime, UTC
from socius_engine.domain import AgentTurnReport, TickReport, RejectedAttempt
base = dict(session_id="s", tick_id=1, status="COMMIT", rng_seed=42, graph_version_before=0,
            graph_version_after=1, trace_id="t", started_at=datetime.now(UTC),
            finished_at=datetime.now(UTC))
plain = TickReport(**base, agents=(AgentTurnReport(agent_id="kael"),))
noisy = TickReport(**base, agents=(AgentTurnReport(agent_id="kael", rejected_attempts=(
    RejectedAttempt(attempt=1, error_code="E_X", error_detail="boom", payload_sha256="a"*64),)),))
print(plain.deterministic_digest() == noisy.deterministic_digest())
```

Observed: **`False`** (`208021c0…` vs `2b17783f…`). The existing tests only mutate top-level
`system2_*`, so they pass while the requirement is false.

Consequence for the benchmark: the B arm ran with `--capture-rejections`, and its five
`rejected_attempts` are inside the recorded digest. Fixing the exclusion changes
`deterministic_digest` for those ticks, so the current
`ab-armB-final`/`ab-armB-s2-final` traces will no longer replay-verify
(`replay ok … digests verified` today). The A/B must be **regenerated after the digest fix**, not
re-used.

---

## 4. Provenance of the A/B (what is solid, what is not)

Solid: B and B+S2 traces are 80 ticks (0–79), metrics match the traces exactly, both recorded
`c0cf5d8…` (40 chars), `dirty=false`, `reset_verified=true`, the command, the 1 200-token budget and
the trace path; arm A is documented as not re-sampled; the B run predates only the assembler/artefact
commits (no `src/`, `tests/` or run-path changes since `c0cf5d8`). B+S2 has 8 calls / 8 committed /
0 rejected, the committed proposal id/kind/summary in the trace, and no `E_STALE_SNAPSHOT`.

Not solid:
1. **Arm A lacks the required per-arm provenance** (full 40-char commit, `dirty`, `command`,
   `reset_verified`, trace). Its metrics can only be reproduced from the old untracked root trace
   `benchmarks/results/external/ab-armA/demo-42/trace.jsonl`, which the tracked summary does not
   point to and which is not in the worktree.
2. **The residual field is not in `error_detail`.** Both B `E_SCHEMA_MISSING_FIELD` records say
   `"Field required"`; `ab-summary.residual_missing_field` names `rationale`, and the excerpt
   (not truncated, 490/634 chars) shows only `action.rationale` — the inference is correct, but the
   specified evidence path does not carry the field name. Add the field name/`loc` to `error_detail`
   (or record it separately) for the next occurrence.
3. **The digest fix invalidates the current traces** (§3), so T5.5's “rerun after T5.1–T5.4” is not
   satisfied for the final code.

---

## 5. Mutations used to test “fails if removed”

Run against copies of the branch `src/` in `/tmp` with `PYTHONPATH`; the repository was not edited.
Unit test baseline: 232.

| Removed/changed behaviour | Result |
|---|---|
| `tick_engine.py` no longer copies `system2_last_committed` | **232 pass — gap** |
| `redact()` removed from the synthesizer's `last_committed` | **232 pass — gap** |
| synthesizer `last_committed` assignment removed | 1 fail (`test_accepted_proposal_is_recorded_for_the_trace`) |
| location line removed (`core.append(_location_line…)`) | 3 fails (location tests) |
| `INTERACT_WITH` removed from the hint | 1 fail (`test_json_object_hint_is_complete`) |
| `startable=yes` forced | 1 fail (`test_in_progress_task_is_not_startable_in_the_prompt`) |
| `->target` removed from `ZDARZ` | 1 fail (`test_event_line_has_actor_and_target_and_legend`) |
| `finish_reason == "length"` branch disabled | 2 fails (truncation tests) |
| `payload_source="normalised"` removed | 1 fail (`test_validation_rejection_is_marked_normalised`) |
| all six identity fields become `setdefault` | 3 fails (identity/truncation tests) |

The T5.2/T5.4 tests are real. T5.1's producer and redaction are not.

---

## 6. Blockers

1. **T2b digest breach** (§3): nested `rejected_attempts` change the digest. This is a gate
   acceptance criterion, not cleanup; it also invalidates the current A/B trace digests.
2. **T5.1 untested producer/redaction** (§5): the synthesizer→tick_engine→trace path and the
   redaction of `system2_last_committed` can be removed without a test failure.
3. **T5.5 arm A provenance** (§4): no full commit, command, dirty flag, reset verification or trace
   path for the baseline arm; the specified `error_detail` does not name the residual field.
4. **Gate metadata / readiness:** `TASKS.md` has no `Worktree:`/`Branch:` header; the branch does not
   contain `main` (`4df51f5`) and the merge gate would reject it; the branch's `TASKS.md` does not
   contain X2-T5 (the contract exists only as an uncommitted root edit); root `TASKS.md`/`BACKLOG.md`
   are dirty.
5. **T5.6 process:** no literal one close-out commit (four T5 commits — `be04a82`, `ebbebbf`,
   `a1cb312`, `0c55ea6` — plus the `c0cf5d8` chore), and no README X2 row (auditor-owned; to be
   added on a passing re-audit, together with correcting the stale M5 row).

---

## 7. Required remediation for this gate (bounded)

1. **Fix the digest (T2b):** exclude `agents[].rejected_attempts` from `deterministic_digest()`
   (e.g. dump agents with `exclude={"rejected_attempts"}`) and add a test where two reports differ
   **only** in nested diagnostics and hash identically. Then regenerate the A/B and B+S2 traces:
   the current recorded digests include the diagnostics and will not replay-verify after the fix.
2. **Close T5.1:** add a test that drives `TickEngine` with a committing synthesizer and asserts
   `TickReport.system2_last_committed` is populated and appears in the JSONL; add a test that a
   summary containing `Bearer`/`sk-`/`api_key=…` is redacted by the producer (not by hand).
3. **Complete T5.5 arm A provenance:** 40-char `4386cac…`, `dirty`, `command`, `reset_verified`,
   trace path (or an explicit, recorded statement that A is a historical baseline whose trace is
   `benchmarks/results/external/ab-armA/demo-42/trace.jsonl`). Put the residual field name into
   `error_detail` (or a `field` field) so the named evidence path works; keep the `rationale`/D16
   explanation.
4. **Metadata before re-audit:** commit `TASKS.md` + `BACKLOG.md` with `Worktree:`/`Branch:` and
   X2-T5; merge/rebase `main` (`4df51f5`) into `feature/x2-s2-contract` so the merge gate passes;
   sync `.pi`/`scripts` with main. This changes the branch HEAD, so re-audit it.
5. **Then regenerate** `summary.csv`/`ablations`/`scale.json`/`evidence` (the test/code change
   invalidates the stamp), run `make audit` 0/0, `ruff check` **and** `ruff format --check`, mypy and
   all four suites, and make **one close-out commit**. Add the README X2 row (auditor) with the final
   80-tick numbers and the caveats (single seed, not <10 %, S2 outside the A/B, D15 parked), and fix
   the stale M5 row.
6. Do not merge until the re-audit passes. The current `44.7 % → 22.7 %` result is real for
   `c0cf5d8` but is **not final** until the digest fix and the A/B regeneration are done.

---

## 8. Scope check

- No parked feature was implemented: the S2 commit path is `reflect` only, `TRUTH_FACT` stays
  refused, no task creation or world effects; D15/D16/D17 are documentation only.
- The work is confined to X2-T1/T2/T2b/T2c/T2d/T3/T4/T5. The only additions beyond the T5 bullets are
  `bench/ab_external.py` (the A/B assembler explicitly required by T5.5) and the location line
  explicitly required by T5.2. No roadmap expansion.
- The dirty root `TASKS.md`/`BACKLOG.md` and the new workflow files are architect-owned and were not
  edited by this audit.

---

# Historical audit record — code vs. plan vs. thesis (pre-X2)

> The sections below are the pre-X2 audit history (Round 1 … Round 31). They are retained for provenance; only
the gate block above is the current verdict.

Snapshot of the repository at `HEAD 81f347b` (audit re-run on the same tree). Scope: does the code match the plan, and does the thesis describe the code truthfully?

**Verdict.** The code that exists is coherent and matches the design, but the repository is at **M0–M2** (contracts, graph layer, retrieval, migration/seed, event queue, activation skeleton, tick skeleton, CLI `db`/`init-world`/`run`). The thesis chapter 4 and the README describe **M2–M8** as if finished. They are not wrong as a *target*, but they are not accurate as a *description* yet.

---

## 1. What exists (verified)
| Area | Status | Evidence |
|---|---|---|
| `domain/` contracts, enums, ontology, predicates, task FSM, errors, IDs | implemented | `src/socius_engine/domain/*` (≈1 300 LOC), 94 tests total |
| `graph/` connection, migrations, seed, repository, retriever, budget, serializer, snapshot, dialect, query templates | implemented (writer partial) | `V001–V007` migrations, `C01–C14` checks, `T1/T2/T5/T9` write templates |
| `orchestrator/` event queue, activation, tick engine | **skeleton** | `tick_engine._turn` returns `WAIT` when no inference, `NotImplementedError` otherwise; activation only handles event-triggered ACTIVE |
| `orchestrator/` gatekeeper, validators, executor, `conflict_suite` | **code complete, unverified** | 6 race scenarios written, parametrised ×20; no run (Docker/testcontainers unavailable) |
| `simulation/` adapter protocol/ABC, `NullAdapter`, seeded RNG | partial | no `ScriptedAdapter`, no procedural world generator |
| `inference/`, `api/`, `adapters/` | **empty packages** | no client, no routes, no Neo4j/llama adapters |
| CLI | partial | `db`, `init-world`, `run`; `gen-world`, `replay`, `conflict-test`, `bench`, `view` missing |
| Tests | unit/integration/contract | no `tests/concurrency/`, no scale suite, no replay e2e |
| CI | minimal | unit only; integration/concurrency commented out |

Positive checks: determinism primitives are in place (`derive_seed`, `rand_key`, sorted agents, event order `(tick, priority, seq)`); the writer uses static templates and a `graph_version` guard; the retriever takes `allowed_visibility` as a bound parameter; migrations record `_Migration` and are idempotent.

## 2. Environment blockers (P0)

1. **Toolchain verified (not a blocker).** `uv 0.13.5` installs from PyPI and `uv python install 3.11` provides CPython 3.11.17; `uv sync --frozen` succeeds against the committed lockfile, `pytest tests/unit tests/contract tests/e2e` → 100 passed, `ruff check`/`format --check` and `mypy --strict` pass. The repo's `.venv` (3.9) is stale and irrelevant. **Docker is absent**, so integration/concurrency cannot run here — and those tests currently fail earlier than Docker (see Round 2).
2. **CI cannot pass on a clean checkout.** `.github/workflows/ci.yml` runs `uv sync --frozen`, but `uv.lock` is in `.gitignore` (and does not exist). Either commit the lockfile (recommended) or drop `--frozen`.
3. ~~No commits~~ — baseline exists (`81f347b`, amended from `62db1e0`). Amendments rewritten while answering make cited hashes unstable (see Round 2).

## 3. Configuration / deployment drift

| Issue | Where | Effect |
|---|---|---|
| `make up` starts `llama-cpp`, and README calls it required | `Makefile`, `README.md` | contradicts D12 and thesis 3.1 ("core is an API client; provider is external") |
| `llama-cpp` mounts `./models` and `./prompts/grammar` that do not exist | `docker-compose.yml` | container crash-loops; `make up` appears to succeed, provider unhealthy |
| `api` depends on `llama-cpp` health and uses `infra/docker/api.Dockerfile` that does not exist | `docker-compose.yml` | `--profile viewer` fails |
| `ui` build context `./ui` missing | `docker-compose.yml` | `--profile viewer` fails |
| System 2 points at the same `:8080` with a different model alias | `.env.example` | one llama.cpp container serves one model; S1/S2 split not operational |
| 3 different context/call budgets | thesis Tab. 3.9 (1 200/3 200, 160 calls), plan B (2 048), code `max_context_tokens=1800`, `Budget.max_tokens=1200`, `cognitive_budget=64` | the thesis cannot be verified against a single source of truth |
| `GraphRepository.session()` and `Writer.session()` are public (still) | graph layer | thesis 4.2 claims "no generic query API"; a caller can still run arbitrary Cypher. `session()` remains public; DB-role split is a documented deviation, not an enforcement |
| System 2 uses the same `:8080` endpoint as System 1 | `.env.example`, settings | one llama.cpp process serves one model; the S1/S2 split is not operational yet (M4) |
| CLI maintenance code runs Cypher directly (`reset`, count) | `cli/commands/common.py` | audit warns: move to `graph/seed.py` so "only `graph/` speaks Cypher" stays literally true |

## 4. README accuracy

| Claim | Reality |
|---|---|
| CLI: `gen-world`, `replay`, `conflict-test`, `bench`, `view` | not implemented (only `db`, `init-world`, `run`) |
| Core includes gatekeeper, validators, context builder, consistency checker | not present |
| `make up` starts Neo4j + llama.cpp as the requirement | provider is optional per D12; also broken mounts |
| "Full repository map … §4.9" | §4.9 lives in `docs/engineering/architecture/part4-sim-eval.md`, not in the master plan |
| Reference adapter: demo world + procedural 1 000 | only `NullAdapter`; `world/demo_v1.json` seed exists |

## 5. Thesis accuracy (chapter 4 and 5)

| Thesis statement | Status | Action |
|---|---|---|
| 3.1 "system nie zawiera silnika inferencji … klient zewnętrznego dostawcy" | **true** (no engine code) | keep |
| 3.2/3.8 provider profiles (`thesis-local`, hybrid, cloud) | partially: base URLs + `allow_remote` exist; no per-role provider, no capability probe | either implement the probe or describe profiles as planned |
| 4.1 module layout incl. `gatekeeper.py`, `validators.py`, `context_builder.py`, `executor.py`, `synthesizer.py`, `consistency.py`, `inference/*`, `api/*`, `adapters/*` | **false today** | implement before submission or move to design/future work |
| 4.1 "naruszenia zależności wykrywane w testach architektonicznych" | no such test | add import-linter test or delete the claim |
| 4.2 "nie istnieje metoda ogólna przyjmująca dowolny tekst zapytania" | partially (`session()` public) | make sessions private; enforce DB users |
| 4.3 "rdzeń realizuje automat tury z 3.4" | skeleton only (no retrieve/infer/validate/commit per turn) | implement M3–M5 |
| 4.3 "planista … wynik i przyczyna aktywacji w śladzie" | no scoring, no reason field written | implement M6 |
| 4.3 "walidacja jako łańcuch funkcji" | absent | implement M3 |
| 4.4 gatekeeper, leases, outbox, idempotencja | writer has a version guard only; no leases/outbox/ledger | implement M3; do not claim yet |
| 4.5 inference client, batching, provider negotiation | absent | implement M4 |
| 4.6 "zaimplementowano dwa adaptery" + CLI commands | only `NullAdapter`; 3 commands | implement M7 or reword |
| 4.7.7 "sześć scenariuszy × 20" | no `tests/concurrency` (Makefile points to a missing dir) | add suite |
| 5.1 "zaprojektowano i zaimplementowano … bramę transakcyjną, współbieżność, System 2" | design done, implementation not | either finish or rewrite ch. 5 in result-conditional form |
| 5.3 contribution "selektywna aktywacja i partie czynią 1 000 agentów wykonalnymi" | not demonstrated | requires the M6 experiment |

The thesis is internally consistent (requirements → design → verification structure), and the *design* chapters 2–3 are accurate. The risk is concentrated in ch. 4.7–5: they currently read as a completed implementation with measurements to be filled in, while the implementation is at M2.

## 5a. Round 1 verification — answers vs. tree (commit `62db1e0`)

The implementation agent answered `docs/engineering/archive/AUDIT_QUESTIONS.md` in `docs/engineering/AUDIT_ANSWERS.md`. Re-audit at the same tree: `audit` → **0 fail, 10 warn**; `pytest tests/unit tests/contract tests/e2e` → **100 passed**, but on **Python 3.9** (`.venv`), not the declared 3.11, and with integration/concurrency unexecutable (no `testcontainers`/Docker); `ruff`/`mypy` unproven.

| Q | Claim | Verification |
|---|---|---|
| 1 | no uv/3.11; lock missing; CI switched to plain `uv sync` | confirmed; lockfile gap remains (audit now warns `lock`) |
| 2 | 100 tests pass; lint/typecheck unproven | confirmed, but the run is 3.9 and excludes the DB suite |
| 3 | baseline `62db1e0`, one commit per milestone | confirmed |
| 4 | public `session()`; 2 write-path offenders | confirmed (`cli/commands/common.py`, `orchestrator/conflict_suite.py`) |
| 5 | T1/T2/T3/T5/T6/T7/T8/T9 + L1–L3; `NotImplementedError` for promote/retract/create_task/transfer | confirmed (`writer.py:172`) |
| 6 | `_TurnAudit` uniqueness + replay pre-check | code confirmed (`V008`, `writer.py:106-112`); test unexecuted |
| 7 | tick engine not wired; `run` writes nothing | confirmed |
| 8 | single managed tx per turn; validation before tx | code confirmed; no passing DB test |
| 9 | leases, version guards, 3 attempts, 6 scenarios | code confirmed; **0 runs** |
| 10 | budgets unreconciled | confirmed (audit warn) |
| 11 | inference package empty; no engine deps | confirmed |
| 12–16 | provider/grammar/batch/TTFT/remote guard not implemented | confirmed |
| 17 | seed/order/digest exist; replay CLI missing | confirmed |
| 19 | activation = events only | confirmed |
| 21 | contract tests cover `NullAdapter` only | confirmed |
| 22 | CLI: `db`, `init-world`, `run`, `conflict-test`; only `run` works without Docker | confirmed |
| 23 | ro/rw in "`.env`-parsed Settings" | **inaccurate** — `Settings` has no such fields; extra env is ignored |
| 25 | validators produce `E_*`; audit written only on commit | confirmed |
| 26 | ch. 4 partially/not-yet per subsection | accurate |
| 29 | 3 `NotImplementedError` left | confirmed |
| 30 | M3 acceptance not passing | accurate |

**Contradictions / process issues**

- Commit message claims "M0-M3 … gatekeeper + ACID", while M3 is partial and no DB test has run. Do not claim a milestone before its acceptance test passes.
- Switching CI from `--frozen` to `uv sync` cleared the audit FAIL but not the reproducibility gap: still no lockfile and no 3.11 run.
- "100 passed" is a Python 3.9 subset; `requires-python >= 3.11` and the DB suite are untested.

**Still open:** Docker-backed M3/integration suite (now blocked *only* by the absent Docker daemon); budgets (1 200/1 800/64/160); public `session()`; write-path offenders; S2 same endpoint; M4+. Stale line in `AUDIT_ANSWERS.md` Q1 ("CI uses plain `uv sync`") still contradicts CI's `--frozen`.

### Round 2 — PO directives (HEAD `81f347b`)

| Directive | Claim | Verification |
|---|---|---|
| uv.lock + Python 3.11 | uv 0.13.5 / 3.11.17 installed; lock committed; `uv sync --frozen`; 100 passed; 74 lint + 79 type errors fixed | **verified**: installed `uv 0.13.5` from PyPI, `uv python install 3.11` → 3.11.17, `uv sync --frozen` → OK; `pytest` → 100 passed; `ruff check`/`ruff format --check` → clean; `mypy --strict` → clean |
| M3 acceptance | Docker unavailable; README stays "partial" | **confirmed**: the `filterwarnings`/testcontainers blocker is fixed (commit `1c8dd16`, narrow ignore filter). Re-run on 3.11: the suites now fail only with `docker.errors.DockerException … FileNotFoundError` (no Docker socket), i.e. the environment is the sole remaining blocker |
| Q23 DB roles | removed the 4 vars; documented the single-admin deviation | confirmed (`.env.example:7`, `README.md:42`) |
| Commit hygiene | one amended commit `045c957` with `AUDIT_ANSWERS.md` | **stale hash**: `045c957` was amended away; HEAD is `81f347b` (contains `uv.lock`, `AUDIT_ANSWERS.md`, env/README fixes). The answer file still says CI uses plain `uv sync` in Q1, contradicting the actual `--frozen` |
| `make audit` 0 fail | 0 fail, 9 warn | confirmed |

### Round 3 — testcontainers filter (commit `1c8dd16`)

Verified independently: `pyproject.toml` now ignores only the `@wait_container_is_ready` deprecation, `filterwarnings=["error"]` stays otherwise. On Python 3.11, `tests/integration` and `tests/concurrency` no longer abort at fixture setup; they reach the container and fail with `docker.errors.DockerException: Error while fetching server API version … FileNotFoundError` (no Docker daemon). Unit/contract/e2e remain 100 passed; `ruff`, `ruff format --check`, `mypy --strict` clean; `audit` unchanged at 0 fail / 9 warn.

**Verdict on Round 2:** the lockfile/toolchain and Q23 are verified fixed, and the milestone claim is honest ("Docker-gated"). The 3.11 + lint/typecheck claim is reproduced. Two issues remain specific to M3: no Docker here, and the testcontainers/filterwarnings incompatibility that would break the suite on a Docker host too. `session()` public, budgets, write-path offenders, same-endpoint S2 and M4+ remain open.

### Round 4 — M3 acceptance reproduced (commits `5457939`…`dbebc8d`)

Docker Desktop's socket is reachable through the relay (`DOCKER_HOST=tcp://localhost:2375`). Re-ran the acceptance on Python 3.11.17:

```
tests/integration            → 25 passed (10.3 s)
tests/concurrency            → 6 passed (22.7 s; 6 scenarios × 20 internal repeats = 120 runs)
tests/unit+contract+e2e      → 100 passed
ruff check / format --check  → clean (77 files)
mypy --strict                → clean (33 files)
make audit                   → 0 fail, 9 warn, 7 info
```

Verified in code:

- **CAS is increment-then-verify** (`T1/T5/T6/…`: `SET version = version + 1 WITH n WHERE version = $expected_version + 1`), which fixes the lost-update race the plan's literal `WHERE version = $expected` recipe would have allowed. The plan (`A §1.6`) and thesis (`3.5`, `4.4`) were corrected to describe this mechanism; the DOCX was rebuilt.
- Replay/idempotency check runs **before** the `graph_version` guard; `L1` no longer couples lease and version; testcontainers fixture uses `password=`.
- Race assertions are real: exactly-one-winner for move/task/item claims, delta merge produces 0.5 (not 0.4), stale version raises `Conflict`, replay is a no-op.

**M3 is now “done” and verified** (README updated). Remaining open: budgets (1 200/1 800/64/160), public `session()`, direct-driver maintenance Cypher, System 2 sharing `:8080`, M4+ (inference client, context builder, batching, replay CLI, scripted adapter).

### Round 5 — budget resolved; M4 core (commit `e43f456`)

**Budget:** verified single source of truth — `settings.py` 1 200 context / 160 calls / batch 16, `.env.example` identical, thesis 3.7 already matched. Audit budget warning cleared (9 → 8 warn); `part4 §4.9` still had `--cognitive-budget 64` in the example/default, corrected now.

**M4 core present** (`inference/{client,capabilities,grammar,mock}.py`, 8 unit tests): HTTP-only client (no engine/weights), OpenAI-compatible payloads with `response_format.json_schema` or llama.cpp `grammar`, `/v1/models` + `/health` probe, warm-up timing, mock backend. Re-ran: 108 unit/contract/e2e passed, ruff/mypy clean, `audit` 0 fail.

**Gaps against the M4 gate** (README correctly says “partial”, so this is not overclaiming):

1. `max_retries` is stored but **never used** — no retry/backoff on connect errors, 429 or 5xx; no timeout-specific handling.
2. **No streaming**: `warmup_ttft_ms` measures the whole 1-token request, not time-to-first-token; `generate` exposes no TTFT. WN_01 cannot be evidenced from this client yet.
3. `warmup()` claims to “verify structured output” but only checks HTTP 200 — the returned content is never parsed or schema-validated.
4. **Capability probe is heuristic**: `supports_json_schema` is inferred from `/v1/models` returning 200. With both `/v1/models` and `/health` present (llama.cpp), the probe reports `provider=llama_cpp` **and** `supports_json_schema=True`; a canary request or `/props` check is needed.
5. `allow_remote` exists only in settings — **no enforcement**; no `thesis-local` refusal test.
6. No grammar fallback path: capability checks live in `warmup()` only; `generate(grammar=...)` does not consult capabilities, and `grammar: none` + validator fallback is not implemented.
7. `json_schema` and `grammar` can be supplied together; no mutual exclusion.
8. Not wired into `TickEngine` (expected M5).

Tests cover happy-path probe/generate/warmup and grammar hashing; missing: retry/timeout paths, error statuses, both-endpoints probe precedence, grammar-unsupported-at-generate, remote guard.

### Round 6 — M4 gate against `TASKS.md` (commit `6b34787`)

Re-ran on 3.11.17: `tests/unit/test_inference.py` 20 passed; unit/contract/e2e 120 passed; `ruff`/`format` clean; `mypy --strict` now includes `inference`; `audit` 0 fail / 8 warn.

| Task | Verdict | Gap |
|---|---|---|
| T1 retry/timeout | partial | no overall deadline; `ttft_deadline_ms` checked only after the first chunk; `RemoteProtocolError` not retried |
| T2 TTFT | pass | SSE first-chunk measurement; injected-clock test |
| T3 warm-up verify | partial | JSON parse only; schema-invalid `{}` accepted (reproduced) |
| T4 evidence probe | partial | grammar canary returns True for a provider that ignores `grammar` (reproduced); json canary `max_tokens=1` truncates to `{` → False on capable providers (reproduced) |
| T5 `allow_remote` | pass | loopback allowlist + opt-in + tests |
| T6 mode negotiation | partial | no auto-degradation to the next supported mode; raises instead |
| T8 tests/docs | partial | README marked M4 done prematurely; corrected to “partial” |

**Verdict:** M4 is **not done**; two tasks pass, five are partial. `TASKS.md` now records the exact fixes and the reproduced evidence.

### Round 7 — M4 re-audit (commit `e1d1cc4`)

Re-ran: 26 inference tests, 126 unit/contract/e2e, `ruff`/`mypy` (inference included) clean, `audit` 0 fail. T2/T4/T5 now pass; three items remain:

- **T1 partial** — overall deadline and `RemoteProtocolError` exist, but a stall before the first byte is not aborted: `ttft_deadline_ms=100` returned after **302 ms** (deadline checked only when a line arrives).
- **T3 partial** — `validate_decision_json` returns a `ValidationError`, `warmup` only catches raised exceptions, so `warmup(..., validator=validate_decision_json)` **accepts `{}`**. The unit test hides this with a local raising wrapper.
- **T6 fail** — degradation for `json_schema` → grammar sends the **canary grammar** and returns `{"canary":"ok"}` as the decision. Degradation must be `none` (validator/repair), never a dummy constraint.

M4 is still **partial**; README corrected. Details and required tests are in `TASKS.md` Round 7.

### Round 8 — M4 re-audit (commit `4e7ee1a`)

28 inference tests / 128 total pass; ruff/mypy/audit clean. T3 (real validator rejects `{}`), T4 and T6 (degradation to `none`, no canary) verified. **T1 regressed**: the stall fix wraps the whole stream in `wait_for(ttft_deadline)`, so a fast first token followed by a 0.5 s completion is aborted at 0.2 s. TTFT must bound only the wait for the first chunk; the remainder runs under `timeout_ms`/remaining. M4 stays partial with one task open.

### Round 9 — M4 re-audit (commit `2b03f53`)

29 inference tests / 129 total pass; ruff/mypy/audit clean. The slow-tail regression and the body-stall abort are fixed (0.502 s tail succeeds; 0.101 s stall aborts). T3/T4/T5/T6 remain green. One narrow T1 gap: the TTFT budget does not cover the response-header wait — with `ttft_deadline_ms=100`, a server that delays headers by 0.5 s returns after **0.502 s**. Wrap `client.send(...)` in `wait_for`, or state that the deadline starts at headers.

### Round 10 — M4 accepted (commit `344ef09`)

Delayed headers now abort at 0.101 s (was 0.502 s); body stalls at 0.101 s; a fast first token with a 0.5 s tail succeeds in 0.502 s; warm-up rejects `{}` with the real validator; canaries and degradation stay green. 31 inference / 131 total tests, ruff/mypy/audit clean.

**M4 is done.** The active contract is now the **M5 gate** in `TASKS.md` (turn pipeline wiring, context builder/budget, System 2, task lifecycle). `session()` privacy, maintenance Cypher and M6+ remain open.

### Round 11 — M5 re-audit (commit `983f621`)

143 unit/contract/e2e, 32 integration, 6 concurrency pass; ruff/mypy/audit clean. T4/T5 pass. Three gaps: **T1** no dispatch (`ActionExecutor` unused, `TickReport.commands` empty) and uncaught inference errors; **T2** S2 budget not enforced on the real S2 path (synthesizer’s own renderer), `mode` doesn’t select a budget; **T3** no single-flight guard, unretrieved task exceptions, synthetic `WAIT` commit instead of the reflection action, evidence resolution stubbed. README corrected to partial.

### Round 12 — M5 re-audit (commit `f3cf908`)

148 unit/contract/e2e, 34 integration, 6 concurrency pass; ruff/mypy/audit clean. T1 (dispatch, outage degradation, per-agent seed), T2 (S2 budget + builder + leakage filter), T4 and T5 verified. **T3 remains partial**: `_evidence_resolves` is still `bool(keys)` and the model's `evidence_keys` are replaced by the snapshot list, so unresolved evidence can never be rejected; the claimed test does not cover it. Residual: dispatch failure is unhandled and runs before `seal_tick`.

### Round 13 — M5 accepted (commit `5355a39`)

151 unit/contract/e2e, 35 integration, 6 concurrency pass; ruff/mypy/audit clean. Evidence resolution is real (model keys preserved, every key checked against the snapshot, missing → rejected with 0 gatekeeper calls). Dispatch runs after `seal_tick` and a failing adapter is counted (`dispatch_failures`) and marks the tick degraded instead of aborting. **M5 done.** Residual: no retry/outbox for dispatch failures; CI still lacks integration/concurrency/audit jobs (now an M6 task).

### Round 14 — M6 re-audit (commit `17878f0`)

167 unit/contract/e2e, 37 integration, 6 concurrency pass; ruff/mypy/audit clean. CI jobs added (T4, pending a run URL). Three gaps: **T1** `last_think_tick`/`next_think_tick` are never written, so activation silence is always `tick - 0` and the budget saturates (~16 %); the 14.9 % measurement is not evidence of selectivity. **T2** `BatchCoordinator` is not wired into the tick (`batch_ids=()`, partial failures hardcoded 0). **T3** the 1 000 × 100 figure has no CLI/profile or committed script, and the only automated scale test is 40 agents.

### Round 15 — M6 re-audit (commit `6634b19`)

167 unit/contract/e2e, 39 integration, 6 concurrency pass; ruff/mypy/audit clean. T1 (think clock persisted, integration test, ratio below budget), T3 (reproducible `bench/scale.py` + artefact, mock-only caveat explicit) and T4 (CI jobs; run URL pending) verified. **T2 partial**: batching is wired, but `BatchRequest` is created without `json_schema`, so batched turns send no structured-output constraint while serial turns do; the `batched == serial` test uses a mock that ignores the schema. One-line fix + assertion.

### Round 16 — M6 accepted (commit `81d8332`)

Batched requests now carry the decision schema; payload-parity tests compare batched vs serial calls; 169 unit/contract/e2e, 40 integration, 6 concurrency pass; ruff/mypy/audit clean. The clean-clone audit failure (links to untracked thesis archives) was fixed, and a clean `git archive` tree now passes `audit` (verified). CI jobs: owner-reported green; clean-clone simulation matches the runner commands; the run URL remains the only missing piece. **M6 done; M7 opened** (ScriptedAdapter, replay/view, deterministic 50-tick evidence, CLI truth).

### Round 17 — M7 re-audit (commit `6df242b`)

186 unit/contract/e2e, 40 integration, 6 concurrency pass; ruff/mypy/audit clean; CLI drift warnings gone. T1 (ScriptedAdapter + conformance), T2 (replay digest/tamper exit 4), T3 (view), T5 (CLI parity) verified. **T4 partial**: `bench/evidence.py` runs `NullAdapter` with a hand-made event stream, not the reference `ScriptedAdapter`; the 50-tick traces are 49 WAIT + 1 SPEAK, and the later SPEAK target is rejected and repaired to WAIT. The determinism claim holds, but the evidence does not demonstrate the reference world or the action pipeline.

### Round 18 — M7 accepted (commit `2c8f367`)

Evidence rebuilt on `ScriptedAdapter` with a context-aware script: 3 identical 50-tick runs, 24 SPEAK + task lifecycle + MOVE (not 49 WAIT), replay digests verified, 0 violations. 186 unit/contract/e2e, 40 integration, 6 concurrency; ruff/mypy/audit clean. **M7 done; M8 opened** (consistency CLI, baselines/matrix, real-provider TTFT/VRAM or documented blocker, thesis tables). CI run URL still the only missing provenance item.

### Round 22 — M8 re-audit (commit `d7b7dfe`)

192 unit/contract/e2e, 44 integration, 6 concurrency pass; ruff/mypy/audit clean. T1 (consistency CLI + injected corruption) and T2 (baselines through the real context seam, documented hashing embedder) verified; T4 is a documented hardware blocker. **T3/T5 partial**: benchmark summaries are gitignored (thesis cites untracked files) and stamped `commit=a18669f`, which predates the bench code; several thesis sentences still say “miejsce na wyniki”/“zaplanowane”. `.gitignore` now tracks summaries, stale wording fixed, DOCX rebuilt — the agent must rerun the matrix at a clean HEAD and commit the artefacts.

### Round 23 — CI green recorded; benchmark provenance enforced

Owner-confirmed: all GitHub checks green after the push (URL not provided). The audit now verifies that every `benchmarks/results/...` file cited by the thesis is **tracked** and that summaries are stamped with one commit and `dirty=false`. Current tree: `FAIL bench` — `benchmarks/results/summary.csv` is untracked; `WARN bench` — stamped `a18669f`, HEAD is later. M8 stays partial exactly on T3/T5 traceability; T1/T2 pass, T4 is a documented hardware blocker.

### Round 23 — M8 accepted

Benchmark artefacts are tracked and stamped (`bbd474f`, `dirty=False`); the audit rule now accepts an ancestor stamp when `src/tests/bench` are unchanged since it (a run cannot stamp its own results commit). Thesis tables/RQ3 match the artefacts (272.8 s, 109.4 calls/tick, 10.9 % ACTIVE), DOCX rebuilt, no placeholders. T4 is a documented hardware blocker (WN_01/WN_02 unverified). Tests 192/44/6, lint/mypy clean, audit 0 fail. **M8 done; M9 submission gate opened** (claim audit, six figures, carry-forwards, delivery).

### Round 24 — M9 re-audit (commit `27a207d`)

Private sessions, `graph/maintenance.py`, compose cleanup, submission notes and figure removal are done; the audit warnings are 0. One real submission blocker remains: replacing the placeholders introduced **duplicate table numbers in ch. 3 (3.4, 3.5, 3.6 twice)** and out-of-order captions. New audit check `tables` reports 3 FAIL. Tests are green (192/44/6). M9 stays partial until ch. 3 is renumbered, references updated, DOCX/PDF rebuilt and the tag moved.

### Round 25 — M9 accepted (final)

Ch. 3 tables renumbered 3.1–3.13 and the duplicate ontology table removed; the `tables` audit check passes. A manual cross-reference pass caught three stale references introduced by the renumbering (`3.6` visibility → 3.7; `3.8` conflicts → 3.10; ch. 5 hardware → 4.7.2), now fixed, DOCX rebuilt. `audit` 0 fail/0 warn; 192/44/6 tests; ruff/mypy clean. Tag `v1.0-thesis` moved to the corrected commit. The only unverified items are WN_01/WN_02, explicitly blocked by hardware and stated as such.

### Round 29 — prompt fixes re-audit (commits `66bdf7d`…`bfd2d0e`)

Re-ran: 210 unit/contract/e2e, 44 integration, 6 concurrency; ruff/mypy clean; `audit` 0 fail. P0-1 (contract in `json_object`), P0-3 (deadline event wording), P0-4 (`due_in_ticks`, no invented calendar), P1-5 cooldown/duplicate gate, P1-6 option B and P2-7 trace fields are present and tested.

**Regression in P0-2.** `ContextBuilder` now does `sections["ZDARZENIA"] = event_lines`, replacing Event nodes from the retrieved slice, while `TurnRunner.prepare()` calls `build(ctx, agent_key=..., tasks=tasks)` **without `events=`**. Every turn in the 30-tick real run reports `events_kept=0`, `events_dropped=0`: agents receive no prior dialogue or event content at all. The unit tests pass because they inject `events=[...]` directly; there is no integration test asserting that a committed dialogue Event reaches the next turn’s prompt.

Consequence: the monologue loop disappeared partly because the agent no longer sees its own/Barris’s earlier lines, not because recency works. Conversations are stateless across turns, so concessions and deadlines cannot persist.

**30-tick run** (`benchmarks/results/external/run/demo-42/trace.jsonl`): 8 turns, 2 degraded, repair 3/8 (37 %), `E_TASK_ILLEGAL_TRANSITION` 2, `E_UNKNOWN_ACTION` 1, `E_SCHEMA_ENUM` 1, `E_SCHEMA_TYPE` (invalid UUID) 1, one provider failure; TTFT 0.9–6.4 s; context 186–363 tokens. Actions: 4 SPEAK, 3 WAIT, 1 BEGIN_TASK. Conversation is coherent but shallow: Marta starts herbs; Barris offers to settle; Kael asks to agree a date; Marta hits an illegal task transition; Kael repeats a similar request at t20; Barris fails at t24 and speaks generically at t25.

**Required before calling P0-2 done:** merge `:Event` nodes from `ctx` with adapter/queue events, sort by `(-tick, key)`, pass the tick’s events from `TurnRunner`/`TickEngine`, and add an integration test that a committed dialogue appears in the next turn’s `events_kept` and prompt. The trace already exposes the symptom (`events_kept == 0`).

### Round 30 — System 2 / narrator key is dead configuration

Confirmed: `LLM_SYSTEM2_API_KEY` is parsed but never read. The only client constructors are
`cli/commands/run.py:71` and `cli/commands/bench.py:177`, and both build **one** `InferenceClient`
from `llm_base_url` + `llm_model_alias` + `llm_api_key`. No production code reads
`llm_system2_base_url`, `llm_system2_model_alias` or `llm_system2_api_key`; the only other hits are
the `Settings` definition and a test that empty keys become `None`.

`MemorySynthesizer` (the S2/narrator path) is instantiated **only in `tests/unit/test_synthesizer.py`**.
`TickEngine` has no synthesizer parameter and `run.py` never creates one, so a `socius run` executes
System 1 only. This is not merely a wrong credential: the S2 role does not run at all.

Fix: one provider factory (`build_inference(settings, role="s1"|"s2")`) that selects the matching
base URL/model/key; construct `MemorySynthesizer` with the S2 client and attach it to the tick
pipeline (or document S2 as not enabled in this profile). Test: a fake transport asserts the S2
request carries `Authorization: Bearer $LLM_SYSTEM2_API_KEY` and that S1 never sees that key.

### Round 31 — P0-2 accepted; stateful conversation verified

P0-2 is **accepted**. `4386cac` merges slice `:Event` nodes with `recent_events()` (dedupe by key,
newest first), fixes the `WITH DISTINCT` ordering in the Cypher query, and adds the turn-level
integration test. `test_committed_dialogue_reaches_the_next_turn` passes; `events_kept` now rises
1 → 2 → 3 → 4 across the four dialogue turns of the 30-tick run and `events_dropped` is 0.

Verification: 210 unit/contract/e2e, 45 integration, 6 concurrency; ruff/mypy clean; `audit` 0 fail,
0 warn. Bench artefacts regenerated at `4386cac` (dirty=false), thesis tables and DOCX synced.

The conversation is now genuinely stateful: Barris’s “znowu o tym samym?” is followed by Kael
referencing the record and proposing instalments, then Barris proposing a talk after the shift at the
tap. No monologue, no invented calendar. Plot is unresolved (no payment, no `COMPLETE_TASK`), which is
acceptable for 30 ticks but should not be reported as task closure.

Still open, unchanged since rounds 28/30:

- **S2 is dead**: `llm_system2_*` is still read only by `Settings`; `MemorySynthesizer` is still
  instantiated only in tests. A production run is System 1 only.
- **Repair remains high**: 3/6 turns in this run needed a retry (50 %), with two
  `E_UNKNOWN_ACTION` and one `E_TASK_ILLEGAL_TRANSITION`. The sample is too small to claim a rate,
  but it is not the <10 % target.
- **No like-for-like 99-tick run** with the event fix; the thesis “after” claims must stay limited to
  the 30-tick sample.
- Movement is still a one-tick teleport; no adjacency/travel time.

## 6. Continuous audit

The active work contract for the implementing agent is [`TASKS.md`](TASKS.md): per-gate tasks, required tests and the evidence format. This document records the audit verdict; `TASKS.md` records what to do next.

Run `make audit` (or `python3 tools/audit_repo.py`) whenever code or docs change. It is stdlib-only and checks: markdown links, thesis section numbering, DOCX freshness, README milestone claims vs files, CLI commands referenced by the Makefile, missing paths in the Makefile/compose, migration numbering, `.env.example` vs `Settings`, budget consistency, direct driver calls outside `graph/`, CI lockfile, credential patterns, and stub markers. `--strict` also fails on warnings.

**P0 — make the repo buildable and honest (1–2 days)**
1. Install `uv` + Python 3.11, run `uv lock`, commit `uv.lock` (no longer git-ignored), make `pytest` run. **Still open — the only audit FAIL.**
2. First commit (baseline M2). **Open.**
3. ~~Align provider story~~ — done: `make up` = Neo4j, `make up-provider` = llama.cpp (`profiles: ["provider"]`), `api` no longer depends on it; `models/`/`prompts/` documented as user-supplied.
4. ~~README status table, quick start, command list, §4.9 pointer~~ — done.
5. Unimplemented Makefile targets remain (they are now flagged as warnings by the audit, not silent).

**P1 — implement to match ch. 4 (M3–M5)**
6. `ContextBuilder` + validators + gatekeeper (lease, optimistic version, outbox, idempotency ledger) and wire the per-turn COMMIT path.
7. `InferenceClient` (HTTP only), grammar capability probe, batched requests; then the thesis 4.5 becomes true.
8. Concurrency suite (six scenarios × 20) and a replay test; make `make test-race` real.
9. Scripted adapter + `gen-world`, `replay`, `conflict-test`, `view` (TUI) so 4.6 is true.

**P2 — consistency**
10. Single budget table (settings → plan → thesis) and one provider/capability description.
11. `socius_ro`/`socius_rw` DB users or a documented deviation; make `session()` private.
12. Decide whether ch. 4 keeps implementation details for features that land later; until parity, mark the unfinished subsections in the draft (e.g. an internal "status" note that is removed at submission).

## 7. What is already good and should not be churned

- Contracts (`AgentDecision`, action union, memory proposals) are stable, frozen, `extra="forbid"`, and match the plan.
- Truth/visibility model is implemented in schema + queries + serializer, with 14 consistency checks.
- Deterministic order and seeding are designed into the first working code, not retrofitted.
- Write path is already static-template-only; the missing pieces (leases/outbox) have a placed seam in `Writer`.
- Tests are organized by layer and cover the domain/graph core, so regressions will be caught as the orchestrator lands.
