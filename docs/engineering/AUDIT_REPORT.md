# AUDIT_REPORT

Gate: D20
Commit: 6dd1bdb736ab785afd71ac710078d1cfe74eb0c9
Verdict: PARTIAL
Ready for merge: no
Waiver: none
Benchmark: fresh D20 arms measured at `0062d2dc4c7890be04dafe2ea7de4941a2efd5aa` (`dirty=false`); mock bench stamped `0062d2dc4c7890be04dafe2ea7de4941a2efd5aa` (`dirty=False`)

> Round 45 — feature audit of `feature/d20-repair` against `docs/engineering/TASKS.md` §D20.
> Evidence read from this worktree: `AUDIT_ANSWERS.md` `D20-R1` (line 2758 onward), the branch diff
> `git diff main...HEAD`, the tracked summaries/`ab-summary.json` and the untracked traces. Read-only:
> no `src/**`, `tests/**`, `bench/**`, `benchmarks/**`, `world/**`, `scripts/**`, `Makefile`, DOCX,
> `TASKS.md` or `BACKLOG.md` was edited. Only this file was written; nothing was merged or pushed.

**Phase (actual).** Feature audit, D20-R1. `TASKS.md` carries `Gate: D20`,
`Worktree: .worktrees/d20-repair`, `Branch: feature/d20-repair`, `Lifecycle: implementing`
(advisory per `WORKFLOW.md` “State model”); the implementer’s state is
`AUDIT_ANSWERS.md` → `Status: READY_FOR_AUDIT`, `Round: D20-R1`.

---

## 1. Tree audited

| Field | Value |
|---|---|
| Worktree | `.worktrees/d20-repair` (resolved by `scripts/gate-root.sh --status`) |
| Branch | `feature/d20-repair` |
| Audited commit (branch HEAD) | `6dd1bdb736ab785afd71ac710078d1cfe74eb0c9` |
| Measured commit (both fresh arms) | `0062d2dc4c7890be04dafe2ea7de4941a2efd5aa` (`dirty=false`) |
| Gate commits | `dd95c2e` (T1–T5 code/tests), `0062d2d` (scripted fixture + transport keys, measured), `6dd1bdb` (fresh arms, artefacts, thesis, answers) |
| `main` | `648de2ce3ff7dc6fd776c70f4648d13ec2fe3b07` — **contained** (`git merge-base --is-ancestor main HEAD` rc=0) |
| `git status --porcelain` | empty at start and before this report was written |
| `scripts/gate-root.sh --status` | `Gate: D20`; `Contains main: yes`; `Clean: yes`; `Lifecycle: implementing` |

The measured tree and the audited tree differ only in docs/artefacts:
`git diff --stat 0062d2d..HEAD -- src tests bench` is **empty**, so the traces describe the same
`src`/`tests`/`bench` bytes as HEAD.

---

## 2. Commands run (exact)

Run from `.worktrees/d20-repair`; caches redirected to `/tmp` because the checkout’s `.runtime` cache
is not writable from a worktree (environment workaround only).

| Command | Output |
|---|---|
| `UV_CACHE_DIR=/tmp/d20a-uv uv run pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `308 passed in 2.33s` |
| `DOCKER_HOST=tcp://localhost:2375 TESTCONTAINERS_HOST_OVERRIDE=localhost … pytest tests/integration …` | `45 passed in 13.64s` |
| `DOCKER_HOST=… … pytest tests/concurrency …` | `6 passed in 23.65s` |
| `RUFF_CACHE_DIR=/tmp/d20a-ruff make UV_CACHE_DIR=/tmp/d20a-uv lint` | `All checks passed!` / `147 files already formatted` |
| `MYPY_CACHE_DIR=/tmp/d20a-mypy make UV_CACHE_DIR=/tmp/d20a-uv typecheck` | `Success: no issues found in 47 source files` |
| `make UV_CACHE_DIR=/tmp/d20a-uv audit` | `audit: 2 fail, 1 warn, 8 info` — the two documented fresh-worktree link FAILs + the DOCX WARN (§7); exit 1 |
| `uv run python tools/audit_repo.py` (from `main`) | `audit: 0 fail, 0 warn, 8 info` |
| `uv run socius replay benchmarks/results/external/ab-armB-d20/trace.jsonl --verify-checksums` | `replay ok 80 ticks (80 COMMIT, 0 degraded), digests verified` |
| `uv run socius replay benchmarks/results/external/ab-armB-s2-d20/trace.jsonl --verify-checksums` | `replay ok 80 ticks (80 COMMIT, 4 degraded), digests verified` |
| `git diff --stat 0062d2d..HEAD -- src tests bench` | empty |
| `git diff main..HEAD -- …/orchestrator/context_builder.py` | empty |
| AST compare of `SYSTEM_PROMPT` (`main` vs `HEAD`) | `True` |
| `git diff main..HEAD -- src/socius_engine/orchestrator/turn.py \| grep MAX_DECISION_TOKENS` | no changed line; base stays `1600` |

Mutations in a scratch copy (`/tmp/d20mut`, no repository file edited; copy verified to import
`socius_engine` from `/tmp/d20mut/src`):

| Mutation | Result |
|---|---|
| `repeated = self._repeated_dialogue(payload, agent_id, tick_id)` → `repeated = None` (`turn.py:767`) | `5 failed, 15 passed` — `test_exact_repeat_within_window_is_rejected`, `test_normalised_repeat_is_rejected`, `test_near_duplicate_of_the_agents_own_utterance_is_rejected`, `test_repeat_counts_as_one_rejection_and_can_recover`, `test_persistent_repeat_degrades_without_committing` all fail; restored file: `20 passed` |
| `for field in ("rationale", "dialogue"):` → `for field in ():` (`turn.py:197`, disables A1/A2) | `11 failed, 9 passed` (includes both hoist tests); restored file: `20 passed` |

The A9 mutation is **stronger** than the implementer’s report (5 tests fail, not 3 + 1 passing by
`-k` filter), and the A1/A2 mutation is also stronger. The tests are not vacuous.

---

## 3. Independent verification of the measurement

### 3.1 Provenance (tracked summaries)

`benchmarks/results/external/ab-armB-d20/summary.json` and `…-s2-d20/summary.json` both record
`arm`, `commit = 0062d2dc…`, `dirty = false`, `ticks_completed = 80`, `ticks_requested = 80`,
`reset_verified = true`, `scenario = demo-42`, `seed = 42`, 3 agents, `max_context_tokens = 1200`,
`max_decision_tokens = 1600`, `retries = 2`, `timeout_ms = 60000`, `ttft_deadline_ms = 30000`, the
exact command, the trace path and `model_resolved = {"id": "deepseek-flash", "name":
"DeepSeek-V4.1-Flash"}`, i.e. the same resolved model as `B_d16` (`d95d966`, `dirty=false`), so the
baseline was correctly **not** re-sampled. `ab-summary.json` carries the same provenance for both
arms at top level (`B_d20`, `B_d20_with_s2`) plus the full metric block, and the `d20_repair.arms`
table. Identical `model_resolved` values confirm the delta is not a cross-model artefact.

### 3.2 Recompute from the raw traces (independent of `bench/metrics.py`)

I recomputed turns, attempts, rejection codes, hoists, repeat blocks, actions, utterances and
degradation directly from the trace `agents[]` / `commands[]`:

| metric | B_d16 (claimed) | B_d20 (recomputed) | B_d20_s2 (recomputed) |
|---|---|---|---|
| turns | 25 | **23** | **25** |
| provider `attempts` | 33 | **23** | **29** |
| `multi_attempt_turns` | 7 | **0** | **4** |
| rejection codes | 2 `E_JSON_PARSE`, 6 `E_SCHEMA_MISSING_FIELD`, 1 `InferenceClientError` | **{}** | **3 `E_TRUNCATED`, 1 `E_REF_UNKNOWN_NODE`** |
| `hoisted_keys` (histogram) | 0 | **17** (`rationale` 2, `dialogue` 15) | **19** (`rationale` 3, `dialogue` 16) |
| `repetitions_blocked` | 0 | **0** | **0** |
| `E_EMPTY_RESPONSE` | 0 | **0** | **0** |
| actions | 2 BEGIN, 16 SPEAK, 7 WAIT | **2 BEGIN, 1 COMPLETE, 15 SPEAK, 5 WAIT** | **2 BEGIN, 1 COMPLETE, 13 SPEAK, 5 WAIT** |
| utterances / distinct | 16 / 16 | **15 / 15** | **13 / 13** |
| degraded turns | 1 transport | **0** | **4 `E_STALE_SNAPSHOT`** |

This matches the tracked `d20_repair` table and `AUDIT_ANSWERS.md` §3.2 exactly (the
`actions` count differs from the dialogue list because S2 proposals are separate). The claim
`E_SCHEMA_MISSING_FIELD [rationale] = 0` in both fresh arms is true; the D16 class was
`missing_fields = {"rationale": 6}` with `missing_dialogue_rejections = 0`

### 3.3 The repeat gate genuinely did not need to fire

Recomputing normalised (`casefold`, punctuation → space, whitespace collapsed) same-agent utterance
similarity inside the 5-tick window directly from the traces: the maximum `SequenceMatcher` ratio is
**0.615** (B_d20_s2, tick 68→71); no exact repeat and nothing ≥ `0.85`. So
`repetitions_blocked = 0` is consistent with the sample, not a silently dead gate. The gate is
pinned by 7 tests and two mutations (§2), and `_last_said` persists on the single `TurnRunner`
instance created before the tick loop (`bench/ab_external.py:168`), so the production wiring exists.

---

## 4. Acceptance — D20

| # | Requirement | Verdict | Evidence |
|---|---|---|---|
| A1 | Action→decision `rationale` hoist | **pass** | `turn.py:197-205`, call `:745`; `test_action_rationale_is_hoisted_to_the_decision_level` (`test_d20_repair.py:168`) asserts `attempts == 1`, no rejection, value on both levels; mutation kills it |
| A2 | …and `dialogue` | **pass** | `turn.py:197-205` (guarded to `SPEAK_TO`); `test_dialogue_is_hoisted_when_only_the_action_carries_it` (`:188`); mutation kills it |
| A3 | Never invents or overwrites | **pass** | `turn.py:196-205`; `test_missing_rationale_everywhere_is_still_rejected` (`:209`), `test_hoist_does_not_overwrite_a_present_value` (`:228`) |
| A4 | One pass, idempotent; X2 de-dup green | **pass** | `test_hoist_is_idempotent` (`:250`); `test_x2_closeout.py` adjusted only so the missing-field fixture is now absent at **both** levels (`:421-436`) — assertion unchanged; full 308-test suite green |
| A5 | Hoists visible and digest-neutral | **pass** | `decision.py:155-160,339-341`; `test_hoisted_keys_are_counted_and_do_not_change_the_digest` (`:270`); `bench/metrics.py:417-418` |
| A6 | Parse failures attributable | **pass** | `client.py:493-521` keeps `finish_reason`/`completion_tokens`; `turn.py:728` (`_parse_failure_detail` `:280`); the pre-existing `finish_reason == "length"` branch (`turn.py:702-720`, was dead on `main` because the client discarded it) now records `E_TRUNCATED`; `test_truncated_json_is_retried_with_the_larger_budget` (`:291`), `test_broken_json_at_stop_is_one_rejection` (`:310`); live B+S2 trace has 3 `E_TRUNCATED`, all recovered on attempt 2 |
| A7 | Empty responses retried, then named | **pass** | `errors.py:73`; `turn.py:269-277,632-666`; `test_empty_response_is_retried_at_a_double_budget` (`:340`, budgets `[1600, 3200]`), `test_persistent_empty_response_is_E_EMPTY_RESPONSE_and_degrades_once` (`:353`); `E_EMPTY_RESPONSE = 0` in both fresh arms (test-only evidence, disclosed) |
| A8 | Repair message actionable | **pass** | `_repair_instruction` `turn.py:293-310`; `action_field_names` `:223`/`_ACTION_FIELDS` `:71-77` derives from `model_fields`; `test_repair_prompt_names_the_pointer_and_the_action_fields` (`:371`) uses `WAIT` **and** `SPEAK_TO`; `SYSTEM_PROMPT`/`_structured_hint` byte-identical to `main` |
| A9 | Repeat-dialogue gate wired and counted | **pass** | `_repeated_dialogue` `turn.py:430-455` (normalised exact + `DIALOGUE_SIMILARITY_THRESHOLD = 0.85`, window 5) called pre-commit at `:767`; 7 tests `:403-526`; **independent mutation**: wiring removed → 5 named tests fail (§2); traces show max in-window similarity 0.615, so `repetitions_blocked = 0` is honest |
| A10 | Telemetry and degeneracy block | **pass** | `bench/metrics.py:240-317` (degeneracy), `:417-428` (hoists/repeats/`E_EMPTY_RESPONSE`/`truncated`/`repair_outcomes`), `:473`; `test_ab_metrics_reports_repair_outcomes_and_degeneracy` (`test_ab_metrics.py:536`); keys present in both arm summaries and `ab-summary.json` |
| A11 | Fresh measurement | **pass** | §3.1–3.2: both arms 80/80, `dirty=false`, `reset_verified=true`, command + resolved model recorded, baseline not re-sampled, traces replay 80/80 with digests verified; measured tree == audited tree for `src/tests/bench` |
| A12 | Honest reporting | **partial** | Numbers are accurate and independently reproduced; zero rationale-class rejections, every occurrent parse/empty failure classified, transport separate, degeneracy and `repetitions_blocked` reported, no `< 10 %` claim. **But the causal attribution is false** (§5): the thesis and `AUDIT_ANSWERS.md` §3.3 say the 17 hoists (2 `rationale`, 15 `dialogue`) explain the 6→0 rejection drop and the attempt-1 acceptance, whereas 15 of those hoists cannot affect validation and only 2 rationale hoists occurred |
| A13 | Mechanical gate | **pass (documented artefacts)** | 308 + 45 + 6 tests green; ruff/mypy clean; `make audit` 2 fail / 1 warn / 8 info in the fresh worktree, `main` 0/0; both FAILs are the gitignored/untracked link targets, the WARN is the mandated `ch5.md` edit (§7) |

Measurement summary (tracked): `B_d20` 23 turns / 23 attempts / 0 multi-attempt / 0 strict schema
repairs / 0 transport failures / 17 hoists / 0 repeats blocked / 0 `E_EMPTY_RESPONSE` / 0 truncated,
`completed_tasks=1`, 123 events kept / 24 dropped, TTFT p50/p95 2806/6788 ms, tick mean 1590.5 ms;
`B_d20_with_s2` 25 / 29 / 4 / **1** (`E_REF_UNKNOWN_NODE`) / 0 / 19 / 0 / 0 / 3 `E_TRUNCATED` (all
recovered on attempt 2), 4 `E_STALE_SNAPSHOT` degraded turns, 120/27 events, TTFT 3366/8535 ms, tick
mean 2596.2 ms. Degeneracy block: no verbatim duplicates, but 6-gram reuse **rises** (B 2.88 % →
15.97 %, B+S2 3.89 % → 6.27 %) and opener diversity falls — reported, not claimed as improvement.

---

## 5. Blocker for this gate — A12 attribution (docs-only fix)

The measured numbers are right; the explanation attached to them is not.

**Where**

- `docs/thesis/ch5.md:209`: “…odrzucenia `E_SCHEMA_MISSING_FIELD` spadły z sześciu do zera,
  **ponieważ** normalizator przenosi teraz `action.<TYPE>.rationale` i `action.<TYPE>.dialogue` na
  poziom decyzji (17 przeniesień: 2 `rationale`, 15 `dialogue`).”
- `docs/engineering/AUDIT_ANSWERS.md:2992-2995`: “…the normaliser hoisted 2 + 15 values in B … **instead
  of rejecting them**. This is the direct behavioural reason for `schema_repairs = 0` in B; the 17
  hoists are also why B accepts those turns on attempt 1.”

**Why it is false**

- Decision-level `dialogue` is **optional** (`domain/decision.py:230`), while `rationale` is required
  (`:233`). A payload whose dialogue exists only inside `action.SPEAK_TO` was already valid in D16 —
  confirmed by the D16 baseline metrics: `missing_fields = {"rationale": 6}`,
  `missing_dialogue_rejections = 0`. Therefore the 15 dialogue hoists cannot have prevented any
  rejection or repair attempt, in either arm.
- Only **2** rationale hoists occurred in `B_d20` (3 in B+S2). That cannot account for six D16
  `E_SCHEMA_MISSING_FIELD` rejections. If the hoist had been absent, at most 2 of the 23 fresh turns
  would have become repairs (`schema_repairs` ≈ 2/23 ≈ 8.7 %), not 6. The remaining D16 rejections
  have no counterpart in the fresh sample, which is also a different sample (23 turns vs 25) with
  no prompt/model change.
- The statement “the 17 hoists are also why B accepts those turns on attempt 1” is therefore
  inaccurate for 15 of the 17 hoists; those turns would have been accepted on attempt 1 anyway.

This is the same class of finding the D16 round-43 audit recorded as a PARTIAL (attribution), and
the evidence contract A12 explicitly requires honest reporting. The remedy is a documentation
correction, not a code or measurement change: the 6→0 observation may be stated as a fact about the
sample (“no `E_SCHEMA_MISSING_FIELD` occurred in either fresh arm; 2 rationale values were hoisted”),
but not as a causal consequence of the 17 hoists.

---

## 6. Scope check

`git diff --name-only main...HEAD` contains: `src/**` (normaliser/repeat gate/`E_EMPTY_RESPONSE`/
stream reason+usage, plus the bench-only scripted fixture), `tests/**`, `bench/metrics.py`,
`bench/ab_external.py`, generated `benchmarks/results/**` + `benchmarks/evidence/**`,
`docs/thesis/ch5.md` and `AUDIT_ANSWERS.md`. It does **not** contain `TASKS.md`, `BACKLOG.md`,
`README.md`, the DOCX, `world/**`, `scripts/**`, `Makefile` or CI. No parked D15/D17/D18/D19 item was
implemented. Two adjacent changes are disclosed and justified in the answers:

- `src/socius_engine/simulation/scripted_inference.py` — deterministic per-agent dialogue cycle, no
  randomness, first line per agent preserved; used only by the mock bench/evidence harnesses
  (`cli/commands/bench.py`, `bench/evidence.py`), never by the A/B or the product turn path. It exists
  because the new gate would otherwise degrade mock runs for a harness-authored repeat; the mock
  artefacts were re-stamped accordingly (audit INFO `only docs/artefacts changed since`).
- `test_x2_closeout.py:421-436` — payload fixture only; the missing-field diagnostic assertion is
  unchanged and still exercised (value now absent at both levels).

The D16 baseline summaries changed **additively** only (new D20 metric keys + degeneracy; the
original values and `commit = d95d966`, `dirty=false` are untouched), so the baseline was not
re-sampled or rewritten. The contract’s per-arm block is split across the same tracked
`ab-summary.json` (provenance + full metrics under `B_d20`/`B_d20_with_s2`, the repair subset under
`d20_repair.arms`); that is acceptable but worth noting for readers.

---

## 7. Environment/known artefacts — not findings

- **`FAIL link` ×2** (`docs/thesis/README.md` → `praca … .pages`, `Architektura … .pdf`): the
  targets are gitignored/untracked and exist only in the main checkout, so a fresh worktree’s
  filesystem link check fails. `main` reports `0 fail, 0 warn` because those ignored files are
  present there. This is the documented fresh-worktree artefact (TD-010 / WORKFLOW), unchanged by
  D20.
- **`WARN thesis` (DOCX older than sources):** expected — `docs/thesis/ch5.md` changed. The DOCX is
  outside the implementer/auditor write surface; rebuild it on `main` after merge
  (`docs/thesis/DOCX_NOTES.md`).
- **Benchmark stamp:** both CSVs stamped `0062d2dc…`, `dirty=False`; `git diff 0062d2d..HEAD -- src
  tests bench` is empty, so the stamp is valid (the audit reports it as INFO).
- The CI `audit` job runs `tools/audit_repo.py` on a fresh checkout, where the same two link FAILs
  occur for the same pre-existing reason (TD-010), not because of this branch.

---

## 8. Verdict and required remediation

**PARTIAL — not ready for merge.** The technical gate is sound: T1–T5 are implemented, each with a
test that fails when the behaviour is removed (independently mutated), the fresh arms are real,
trace-replay-verified, provenance-complete and independently recomputed, and A1–A11 + A13 hold. The
reason for PARTIAL is A12: the thesis (`ch5.md:209`) and `AUDIT_ANSWERS.md` §3.3 attribute the
6→0 `E_SCHEMA_MISSING_FIELD` drop and the attempt-1 acceptance of the fresh B arm to 17 hoists, but
15 of those hoists are validation-inert (decision-level `dialogue` is optional) and only 2 rationale
hoists occurred. This is a reporting correction, not a code or measurement defect.

Required remediation for this gate (docs only, no new scope, no re-measurement):

1. `docs/thesis/ch5.md:209` — replace the causal “ponieważ … 17 przeniesień” clause with the measured
   statement: no `E_SCHEMA_MISSING_FIELD` occurred in either fresh arm; the normaliser hoisted 2
   `rationale` values in `B_d20` (3 in B+S2) and 15/16 `dialogue` values, and the dialogue hoists are
   telemetry because decision-level `dialogue` is optional; the 6→0 difference is also a different
   sample (23 vs 25 turns) and is not attributable to the hoist alone.
2. `docs/engineering/AUDIT_ANSWERS.md:2988-2997` — same correction: remove “instead of rejecting
   them” for dialogue and “the 17 hoists are also why B accepts those turns on attempt 1”; state the
   upper bound that only the 2 rationale hoists can affect validation (at most 2/23).
3. Re-run the unit/contract/e2e suite and `make audit` on the corrected tree, record the change in a
   `D20-R2` answer, and request a re-audit. No `src`, `tests`, `bench`, artefact or stamp change is
   needed; `AUDIT_ANSWERS.md` is allowed to change only because a re-audit follows.

After that correction the gate can be PASS. The README status row was deliberately **not** updated
(the gate has not passed; the auditor adds it only after a passing gate).
