# TASKS — active work contract

This file is the active work contract. The **architect** owns it and the **auditor** verifies it; the implementer must not edit it. If a requirement is wrong or impossible, say so in `docs/engineering/AUDIT_ANSWERS.md` and the architect will reconcile it. Ownership and the full loop are in [`docs/engineering/WORKFLOW.md`](WORKFLOW.md).

**Evidence format for every task:** claim + `file:line` + test name + the command you ran and its output. "Implemented" without a test that fails if the code is removed is not accepted. One commit per gate that contains the whole gate (code, tests, evidence); the README milestone/status row is written by the architect in housekeeping with the gate's merge record (D33-T5). History is in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md); do not append per-round narrative here.

Status: **all required gates through D30 accepted; slide-truth roadmap gate 1 (D34) accepted and merged; D41 accepted and merged; cleanup-D41 merged; D36 accepted and merged; cleanup-D36 merged; D35 accepted and merged; cleanup-D35 merged; D38 accepted and merged; cleanup-D38 merged; D39 accepted and merged; cleanup-D39 merged; D37 accepted and merged; cleanup-D37 merged; D43 accepted and merged; cleanup-D43 merged; D44 accepted and merged; cleanup-D44 merged; D45 accepted and merged; cleanup-D45 merged; D46 accepted and merged; cleanup-D46 merged; D47 active (owner pass 2026-12-20).** D30 (D23 agency capability) merged `65791a0` (Round 67 PASS); cleanup-D30 merged `182d207` (Round 68 PASS, docs-only, benchmark-neutral). **D34** (System 2 reflection identity and honest commit) merged `749f5ee` (Round 69 PASS, audited `56d1250`, branch tip `37e3620`); **cleanup-D34** merged `9d1067c` (Round 70 PASS, docs-only, benchmark-neutral; TD-031 candidate); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D41** (decision-contract robustness: fix the measured degradation classes + a recorded provider pair) merged `e3b646e` (Round 71 PASS, audited `1d7d59d`, branch tip `eb12b23`); **cleanup-D41** merged `06bdf2e` (Round 72 PASS, docs-only, benchmark-neutral; TD-032/TD-033 candidates); **D36** (knowledge isolation and tick correctness) merged `6832a01` (Round 73 PASS, audited `687fa06`, branch tip `9af936d`); **cleanup-D36** merged `a02cc5c` (Round 74 PASS, docs-only, benchmark-neutral; TD-034/TD-035/TD-036 candidates); **D35** (subjective memory: belief/perception write surface + witness-scoped speech) merged `cf39936` (Round 75 PASS, audited `7d7497c`, branch tip `0941dda`); **cleanup-D35** merged `df286de` (Round 76 PASS, docs-only, benchmark-neutral; TD-037 candidate, TD-030/TD-033 refreshed); **D38** (relationship dynamics + System 2 long-term memory) merged `ff357ee` (Round 77 PASS, audited `2272eb5`, branch tip `80c251b`); **cleanup-D38** merged `7c1308e` (Round 78 PASS, docs-only, benchmark-neutral; TD-038/TD-039/TD-040 candidates, TD-031/TD-034/TD-036 refreshed); **D39** (character: traits in context + needs/mood/energy dynamics) merged `692998b` (Round 79 PASS, audited `cfb003c`, branch tip `d14c253`); **cleanup-D39** merged `27da65e` (Round 80 PASS, docs-only, benchmark-neutral; TD-041/TD-042 candidates, TD-005/TD-035 refreshed); **D37** (product-CLI parity, batching, loadable `gen-world`, benchmark honesty, test-gap closure, query parity) merged `9ba5de9` (Round 81 PASS, audited `6fb0c7a`, branch tip `2701c66`); **cleanup-D37** merged `6605b8a` (Round 82 PASS, docs-only, benchmark-neutral; TD-043/TD-044 candidates, TD-017 done); **D43** (`memory_proposals` refusals are turn-fatal — owner decision 2026-12-20: promote; architect decisions M1–M6 below) merged `6c1faee` (Round 83 PASS, audited `97c32b5`, branch tip `b8bae56`); **cleanup-D43** merged `853b878` (Round 84 PASS, docs-only, benchmark-neutral; TD-011 done, TD-045/TD-046 candidates); **D44** (day clock + deterministic daily plans — promotes D1) merged `15a9653` (Round 85 PASS, audited `26b67c5`, branch tip `2b046b7`); **cleanup-D44** merged `9231a06` (Round 86 PASS, docs-only, benchmark-neutral; TD-047/TD-048 candidates); **D45** (needs drive behaviour) merged `742cd2f` (Round 87 PASS, audited `08ff892`, branch tip `dc5aa01`); **cleanup-D45** merged `4c81fdf` (Round 88 PASS, docs-only, benchmark-neutral; TD-049 candidate); **D46** (stimulus loop + ambient world) merged `f992262` (Round 89 PASS, audited `d1476a4`, branch tip `c3b4969`); **cleanup-D46** merged `d4838f3` (Round 90 PASS, docs-only, benchmark-neutral; TD-050/TD-051/TD-052 candidates); **D47** (narrator-authored plans + D11/D15 riders + CI cost-hygiene rider) merged `4b95ba7` (Round 91 PASS, audited `3e48d3d`, branch tip `3e48d3d`); **cleanup-D47** merged `b0fb8d5` (Round 93 PASS, docs-only, benchmark-neutral; Round 92 FAIL was the architect's `main` advance mid-audit, remediated by conductor sync + Round 93); **D48** (typed world effects — autonomy roadmap #5, promotes D3/D18 option 3/D4 slice) merged `b61f5b0` (Round 94 PASS, audited `142f332`, branch tip `e072d48`); **cleanup-D48** merged `5115742` (Round 95 PASS, docs-only, benchmark-neutral; TD-055..TD-057 candidates); **D49** (movement realism — autonomy roadmap #6, promotes D5) merged `93a2338` (Round 96 PASS, audited `b4af883`, branch tip `e24f5de`); **cleanup-D49** merged `7cd1801` (Round 97 PASS, docs-only, benchmark-neutral; TD-058..TD-063 candidates); **D70** (provider-run efficiency — V1 prompt-diff classifier, V4 matrix workers, V5 budgets + degraded-rate reporting, V6 eligibility rule, V3 pre-run procedure, riders R-a/R-b) merged `450f920` (Round 99 PASS, audited `fefbb82`, branch tip `d1dca16`); **cleanup-D70** merged `3764132` (Round 100 PASS, docs-only, benchmark-neutral; TD-009 done, TD-064/TD-065 candidates); **D50** (living-simulation evaluation + dialogue quality — promotes D13/D22/D21-a; riders D17 + degradation target) merged `8c6950d` (Round 101 PASS, audited `686a110`, branch tip `c4fa97c`); **cleanup-D50** merged `84caeb5` (Round 103 PASS after Round 102 FAIL on an unapproved `src/` comment edit + stale audit quote, remediated; TD-066..TD-071 candidates); **D51** (improvised acts + declarative task conditions) merged `15078dc` (Round 104 PASS, audited `9a25311`, branch tip `3137bbe`); **cleanup-D51** merged `08ad95a` (Round 105 PASS, docs-only, benchmark-neutral; TD-055 done, TD-072..TD-075 candidates); **D52** (affordances + intent resolution) merged `735e0f0` (Round 106 PASS, audited `3b350e9`, branch tip `5891b80`); **cleanup-D52** merged `38a8930` (Round 107 PASS, docs-only, benchmark-neutral; TD-076..TD-079 candidates); **the autonomy roadmap is complete** (D44–D52 + D70, each with its cleanup); **D53** (embedding API and adapter loading — with riders P1-expanded packaging, P4-trimmed worker-only compose, P6a DB user split) merged `0869471` (Round 108 PASS, audited `b103bf3`, branch tip `ca6ba66`); **cleanup-D53** is the active cleanup gate — the **integration roadmap** (D53 → D60) is under way. Roadmaps so far: D44 ✅, D45 ✅, D46 ✅, D47 ✅, D48 ✅, D49 ✅, D70 ✅, D50 ✅, D51 ✅, D52 ✅, D53 ✅ (plus cleanups). **Owner direction 2026-12-21:** an **integration roadmap** (external engines, embedding vectors, dual-mode drivers) is recorded in [`BACKLOG.md`](BACKLOG.md) § "Integration roadmap" — ordered gates D53 → D54 → D55 → D56 → D57 → D58 → D59 → D60, **executed after the autonomy roadmap**; nothing in it is authorized until the architect promotes each gate into this file. **Owner decision 2026-12-20:** an **autonomy roadmap** (agents that act on their own, without predefined tasks) is recorded in [`BACKLOG.md`](BACKLOG.md) § "Autonomy roadmap" — ordered gates D44 (day clock + deterministic daily plans, promotes D1) → D45 (needs drive behaviour) → D46 (stimulus loop + ambient world, promotes D36-a/D14) → D47 (narrator-authored plans, promotes D2/D12) → D48 (typed world effects, promotes D3/D18 option 3/D4 slice) → D49 (movement realism, promotes D5) → D50 (living-sim evaluation + dialogue quality, promotes D13/D22/D21-a). **Nothing after D44 is authorized** until the architect promotes each gate into this file. The slide-truth roadmap (D34 → D36 → D35 → D38 → D39 → D37, plus D41) is complete; **the post-roadmap provider check has been executed** (2026-12-20, `B_d37`, clean `main` `81bc09e`, 80/80 ticks, `DeepSeek-V4.1-Flash`, `dirty=False`; artefact `benchmarks/results/external/ab-armB-d37/summary.json` untracked on `main`; numbers and caveats in `BACKLOG.md` § D17; new parked item **D43** for the turn-fatal `memory_proposals` refusals). Post-merge CI on the D30 baseline was run `50533279616` 10/10 green on `aac3206`; post-merge CI for D41 (`e3b646e`), cleanup-D41 (`06bdf2e`) and the D36 opening commits was **green 10/10** (audit, concurrency, integration, lint, shellcheck, typecheck, unit, workflow-scripts macos/ubuntu/windows) — owner-supplied job list on 2026-12-19; the Actions run id was not captured in the architect sandbox. Post-merge CI for D36 (`6832a01`), cleanup-D36 (`a02cc5c`) and the housekeeping commits was also **green** (owner report 2026-12-19: "CI all passed"). Earlier closed gates (M4–M9, X1/X2, D16, D20, D21, D23, D25, D27–D29, D31–D33 and their cleanups) are recorded in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md) and the gate-history index below. Round labels for a feature gate are `D<n>-R1`, `D<n>-R2`, … in `AUDIT_ANSWERS.md`; do not reuse the auditor's `Round N` namespace.

**Owner hold (2026-12-21): LIFTED 2026-12-21** — the owner gave the pass ("Alright, so I am going to sleep and you may start doing your job"); the standing delegation below resumes for **D70 → D50 → D51 → D52 → D53–D60 → D61–D64/D68/D69/D67** (plus each cleanup). Recorded while held (owner decision 2026-12-21, under the standing delegation): the D70 brief carries the V5 degraded-rate/per-reason reporting fields and **riders R-a** (in-turn regenerate on `REGENERATE`-class `Conflict` with a fresh snapshot + one capped retry) and **R-b** (rejection detail: guard/node/expected/actual); the degradation placement names D50 (ceiling on reducible reasons + multi-seed protocol — **no 10 % per-run threshold**: owner dropped that number 2026-12-21), D51 (unmet-condition visibility), D52 (affordances gate closure) and D62 (deep `conflicts` truth).

**Owner standing delegation (2026-12-19):** the owner granted the architect standing permission to close the remaining slide-truth roadmap gates (D35 → D38 → D39 → D37, plus each gate's cleanup) autonomously — record the human merge approval citing this delegation, merge/push after `merge-gate --require-human-approval`, and when opening a new roadmap gate choose the architect's recommended option. **Stop and wait for the owner** on anything unexpected: an auditor FAIL/PARTIAL that needs a scope change, a `BLOCKED` handoff needing a waiver/defer/revert, a merge conflict, a gate outside the recorded roadmap, a new owner decision not covered by the recorded recommended options, or a missing-evidence situation.

**Owner direction (2026-12-20, recorded — not started):** the **action-channel split** (world-state typed effects vs shared-observation improv events vs private beliefs vs engine-internal state) and two new roadmap gates — **D51** (improvised acts + declarative task conditions) and **D52** (affordances + intent resolution) — are recorded in [`BACKLOG.md`](BACKLOG.md) § "Autonomy roadmap" (with the routing rule and open questions). Nothing is authorized or started.

**Owner hold (2026-12-20): LIFTED 2026-12-20** — the owner gave the pass ("Ok, you may now continue") and the delegation below resumes for D47–D52.

**Owner standing delegation — autonomy roadmap (2026-12-20):** the owner granted the architect the same standing permission for the **autonomy roadmap** (D44 → D45 → D46 → D47 → D48 → D49 → D50, plus each gate's cleanup): run the full cycle autonomously — record the human merge approval citing this delegation, merge/push after `merge-gate --require-human-approval`, and when opening a new roadmap gate choose the architect's recommended option recorded in `BACKLOG.md` § "Autonomy roadmap". **Stop and wait for the owner** on anything unexpected: an auditor FAIL/PARTIAL needing a scope change, a `BLOCKED` handoff needing a waiver/defer/revert, a merge conflict, a gate outside the recorded autonomy roadmap, a new owner decision not covered by the recorded defaults, or a missing-evidence situation.

**Owner standing delegation — all roadmaps (2026-12-21):** the owner granted the architect standing
permission to run **all three recorded roadmaps** autonomously to completion — the remainder of the
**autonomy roadmap** (D49 → D50 → D51 → D52), the **integration roadmap** (D53 → D54 → D55 → D56 →
D57 → D58 → D59 → D60), and the **post-roadmap + maintainability queue** (D61 → D62 → D63 → D64 →
D68 → D69 → D67; D66 is a pointer), **plus each gate's cleanup**. For every gate: promote it into
this file with the architect's recommended option recorded in [`BACKLOG.md`](BACKLOG.md) (and for
D51/D52 answer the recorded open questions with the architect's recommended default, recorded
explicitly in the gate's decisions at promotion), run implementer → auditor → remediation via the
conductor, record the human merge approval citing this delegation, run
`merge-gate.sh --require-human-approval`, merge/push `main`, do the contract housekeeping, open the
cleanup worktree and the next gate. **Stop and wait for the owner** on anything unexpected: an
auditor FAIL/PARTIAL needing a scope change, a `BLOCKED` handoff needing a waiver/defer/revert, a
merge conflict, a new owner decision not covered by the recorded defaults, or missing evidence.
The three roadmaps execute strictly in order; nothing outside them is authorized.

**Post-roadmap provider check (owner decision 2026-12-19, reaffirmed):** when **D37 and cleanup-D37** close, the next action is **one quick provider run** — a fresh recorded pair on a clean tree (`deepseek-flash`, 80 ticks, seed 42, resolved model id captured, `dirty=false`), an observability check of the gates just shipped, **not** a gate claim (single seed, single provider). Record the pair in `BACKLOG.md` § D17 and in the D37 merge record; do **not** close the roadmap without it.

---

## Slide-truth roadmap (owner decision, 2026-12-19 — top priority)

The owner asked that the claims made on the project slides ("czym ma być / po co / jak działa") become
**true in the tree**, not just designed. The 2026-12-19 source survey ([`SRC_SURVEY.md`](SRC_SURVEY.md))
identified the gaps and they are split into six ordered gates. **One gate is active at a time**; each
feature gate is followed by its cleanup gate; nothing after the active gate is authorized until the
architect promotes it into this file. Briefs for the queued gates live in
[`BACKLOG.md`](BACKLOG.md) § "Slide-truth roadmap".

| Order | Gate | Slide claim it makes true | Brief |
|---|---|---|---|
| 1 | **D34** (merged `749f5ee`; cleanup-D34 merged `9d1067c`) | Slajd 3.5 — System 2 asynchronously tidies memory | S2's commit is real and honestly counted (was a silent no-op: turn-id collision with S1) |
| 2 | **D36** (merged `6832a01`; cleanup-D36 merged `a02cc5c`) | Slajd 2.3 — agent knows only what it saw/heard; Slajd 3.1 — only stimulated agents wake (reworded per D42/B-a: stimulated agents wake first; a silence ceiling guarantees liveness) | knowledge-isolation correctness (fail-closed renderer, belief provenance, `LOCATION` scope, S2 ACL parity) + activation/stimulus correctness |
| 3 | **D35** (merged `cf39936`; cleanup-D35 merged `df286de`) | Slajd 1.3 — subjective memory: facts vs beliefs, mistakes, lies, gossip | belief write surface (`memory_proposals` → `KNOWS_ABOUT`), `evidence_event_id` as graph key, witness-scoped `SPEAK_TO`, explicit `assert_fact` refusal |
| 4 | **D38** (merged `ff357ee`; cleanup-D38 merged `7c1308e`) | Slajd 3.5 — System 2 updates long-term relations; Slajd 1.2 — relations matter | S2 kind dispatch (`RELATIONSHIP_DELTA` → `change_relation`), `T8` hardening, explicit refusals for `TASK_CREATION`/`GLOBAL_EVENT`, relations rendered in the S1 prompt |
| 5 | **D39** (merged `692998b`; cleanup-D39 merged `27da65e`) | Slajd 1.2 — personalities, needs, relations drive decisions | `traits` in the agent context + deterministic per-tick mood/energy dynamics through a static template with a real `mood_delta` |
| 6 | **D37** (merged `9ba5de9`; cleanup-D37 merged `6605b8a`) | Slajd 2.4 — computational scalability | product-CLI batching parity (`--batch-size`, `--scenario`), loadable `gen-world` (alias dump + adapter honours the fixture), honest `bench` (consistency computed, agents from fixture, harness in the dirty stamp), D25 label fix, CLI/unit test gaps, query parity for `repository`/`writer` |


**Owner decision (2026-12-19):** **D41** (decision-contract robustness — fix the measured degradation classes from the
2026-12-19 probe, with a fresh recorded provider pair) ran **before** the six roadmap gates below; D41 (`e3b646e`) and
cleanup-D41 (`06bdf2e`) are closed and archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). The roadmap
continues in the recorded order (D36 → D35 → D38 → D39 → D37); D41 follow-ups and one slide-wording decision are parked in
[`BACKLOG.md`](BACKLOG.md) (§ D41-a, § D42).
**Known wording exception (not code):** the slide's "Event Sourcing" is not what the tree does — it
records an event log plus deterministic replay from the recorded trace, and state is a mutable
versioned graph, not a fold of events. Recommended: reword the slide to "dziennik zdarzeń +
deterministyczny replay". Optional **D40** in `BACKLOG.md` if proper event sourcing is ever wanted.

---




---

Gate: D53
Worktree: .worktrees/chore-d53
Branch: chore/d53
Contract root: main (this file and BACKLOG.md)
Evidence root: .worktrees/chore-d53 (CLEANUP_ANSWERS.md, TECH_DEBT.md, AUDIT_REPORT.md)
Lifecycle: cleanup
ImplementerWrite: —
Merge commit: 0869471
Closed: 2026-12-22 — D53 accepted and merged (Round 108 PASS); cleanup-D53 now open
Baseline: main `0869471` (D53 merged; cleanup-D52 `38a8930` merged; D54 is the next gate after cleanup-D53; integration roadmap continues D54 → D60; post-roadmap queue D61–D64/D68/D69/D67 recorded in `BACKLOG.md` — not authorized)

---

---

---

# D53 (active) — Embedding API and adapter loading (integration roadmap #1)

**Owner direction (2026-12-21):** the engine is a world kernel with vectors — a host must be able to
attach without editing `src/`. **Owner decision (recommended default, answered here):** API shape —
**both** Python library entry points and `--adapter module:Class`. **Named riders (before the gate
opens):** **P1-expanded packaging + wheel data-path fix**, **P4-trimmed worker-only compose
profile**, **P6a `socius_ro`/`socius_rw` DB user split**.

**Decisions (architect):**

- **D1 — public embedding API in `socius_engine/api/`** (no longer an empty package): documented,
  pin-able entry points (`__all__`): construct the engine from settings / fixture / an adapter
  instance, drive the loop tick by tick (`run_tick`), read `TickReport`s and dispatched
  `WorldCommand`s, and register/inspect an adapter. Existing CLI/digest behaviour stays identical —
  the API is a facade over the existing `TickEngine`/`GraphRepository`/`Writer`/adapter seam, not a
  second engine.
- **D2 — adapter loading + protocol handshake.** Adapter resolution order: explicit
  `--adapter module:Class` (and the API equivalent) → entry-point group
  `socius_engine.adapters` → built-in `scripted`/`null`. A **protocol version constant**
  (`ADAPTER_PROTOCOL_VERSION` in `simulation/adapter.py`) + the existing `AdapterCapabilities`
  handshake; an adapter declaring a different protocol version is refused with a clear typed error
  (CLI non-zero exit naming expected vs actual); an unknown/import-failing/incorrect class path is
  a clear error, never a silent fallback. `--adapter` accepts `module:Class` without editing `src/`.
- **D3 — reference host loop + parity.** A documented reference host loop (in `api/` + a docstring
  example) drives N ticks through the API with the scripted adapter; a test proves the mock trace
  digest for the same seed/ticks equals the `socius run` result (and existing CLI tests stay
  green). This is the acceptance for "a host can embed the kernel without editing `src/`".
- **R1 — P1-expanded packaging.** `py.typed`, `LICENSE` (MIT, matching `pyproject.toml:7`), project
  URLs, a documented extras set (core stays thin — no new runtime dependency), and a wheel + sdist
  build; **wheel data-path fix**: `migrations/` and `world/demo_v1.json` must resolve from an
  installed wheel (`importlib.resources` and/or hatch include) — the repo-relative sites are
  `graph/migrations.py:21`, `cli/commands/common.py:25-26`, `orchestrator/tick_engine.py:81`; keep
  existing classifiers and the dev group; `py.typed` means **`mypy --strict` is widened to the
  whole `socius_engine` package** (currently four packages, `pyproject.toml:67`) — fix rather than
  hide; a clean-venv smoke test installs the wheel and runs a mock quickstart to a committed tick.
- **R2 — P4-trimmed worker-only compose.** `docker compose --profile app` brings up the worker
  path only (no server, no built-in UI), with healthchecks and graceful shutdown; fix
  `Makefile:55` (`ui/` target); `.env.example` completeness is a regression guard, not a fix.
- **R3 — P6a DB user split.** Provision `socius_ro` (read) and `socius_rw` (write) users
  (compose init / documented provisioning); `GraphRepository` runs as `socius_ro`, the writer as
  `socius_rw`; fix the four docstrings that already claim the split (`graph/__init__.py:3`,
  `graph/connection.py:3-5`, `graph/repository.py:1`, `domain/invariants.py:64`); decide the fate
  of `run_admin_query`: **keep it as the one documented admin (rw) path** used by
  migrations/maintenance; a test proves the ro user cannot write (and rw can).
- **Eligibility (V6) — no provider pair.** No prompt/schema change: the V1 manifest pair must be
  **identical** (`hashes_equal: true` → `mock_restamp`); no digest/dispatch change. Mock summaries
  re-stamped at the implementation commit (src changed), manifest pair recorded as the reason no
  provider pair was run.

## Where this gate starts (read from the tree 2026-12-22, `main` @ `38a8930`)

- `simulation/adapter.py:1-6,196-233` — the environment adapter protocol (`drain_external_events`,
  `get_observations`, `apply_actions`, `on_tick_end`, `get_world_snapshot`, `AdapterCapabilities`);
  `tick_engine.py:220-221` — `run()` is a for-loop over public `run_tick()`.
- `run.py:145-148` hardcodes `adapter in {"scripted", "null"}`; `pyproject.toml` has no entry
  points, no `py.typed`, no `LICENSE`, no URLs (`pyproject.toml:7` MIT declared); `api/` is empty.
- Repo-relative data paths: `graph/migrations.py:21`, `cli/commands/common.py:25-26`,
  `orchestrator/tick_engine.py:81`; packaging ships only `src/socius_engine` (`pyproject.toml:50`).
- DB session code: `graph/connection.py`, `graph/repository.py`, `graph/writer.py`; the four
  docstrings claiming `socius_ro`/`socius_rw`; `run_admin_query` in `graph/connection.py`.
- `docker-compose.yml`, `Makefile:55` (`ui/` target), `.env.example`; `tests/contract/
  test_adapter_contract.py` is the adapter seed (P3 stays parked for after D54).

## D53-T1. Public `api/` package + reference host loop (D1, D3)

`api` exports (construct engine, drive `run_tick`, read reports/commands, adapter registration),
documented; reference loop + parity test (mock digest equals `socius run`); existing CLI unchanged.

## D53-T2. Adapter loading + protocol handshake (D2)

`--adapter module:Class` + API equivalent; entry-point group `socius_engine.adapters`; resolution
order; `ADAPTER_PROTOCOL_VERSION` + capabilities handshake with a typed refusal on mismatch;
unknown/broken adapter path → clear error; unit + integration tests (a test-defined adapter class
loads by path and runs a tick; mismatched version refused).

## D53-T3. Packaging rider P1 (R1)

`py.typed`, `LICENSE`, URLs, extras, wheel + sdist build; wheel data-path fix (`importlib.resources`
/ include) for migrations + fixture; mypy strict widened to the whole package; clean-venv wheel
quickstart test (mock).

## D53-T4. Compose rider P4 (R2) + DB user split rider P6a (R3)

Worker-only `--profile app` with healthchecks + graceful shutdown; `Makefile:55` fix; `.env.example`
completeness guard; `socius_ro`/`socius_rw` provisioning + wiring + the four docstrings +
`run_admin_query` decision; ro-cannot-write / rw-can test.

## D53-T5. Evidence and regression

V1 manifest pair (`hashes_equal: true` → `mock_restamp`); mock re-stamp at the implementation
commit; lint/format/`mypy --strict`; unit/contract/e2e; integration/concurrency; `make audit` 0 fail.

## Evidence format for this gate

`docs/engineering/AUDIT_ANSWERS.md` answers **A1–A10**: **A1** `api/` exports + reference host loop +
mock-digest parity with `socius run`; **A2** adapter loading (`--adapter module:Class`, entry-point
group, resolution order) + protocol version handshake + typed refusal tests; **A3** existing
CLI/digest behaviour unchanged; **A4** R1 packaging (files, extras, wheel+sdist built, wheel data
paths resolved via importlib/resources, clean-venv quickstart, mypy strict widest scope result);
**A5** R2 compose profile (worker-only, healthchecks, shutdown, `Makefile:55`, `.env.example`);
**A6** R3 DB split (`socius_ro`/`socius_rw` provisioning + wiring, four docstrings, `run_admin_query`
decision, ro-cannot-write test); **A7** manifest pair + eligibility (`mock_restamp`) + mock re-stamp
at the implementation commit; **A8** honest reading (what this gate does and does not prove; any
negative result); **A9** no regression (lint/format/mypy, unit/contract/e2e, integration/concurrency,
`make audit` 0 fail); **A10** scope boundary (only `ImplementerWrite` areas + necessary companion
edits disclosed; no `TASKS.md`, `BACKLOG.md`, `README.md`, `docs/thesis/**`, DOCX edit; no
prompt/schema/world-behaviour change; no D54+ feature — no ingress record, no failure semantics,
no tick budget).

**BLOCKED clause.** `BLOCKED` only for external causes: the provider unreachable after the harness
retries, or a policy block (a file outside `ImplementerWrite`). Record the exact command, trace
excerpt and commit; do not edit generated artefacts or weaken a check.

## Out of scope

D54 (recorded ingress, adapter failures, tick budget); D55 (interactive profile, latency probe);
D56 (scale mode, society metrics, provider scale probe); D57 (clock granularity); D58/D59
(multi-client, participant); D60 (geometry); a built-in UI or server; P3 conformance kit (after
D54); P5/P8 (D56); SemVer freeze; new prompt/schema/world behaviour; a second engine.

## Definition of done

A1–A10 hold; an external host constructs the engine, drives ticks, reads reports/commands and loads
its own adapter by `module:Class` or entry point without editing `src/`; protocol version mismatch
is refused clearly; the reference loop reproduces the `socius run` mock digest; `py.typed` +
`LICENSE` + wheel/sdist + wheel data paths + widened mypy strict; worker-only compose profile with
healthchecks; `socius_ro`/`socius_rw` split wired and test-pinned with the four docstrings truthful;
manifest pair shows no prompt change and the mock summaries are re-stamped; `make audit` 0 fail; the
auditor's PASS is the only thing that closes D53.

---

## D53 acceptance and merge record (architect, Round 108)

**Auditor verdict.** `AUDIT_REPORT.md` Round 108 (`Gate: D53`), audited commit
`b103bf317b16e0e10b5a4125a379dd3a1a34d486`, branch tip
`ca6ba66902b9af82c1bc0d79e482e3f7bd7fc318` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Blockers: none`, `Required remediation: none`. First-pass
PASS.

**What shipped.** Embedding API + adapter loading (integration roadmap #1) and its three named
riders:
- **D1 `api/`** — documented `__all__` surface (engine construction, `run_tick`, reports/commands/
  world commands, adapter registration/inspection, protocol types); `api/engine.py` wires the same
  `TickEngine`/`GraphRepository`/`Writer`/gatekeeper/turn pipeline/adapter seam as `socius run`;
  `run_reference_host_loop`; integration parity test: 11-tick API trace `recorded_digest` == CLI.
- **D2 adapter loading** — `--adapter module:Class` + `socius_engine.adapters` entry-point group +
  built-ins; resolution order explicit → registered → entry point → built-ins (no silent
  fallback); `ADAPTER_PROTOCOL_VERSION = "1.0"`, `AdapterCapabilities.protocol_version`, typed
  `AdapterProtocolVersionMismatch(expected, actual)`; CLI exits non-zero on unknown/mismatched.
- **D3 parity** — plugin adapter class defined outside `src/` loads by path and runs through both
  API and CLI; existing CLI/digest behaviour unchanged.
- **R1 (P1-expanded)** — `LICENSE` (MIT), `src/socius_engine/py.typed`, project URLs, `dev` extra
  (core deps unchanged), wheel force-includes `migrations/` + `world/demo_v1.json`, sdist source/
  data only, `graph/resources.py` (`importlib.resources` + checkout fallback) used at the four
  repo-relative sites, `mypy --strict` widened to the whole package (87 files clean); integration
  test builds wheel+sdist offline, installs the wheel into a clean venv and runs a mock quickstart
  to committed ticks.
- **R2 (P4-trimmed)** — `docker-compose.yml` `worker` service under `profiles: ["app"]` (depends on
  healthy neo4j, role credentials, isolated venv, atomic ready-file healthcheck,
  `stop_grace_period: 15s`, no server/UI); `api/worker.py` ready-file + SIGTERM/SIGINT; `Makefile:55`
  `viewer` → `tools/watch_trace.py`; `.env.example` complete (regression test).
- **R3 (P6a)** — `graph/provisioning.py` idempotently provisions `socius_ro`/`socius_rw` (role grants
  attempted, gracefully skipped on Community), `open_role_connections` wires repository→ro
  (`READ_ACCESS`) and writer→rw; four docstrings truthful; `run_admin_query` kept as the one
  documented admin path; integration test proves ro cannot write / rw can, and `GraphRepository`
  refuses writes even on a write driver.
- **V6 evidence** — manifest pair byte-identical (`4cac7b21…`, `hashes_equal: true`, `pair_required:
  false` → `mock_restamp`, no provider pair); mock summaries re-stamped at `0b1a2f6` (only
  `commit`/`wall_s` changed vs `main`). **Disclosed limitation:** Neo4j 5.26 Community does not
  support `GRANT ROLE`; there the ro guarantee is distinct credentials + `READ_ACCESS` session mode
  (test-pinned), with role grants on Enterprise only.

**Checks (auditor round, clean tree).** ruff/format clean (241 files); `mypy --strict` clean (87
files); unit/contract/e2e **1172 passed**; real-Neo4j integration **169 passed**, concurrency **6
passed**; manifest + eligibility replayed identical; `docker compose --profile app config` rc=0
(only `neo4j` + `worker`); worker SIGTERM smoke → clean exit, ready-file removed; `make audit` 0
fail / 1 documented DOCX-mtime WARN / 9 info; scope OK.

**Merge environment note.** D53 changes `pyproject.toml`/`uv.lock`; `main`'s pre-existing `.venv`
needed a one-time re-sync that resolves the build backend (`hatchling`) — in the sandbox the
bundled `.runtime/cache` satisfies it with `UV_OFFLINE=1 make audit` (`0 fail, 0 warn, 9 info`);
after that sync bare `make audit` → `0 fail, 0 warn, 9 info`. No source change involved.

**Human approval.** `approvals.mjs merge-approve` record `M-mxyfn49q-fe74`, `--by human`, note:
standing owner delegation 2026-12-21 (all three roadmaps + each cleanup); D53 Round 108 PASS.
`merge-gate.sh --require-human-approval feature/d53-embedding-api` → `OK`.

**Merge record (no post-merge audit).** Merge commit `0869471fcc82a43059fe331b06fa3419305e05da`
(`--no-ff` of `feature/d53-embedding-api` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d53-embedding-api^{tree}
2252334c8f48f205a34e124d526af037716f144e  (merge tree == branch tree)
2252334c8f48f205a34e124d526af037716f144e
$ git diff --name-only b103bf3..0869471
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `db9a756..0869471`.

**Post-merge.** `.worktrees/d53-embedding-api` removed; branch
`feature/d53-embedding-api` deleted; `.worktrees/chore-d53` (branch `chore/d53`) created;
**cleanup-D53 opened**.

---

## Gate history index

Full text (D49/cleanup-D49, D48/cleanup-D48, D47/cleanup-D47, D46/cleanup-D46, D45/cleanup-D45, D44/cleanup-D44, D43/cleanup-D43, D37/cleanup-D37, D39/cleanup-D39, D38/cleanup-D38, D35/cleanup-D35, D36/cleanup-D36, D41/cleanup-D41, D34/cleanup-D34, D30/cleanup-D30, D33/cleanup-D33, D32/cleanup-D32, D31/cleanup-D31, D29/cleanup-D29,
D28/cleanup-D28, D27/cleanup-D27, D23, D25, D21, D20, D16, the X2/X1 gates, M9–M4) is in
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
| D30 D23 agency capability (payment channel + settlement + handle parity) | Round 67 | accepted; merged `65791a0` — coin + `T10`/`T11`/`T12`, `i:`/`t:` handle parity, one prompt clause, mock re-stamp; **no claim the model pays**; pre-existing D25 generator-string test failure excluded | archive |
| cleanup-D30 | Round 68 | accepted; merged `182d207` — docs-only (TD-030 candidate), benchmark-neutral | archive |
| D34 System 2 reflection identity and honest commit | Round 69 | accepted; merged `749f5ee` — S2 identity (`:s2:`) + lease split, replay not counted as committed, digest S2-independent, mock re-stamp 0 behavioural diff | archive |
| cleanup-D34 | Round 70 | accepted; merged `9d1067c` — docs-only (TD-031 candidate), benchmark-neutral | archive |
| D41 decision-contract robustness | Round 71 | accepted; merged `e3b646e` — alias rename, unambiguous type inference, wrapper unwrap, `tone` coercion, `E_VERB_UNSUPPORTED` guard, provider pair `B_d41_base`/`B_d41`; **no rate-reduction claim** (sample emitted none of the three classes) | archive |
| cleanup-D41 | Round 72 | accepted; merged `06bdf2e` — docs-only (TD-032/TD-033 candidates), benchmark-neutral | archive |
| D36 knowledge isolation and tick correctness | Round 73 | accepted; merged `6832a01` — fail-closed renderer, belief provenance, `LOCATION` scope, S2 ACL parity, fail-closed signal read, real activation state + stimulus to prompt | archive |
| cleanup-D36 | Round 74 | accepted; merged `a02cc5c` — docs-only (TD-034/TD-035/TD-036 candidates), benchmark-neutral | archive |
| D35 subjective memory (belief writes + witness-scoped speech) | Round 75 | accepted; merged `cf39936` — `memory_proposals` → `KNOWS_ABOUT` write, graph-key evidence ids, `PARTICIPATED_IN` witnesses + tightened Event gate, `assert_fact` typed refusal | archive |
| cleanup-D35 | Round 76 | accepted; merged `df286de` — docs-only (TD-037 candidate, TD-030/TD-033 refreshed), benchmark-neutral | archive |
| D38 relationship dynamics + S2 long-term memory | Round 77 | accepted; merged `ff357ee` — per-kind S2 dispatch (no collapse), `RELATIONSHIP_DELTA` → `change_relation` with target/delta guards, explicit refusals, `T8` hardening, outgoing `trust=`/`aff=` in the prompt, S1 never writes `KNOWS` | archive |
| cleanup-D38 | Round 78 | accepted; merged `7c1308e` — docs-only (TD-038/TD-039/TD-040 candidates; TD-031/TD-034/TD-036 refreshed), benchmark-neutral | archive |
| D39 character (traits in context + deterministic mood/energy dynamics) | Round 79 | accepted; merged `692998b` — `traits=` in the AGENT line, pure `character_tick` model, `T14_character_tick.cypher` under version guard, per-tick gatekeeper update for all agents, `mood_delta` live in activation | archive |
| cleanup-D39 | Round 80 | accepted; merged `27da65e` — docs-only (TD-041/TD-042 candidates; TD-005/TD-035 refreshed), benchmark-neutral | archive |
| D37 product-CLI parity, batching, gen-world, bench honesty, D25 label, query parity | Round 81 | accepted; merged `9ba5de9` — `--batch-size` wired, `scale` scenario, loadable `gen-world`, computed `consistency_ok`, D25 generator label fixed (unit suite fully green), CLI smoke tests, no inline Cypher in repository/writer | archive |
| cleanup-D37 | Round 82 | accepted; merged `6605b8a` — docs-only (TD-043/TD-044 candidates; TD-017 done), benchmark-neutral | archive |
| D43 `memory_proposals` refusals turn-fatal | Round 83 | accepted; merged `6c1faee` — drop+record invalid proposals, truthful `predicate` schema, digest-neutral drop telemetry, commit-rejection report, provider pair (base 4 degraded/18 multi → treatment 0/4) | archive |
| cleanup-D43 | Round 84 | accepted; merged `853b878` — docs-only (TD-011 done, TD-045/TD-046 candidates), benchmark-neutral | archive |
| D44 day clock + deterministic daily plans (autonomy roadmap #1, promotes D1) | Round 85 | accepted; merged `15a9653` — `DZIEN` line, deterministic 0–1 daily plan, `T15_create_task` write, day-boundary planner; provider pair: turns 25→32, degraded 6→1, tasks begun 2→9, completed 2→4 | archive |
| cleanup-D44 | Round 86 | accepted; merged `9231a06` — docs-only (TD-047/TD-048 candidates), benchmark-neutral | archive |
| D45 needs drive behaviour (autonomy roadmap #2) | Round 87 | accepted; merged `742cd2f` — `social`/`purpose` needs (pure model, `T14` write, AGENT render, `"needs"` activation signal); provider pair: turns 26→28, degraded 1→0, speech 11→13, completions 3→2 | archive |
| cleanup-D45 | Round 88 | accepted; merged `4c81fdf` — docs-only (TD-049 candidate), benchmark-neutral | archive |
| D46 stimulus loop + ambient world (autonomy roadmap #3, promotes D36-a/D14) | Round 89 | accepted; merged `f992262` — committed `SPEAK_TO` stimulates target+witnesses next tick (`event_participants.cypher`), deterministic ambient beats (`EventKind.AMBIENT`, `T16_ambient_beat.cypher`, location-visible, no wake); provider pair turns 33→60, `SPEAK_TO` 13→22, degraded 5→4 | archive |
| cleanup-D46 | Round 90 | accepted; merged `d4838f3` — docs-only (TD-050/TD-051/TD-052 candidates), benchmark-neutral | archive |
| D47 narrator-authored plans + D11/D15 riders + CI cost-hygiene rider | Round 91 | accepted; merged `4b95ba7` — narrator `TASK_CREATION` validated + capped (`created_by`), S2 commits at the tick barrier, D11 wording at all N3 sites, CI `workflow_dispatch` + concurrency, `errors` aggregation fix; provider pair turns 65→75, degraded 5→2, S2 committed 0 in sample (caveat) | archive |
| cleanup-D47 | Round 93 | accepted; merged `b0fb8d5` — docs-only (TD-039 done, TD-053/TD-054 candidates), benchmark-neutral; Round 92 FAIL was the architect's `main` advance mid-audit | archive |
| D48 typed world effects (autonomy roadmap #5, promotes D3/D18 option 3/D4 slice) | Round 94 | accepted; merged `b61f5b0` — `DROP`/`USE`/`PAY_GOLD`, item placement, `T21_delivery_guard`, E11 verb-default removal, `i_ziola` fixture; provider pair turns 82→90, degraded 4→24 (10 `E_TASK_REQUIREMENT_UNMET`, 8 `E_SCHEMA_TYPE`, 5 stale), `PAY_GOLD` 3, no committed completion of `t_seed_herbs` in sample | archive |
| cleanup-D48 | Round 95 | accepted; merged `5115742` — docs-only (TD-055..TD-057 candidates, line refs), benchmark-neutral | archive |
| D49 movement realism (autonomy roadmap #6, promotes D5) | Round 96 | accepted; merged `93a2338` — `CONNECTS` routes + `travel_ticks` validation, deterministic min-tick path, `MOVE_TO` journey (`T18_move`), engine arrival pass (`T19_arrive`, `move-worker`, `arrival_errors`), in-transit isolation (C05 + activation), context exit list; provider pair turns 129→73, degraded 49→30, `MOVE_TO` 0→8 (8 arrivals, 0 in transit at tick 80) | archive |
| cleanup-D49 | Round 97 | accepted; merged `7cd1801` — docs-only (TD-058..TD-063 candidates, line refs), benchmark-neutral | archive |
| D70 provider-run efficiency (V1 prompt-diff classifier, V4 matrix workers, V5 budgets + degraded-rate/reason reporting, V6 eligibility rule, V3 pre-run procedure, riders R-a/R-b) | Round 99 | accepted; merged `450f920` — V1 manifest+eligibility (manifest pair equal, no prompt change), V4 `--workers`/per-arm DB/backoff/recovery, V5 `usage`/`incomplete`/`degraded_rate`/`degraded_reasons`/`conflict_retry`, V6+V3 in `WORKFLOW.md`, R-a regenerate + R-b guard/node/expected/actual; pair base 161de51 → 4e9d3e9: degraded 33/77 → 14/64, `E_STALE_SNAPSHOT` 20 → 6, `conflict_retry` 8 | archive |
| cleanup-D70 | Round 100 | accepted; merged `3764132` — docs-only (TD-009 done, TD-064/TD-065 candidates, line refs), benchmark-neutral | archive |
| D50 living-simulation evaluation + dialogue quality (autonomy roadmap #7, promotes D13/D22/D21-a; riders D17 + degradation target) | Round 101 | accepted; merged `8c6950d` — `evaluation` block (task completion/non-WAIT/moves/speeches/effect+stimulus/threads), 2×2 four-arm matrix (`A_none`/`B_det`/`C_narr`/`D_both`) × 3 seeds = 12 arms, D22 prompt clause (**negative result**: truncation/schema rejections rose, `six_gram_reuse` fell), D21-a window 18 / threshold 0.65, degradation split (transport excluded, pooled rate/reasons, deterministic/scripted 0); exact A7 numbers in `AUDIT_ANSWERS.md` + `matrix-summary.json` | archive |
| cleanup-D50 | Round 103 | accepted; merged `84caeb5` — docs-only after remediation (Round 102 FAIL: unapproved `src/` comment edit reverted, stale audit quote fixed; TD-066..TD-071 candidates, line refs), benchmark-neutral | archive |
| D51 improvised acts + declarative task conditions (autonomy roadmap #8; open questions answered in the contract; unmet-condition visibility + `E_TASK_REQUIREMENT_UNMET` precheck rider) | Round 104 | accepted; merged `15078dc` — `IMPROVISE` (what ≤ 200) → single `action` Event (`T17_improv_event`, witnesses, CAS, replay no-op, event-only write), witness stimulus next tick + visibility, closed condition DSL (`at`/`item_at`/`item_owned`/`debt_amount`) + 4 read guards + legacy `deliver_item` compile, task-line condition status + repairable precheck with commit-time backstop; pair base 84caeb5 → 092690a: degraded 56/107 → 49/124 (0.5234 → 0.3952), 8→0 `E_TASK_REQUIREMENT_UNMET`, `improv_commits=0` (negative activation, stated) | archive |
| cleanup-D51 | Round 105 | accepted; merged `08ad95a` — docs-only (TD-055 done, TD-072..TD-075 candidates, line refs), benchmark-neutral | archive |
| D52 affordances + intent resolution (autonomy roadmap #9 — last autonomy gate; owner degradation rider: affordances gate closure) | Round 106 | accepted; merged `735e0f0` — `DOSTĘPNE` affordance block (`TAKE`/`DROP`/`USE`/`GIVE`, `SPEAK_TO`/`PAY_GOLD`, `BEGIN_TASK`, `COMPLETE_TASK` only when the condition is satisfied), structured `INTENT` (verb/object/target/quantity) + fixture `intent_synonyms` table (16 demo verbs) + pure deterministic resolver → existing typed path, `E_INTENT_UNSUPPORTED` repairable no-write, replay records raw intent + resolved action without re-inference (digest-excluded), `intent_*` metrics; pair base 08ad95a → 67175fa: degraded 30/113 (0.2655) → 32/105 (0.3048); `intent_commits=0` (negative activation, stated) | archive |
| cleanup-D52 | Round 107 | accepted; merged `38a8930` — docs-only (TD-076..TD-079 candidates, line refs), benchmark-neutral | archive |
| D53 embedding API + adapter loading (integration roadmap #1; riders P1-expanded packaging, P4-trimmed worker-only compose, P6a DB user split) | Round 108 | accepted; merged `0869471` — public `api/` surface + reference host loop (mock-digest parity with `socius run`), `--adapter module:Class` + `socius_engine.adapters` entry-point group + `ADAPTER_PROTOCOL_VERSION` handshake with typed refusal, P1 (`py.typed`, `LICENSE`, URLs, `dev` extra, wheel force-include + `importlib.resources` data paths, mypy strict on 87 files, clean-venv wheel quickstart), P4 (worker-only `--profile app`, healthchecks, graceful shutdown, `Makefile:55`), P6a (`socius_ro`/`socius_rw` provisioning + role wiring + 4 docstrings; Communities enforce via `READ_ACCESS` + credentials, disclosed); manifest pair identical → `mock_restamp`, no provider pair; unit/contract/e2e `1172 passed`, integration `169`, concurrency `6` | this file |
| cleanup-D53 | — | active | this file |

Round numbers are not contiguous and the archive is not a substitute for `AUDIT_REPORT.md`; when they
disagree, the audit log wins.
