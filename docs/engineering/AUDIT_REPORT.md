# AUDIT_REPORT

Gate: D21
Commit: 9d5df64cc6cba04f424c16f5dd72f6ac290f4e36
Verdict: PASS
Ready for merge: yes
Waiver: none
Benchmark: fresh D21 arms measured at `39ea820a5e060eab3612c5f573399605a0ca23fe` (base, `dirty=false`) and `329ef3bd67554d27a5756a72a4a482d4effe0795` (treatment, `dirty=false`); mock bench stamped `920a48a93d074dc211adde3cf33ded8aa93de5a5` (`dirty=False`), no `src`/`tests`/`bench` change since

> Round 48 — re-audit of `feature/d21-prompt-contract` for gate **D21** after the D21-R2 remediation of
> the round-47 FAIL. Evidence read from the active worktree (never from `main`’s older copies):
> `AUDIT_ANSWERS.md` → `D21-R2` (line 3550 onward) and `D21-R1`, `TASKS.md` §D21 **including the
> architect’s amendment**, the branch diff, the tracked arm summaries and the untracked traces.
> Read-only audit: no `src/**`, `tests/**`, `bench/**`, `benchmarks/**`, `world/**`, `scripts/**`,
> `Makefile`, DOCX, `TASKS.md` or `BACKLOG.md` was edited. Only this file was written; nothing was
> merged or pushed.

**Phase (actual).** Feature audit, second round of D21. `TASKS.md` carries `Gate: D21`,
`Worktree: .worktrees/d21-prompt-contract`, `Branch: feature/d21-prompt-contract`,
`Lifecycle: planned` (advisory per `WORKFLOW.md` “State model”). The implementer’s state is
`AUDIT_ANSWERS.md` → `Status: READY_FOR_AUDIT`, `Round: D21-R2`.

---

## 1. Tree audited — the round-47 blocker is resolved

| Field | Value |
|---|---|
| Worktree | `.worktrees/d21-prompt-contract` (resolved by `scripts/gate-root.sh --status`) |
| Branch | `feature/d21-prompt-contract` (matches `TASKS.md`) |
| Audited commit (branch HEAD) | `9d5df64cc6cba04f424c16f5dd72f6ac290f4e36` |
| `main` | `d3e3c39c9618b0be39a40002edbb2274cdc48b17` — **contained** |
| Merge commit | `73c4e81` — brings the binding amendment `d3e3c39` (`docs/engineering/TASKS.md` only) |
| Remediation commit | `9d5df64` — `docs/engineering/AUDIT_ANSWERS.md` only |
| `scripts/gate-root.sh --require-clean --require-main` | exit **0**; `Contains main: yes`; `Clean: yes` |

```text
$ scripts/gate-root.sh --status
Gate: D21
Lifecycle: planned
Branch: feature/d21-prompt-contract
Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d21-prompt-contract
HEAD: 9d5df64
Contains main: yes
Clean: yes

$ scripts/gate-root.sh --require-clean --require-main; echo rc=$?
/Users/marcinnisio/Repos/socius-engine/.worktrees/d21-prompt-contract
rc=0
```

The amendment is now inside the audited tree, so the contract tension round 47 reported is closed by
the contract itself rather than by the implementer’s note:

```text
$ grep -n "Amendment, 2026-10-25" docs/engineering/TASKS.md
66:**Amendment, 2026-10-25 (architect).** … `rationale` is **required on every action** …
$ git diff --quiet main..HEAD -- docs/engineering/TASKS.md docs/engineering/BACKLOG.md; echo rc=$?
rc=0          # the branch does not modify either contract file
```

**The remediation is docs-only and the measured tree is unchanged.** Independent check:

```text
$ git diff --stat 329ef3b..HEAD -- src tests bench
(empty)
$ git diff --name-only 914bb8f..HEAD
docs/engineering/AUDIT_ANSWERS.md
docs/engineering/AUDIT_REPORT.md   # round-47 auditor report (metadata)
docs/engineering/TASKS.md          # the amendment, via the merge of main
$ git diff --stat 914bb8f..HEAD -- benchmarks
(empty)
```

So both arms, all tracked summaries and both traces still describe HEAD’s `src`/`tests`/`bench` bytes;
no re-measurement was required and none was claimed.

---

## 2. Commands run (exact, in `.worktrees/d21-prompt-contract` at `9d5df64`)

Cache dirs redirected to `/tmp` because the worktree’s linked `.runtime` cache is read-only here
(environment workaround only; `make lint` without it fails with
`error: Could not acquire lock … Operation not permitted`, as the implementer documents).

| Command | Output |
|---|---|
| `uv run --python 3.11 pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `314 passed in 2.37s` |
| `uv run --python 3.11 pytest tests/unit/test_d21_prompt_contract.py tests/unit/test_ab_external.py tests/unit/test_d20_repair.py …` | `31 passed in 0.16s` |
| `DOCKER_HOST=tcp://localhost:2375 TESTCONTAINERS_HOST_OVERRIDE=localhost … pytest tests/integration …` | `45 passed in 13.70s` |
| `DOCKER_HOST=… … pytest tests/concurrency …` | `6 passed in 28.67s` |
| `make UV_CACHE_DIR=/tmp/audit-d21r2-uv RUFF_CACHE_DIR=… lint` | `All checks passed!` / `148 files already formatted` |
| `make UV_CACHE_DIR=/tmp/audit-d21r2-uv MYPY_CACHE_DIR=… typecheck` | `Success: no issues found in 47 source files` |
| `make UV_CACHE_DIR=/tmp/audit-d21r2-uv audit` | `audit: 0 fail, 1 warn, 8 info` — the DOCX `WARN` only |
| `uv run --python 3.11 socius replay …/ab-armB-d21-base/trace.jsonl --verify-checksums` | `replay ok 80 ticks (80 COMMIT, 1 degraded), digests verified` |
| `uv run --python 3.11 socius replay …/ab-armB-d21/trace.jsonl --verify-checksums` | `replay ok 80 ticks (80 COMMIT, 0 degraded), digests verified` |

The only `WARN` is `DOCX is older than its sources` — the documented mtime artefact
(`tools/audit_repo.py:134-145`, TD-010b), expected here because `docs/thesis/ch5.md` changed in this
gate; the DOCX is rebuilt on `main` after merge (`docs/thesis/DOCX_NOTES.md`) and is outside the
branch write surface. Neither `FAIL link` row from the auditor instruction reproduced (fixed in
`f688a3d`), and the same command reports `0 fail, 0 warn, 8 info` on `main`, so there is no code
finding here.

---

## 3. Acceptance — D21

| # | Requirement | Verdict | Evidence (independently verified) |
|---|---|---|---|
| A1 | Hint advertises `rationale` once, at the decision level | **pass** | `orchestrator/turn.py:550-551` (envelope line carries `"rationale":"<powod>"`), `:553-561` (six action shapes with no `rationale`); `tests/unit/test_d21_prompt_contract.py:155` `test_hint_advertises_rationale_once` asserts `assembled.count('"rationale":') == 1`, the single occurrence being the envelope line |
| A2 | Every action shape still lists its required fields | **pass** | `turn.py:553-561`; `test_d21_prompt_contract.py:173` `test_hint_lists_every_action_field`; cross-checked against the live models — required sets are `WAIT {type}`+`duration_ticks`, `MOVE_TO {type,target_location_id}`, `SPEAK_TO {type,target_agent_id,dialogue}`, `INTERACT_WITH {type,target_object_id,verb}`, `BEGIN_TASK {type,task_id}`, `COMPLETE_TASK {type,task_id,outcome}`, all listed. The only model-required field **not** advertised is `rationale`, which is exactly what the amendment (`TASKS.md:66-78`) authorises and explains |
| A3 | Hoist still works; nothing is relaxed | **pass** | `turn.py:196-203` (action→decision) and `:204-211` (decision→action) unchanged in this gate; `test_d21_prompt_contract.py:186` `test_action_only_rationale_still_validates`, `:202` `test_missing_rationale_everywhere_is_still_rejected`; mutation 2 below |
| A4 | Treatment `hoisted_key_histogram.rationale == 0` **and** the amendment’s inversion stated | **pass** | tracked `ab-summary.json` → `d21_prompt_contract.arms.B_d21.hoisted_key_histogram = {"action.rationale": 22, "dialogue": 14}` (no `rationale` key) vs base `{"action.rationale": 1, "dialogue": 12, "rationale": 2}`; `action.rationale` = **22/22** turns (base 1/21), total `hoisted_keys` **15 → 36**. A4 and A10 rows now state the inversion in the acceptance table itself, and §6.2 records the coupling |
| A5 | No repair-class regression, read against the noise floor | **pass** | treatment `schema_repairs` 0 (base 0), `truncated` 0 (base 1), `transport_failures` 0/0, `multi_attempt_turns` 0 (base 1); the ±1-turn difference is the noise band the contract recorded, and no repair-rate claim is made |
| A6 | Degeneracy block reported, not claimed | **pass** | both arm summaries carry `degeneracy`; the evidence reports the treatment as **worse** on opener ratio (0.4167 → 0.1429), 6-gram reuse (2.73 % → 17.03 %), engine vocabulary (0.0 → 0.3571, `tick`×5) and MATTR-50 (0.9354 → 0.8506) |
| A7 | Prompt scope | **pass** | `git diff main..HEAD -- …/context_builder.py` empty; `SYSTEM_PROMPT` AST-literal-equal and byte-equal (529 bytes both sides); entire `turn.py` diff is 6 lines in / 6 out, all inside the six action literals — envelope line, `Zasady:` line and the `supports_json_schema` trigger untouched |
| A8 | Fresh, attributable arms | **pass** | both summaries `dirty=false`, `ticks_completed=80/80`, `reset_verified=true`, identical `model_resolved` (`deepseek-flash` / `DeepSeek-V4.1-Flash`), commands recorded; both traces replayed by the auditor at the merged tree with verified digests; no `src`/`tests`/`bench` change after the treatment commit `329ef3b` |
| A9 | Mechanical gate | **pass** | §2: 314 + 45 + 6 tests green, ruff check + format clean, mypy strict clean (47 files), `make audit` 0 fail / 1 warn / 8 info |
| A10 | Honest reporting | **pass** | direction stated as `rationale` hoists 2–3 → 0 **and** `action.rationale` 1/21 → 22/22 with total hoists 15 → 36, i.e. “the ambiguity moved, not eliminated”; zero action→decision hoists is framed as a mechanism claim; no repair-rate, quality or `< 10 %` claim; `repetitions_blocked=0` and `E_EMPTY_RESPONSE=0` disclosed as test-only evidence |

### 3.1 Acceptance tests have teeth (independent mutation, repository untouched)

`src/` was copied to `/tmp` and put on `PYTHONPATH`; no worktree file was modified
(`git status --porcelain` empty before and after):

```text
# mutation 1 — put ,"rationale":"..." back on all six action lines (undoes D21-T1)
$ PYTHONPATH=/tmp/mut-r2 uv run --python 3.11 pytest tests/unit/test_d21_prompt_contract.py -q …
2 failed, 2 passed in 0.13s
FAILED test_hint_advertises_rationale_once
FAILED test_hint_lists_every_action_field

# mutation 2 (round 47, identical src bytes) — disable the D16 action→decision hoist
$ PYTHONPATH=/tmp/mut-src2 uv run --python 3.11 pytest tests/unit/test_d21_prompt_contract.py -q …
1 failed, 3 passed in 0.10s
FAILED test_action_only_rationale_still_validates   (KeyError: 'rationale')
```

The Definition of done (“removing the edit makes at least one named test fail”) is satisfied, and the
safety net in A3 also has teeth.

### 3.2 The measured pair (recomputed from the tracked summaries, not from prose)

| metric | `B_d21_base` (`39ea820`) | `B_d21` (`329ef3b`) |
|---|---|---|
| ticks / `dirty` / `reset_verified` | 80/80, `false`, `true` | 80/80, `false`, `true` |
| `model_resolved.id` | `deepseek-flash` | `deepseek-flash` (identical) |
| turns / attempts / multi-attempt | 21 / 22 / 1 | 22 / 22 / 0 |
| strict `schema_repairs` | 0 | 0 |
| `truncated` / `transport_failures` / `E_EMPTY_RESPONSE` | 1 / 0 / 0 | 0 / 0 / 0 |
| `errors` | `E_CYPHER_LEAK` 1, `E_TRUNCATED` 1 | `{}` |
| `missing_fields` | `{"/rationale": 1}` | `{}` |
| `hoisted_keys` | **15** | **36** |
| `hoisted_key_histogram` | `{action.rationale: 1, dialogue: 12, rationale: 2}` | `{action.rationale: 22, dialogue: 14}` — **`rationale` absent = 0** |
| `decision_rationale_missing_rejections` | 0 | 0 |
| `repetitions_blocked` / `dropped_keys` | 0 / 0 | 0 / 0 |
| `completed_tasks` | 1 | 1 |
| degeneracy `mattr_50` | 0.9354 | 0.8506 |

`ab-summary.json` matches these key-for-key and records `arm_B_d21_base_commit` / `arm_B_d21_commit` /
`*_dirty` provenance. The two arm summaries are tracked (`git ls-files benchmarks/results/external` →
12 files, working tree clean); the traces are gitignored by policy and were replayed in this worktree
(§2). **A4 holds on both readings**: action→decision `rationale` = 0 of 22 turns, and the amendment’s
stricter requirement `action.rationale` = 22/22 with total hoists rising 15 → 36 (because
`ActionBase.rationale` is `Field(min_length=1)` on an `extra="forbid"` base and the D16 down-hoist at
`turn.py:204-211` supplies it before validation).

---

## 4. Scope check

`git diff --name-only main..HEAD` (14 files): `src/socius_engine/orchestrator/turn.py` (±6 hint
lines), `tests/unit/test_d21_prompt_contract.py` (new), `tests/unit/test_ab_external.py` (two
assembler tests), `bench/ab_external.py` (D21 arm constants, trace checks, `d21_prompt_contract`
table), the three tracked `benchmarks/results/external/ab-*d21*` summaries plus the re-stamped
`benchmarks/results/{summary,ablations/summary}.{csv,json}`, `docs/thesis/ch5.md` (D21 paragraph),
`docs/engineering/AUDIT_ANSWERS.md` and this auditor report.

Verified absent: `TASKS.md` (identical to `main`), `BACKLOG.md` (identical to `main`), `README.md`,
`context_builder.py`, `world/**`, `scripts/**`, `.github/**`, `Makefile`, the DOCX. No parked item was
implemented early — D22 (brevity rule), D23 (settleability), D21-a (threshold recalibration) and D24
(PDF rendering) remain untouched; `git diff main..HEAD -- docs/engineering/TASKS.md
docs/engineering/BACKLOG.md` is empty, so the branch does not rewrite the contract or the backlog.

---

## 5. Blockers

None.

Non-blocking observations (not merge prerequisites):

1. `README.md:49` still reads “**D20 (active)**”; the status table has no D21 row. The row is
   auditor-owned, but this round’s instruction was to commit only `AUDIT_REPORT.md`, so it was left
   untouched — `merge-gate` accepts `README.md` as post-audit metadata if the architect wants it
   added before merging.
2. `truncated` 1 → 0 and `multi_attempt_turns` 1 → 0 are inside the contract’s recorded ±1-turn noise
   band; the report states this and makes no repair-rate claim, which is correct.
3. `repetitions_blocked = 0` and `E_EMPTY_RESPONSE = 0` in both arms remain test-only evidence; both
   the implementer and this report say so.
4. The base arm’s single `missing_fields {"/rationale": 1}` belongs to the truncated turn, not to a
   schema-shape mistake (`decision_rationale_missing_rejections = 0` in both arms); the artefact and
   the prose agree.

---

## 6. Verdict

**PASS — ready for merge.** The round-47 blocker is resolved exactly as required: `main`
(`d3e3c39`, the binding D21 amendment) is contained, `--require-clean --require-main` exits 0, and the
remediation is docs-only with `git diff 329ef3b..HEAD -- src tests bench` empty, so the recorded arms
and their replay-verified traces describe the audited bytes. The evidence was brought in line with the
amendment — A4/A10/§3.3/§6.2 now state the inversion explicitly (`action.rationale` 22/22 vs 1/21,
total hoists 15 → 36, “the ambiguity moved, not eliminated”, coupling to the D16 down-hoist recorded)
and no “hoists eliminated” claim is made.

Verified independently at `9d5df64`: A1–A10 hold; 314 unit/contract/e2e, 45 integration and 6
concurrency tests pass; ruff check + format and mypy strict are clean; `make audit` reports 0 fail
(one documented DOCX-mtime WARN, 8 INFO); both traces replay 80/80 with verified digests; the
acceptance tests fail under two independent mutations of the current `src`; the diff stays inside
§D21 and implements no parked item.

The auditor’s PASS is the only thing that closes D21. There is no post-merge audit.
