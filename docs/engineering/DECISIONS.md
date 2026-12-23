# DECISIONS — gate log and post-ADR decision records

This file records **what was decided and shipped, and when**. It does not restate the design:

- the scope decisions **D1–D12** are in [`ARCHITECTURE.md`](ARCHITECTURE.md) §1.4 (`:58`);
- the architecture decisions **ADR-01 … ADR-10** are in [`ARCHITECTURE.md`](ARCHITECTURE.md) §3.8
  (`:293`).

What lives here instead is (1) a compact **gate log** — one line per shipped gate — and (2) ten
**ADR-lite records** for the load-bearing choices the tree actually shows and that the ADR table
does not spell out (digest exclusion, record-before-obey, driver profiles, role boundaries, …). Each
record is half a page: Context / Decision / Consequences, with real `file:line` anchors.

Sources: [`TASKS.md`](TASKS.md) gate-history index + [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md)
(full gate text), merge dates from `git log main --merges --date=short`.

## 1. Gate log

Most feature gates from D27 onward are followed by a `cleanup-<gate>` merge (docs/register-only,
benchmark-neutral) — one per gate, not listed separately below; D16, D20, D21 and D25 predate the
cleanup pattern, and D23 was closed without a merge (negative result). Round numbers are the
auditor's and are deliberately not contiguous. A **negative result** is recorded as one, never
hidden.

| Round | Gate | Merged | Outcome (one line) |
|---|---|---|---|
| 10 | M4 inference client (API-only) | 2026-10-22 | accepted; HTTP client, capability probe, grammar, mock backend (archive) |
| 13 | M5 turn pipeline, S2 endpoint | 2026-10-22 | accepted (archive) |
| 16 | M6 activation, batching, scale, CI | 2026-10-22 | accepted (archive) |
| 18 | M7 replay, view, 50-tick evidence | 2026-10-22 | accepted (archive) |
| 23 | M8 consistency checker, baselines, matrix | 2026-10-22 | accepted (archive) |
| 25 | M9 submission readiness | 2026-10-22 | accepted (archive) |
| 26 | X1 external provider pilot | 2026-10-23 | delivered post-submission; archived (no merge commit) |
| 30–41 | X2 narrator + repair A/B | 2026-10-23 | accepted; merged `5b49a3e` |
| 44 | D16 decision-envelope normalisation | 2026-10-24 | merged `99ef2b2` — no measured improvement |
| 46 | D20 technical soundness | 2026-10-25 | merged `a4c1d2a` — repair classes classified, degeneracy not improved |
| 48 | D21 prompt-contract clarity | 2026-10-25 | merged `5e1d837` — mechanism confirmed, ambiguity moved |
| 49 | D25 measurement honesty | 2026-10-25 | merged `1bfdbb6` — instruments only; no run ever changed the world |
| 51 | D23 settleable debt | not merged (closed 2026-12-19) | accepted as a **negative result** (A15: merge nothing) |
| 52 | D27 benchmark/test runtime | 2026-12-19 | merged `8610093` — one-row bench 5.2 s, 0 diffs |
| 54 | D28 CI green + notification hygiene | 2026-12-19 | merged `96f0d29` — CI 9/10 (Windows `expand` test) |
| 56–57 | D29 CI Windows green + gate-watch hardening | 2026-12-19 | merged `da80ce7` — 10/10 green |
| 58–59 | D31 Docker socket without the TCP relay | 2026-12-19 | merged `05e2ed8` |
| 60–62 | D32 D31 A8 remediation | 2026-12-19 | merged `fd5535e` — socket assertions + TD-025 |
| 63–66 | D33 workflow ergonomics + Windows `test-workflow.sh` fix | 2026-12-19 | merged `f5dbe87` — conductor sync, offline caches, CI 10/10 |
| 67 | D30 D23 agency capability | 2026-12-19 | merged `65791a0` — coin + T10/T11/T12, handle parity |
| 69 | D34 System 2 reflection identity + honest commit | 2026-12-19 | merged `749f5ee` — S2 identity, replay not counted as committed |
| 71 | D41 decision-contract robustness | 2026-12-19 | merged `e3b646e` — alias/type/wrapper guards; no rate-reduction claim |
| 73 | D36 knowledge isolation + tick correctness | 2026-12-19 | merged `6832a01` — fail-closed renderer, belief provenance, ACL parity |
| 75 | D35 subjective memory | 2026-12-20 | merged `cf39936` — `KNOWS_ABOUT` writes, witness-scoped speech |
| 77 | D38 relationship dynamics + S2 long-term memory | 2026-12-20 | merged `ff357ee` — per-kind S2 dispatch, `T8` hardening |
| 79 | D39 character | 2026-12-20 | merged `692998b` — traits in context, deterministic mood/energy |
| 81 | D37 product-CLI parity, batching, gen-world, bench honesty | 2026-12-20 | merged `9ba5de9` — computed consistency, no inline Cypher |
| 83 | D43 `memory_proposals` refusals turn-fatal | 2026-12-20 | merged `6c1faee` — drop + record invalid proposals |
| 85 | D44 day clock + deterministic daily plans | 2026-12-20 | merged `15a9653` — `DZIEN` line, `T15_create_task` |
| 87 | D45 needs drive behaviour | 2026-12-20 | merged `742cd2f` — social/purpose needs, `needs` activation signal |
| 89 | D46 stimulus loop + ambient world | 2026-12-20 | merged `f992262` — speech stimulates witnesses, ambient beats |
| 91 | D47 narrator-authored plans | 2026-12-21 | merged `4b95ba7` — S2 commits at the tick barrier |
| 94 | D48 typed world effects | 2026-12-21 | merged `b61f5b0` — DROP/USE/PAY_GOLD, delivery guard |
| 96 | D49 movement realism | 2026-12-21 | merged `93a2338` — CONNECTS routes, journey, engine arrival pass |
| 99 | D70 provider-run efficiency (V1/V4/V5/V6/V3) | 2026-12-22 | merged `450f920` — manifest + eligibility, matrix workers, degraded-rate fields |
| 101 | D50 living-simulation evaluation + dialogue quality | 2026-12-22 | merged `8c6950d` — evaluation block, 12-arm matrix; D22 clause negative |
| 104 | D51 improvised acts + declarative task conditions | 2026-12-22 | merged `15078dc` — IMPROVISE event, closed condition DSL, precheck |
| 106 | D52 affordances + intent resolution | 2026-12-22 | merged `735e0f0` — `DOSTĘPNE` block, deterministic intent resolver |
| 108 | D53 embedding API + adapter loading | 2026-12-22 | merged `0869471` — public `api/`, adapter entry points, packaging |
| 111 | D54 recorded ingress + adapter failures + tick budget | 2026-12-22 | merged `042891a` — recorded external ingress, typed failures, `deadline_ms` |
| 113 | D55 interactive driver profile | 2026-12-22 | merged `aa9a805` — host-paced step, repair cap 1, save/rewind |
| 118 | D56 societal scale mode | 2026-12-22 | merged `d02ff11` — off-stage routine, society metrics |
| 120 | D57 clock granularity | 2026-12-22 | merged `617e030` — validated `ticks_per_day`, derived clock |
| 122 | D58 multi-client frontends | 2026-12-22 | merged `644654f` — `DriverLock`, trace cursor view, client bindings |
| 125 | D59 participant mode | 2026-12-22 | merged `d0a4224` — Player through the full validator chain, private speech |
| 127 | D60 world geometry adapter | 2026-12-22 | merged `71ed5ed` — adapter-owned coordinates, core unchanged |
| 129 | D61 tech-debt wave + cleanup-inside-gate policy | 2026-12-22 | merged `5f369ca` — `CleanupAllowance` guard, TD wave, inline-Cypher scan |
| 131 | D71 measurement truth + probe protocol v2 | 2026-12-22 | merged `ae24bef` — `id_leakage`, answerhood v2, honest sample selection |
| 133 | D72 manifest gap closure | 2026-12-22 | merged `1b5bbf9` — `MANIFEST_VERSION` 2, `behaviour_sha256` |
| 135 | D73 identity & naming hygiene | 2026-12-23 | merged `2ebebc0` — degraded down, `id_leakage` worse (**negative naming result**) |
| 138 | D74 question follow-through | 2026-12-23 | merged `6935980` — `answered_lexical@5` 42.7 % → 69.5 % |
| 140 | D75 staggered activation | 2026-12-23 | merged `b538825` — active cap 8, tokens 7.70 M → 3.93 M |
| 142 | D76 S2 short-horizon social updating | 2026-12-23 | merged `32ec76b` — S2 commits 5 → 14; `RELATIONSHIP_DELTA` 0 (negative) |
| 146 | D77 verification probe at protocol v2 | 2026-12-23 | merged `9355b9e` — tokens/tick −41 %, speech `id_leakage` worse |
| 148 | D62 tick plumbing truth + prompt/validator consistency | 2026-12-23 | merged `d3d2440` — real `stage_ms`/`conflicts`/`commit_tx_id`, T7 ownership |
| 151 | D63 contract/telemetry compression + module split | 2026-12-23 | merged `370d191` — 52 files, `TurnDiagnostics` excluded by construction |
| 154 | D64 testing depth | 2026-12-23 | merged `4d82709` — property suites, cassettes, coverage ratchet; 2 xfail findings |
| 156 | D68 human-first local loop | 2026-12-23 | merged `52497df` — `bootstrap`/`doctor`/`test-fast`/`test-full` |
| — | **D67 docs and process diet** | — | **in progress (this gate)** |
| — | D69 anti-regrowth static gates | — | **HELD** — needs PyPI access (owner decision) |

## 2. ADR-lite records

### 1. Digest exclusion: replay state is digested, diagnostics are excluded by construction

- **Status:** accepted — D54 (replay ingress), D57 (`ticks_per_day`), D62 (`stage_ms`/`conflicts`),
  D63 (`TurnDiagnostics`).
- **Context.** `TickReport.deterministic_digest()` is the byte-identity claim for replay. Wall-clock
  fields vary per run; diagnostics (`attempted_action_type`, retries, hashes) are observability and
  change whenever a prompt or provider changes.
- **Decision.** Hash replay state only. Exclude wall clock, `trace_id`, `tick_duration_ms`,
  `stage_ms`, `conflicts`, `commit_tx_id`, `ticks_per_day` and the whole `diagnostics` sub-model as
  one unit (`"agents": {"__all__": {"diagnostics"}}`), so any field added to `TurnDiagnostics` is
  excluded automatically with no hand-maintained nested name list.
- **Consequences.** Diagnostics are free to grow (D63); a new replay-relevant field must be added
  deliberately and moves the pinned digests once, declared in gate evidence. Observability excluded
  from the digest is still recorded in the trace.
- **Anchors:** `src/socius_engine/domain/decision.py:604` (`deterministic_digest`), `:629` (the
  `__all__` exclusion), `src/socius_engine/domain/diagnostics.py:118` (`TurnDiagnostics`).

### 2. Single write path behind a deterministic gatekeeper; static Cypher only

- **Status:** accepted — ARCHITECTURE ADR-02/ADR-08 (D2/D3), enforced since M3, D61 inline-Cypher
  scan.
- **Context.** The graph-corruption vector is an LLM emitting Cypher or mutating state directly.
  Replay and auditability also require one ordered commit point.
- **Decision.** LLMs propose `AgentDecision`/`System2Proposal` JSON; `TransactionGatekeeper` reduces
  a validated decision into `ValidatedAction`s (whitelisted kinds, resolved keys) and `Writer` is
  the only mutating component. One transaction per turn: replay check → graph-version guard → lease
  guard → static template from `TEMPLATE_BY_KIND`. Query text lives in
  `src/socius_engine/graph/cypher/` and is loaded verbatim.
- **Consequences.** No dynamic Cypher, no inline Cypher (pinned by an AST test), and no write outside
  `Writer`; the cost is that every new action needs a static template plus mapping (see
  [`../cookbooks/ADD_AN_ACTION.md`](../cookbooks/ADD_AN_ACTION.md)).
- **Anchors:** `src/socius_engine/orchestrator/gatekeeper.py:476` (`TransactionGatekeeper`), `:494`
  (`commit_turn`); `src/socius_engine/graph/writer.py:122` (`Writer`), `:131` (`commit_turn`), `:154`
  (`_commit`); `src/socius_engine/graph/queries.py:47` (`WRITE_QUERIES`);
  `tests/unit/test_d37_graph_units.py:73` (no inline Cypher).

### 3. Deterministic RNG and a derived clock

- **Status:** accepted — D44 (day clock), D57 (`ticks_per_day`).
- **Context.** Activation order, routine beats and the day planner must be reproducible from the
  session seed without hidden global state; a dual-mode world needs a day length other than 20.
- **Decision.** All ordering randomness comes from `derive_seed(session_seed, tick, agent_id)` (a
  pure function); the day/phase are derived from a validated `ticks_per_day` (`4..240`, multiple of
  4, default 20 ⇒ `PHASE_LENGTH = ticks_per_day // 4`), and `phase_for` is index-safe. `DZIEN`
  render, planner, S2 horizon, ambient cadence and society throughput all follow that one clock.
- **Consequences.** Default-20 digests stay byte-identical; a non-default clock carries
  `ticks_per_day` in the report (digest-excluded) and `rewind` refuses a mismatch. Never seed from
  the wall clock.
- **Anchors:** `src/socius_engine/simulation/rng.py:29` (`derive_seed`),
  `src/socius_engine/domain/day_clock.py:81` (`validate_ticks_per_day`), `:102` (`day_for`), `:112`
  (`phase_for`).

### 4. Record-before-obey: recorded ingress replays without the adapter

- **Status:** accepted — D54 (recorded external ingress), D55 (host-paced ingress).
- **Context.** A live adapter (or a human) injects events that are not reproducible from the seed, so
  a replay that calls the adapter again cannot be byte-identical.
- **Decision.** External rows are recorded as `ExternalEventRecord`s with a deterministic id
  (hash of session, tick, ordinal, payload) and a tick-derived `occurred_at`; replay feeds the
  recorded rows and **never** calls `drain_external_events`. The new report fields
  (`external_events`, `adapter_failures`) are digest-excluded so existing digests are pinned.
- **Consequences.** Replay reproduces the same payload as the live run; adapter failures are typed
  and counted, and a tick budget (`deadline_ms`) bounds the drain instead of hanging.
- **Anchors:** `src/socius_engine/orchestrator/tick_ingress.py:60` (`_ingest_external_rows`),
  `src/socius_engine/orchestrator/tick_engine.py:272` (replay never drains),
  `src/socius_engine/domain/decision.py:560` (`TickReport.external_events`), `:646` (digest
  exclusion).

### 5. Prompt-manifest V6 eligibility: a provider pair is mandatory iff a hash moved

- **Status:** accepted — D70 (V1/V5/V6/V3), D72 (`MANIFEST_VERSION` 2 + `behaviour_sha256`).
- **Context.** Provider runs are scarce and noisy; “the prompt did not change” was an assumption
  rather than a measurement, and a feature might never actually fire.
- **Decision.** `tools/prompt_manifest.py` fingerprints the prompt-affecting surface (S1/S2 prompts,
  structured hints, action/proposal schemas, repair texts, fixture, budgets, mode/ticks, scripted
  mock contexts, and a `behaviour_sha256` over named activation/S2/think-clock knobs).
  `evaluate_eligibility` returns `pair_required` iff a hash moved, the feature has no prior recorded
  activation, it is a measurement gate, or digest/dispatch semantics changed; otherwise the gate is a
  `mock_restamp` with the manifest pair as justification.
- **Consequences.** A behaviour-only change (e.g. D75's activation cap) still requires a pair; a
  manifest-identical change needs none. Zero activation is a negative result, not a pass.
- **Anchors:** `tools/prompt_manifest.py:63` (`MANIFEST_VERSION`), `:691` (`evaluate_eligibility`),
  `:740` (verdict); [`WORKFLOW.md`](WORKFLOW.md):755 (§ V6).

### 6. Driver profiles: interactive defaults differ from the product/CLI profile

- **Status:** accepted — D55 (interactive profile), D58 (multi-client), D75 (cognitive budget).
- **Context.** A human-paced session wants low latency per tick; a benchmark/CLI run wants the
  configured behaviour and the full repair budget.
- **Decision.** The interactive profile is explicit opt-in (`interactive`, default off; default
  `interactive_system2_every=None` puts S2 off the interactive tick barrier; interactive repair cap
  `INTERACTIVE_MAX_ATTEMPTS = 2` vs `MAX_ATTEMPTS = 3`; host-paced `step()` drives one tick at a
  time). The per-tick active cap `cognitive_budget` defaults to 8 for the product (`Settings`) while
  bench ablations keep 10,000.
- **Consequences.** Non-interactive behaviour is unchanged by default; the same engine serves both
  drivers, and profile differences are visible in the trace/report instead of hidden in a CLI flag.
- **Anchors:** `src/socius_engine/config/settings.py:166` (`interactive`), `:157`
  (`cognitive_budget`); `src/socius_engine/api/engine.py:1011` (`step`), `:1427` (`create_engine`);
  `src/socius_engine/orchestrator/turn_constants.py:16` (`INTERACTIVE_MAX_ATTEMPTS`).

### 7. Truth/belief split with evidence-gated promotion

- **Status:** accepted — ARCHITECTURE ADR-05; D35 (belief writes + witness-scoped speech).
- **Context.** An agent can be wrong without corrupting the world. If a model claim became world
  truth directly, one hallucination would poison every agent's context.
- **Decision.** `:Fact` carries `truth` and an `origin` (a model claim defaults to `LLM_CLAIM`);
  agents hold beliefs only through `(:Agent)-[:KNOWS_ABOUT {confidence, source, learned_tick}]->(:Fact)`,
  written by the static `T13_knows_about.cypher` template; only beliefs are rendered into that
  agent's prompt. Promotion to world truth requires System 2 plus evidence keys that resolve to
  existing graph nodes (INV-01 checked by `C01_dangling_refs.cypher`).
- **Consequences.** Containment instead of prevention: contradictions stay reviewable, and the
  invariant set (INV-01..INV-15) plus the C01–C14 checks are the enforcement points.
- **Anchors:** `src/socius_engine/domain/models.py:109` (`Fact`), `:130` (`origin`),
  `src/socius_engine/domain/invariants.py:1` (INV-01..INV-15),
  `src/socius_engine/graph/cypher/write/T13_knows_about.cypher`;
  [`ARCHITECTURE.md`](ARCHITECTURE.md):293 (ADR-05).

### 8. Role boundaries and the worktree conductor

- **Status:** accepted — [`WORKFLOW.md`](WORKFLOW.md) (roles / blackboard / worktree lifecycle).
- **Context.** Multi-agent work on one repo needs a contract that is not edited by the party being
  audited, and evidence bound to the audited commit.
- **Decision.** Four roles with disjoint write scopes (architect, implementer, auditor, cleaner);
  the contract (`TASKS.md`, `BACKLOG.md`) lives on `main`, evidence (`AUDIT_ANSWERS.md`,
  `AUDIT_REPORT.md`, `TECH_DEBT.md`) is written in the active worktree and becomes canonical only
  after merge; the active gate worktree is resolved from `TASKS.md` by the conductor
  (`gate-root.sh`), and one gate runs at a time.
- **Consequences.** No role edits another's file; the human owner is the final authority and no
  other role merges or pushes. The coordination cost is real, so docs-only or typo fixes use the
  shorter loop.
- **Anchors:** [`WORKFLOW.md`](WORKFLOW.md):20 (Roles), :264 (Blackboard files — one writer each),
  `automation/workflow/gate-root.sh`, `automation/workflow/check-role-scope.sh`, `.pi/roles/` prompts.

### 9. Benchmark-neutral cleanup policy (D61)

- **Status:** accepted — D61 (`CleanupAllowance:` header + scope-guard enforcement).
- **Context.** Cleanup gates had to prove they could not move a benchmark number, and a full
  feature-gate re-stamp for a few deleted lines was expensive.
- **Decision.** A cleanup diff is benchmark-neutral when removed symbols are unreferenced, added
  `src/` lines are imports/comments/blank only, test changes are additive, harness changes carry a
  preserving test, and no generated artefact, thesis source or DOCX changed. Inside a feature gate
  the `CleanupAllowance:` header permits **deletions/dedupe/rename only**, no added executable
  lines, **≤ 40 changed lines**, on files the gate already touches — enforced by
  `check-role-scope.sh`; each deletion carries a revert test.
- **Consequences.** A neutral cleanup keeps the benchmark stamp valid and is reported as
  `benchmark-neutral cleanup since …`, not a FAIL; anything that adds behaviour goes to a code gate
  with a normal re-stamp.
- **Anchors:** `tools/audit_repo.py:611` (`_benchmark_neutral`),
  `automation/workflow/check-role-scope.sh`, [`WORKFLOW.md`](WORKFLOW.md):391
  (“Benchmark-neutral cleanup”), :411 (“Cleanup inside a feature gate (D61-D1)”).

### 10. Evidence and activation policy (D61 / D70 V5)

- **Status:** accepted — D61 (activation-evidence sentence), D70 (V5 reporting fields).
- **Context.** “Implemented” was accepted without proof that the feature fired, and a held-out
  per-run quality threshold rewarded hiding failures.
- **Decision.** Every gate states whether its own feature actually fired in the recorded sample, as a
  count; a zero is a **negative result**, stated as such. There is no per-run quality threshold.
  Provider summaries carry `usage`, `incomplete`, `degraded_rate`, `degraded_reasons` and
  `conflict_retry`; single-seed pairs are observability, while the deterministic mechanism tests
  remain the proof. Diagnostics and timings stay digest-neutral.
- **Consequences.** Gates can close honestly on a negative result (D73 id leakage, D76
  `RELATIONSHIP_DELTA`, D61 activation 0); the cost is that every gate must measure and report.
- **Anchors:** [`WORKFLOW.md`](WORKFLOW.md):811 (“Evidence format”), :824-825 (zero is a negative
  result), [`TASKS.md`](TASKS.md):5 (evidence format header), `tools/prompt_manifest.py:691`
  (`--activation-count` feeds eligibility).
