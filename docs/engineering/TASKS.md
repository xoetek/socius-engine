# TASKS — active work contract

This file is the active work contract. The **architect** owns it and the **auditor** verifies it; the implementer must not edit it. If a requirement is wrong or impossible, say so in `docs/engineering/AUDIT_ANSWERS.md` and the architect will reconcile it. Ownership and the full loop are in [`docs/engineering/WORKFLOW.md`](WORKFLOW.md).

**Evidence format for every task:** claim + `file:line` + test name + the command you ran and its output. "Implemented" without a test that fails if the code is removed is not accepted. One commit per gate that contains the whole gate (code, tests, evidence); the README milestone/status row is written by the architect in housekeeping with the gate's merge record (D33-T5). History is in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md); do not append per-round narrative here.

Status: **all required gates through D30 accepted; slide-truth roadmap gate 1 (D34) accepted and merged; D41 accepted and merged; cleanup-D41 merged; no active gate.** D30 (D23 agency capability) merged `65791a0` (Round 67 PASS); cleanup-D30 merged `182d207` (Round 68 PASS, docs-only, benchmark-neutral). **D34** (System 2 reflection identity and honest commit) merged `749f5ee` (Round 69 PASS, audited `56d1250`, branch tip `37e3620`); **cleanup-D34** merged `9d1067c` (Round 70 PASS, docs-only, benchmark-neutral; TD-031 candidate); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D41** (decision-contract robustness: fix the measured degradation classes + a recorded provider pair) merged `e3b646e` (Round 71 PASS, audited `1d7d59d`, branch tip `eb12b23`); **cleanup-D41** merged `06bdf2e` (Round 72 PASS, docs-only, benchmark-neutral; TD-032/TD-033 candidates); **no active gate** (owner decision: D41 ran before the rest of the roadmap; **D36 → D35 → D38 → D39 → D37** follow in order). Post-merge CI on the D30 baseline was run `50533279616` 10/10 green on `aac3206`. Earlier closed gates (M4–M9, X1/X2, D16, D20, D21, D23, D25, D27–D29, D31–D33 and their cleanups) are recorded in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md) and the gate-history index below. Round labels for a feature gate are `D<n>-R1`, `D<n>-R2`, … in `AUDIT_ANSWERS.md`; do not reuse the auditor's `Round N` namespace.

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
| 2 | D36 | Slajd 2.3 — agent knows only what it saw/heard; Slajd 3.1 — only stimulated agents wake | knowledge-isolation correctness (fail-closed renderer, provenance, location scope) + tick riders |
| 3 | D35 | Slajd 1.3 — subjective memory: facts vs beliefs, mistakes, lies, gossip | belief/perception write surface (`memory_proposals`, `T3`/`T7`), witness-scoped speech |
| 4 | D38 | Slajd 3.5 — System 2 updates long-term relations; Slajd 1.2 — relations matter | relationship dynamics + S2 kind dispatch (`RELATIONSHIP_DELTA` → `T8`) |
| 5 | D39 | Slajd 1.2 — personalities, needs, relations drive decisions | `traits` in the agent context + deterministic needs/mood/energy dynamics |
| 6 | D37 | Slajd 2.4 — computational scalability | product-CLI batching parity, loadable `gen-world`, benchmark honesty, test-gap closure |


**Owner decision (2026-12-19):** **D41** (decision-contract robustness — fix the measured degradation classes from the
2026-12-19 probe, with a fresh recorded provider pair) runs **before** the six roadmap gates below; once D41 and its cleanup
are closed, the roadmap continues in the recorded order (D36 → D35 → D38 → D39 → D37). D41 is briefed in
[`BACKLOG.md`](BACKLOG.md) § D41 and contracted below.
**Known wording exception (not code):** the slide's "Event Sourcing" is not what the tree does — it
records an event log plus deterministic replay from the recorded trace, and state is a mutable
versioned graph, not a fold of events. Recommended: reword the slide to "dziennik zdarzeń +
deterministyczny replay". Optional **D40** in `BACKLOG.md` if proper event sourcing is ever wanted.

---

Gate: cleanup-D41 (merged)
Worktree: none — merged at `06bdf2e` and removed
Branch: chore/d41
Contract root: main (this file and BACKLOG.md)
Evidence root: main (CLEANUP_ANSWERS.md, TECH_DEBT.md, AUDIT_REPORT.md; the chore worktree was removed after merge)
Lifecycle: merged
Merge commit: 06bdf2e
Closed: 2026-12-19 — cleanup-D41 accepted and merged; no active gate
ImplementerWrite: —
Baseline: main `06bdf2e` (D41 `e3b646e` + cleanup-D41 `06bdf2e` merged; D34 `749f5ee` + cleanup-D34 `9d1067c` merged; probe evidence 2026-12-19 @ `cb4467b`)

---

# D41 (active) — Decision-contract robustness: fix the measured degradation classes

**Owner decision (2026-12-19):** D41 runs **before** the rest of the slide-truth roadmap
(D36 → D35 → D38 → D39 → D37 follow in order after D41). The 2026-12-19 probe on current `main`
(80 ticks, real `deepseek-flash`, 34 turns) degraded **16 turns (47 %)**; 14 of them are model-side
shapes the normaliser can repair value-preservingly (alias keys, a missing action `type`, an invalid
`tone`) and 2 are empty provider responses. This gate fixes those classes and proves the effect with
a fresh recorded provider pair — the first provider arm since D23.

## Where this gate starts (read from the tree, 2026-12-19, `main` @ `8411ca3`)

- **Normalisers today.** `normalise_action_envelope`
  (`src/socius_engine/orchestrator/turn.py:150-230`) drops unknown keys and hoists
  `rationale`/`dialogue` both ways; `_coerce_action_shape` (`turn.py:456-503`) renames wrapper-level
  keys (`type`/`action`/`target`/`utterance`…). The residual classes are **inside** a typed action
  and in `tone`. `_ACTION_FIELDS` (`turn.py:71-78`) is the closed per-action field set.
- **Probe evidence (2026-12-19, `socius run` on `main` @ `cb4467b`, 80 ticks, seed 42, S2 off, real
  `deepseek-flash`, `json_object`, 34 turns, 16 degraded):**
  - `E_SCHEMA_MISSING_FIELD` 5 turns — rejection details
    `Field required [action.SPEAK_TO.dialogue]` ×10, `[action.SPEAK_TO.target_agent_id]` ×6,
    `[action.INTERACT_WITH.target_object_id]` ×3;
  - `E_UNKNOWN_ACTION` 5 turns — `unknown action type None [/action/type]` ×10;
  - `E_SCHEMA_ENUM` 4 turns — `tone` outside `neutral|warm|cold|hostile|pleading` ×6;
  - `E_EMPTY_RESPONSE` 2 turns (ticks 51, 66) — empty after D20-T2's 2×-budget retry.
  - Dropped-key histogram over the 16 degraded turns: `target` 10, `type` 9, `agent` 6, `tick` 6,
    `content` 6, `action.target` 5, `due_tick` 3, `message` 3, `verb` 2, `action.text` 2,
    `action.SPEAK_TO` 2, `action.utterance` 1, `action.target_id` 1, `text` 1.
- **`tone` is not stored in the graph.** It is only carried in the executor's `WorldCommand.payload`
  (`orchestrator/executor.py:92`) and listed in the hint (`turn.py:556`); `SpeakTo.tone` is a
  `Literal[...]` with default `"neutral"` (`domain/actions.py:49`).
- **The recording harness.** `benchmarks/harness/ab_external.py` runs one arm and writes
  `summary.json` + gitignored `trace.jsonl` into `--out`; it requires a `dirty=false` tree, probes
  and records `model_resolved`, and resets/seeds the world itself. Raw traces under
  `benchmarks/results/external/*/*` are gitignored; only `summary.json` is tracked
  (`.gitignore:41-43`). `measurement_v2.py` resolves a fixed arm-name set
  (`trace_lookup.DEFAULT_ARM_DIRS`), so the D41 pair is compared from the two `summary.json` files,
  not from the derived D25 table; do **not** edit the harness.

## D41-T1. Alias renaming inside a typed action (value-preserving)

Extend `normalise_action_envelope` (or an adjacent pure helper in `turn.py`): when `action.type` is a
known action, rename **documented aliases** onto the canonical key before validation, with telemetry
`aliased_key_histogram` (e.g. `"action.target" → "target_agent_id"`):
- `target` / `target_id` → the type's target field: `target_agent_id` (`SPEAK_TO`),
  `target_object_id` (`INTERACT_WITH`), `target_location_id` (`MOVE_TO`), `task_id`
  (`BEGIN_TASK`/`COMPLETE_TASK`);
- inside `SPEAK_TO`: `message` / `text` / `utterance` / `content` → `dialogue`.
Never overwrite a present canonical value; when two aliases for the same canonical key are both
present with different values, leave the payload for the validator (no guessing). Record the rename
in the turn report/trace. Any further alias added must be measured in the fresh arms and pinned by a
test; the list above is the contract minimum.

## D41-T2. Unambiguous action-type inference when `type` is absent

Extend `_coerce_action_shape` so an `action` dict **without** `type` is given a type only when
**exactly one** action shape is determined by the present fields:
- `verb` (with or without an object) ⇒ `INTERACT_WITH`;
- `dialogue` (or a dialogue alias) + a target ⇒ `SPEAK_TO`;
- `task_id` + `outcome` ⇒ `COMPLETE_TASK`; `task_id` alone ⇒ `BEGIN_TASK`;
- `target_location_id` ⇒ `MOVE_TO`;
- no action fields, or `duration_ticks` alone ⇒ `WAIT`.
Two or more shapes match (e.g. `verb` + `target_location_id`) or none match ⇒ **do not guess**: leave
it to validation (`E_UNKNOWN_ACTION` stays, as today). Telemetry `inferred_type_histogram`.

## D41-T3. Single-key action wrapper unwrap

Some responses nest the action under its own type key (`action: {"SPEAK_TO": {…}}`; seen as dropped
`action.SPEAK_TO` ×2 in the probe). When `action` is an object with exactly one key that names a known
action type and the value is an object, lift that value and give it `type` from the key; record it
(`unwrapped_action_wrapper` counter/histogram). Anything else (two keys, unknown key, non-object
value) is left untouched.

## D41-T4. `tone` tolerance (frozen decision: coerce to `"neutral"` + telemetry)

`tone` is presentational only (it never reaches the graph; `executor.py:92` puts it in the command
payload). **Decision:** an unknown `tone` value is coerced to `"neutral"` and counted (`tone_unknown`
in the turn report/trace) rather than failing the turn. The five canonical values stay as-is and are
still advertised in `_structured_hint` (`turn.py:556`); an absent `tone` still defaults to
`"neutral"`. Do not widen the field to free text and do not remove the canonical enum from the hint.

## D41-T5. Empty provider responses — out of scope

D20-T2's single 2×-budget retry stays as it is. Two turns (6 % of turns) were empty after it in the
probe; **no** new retry logic, budget or `MAX_ATTEMPTS` change in this gate.

## D41-T6. Recorded provider pair (first provider arm since D23)

Run the harness twice on clean trees (`dirty=false`), 80 ticks, seed 42, `demo` world, S2 off,
`--capture-rejections`:
1. **Baseline, first, at the branch base before any edit:**
   `uv run python benchmarks/harness/ab_external.py --arm B_d41_base --ticks 80 --seed 42 --capture-rejections --out benchmarks/results/external/ab-armB-d41-base`
2. **Treatment, after the implementation commit:**
   `uv run python benchmarks/harness/ab_external.py --arm B_d41 --ticks 80 --seed 42 --capture-rejections --out benchmarks/results/external/ab-armB-d41`

Credentials come from the worktree `.env` (`LLM_BASE_URL=https://api.deepseek.com`,
`LLM_MODEL_ALIAS=deepseek-flash`, `LLM_API_KEY`, `ALLOW_REMOTE=true`, `LLM_TIMEOUT_MS=60000`,
`TTFT_BUDGET_MS=30000`); a reachable Neo4j on `bolt://localhost:7687` is required (the harness
resets and seeds the world). **Environment note:** Neo4j 5.26 Community has only the `neo4j` and
`system` databases (`CREATE DATABASE` is unsupported), so the worktree `.env`'s per-worktree
`NEO4J_DATABASE` name will not exist — export `NEO4J_DATABASE=neo4j` (and `NEO4J_URI`/`NEO4J_USER`/
`NEO4J_PASSWORD` matching the container you start, e.g.
`docker run -d -p 127.0.0.1:7687:7687 -e NEO4J_AUTH=neo4j/<value from .env> neo4j:5.26-community`)
for the harness runs. That is environment setup, not a scope change; never print or commit
credentials. Commit the two tracked `summary.json`
files; the raw `trace.jsonl` stays gitignored. Record in `AUDIT_ANSWERS.md`: both `commit`, `dirty`,
`model_resolved`, `ticks_completed`, and a side-by-side table of degraded turns, degraded-by-reason
counts and repair-class counts from each `summary.json`.

## D41-T7. Unsupported `INTERACT_WITH` verbs must never abort the run (D36 rider pulled forward)

**Why this is in D41.** The D41-R1 treatment arm aborted at `gatekeeper.py:164`
(`NotImplementedError: write mapping for 'INTERACT_WITH' lands in M5`): the schema and the prompt
allow `OPEN|READ|USE|DESTROY`, only `TAKE`/`GIVE` have a write mapping, and D41-T1/T2 make
previously-invalid `INTERACT_WITH` payloads valid so they reach `to_validated_actions`. The abort is
a pre-existing D36 defect; it blocks D41's own provider evidence, so the rider is pulled into this
gate (and removed from the D36 brief).

**Contract.**
- `SemanticValidator` rejects an `InteractWith` verb outside the supported set (`TAKE`, `GIVE`) as a
  normal validation failure **inside the attempt loop**, with a new error code `E_VERB_UNSUPPORTED`
  (`domain/errors.py`), `json_pointer=/action/verb` and a repair hint naming the supported verbs. The
  turn keeps its normal repair budget: a repair returning `TAKE`/`GIVE` commits; if the verb survives
  all attempts the turn degrades with `fallback_reason=E_VERB_UNSUPPORTED`.
- `gatekeeper.to_validated_actions` replaces the `NotImplementedError` for non-`TAKE`/`GIVE` verbs
  with `TurnRejected(ErrorCode.E_VERB_UNSUPPORTED)` as a defence-in-depth backstop (no model decision
  may raise `NotImplementedError` out of the turn). Share one `SUPPORTED_INTERACT_VERBS` constant
  between validator and gatekeeper; do **not** change the action schema, the verb literal or the
  prompt.
- `writer.py`'s `NotImplementedError` kinds (`promote_fact|retract_fact|create_task`) are **not** in
  scope (no product path emits them; D36/D37 remain).

## Acceptance (binding)

| # | Requirement | Evidence |
|---|---|---|
| A1 | Alias renaming works and never guesses | unit tests per alias (`target`/`target_id` for `SPEAK_TO`/`INTERACT_WITH`/`MOVE_TO`/task kinds; `message`/`text`/`utterance`/`content` inside `SPEAK_TO`), no-overwrite rule, conflicting aliases left to the validator, `aliased_key_histogram` counted; each test fails if reverted |
| A2 | Type inference only when unambiguous | unit tests for each single-shape case accepted with the right `type`; a two-shape payload still fails `E_UNKNOWN_ACTION`; empty/`duration_ticks` ⇒ `WAIT`; `inferred_type_histogram` counted |
| A3 | Wrapper unwrap bounded | unit test `action: {"SPEAK_TO": {...}}` unwrapped and validated; two-key / unknown-key / non-object cases untouched |
| A4 | `tone` tolerance | unit test: unknown tone → `"neutral"` + `tone_unknown`; canonical values pass; absent tone defaults; a non-`SPEAK_TO` action with stray `tone` is still dropped as today |
| A5 | No regression | `ruff check` + `ruff format --check`; strict `mypy`; unit/contract/e2e green (sole failure the pre-existing D25 generator-string test, reproduced on `main`; record the passed count); integration/concurrency green (or BLOCKED with the exact error, CI verifier); `make audit` 0 fail; mock re-stamp only if the mock matrix actually changes (`socius bench` never degrades — record the diff or the zero diff) |
| A6 | Recorded provider pair (both arms complete) | both `summary.json` recorded at `dirty=false` with `ticks_completed=80/80`, `reset_verified=true`, resolved model id, S2 off; **treatment `B_d41` has 0 rejections or degraded turns attributable to the three normalised classes** — no `E_SCHEMA_MISSING_FIELD` on `action.SPEAK_TO.dialogue`/`target_agent_id`/`action.INTERACT_WITH.target_object_id`, no `E_UNKNOWN_ACTION: unknown action type None`, no invalid-`tone` `E_SCHEMA_ENUM`; **multi-attempt (repair) turns ≤ the baseline's 8/25**; the per-class table for both arms and the `E_VERB_UNSUPPORTED` count (`B_d41` only) are in `AUDIT_ANSWERS.md`; if the sample emits none of the three classes the pair records that explicitly and the class fixes rest on A1–A4/A8 (no rate-reduction claim); the single-seed / single-provider caveat is stated (D17 remains parked) |
| A7 | Unsupported `INTERACT_WITH` verbs never abort, and are repairable | unit tests: `OPEN`/`READ`/`USE`/`DESTROY` rejected inside the attempt loop with `E_VERB_UNSUPPORTED`, pointer `/action/verb`, hint naming `TAKE`/`GIVE`; a repair returning `TAKE`/`GIVE` commits; all-attempts-unsupported degrades with `fallback_reason=E_VERB_UNSUPPORTED`; a direct `to_validated_actions(InteractWith(verb="OPEN"))` raises `TurnRejected` (never `NotImplementedError`); the treatment arm completes 80/80 (A6) |
| A8 | The three classes commit through the turn pipeline, not only the helper | a `TurnRunner`/`run_prepared` unit test per class (alias-only `SPEAK_TO`, typeless `INTERACT_WITH`/`SPEAK_TO`, invalid `tone`) with a stub inference returning that payload once: the turn commits on attempt 1 (`degraded=False`, no repair) and records the telemetry counter; each fails if the normaliser is removed |
| A9 | Scope boundary | only `src/socius_engine/orchestrator/turn.py` (normalisers; hint text unchanged), `src/socius_engine/orchestrator/validators.py` + `gatekeeper.py` (D41-T7 guard only), `src/socius_engine/domain/{actions.py,errors.py}` (tone handling / `E_VERB_UNSUPPORTED` only), `src/socius_engine/domain/decision.py` + `orchestrator/tick_engine.py` (telemetry fields only if needed), `tests/**`, `benchmarks/results/external/ab-armB-d41-base/summary.json`, `benchmarks/results/external/ab-armB-d41/summary.json`, optional mock summary re-stamp (`benchmarks/results/summary.{csv,json}`, `benchmarks/results/ablations/**`), `docs/engineering/AUDIT_ANSWERS.md`; **no** prompt/hint text change, no action type/verb added or removed, no change to `E_REF_UNKNOWN_NODE`/object-existence checks, no `MAX_ATTEMPTS`/budget/retry change, no provider/model change, no harness code change (`benchmarks/harness/**`), no `automation/**`, no `README.md`/`TASKS.md`/`BACKLOG.md` |

**BLOCKED, not FAIL, when:** the provider or the graph is unreachable from the role sandbox (record
the exact error and do not edit code around it); no repo secret is ever printed or committed. If only
one arm can complete, stop BLOCKED with the recorded evidence rather than asserting a comparison.

## Evidence format (binding for D41)

```text
claim
file:line
test name
command + output
```

Plus the two arm summaries (commit, dirty, model_resolved, ticks), the per-class degraded table and
the explicit note that the pair is a single-seed sample, not a distribution claim.

## Out of scope (explicit)

- The slide-truth roadmap remainder — **D36** (knowledge isolation + tick riders; the
  unsupported-`INTERACT_WITH`-verb guard is pulled forward into D41-T7 and is no longer part of D36),
  **D35** (subjective
  memory), **D38** (relations + S2 dispatch), **D39** (traits/needs), **D37** (CLI/batching/test gaps)
  — promoted one at a time after D41.
- Prompt rewrite (`SYSTEM_PROMPT`, `_structured_hint`, the D20 repair message stay byte-identical);
  no `json_schema`/strict-mode switch; no second provider or seed.
- Empty-response retry/budget changes (D41-T5); no synonym table beyond the measured aliases in
  T1/T3.
- Cleanup/dead-code work (TD-031 etc. stay in `TECH_DEBT.md`); no thesis/DOCX change.

## Architect triage (D41-R1 BLOCKED, 2026-12-19)

The implementer stopped `BLOCKED` (evidence commit `6b256a6`, implementation `af10044`, baseline arm
recorded `5fd292a`): D41-T1–T4, tests, lint/mypy, integration/concurrency (68 passed via the
out-of-repo loopback shim) and the mock re-stamp are complete; the `B_d41` treatment arm aborted at
tick 16 with `NotImplementedError: write mapping for 'INTERACT_WITH' lands in M5` at
`gatekeeper.py:164` (no `summary.json`), and the approval-queue request could not be written from the
role sandbox (`EPERM` on `.runtime/approvals/D41.jsonl` — recorded in `AUDIT_ANSWERS.md`).

**Decision: expand D41 scope minimally to pull the D36 unsupported-verb rider forward (D41-T7) and
rerun the treatment arm.** Reasons: (1) the guard is required for D41's own provider evidence — a
rerun without it is a coin flip because the model demonstrably emits non-`TAKE`/`GIVE`
`INTERACT_WITH` verbs; (2) an allowed model action aborting the tick/run is a real product defect and
the D36 brief already schedules exactly this fix ("unsupported `INTERACT_WITH` verbs degrade to a
validation rejection instead of aborting the tick"); (3) the change is one bounded guard + one error
code + tests, not a redesign. It is removed from the D36 brief so the two gates do not double-work.

**A6 reconciled against the completed baseline (`B_d41_base`, `6a83139`, `dirty=false`, 80/80,
`DeepSeek-V4.1-Flash`):** 25 turns, 24 committed, 1 degraded (`E_TASK_ILLEGAL_TRANSITION`, the
settlement guard), 8 multi-attempt turns (3 `E_SCHEMA_TYPE` on
`memory_proposals.0.evidence_event_id` invalid UUID, 4 `E_TRUNCATED`, 1 empty-response retry), **zero
occurrences of the three normalised classes**. "Strictly fewer degraded turns than the baseline" is
therefore variance-sensitive (the baseline's one degraded turn is a non-normalisable class), so A6 now
requires the treatment to have zero rejections/degraded turns of the three normalised classes and a
multi-attempt count not worse than the baseline's, with the class-zero and turn-pipeline proofs
resting on A1–A4/A8; no rate-reduction claim is made if the sample emits none of the classes.

**Still to do from the R1 handoff:** add D41-T7 + its unit tests (+ the A8 turn-pipeline tests);
rerun `B_d41` on the clean implementation commit and commit the tracked `summary.json`; verify
A1–A9; rewrite `AUDIT_ANSWERS.md` (`READY_FOR_AUDIT`). The stale `BLOCKED` handoff stays in the
branch history (`6b256a6`).

## Definition of done

A1–A9 hold; the normaliser changes are test-pinned and the provider pair shows the measured classes
zeroed in the treatment with fewer degraded turns; `make audit` 0 fail; the auditor's PASS is the only
thing that closes D41.

---

## D41 acceptance and merge record (architect, Round 71)

**Auditor verdict.** `AUDIT_REPORT.md` Round 71 (`Gate: D41`), audited commit
`1d7d59d4273bb6fe50627d7aace8072ca0c8e3cb`, branch tip `eb12b2323f9a18995b99b6d1cc290db8fce5e5a9`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`, `Waiver: none`,
`Blockers: none`, `Required remediation: none`. Branch based on contract commit `cb57dc9`; clean;
`contains main=no` by exactly one main-side workflow commit (see merge record).

**What shipped.** Decision-contract robustness: `_rename_action_aliases` (`orchestrator/turn.py:214`)
renames alias keys value-preservingly (never guesses, skips a present canonical key, records
`action.<alias>-><canonical>`); `_infer_action_type` (`turn.py:117-165`) infers a missing `type` only
when exactly one shape matches and keeps `E_UNKNOWN_ACTION` otherwise; the single-key action wrapper
is unwrapped only for one known action key whose value is an object (`turn.py:593-605`); unknown
`SPEAK_TO.tone` coerces to `neutral` (`turn.py:313-322`) with `tone_unknown` telemetry; the D41-T7
guard pulls the D36 unsupported-`INTERACT_WITH`-verb fix forward — shared
`SUPPORTED_INTERACT_VERBS = {TAKE, GIVE}` (`orchestrator/validators.py:73`, `gatekeeper.py:113-116`)
and new error `E_VERB_UNSUPPORTED` (`domain/errors.py:60`) raised inside the attempt loop. Telemetry
fields are diagnostics-only and excluded from `deterministic_digest()` (`domain/decision.py:349-361`).
Fresh recorded provider pair `B_d41_base` (`6a83139`) vs `B_d41` (`7b50ab3`), both 80/80 ticks,
`dirty=false`, `DeepSeek-V4.1-Flash`: treatment has **zero** rejections of the three normalised
classes, `E_VERB_UNSUPPORTED = 2` handled without abort, multi-attempt turns `7 <= 8` baseline. No
rate-reduction claim is made: neither arm emitted the three classes (recorded in `AUDIT_ANSWERS.md`
§A6), so the class proof rests on A1–A4/A8. Tests: `tests/unit/test_d41_decision_contract.py`
(26 tests); mock summaries re-stamped at `7b50ab3` with zero behavioural diff (30 + 40 rows).

**Human approval.** `approvals.mjs merge-approve` record `M-mxuz5y1v-4048`, approved by **human**,
bound to `feature/d41-decision-contract@eb12b2323f9a18995b99b6d1cc290db8fce5e5a9`
("explicit human approval (owner: commit main-side workflow edits, then merge)");
`merge-gate.sh --require-human-approval` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `e3b646e` (`--no-ff` of
`feature/d41-decision-contract` into `main`).

```text
$ git rev-parse e3b646e^{tree} feature/d41-decision-contract^{tree}
6836753394499796b19a039e2b31854c504db130  (merge tree)
a189e19ec27929ab74d9bf6db8fd95395bb3412c  (branch tree — NOT equal by design)
$ git diff --name-only feature/d41-decision-contract e3b646e
.gitignore                    # main-side owner edit 0ed6a23 (ignore jarvis/)
automation/workflow/role.sh   # main-side owner edit 51c39d9 (architect personality injection)
$ git diff --name-only 1d7d59d eb12b23
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ git ls-files benchmarks/results/external benchmarks/evidence | wc -l
19
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

The merge tree differs from the branch tree **only** by two main-side workflow commits (`0ed6a23`
`.gitignore`, `51c39d9` `automation/workflow/role.sh`); the `.pi/roles/architect.md` change in
`0ed6a23` cancels out with its local revert in `51c39d9`. No `src/**`, `tests/**`, `benchmarks/**`
delta vs the audited branch. `make audit` is 0 fail 0 warn on the merged tree.

**Push (VERIFIED).** `git push origin main`: `cb57dc9..e3b646e`. **Post-merge CI: pending
verification** — the architect sandbox allowlists only `api.deepseek.com`, so the GitHub Actions run
on `e3b646e` could not be read here; the next host-capable session records the run id and job count
(previous green baseline: run `50533279616`, 10/10 on `aac3206`).

**Post-merge.** `.worktrees/d41-decision-contract` removed; branch
`feature/d41-decision-contract` merged and deleted; `.worktrees/chore-d41` (branch `chore/d41`)
created; **cleanup-D41 opened**. D41 closed; the next roadmap gate **D36** (knowledge isolation and
tick correctness) stays parked in `BACKLOG.md` until promoted.

---

## cleanup-D41 acceptance and merge record (architect, cleanup Round 72)

**Auditor verdict.** `AUDIT_REPORT.md` Round 72 (`Gate: cleanup-D41`), audited commit
`6ce3b104cc5a483404ef0bfd41c75442cdc74784`, branch tip `5a85fde87fb4903f06bb2302705adb57a761ac9a`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`,
`Benchmark: neutral — no re-stamp`, `Waiver: none`, `Blockers: none`, `Required remediation: none`.
Branch based at `7f0938f`; clean; `contains main=yes` at audit start (`main` later advanced by the
architect's one-line `Lifecycle: cleanup-audit` commit `d552afb`).

**Cleanup scope.** Docs-only: `TECH_DEBT.md` (+**TD-032** `tests/unit/test_d41_decision_contract.py:1-11`
module header names only A1–A4 and omits T7/A8; +**TD-033** `orchestrator/gatekeeper.py:169-171` final
`raise NotImplementedError(...)` now unreachable after D41-T7; both `candidate`, register-only, no
source edit) and `CLEANUP_ANSWERS.md` (`Verdict: READY`, `Benchmark: neutral`, `Waiver: none`), plus
`AUDIT_REPORT.md`. No `src/**`, `tests/**`, `benchmarks/**`, `world/**`, `automation/**`, `tools/**`,
`Makefile`, `migrations/**`, thesis/DOCX, `README.md`, `TASKS.md` or `BACKLOG.md` change; no cleanup
deletion or refactor. The auditor verified both findings and all nine D41 symbols as referenced;
non-blocking note: TD-032's cited line refs are off by one (`:570,699` vs actual `:571,700`).

**Human approval.** `approvals.mjs merge-approve` record `M-mxuzaxv8-2081` (`--gate cleanup-D41`),
approved by **human**, bound to `chore/d41@5a85fde87fb4903f06bb2302705adb57a761ac9a`
("explicit human approval (chat: y)"); `merge-gate.sh --require-human-approval chore/d41` -> `OK`.
(A first record, `M-mxuzawgn-a100`, was made without `--gate` and landed under `D41`; the effective
gate for a `chore/*` branch is `cleanup-D41` and `M-mxuzaxv8-2081` is the authorizing record.)

**Merge record (no post-merge audit).** Merge commit `06bdf2ed63fec592f35f39750853e29932f14044`
(`--no-ff` of `chore/d41` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d41^{tree}
33898340ac017cc630a7d450f48d49a93864707b  (merge tree)
a81be3f403bf8eef79862ad08429e85c808367a0  (branch tree — differs by the main-side Lifecycle line only)
$ git diff --name-only chore/d41 HEAD
docs/engineering/TASKS.md  (main-side Lifecycle: cleanup-audit commit d552afb)
$ git diff --name-only 6ce3b10 5a85fde
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ git ls-files benchmarks/results/external benchmarks/evidence | wc -l
19
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `d552afb..06bdf2e`. **Post-merge CI: pending
verification** (sandbox cannot read GitHub Actions; previous green baseline run `50533279616`, 10/10
on `aac3206`). The D41 feature merge `e3b646e` CI run is likewise still unverified.

**Post-merge.** `.worktrees/chore-d41` removed; branch `chore/d41` merged and deleted. **No active
gate.** Next roadmap gate **D36** (knowledge isolation and tick correctness) stays parked in
`BACKLOG.md` until promoted; its brief shrinks because D41-T7 pulled the unsupported-`INTERACT_WITH`
verb guard forward.

---

## Gate history index

Full text (D34/cleanup-D34, D30/cleanup-D30, D33/cleanup-D33, D32/cleanup-D32, D31/cleanup-D31, D29/cleanup-D29,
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
| D41 decision-contract robustness | Round 71 | accepted; merged `e3b646e` — alias rename, unambiguous type inference, wrapper unwrap, `tone` coercion, `E_VERB_UNSUPPORTED` guard, provider pair `B_d41_base`/`B_d41`; **no rate-reduction claim** (sample emitted none of the three classes) | this file |
| cleanup-D41 | Round 72 | accepted; merged `06bdf2e` — docs-only (TD-032/TD-033 candidates), benchmark-neutral | this file |

Round numbers are not contiguous and the archive is not a substitute for `AUDIT_REPORT.md`; when they
disagree, the audit log wins.
