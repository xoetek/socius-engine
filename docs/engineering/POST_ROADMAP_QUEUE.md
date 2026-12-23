# External proposals — triage summary (architect + surveyor, 2026-12-21)

**Status: RECORD ONLY. Not a contract, not authorized.** This file was replaced on 2026-12-21
(after four proposal waves from the external agent) with a single summary of what was accepted,
folded, rejected and voided. The authoritative register is `docs/engineering/BACKLOG.md`
(§ "Post-roadmap queue", § "Maintainability / bus-factor track", § "Product-readiness track",
§ "Provider-run efficiency track"); the active contract is `docs/engineering/TASKS.md`.

Four external proposal waves were reviewed and triaged against the tree, each verified by the
architect and rated independently by the read-only `src-surveyor`:

1. **Post-roadmap queue** — D61–D67 (tech-debt, tick plumbing, compression, testing, docs diet) at `6aac9c0`.
2. **Product-readiness track** — P1–P10 (packaging, API facade, conformance kit, local stack,
   observability, security, session lifecycle, provider resilience, reliability, release) at `28bfe73`.
3. **Maintainability / bus-factor track** — M1–M8 (ADRs, contributor surface, cookbooks,
   human-first dev loop, anti-regrowth gates, docs split, release conventions, knowledge redundancy)
   folded at `b0048af`.
4. **Provider-run efficiency track** — V1–V6 (prompt-diff classifier, arm reuse, pre-run base arm,
   parallel matrix workers, measurement budgets, evidence minimums) folded at `9a13adc`/`b4a7976`.

---

## Current queue (all three roadmaps, one gate + cleanup at a time)

Owner umbrella delegation 2026-12-21: D49–D52, D53–D60, D61–D64/D68/D69/D67 + every cleanup.

```text
D49 (in flight) → cleanup-D49 → D70 (provider-run efficiency) → cleanup-D70 → D50 → D51 → D52
→ D53 → D54 → D55 → D56 → D57 → D58 → D59 → D60
→ D61 → D62 → D63 → D64 → D68 → D69 → D67        (D66 = pointer only)
```

Owner decision 2026-12-21 (speed-up): **D70 runs before D50**, so the classifier, matrix workers
and evidence rules speed up D50 and every prompt-affecting gate after it.

---

## Implemented from external proposals (shipped)

| item | origin | where |
|---|---|---|
| **E11** — remove the missing-`INTERACT_WITH`-verb `"USE"` coercion (missing verb → repairable `E_SCHEMA_MISSING_FIELD`, no invented verb) | wave 1, their D62-6 | pulled into **D48** as amendment E11 (`c0c94c2`), shipped `e43bca0` in merge `b61f5b0` (Round 94 PASS) |

Everything else below is queued or refused — nothing else from the proposals has shipped.

## Queued as gates / named riders (parked, nothing authorized yet)

| wave | proposal | destination |
|---|---|---|
| 1 | D61 tech-debt wave + cleanup-inside-the-gate policy + feature-activation evidence policy | **D61** (3rd roadmap, gate 1) |
| 1 | D62 tick plumbing truth (`stage_ms`/`conflicts`/`commit_tx_id`, live `expected_graph_version`/`E_CONTEXT_STALE`, T7 `owner_id`, `"utterance"` alias) | **D62** (gate 2) |
| 1 | D63 module split, structural digest exclusion, comment hygiene, Polish-string externalisation, complexity ceiling, mypy-on-test-helpers | **D63** (gate 3) |
| 1 | D64 property tests, cassette tests for inference transport, coverage ratchet, golden traces, model-based conflict test | **D64** (gate 4) |
| 1 | D67 docs/process diet, ADR-lite, cookbooks, onboarding walkthrough, CONTRIBUTING/SECURITY, generated module map deferred, TD-027 dead-ref check, two stale live-doc lines | **D67** (last) + **D68**/**D69** as gates |
| 1 | D66 leftovers (D35-a, D7, full D4, D10) | pointer only — stay parked |
| 2 | P1 packaging (`py.typed`, LICENSE, extras, wheel/sdist build, **wheel data-path fix**) | **D53 rider** (expanded) |
| 2 | P4 worker-only compose profile, healthchecks, graceful shutdown, `Makefile:55` fix | **D53 rider** (trimmed) |
| 2 | P6a `socius_ro`/`socius_rw` DB split + four docstrings that already claim it exists + decide `run_admin_query` | **D53 rider** |
| 2 | P2 export-surface pin only (SemVer deferred) | **D53** |
| 2 | P3 adapter conformance kit + reference hosts + quickstart | **D53 + D54 + D64** |
| 2 | P5 cost/token accounting | **D56** |
| 2 | P5 structured logs/metrics | **after D63** (structural digest exclusion first) |
| 2 | P8 provider fallback/breaker (record model id digest-visibly; re-record) | **D56** |
| 2 | P6b auth/tenant/identity criteria (as acceptance riders, not a standalone gate) | **D58 / D59** |
| 2 | P9 soak/load/sizing + viewer packaging | own gate after D55/D56 (natural slot after D60) |
| 2 | P10 release engineering + support docs | **D67**; release job after P1 |
| 3 | M4 human-first local loop (`make bootstrap`/`doctor`/`test-fast` no-Docker/`test-full`, `.PHONY` fix, README dev-loop block, optional-harness banner on `WORKFLOW.md` — do not move it) | **D68** (new gate) |
| 3 | M5 static-gate slice (`vulture`/`deptry`/`pip-audit` dev deps + checked-in baselines + CI above-baseline job; pre-commit mypy 3-vs-4 fix; mypy widening after P1) | **D69** (new gate) |
| 3 | M1 ADRs (decision-log subset), M2 `CONTRIBUTING`/`SECURITY` (no CODEOWNERS), M3 three cookbooks, M6 checker only (TD-027 into `audit_repo.py`), M7 release/changelog gated on D54/D55/D62, M8 tick walkthrough + good-first-change list | **D67** / **P10** |
| 4 | V1 prompt-diff classifier (standalone tool; S1 system prompt, capability-conditional hint, action schema, **S2 prompt + schema, repair texts**, fixture hash, context budget, tick/mode) + eligibility helper | **D70** |
| 4 | V4 bounded matrix workers (2–4, separate `NEO4J_DATABASE`, 429/5xx backoff, deterministic sorted assembly, failed/incomplete arms recorded) | **D70** |
| 4 | V6 eligibility rule text + activation counts per feature (zero = negative result) | **D70** + **D61** (reporting already policy) |
| 4 | V3 architect pre-runs the base arm from the branch-base commit during implementer work | **D70** (`WORKFLOW.md` procedure; then standing practice) |
| 4 | V5 measurement budgets (arms, seeds 3–5, ticks, agents, concurrency, retry budget, stop rule; incomplete arm recorded) | declared in **D50** and **D56** contracts |
| 4 | V2 arm reuse by content identity (resolved model name + source-tree + fixture + manifest + harness blob hash, not whole-tree) | **D56** optional rider, only if the scale matrix needs it |

## Rejected (refused)

| wave | refused | why |
|---|---|---|
| 1 | "D61/D62 ride as riders on any D48–D60 gate" | rider rule: named in the contract before the gate opens, never mid-gate |
| 2 | P6b auth/tenant as a standalone gate | pre-empts D58/D59; "one graph per session" contradicts single-world SSoT; no session entity exists yet |
| 2 | P7 retention/pruning and upgrade-rollback as written | `_TurnAudit.turn_key` is the idempotency ledger; Events/traces are replay evidence; migrations are checksum-immutable (no downgrade) |
| 2 | P2 SemVer freeze before D54/D55/D62 | freezes shapes still moving |
| 2 | OTel/Prometheus as core dependencies | extras only; keeps thin core |
| 2 | `CODEOWNERS` / reviewer theatre; numeric readiness scores | one maintainer; no rubric in the tree |
| 3 | M6 wholesale docs move | not docs-only: edits 10 workflow scripts, 19 `.pi` paths, `check-role-scope.sh` allowlists |
| 3 | M5 "comment tickets → commit trailers + `TRACEABILITY.md`" | deletes in-file provenance cited by TECH_DEBT/D63/D64; second index that rots |
| 3 | any comment/ADR pass touching docstrings | `_benchmark_neutral` (`tools/audit_repo.py:297-326`, TD-030) fails `make audit` on an added non-`#` src line |
| 4 | "no provider egress for sandboxed roles" premise | not a tree policy (`prepare-worktree-sandbox.py:245-269`); host-only runs are convention; D47 B2 was proxy TLS flakiness |
| 4 | V2 as written | `make audit` doesn't check external stamps; `external/arms/` gitignored; `.id` is the alias; whole-tree hash breaks on docs-only commits |
| 4 | any change to `deterministic_digest()` inputs; mid-D49 amendment of skip eligibility | `prompt_hash` is already in the digest; eligibility goes to a contract before it opens |

## Voided (stale, already true, or folded away — not "rejected", just doesn't exist)

- **D65** as a gate — folded into D50/D55/D56/D17; only the activation-evidence policy survives in D61.
- **D62-4 `deadline_ms`** and **`on_tick_end`** — already D54.
- **P1 "add classifiers"** (exist at `pyproject.toml:10-17`), **P4 ".env completeness gap"** (already
  complete), **P9 "promote the viewer"** (`socius view --json` exists; `watch_trace.py` tracked and
  documented), **P7 "upgrade rollback"** (no downgrade by design).
- **Stale counts/premises:** "807 tests" → ~1,101 collected; "TASKS ~500 lines" → 313; "632 commits"
  → 645 (572 non-merge); "259 ticket tokens" → 242; "TD-027 in TECH_DEBT" → in `BACKLOG.md`;
  "31 docs md" → 30 tracked; "live/archive indexes missing" → they exist.
- **Wave 4:** the "~4–8 h saved" estimate (pair wall is 20–40 % of gate span); "audit verifies
  external stamps" (it does not); `hardware`/`harness_version`/`fixture_hash` summary fields it
  assumed exist.

## Verified tree facts that shaped the triage (2026-12-21, `main` @ `5a4eb85`)

- `py.typed` and `LICENSE` absent (MIT declared at `pyproject.toml:7`); no extras; classifiers exist.
- A wheel cannot run anything today: `graph/migrations.py:21`, `cli/commands/common.py:25-26`,
  `orchestrator/tick_engine.py:81` resolve repo-relative paths; `pyproject.toml:50` ships only
  `src/socius_engine`.
- Four docstrings assert a `socius_ro`/`socius_rw` split that does not exist
  (`graph/__init__.py:3`, `connection.py:3-5`, `repository.py:1`, `domain/invariants.py:64`).
- `stage_ms={}`, `conflicts={}`, `commit_tx_id=None` hard-coded (`tick_engine.py:374-384`);
  `on_tick_end` never called; `expected_graph_version` never passed (`turn.py:993`) → `E_CONTEXT_STALE`
  dead; `T7_item_claim` sets `owner_key` without `owner_id`.
- `log_level` and `api_cors_origins` have zero consumers; `completion_tokens` absent from
  `domain/`/`telemetry/`; `_Run` never instantiated; `session_id` is a free string.
- `prompt_hash` is per-turn context-text SHA-256 (`context_builder.py:76-86`) and is **inside**
  `deterministic_digest()`; digest exclusion is hand-maintained (`domain/decision.py:339-360`).
- `make audit` checks stamps only on `benchmarks/results/summary.csv` + `ablations/summary.csv`;
  `external/arms/` is gitignored; `dirty` excludes `benchmarks/**`; `model_resolved.id` is the alias.
- `.pi` is a CI dependency (`ci.yml:89-108`); never delete it. `make test` needs Docker
  (`tests/conftest.py:24-30`); no no-Docker unit target. Coverage floor 60 % and ruff-on-tests
  already exist. `.pre-commit-config.yaml` mypy covers 3 packages vs 4 in CI.
- 242 ticket-coded tokens in `src/**/*.py` (34 files; `orchestrator/turn.py` densest at 43).
