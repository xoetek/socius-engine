# Implementation audit — code vs. plan vs. thesis

Snapshot of the repository as of the current working tree (no commits yet). Scope: does the code match the plan, and does the thesis describe the code truthfully?

**Verdict.** The code that exists is coherent and matches the design, but the repository is at **M0–M2** (contracts, graph layer, retrieval, migration/seed, event queue, activation skeleton, tick skeleton, CLI `db`/`init-world`/`run`). The thesis chapter 4 and the README describe **M2–M8** as if finished. They are not wrong as a *target*, but they are not accurate as a *description* yet.

---

## 1. What exists (verified)

| Area | Status | Evidence |
|---|---|---|
| `domain/` contracts, enums, ontology, predicates, task FSM, errors, IDs | implemented | `src/socius_engine/domain/*` (≈1 300 LOC), 94 tests total |
| `graph/` connection, migrations, seed, repository, retriever, budget, serializer, snapshot, dialect, query templates | implemented (writer partial) | `V001–V007` migrations, `C01–C14` checks, `T1/T2/T5/T9` write templates |
| `orchestrator/` event queue, activation, tick engine | **skeleton** | `tick_engine._turn` returns `WAIT` when no inference, `NotImplementedError` otherwise; activation only handles event-triggered ACTIVE |
| `simulation/` adapter protocol/ABC, `NullAdapter`, seeded RNG | partial | no `ScriptedAdapter`, no procedural world generator |
| `inference/`, `api/`, `adapters/` | **empty packages** | no client, no routes, no Neo4j/llama adapters |
| CLI | partial | `db`, `init-world`, `run`; `gen-world`, `replay`, `conflict-test`, `bench`, `view` missing |
| Tests | unit/integration/contract | no `tests/concurrency/`, no scale suite, no replay e2e |
| CI | minimal | unit only; integration/concurrency commented out |

Positive checks: determinism primitives are in place (`derive_seed`, `rand_key`, sorted agents, event order `(tick, priority, seq)`); the writer uses static templates and a `graph_version` guard; the retriever takes `allowed_visibility` as a bound parameter; migrations record `_Migration` and are idempotent.

## 2. Environment blockers (P0)

1. **No working toolchain here.** No `uv`, no Python ≥ 3.11; `.venv` is Python 3.9 and lacks `testcontainers` → `pytest` fails at collection (`ModuleNotFoundError`). The project declares `requires-python = ">=3.11"`.
2. **CI cannot pass on a clean checkout.** `.github/workflows/ci.yml` runs `uv sync --frozen`, but `uv.lock` is in `.gitignore` (and does not exist). Either commit the lockfile (recommended) or drop `--frozen`.
3. **No commits.** `git log` → "does not have any commits yet"; the whole tree is untracked, so there is no baseline to diff against or to tag as M2.

## 3. Configuration / deployment drift

| Issue | Where | Effect |
|---|---|---|
| `make up` starts `llama-cpp`, and README calls it required | `Makefile`, `README.md` | contradicts D12 and thesis 3.1 ("core is an API client; provider is external") |
| `llama-cpp` mounts `./models` and `./prompts/grammar` that do not exist | `docker-compose.yml` | container crash-loops; `make up` appears to succeed, provider unhealthy |
| `api` depends on `llama-cpp` health and uses `infra/docker/api.Dockerfile` that does not exist | `docker-compose.yml` | `--profile viewer` fails |
| `ui` build context `./ui` missing | `docker-compose.yml` | `--profile viewer` fails |
| System 2 points at the same `:8080` with a different model alias | `.env.example` | one llama.cpp container serves one model; S1/S2 split not operational |
| 3 different context/call budgets | thesis Tab. 3.9 (1 200/3 200, 160 calls), plan B (2 048), code `max_context_tokens=1800`, `Budget.max_tokens=1200`, `cognitive_budget=64` | the thesis cannot be verified against a single source of truth |
| `GraphRepository.session()` and `Writer.session()` are public | graph layer | thesis 4.2 claims "no generic query API"; a caller can still run arbitrary Cypher. Make them private and/or enforce `socius_ro`/`socius_rw` users (plan A §1.1), which compose does not create |
| CLI maintenance code runs Cypher directly (`reset`, count) | `cli/commands/common.py` | audit warns: move to `graph/seed.py` so "only `graph/` speaks Cypher" stays literally true |

## 4. README accuracy

| Claim | Reality |
|---|---|
| CLI: `gen-world`, `replay`, `conflict-test`, `bench`, `view` | not implemented (only `db`, `init-world`, `run`) |
| Core includes gatekeeper, validators, context builder, consistency checker | not present |
| `make up` starts Neo4j + llama.cpp as the requirement | provider is optional per D12; also broken mounts |
| "Full repository map … §4.9" | §4.9 lives in `docs/plan/part4-sim-eval.md`, not in the master plan |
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

## 6. Continuous audit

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
