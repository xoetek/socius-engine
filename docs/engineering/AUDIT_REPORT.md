# AUDIT_REPORT

Gate: D21
Commit: 914bb8ff8cdffe747e2d5ec6263e99bb2041aa71
Verdict: FAIL
Ready for merge: no
Waiver: none
Benchmark: fresh D21 arms measured at `39ea820…` (base, `dirty=false`) and `329ef3b…` (treatment, `dirty=false`); mock bench stamped `920a48a93d074dc211adde3cf33ded8aa93de5a5` (`dirty=False`)

> Round 47 — first audit of `feature/d21-prompt-contract` for gate **D21**. Evidence read from the
> active worktree (not `main`): `AUDIT_ANSWERS.md` → `D21-R1` (§1–§7), `TASKS.md` §D21 as read from
> `main` by `scripts/gate-root.sh`, the branch diff, the tracked arm summaries and the untracked
> traces. Read-only audit: no `src/**`, `tests/**`, `bench/**`, `benchmarks/**`, `world/**`,
> `scripts/**`, `Makefile`, DOCX, `TASKS.md` or `BACKLOG.md` was edited. Only this file was written;
> nothing was merged or pushed.

**Phase (actual).** Feature audit, first round of D21. `TASKS.md` carries `Gate: D21`,
`Worktree: .worktrees/d21-prompt-contract`, `Branch: feature/d21-prompt-contract`,
`Lifecycle: planned` (advisory per `WORKFLOW.md` “State model”). The implementer’s state is
`AUDIT_ANSWERS.md` → `Status: READY_FOR_AUDIT`, `Round: D21-R1`.

---

## 1. Tree audited — and the one blocker

| Field | Value |
|---|---|
| Worktree | `.worktrees/d21-prompt-contract` (resolved by `scripts/gate-root.sh --status`) |
| Branch | `feature/d21-prompt-contract` (matches `TASKS.md`) |
| Branch HEAD audited | `914bb8ff8cdffe747e2d5ec6263e99bb2041aa71` |
| Measured commits | base `39ea820a5e060eab3612c5f573399605a0ca23fe`, treatment `329ef3bd67554d27a5756a72a4a482d4effe0795` (both `dirty=false`) |
| Merge base with `main` | `6c38f12b7a702bcfaf79097d0a7efb4cd982180d` |
| `main` | `d3e3c39c9618b0be39a40002edbb2274cdc48b17` — **NOT contained** |
| `git status --porcelain` | empty at start, during the audit and before this report was written |
| `scripts/gate-root.sh --status` | `Gate: D21`; `Contains main: no`; `Clean: yes` |

**Blocker: the audited worktree does not contain current `main`.** `main` advanced after the
implementer’s merge by exactly one contract commit, and that commit is *binding on this gate*:

```text
$ scripts/gate-root.sh --require-clean --require-main
gate-root: /Users/marcinnisio/Repos/socius-engine/.worktrees/d21-prompt-contract does not contain current main
gate-root: run: git -C …/.worktrees/d21-prompt-contract merge main
$ echo $?
2

$ git merge-base --is-ancestor main HEAD; echo rc=$?
rc=1

$ git log --oneline 6c38f12..main
d3e3c39 gate: D21 — reconcile the hint/schema tension (action.rationale is required, hoist is load-bearing)

$ git show --stat --oneline d3e3c39
d3e3c39 gate: D21 — reconcile the hint/schema tension (action.rationale is required, hoist is load-bearing)
 docs/engineering/TASKS.md | 15 +++++++++++++++
 1 file changed, 15 insertions(+)
```

`WORKFLOW.md` §“Worktree lifecycle and approvals” (step 3) requires the auditor’s tree to be clean
**and to contain `main`**, and states that a main-behind worktree is a FAIL that the auditor must not
repair; this document’s own instruction repeats it (“If the worktree is missing, dirty or does not
contain main, return FAIL”). The auditor does not merge, so this round cannot be a PASS.

The delta is not a formality. The missing amendment is the architect’s reconciliation of the very
contract tension this gate touches (`ActionBase.rationale` is required on every action — verified
below — while D21-T1.2 removes it from every hint shape). Consequences:

- read from the branch, `docs/engineering/TASKS.md` still contains the pre-amendment text, so §6.2 of
  `AUDIT_ANSWERS.md` (“the gate contract’s parenthetical … is factually wrong”) is the only record of
  how that tension was decided; the architect’s decision (amendment, 22/22 `action.rationale`, total
  hoists rise 15 → 36, no “hoists eliminated” claim admissible) is not in the audited tree;
- `merge-gate`/`preflight` would *tolerate* a `TASKS.md`-only main delta (`scripts/preflight.sh:81`,
  `scripts/merge-gate.sh:80`), so this is not a merge-safety finding — it is the audit precondition
  and the contract-consistency finding. Merging `main` costs one commit and no code change.

**Everything below was still executed and independently verified**, so the implementer knows that the
remediation is a merge plus a re-run, not a redesign. No requirement A1–A10 failed on the bytes
audited; the verdict is FAIL solely on the tree precondition.

---

## 2. Commands run (exact, in `.worktrees/d21-prompt-contract` at `914bb8f`)

`.runtime`/cache dirs redirected to `/tmp` because the worktree’s linked `.runtime` cache is not
writable (environment workaround only, no repository change; `make lint` without the override fails
with `error: Could not acquire lock … Operation not permitted`, exactly as `AUDIT_ANSWERS.md` §5
describes).

| Command | Output |
|---|---|
| `uv run --python 3.11 pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `314 passed in 2.33s` |
| `uv run --python 3.11 pytest tests/unit/test_d21_prompt_contract.py -o addopts="" -q -p no:cacheprovider` | `4 passed in 0.06s` |
| `DOCKER_HOST=tcp://localhost:2375 TESTCONTAINERS_HOST_OVERRIDE=localhost … pytest tests/integration …` | `45 passed in 13.72s` |
| `DOCKER_HOST=… … pytest tests/concurrency …` | `6 passed in 33.39s` |
| `make UV_CACHE_DIR=/tmp/audit-d21-uv RUFF_CACHE_DIR=/tmp/audit-d21-ruff lint` | `All checks passed!` / `148 files already formatted` |
| `make UV_CACHE_DIR=/tmp/audit-d21-uv MYPY_CACHE_DIR=/tmp/audit-d21-mypy typecheck` | `Success: no issues found in 47 source files` |
| `make UV_CACHE_DIR=/tmp/audit-d21-uv audit` | `audit: 0 fail, 1 warn, 8 info` — the DOCX WARN only |
| `uv run python tools/audit_repo.py` (from `main`) | `audit: 0 fail, 0 warn, 8 info` |
| `uv run --python 3.11 socius replay …/ab-armB-d21-base/trace.jsonl --verify-checksums` | `replay ok 80 ticks (80 COMMIT, 1 degraded), digests verified` |
| `uv run --python 3.11 socius replay …/ab-armB-d21/trace.jsonl --verify-checksums` | `replay ok 80 ticks (80 COMMIT, 0 degraded), digests verified` |

The audit’s own `FAIL link`×2 prediction did **not** reproduce: `docs/thesis/README.md` now uses code
spans (`f688a3d`), so this worktree reports `0 fail`, one `WARN thesis` (DOCX older than sources —
mtimes, TD-010b) which `main` also would report for a changed `ch5.md`. Not a finding.

---

## 3. Acceptance — D21

| # | Requirement | Verdict | Evidence (independent) |
|---|---|---|---|
| A1 | Hint advertises `rationale` once, at the decision level | **pass** | `orchestrator/turn.py:550-551` (envelope carries `"rationale":"<powod>"`), `:553-561` (six action shapes, no `rationale`); `tests/unit/test_d21_prompt_contract.py:155` `test_hint_advertises_rationale_once` (`assembled.count('"rationale":') == 1`) |
| A2 | Every action shape still lists its required fields | **pass** | `turn.py:553-561`; `test_d21_prompt_contract.py:173` `test_hint_lists_every_action_field`; compared against the live models (`model_fields`): `WAIT {type,duration_ticks}`, `MOVE_TO {type,target_location_id}`, `SPEAK_TO {type,target_agent_id,dialogue,tone}`, `INTERACT_WITH {type,target_object_id,verb}`, `BEGIN_TASK {type,task_id}`, `COMPLETE_TASK {type,task_id,outcome}` — the **only** model-required field not advertised is `rationale`, which is exactly what `d3e3c39` reconciles (§1) |
| A3 | Hoist still works; nothing relaxed | **pass** | `turn.py:196-203` (action→decision) unchanged; `test_d21_prompt_contract.py:186` `test_action_only_rationale_still_validates`, `:202` `test_missing_rationale_everywhere_is_still_rejected`; independent mutation below |
| A4 | Treatment `hoisted_key_histogram.rationale == 0` | **pass** | `ab-summary.json` → `d21_prompt_contract.arms.B_d21.hoisted_key_histogram = {"action.rationale": 22, "dialogue": 14}` (no `rationale` key); base `= {"action.rationale": 1, "dialogue": 12, "rationale": 2}`. Direction 2–3 → 0, inside the noise band `{2,3}` the contract recorded |
| A5 | No repair-class regression, read against the noise floor | **pass** | treatment `schema_repairs` 0 (base 0), `truncated` 0 (base 1), `transport_failures` 0/0, `multi_attempt_turns` 0 (base 1) — ≤ as required, ±1 turn treated as noise, no repair-rate claim made |
| A6 | Degeneracy block reported, not claimed | **pass** | both arm summaries carry `degeneracy`; `AUDIT_ANSWERS.md` §3.4 reports the treatment as **worse** on opener ratio (0.4167 → 0.1429), 6-gram reuse (2.73 % → 17.03 %), engine-vocabulary (0.0 → 0.3571, `tick`×5) and MATTR-50 (0.9354 → 0.8506) |
| A7 | Prompt scope | **pass** | `git diff 6c38f12..HEAD -- src/socius_engine/orchestrator/context_builder.py` → empty; whole `turn.py` diff is 6 lines in / 6 out, all inside the six action literals; envelope line, `Zasady:` line, trigger condition and `SYSTEM_PROMPT` untouched |
| A8 | Fresh, attributable arms | **pass** | both summaries `dirty=false`, `ticks_completed=80/80`, `reset_verified=true`, identical `model_resolved` `{id: deepseek-flash, name: DeepSeek-V4.1-Flash}`; commands recorded; both traces replay 80/80 with verified digests (§2); no `src`/`tests`/`bench` change after `329ef3b` (`git diff --stat 329ef3b..HEAD` = artefacts/docs only) |
| A9 | Mechanical gate | **pass** | §2: 314 + 45 + 6 tests, ruff + format clean, mypy strict clean, `make audit` 0 fail / 1 warn (DOCX mtime) / 8 info. Note the readme-link FAILs the instruction warns about do **not** occur here any more |
| A10 | Honest reporting | **pass** | §3.3/§3.5 and the new `ch5.md` paragraph state the inversion the amendment demands (`action.rationale` 1 → 22 of 22 turns, total hoists 15 → 36), call zero action→decision hoists a **mechanism** claim, make no repair-rate/quality/`< 10 %` claim, and disclose that `repetitions_blocked=0` and `E_EMPTY_RESPONSE=0` are test-only evidence |

### 3.1 Independent mutation of the acceptance tests (no repository file edited)

Copies of `src/` were made in `/tmp` and put on `PYTHONPATH`; the worktree was never modified
(`git status --porcelain` empty before and after).

```text
# mutation 1 — put ,"rationale":"..." back on all six action lines (undoes D21-T1)
$ cp -r src /tmp/mut-src && <patch /tmp/mut-src/socius_engine/orchestrator/turn.py>
$ PYTHONPATH=/tmp/mut-src uv run --python 3.11 pytest tests/unit/test_d21_prompt_contract.py -q …
2 failed, 2 passed in 0.10s
FAILED test_hint_advertises_rationale_once
FAILED test_hint_lists_every_action_field

# mutation 2 — disable the D16 action→decision hoist: `for field in ("rationale","dialogue"):` → `for field in ():`
$ PYTHONPATH=/tmp/mut-src2 uv run --python 3.11 pytest tests/unit/test_d21_prompt_contract.py -q …
1 failed, 3 passed in 0.10s
FAILED test_action_only_rationale_still_validates   (KeyError: 'rationale')
```

So the tests have teeth in both directions, exactly as `AUDIT_ANSWERS.md` §2 claims; the D21-Definition
of done (“removing the edit makes at least one named test fail”) is satisfied.

### 3.2 The measured pair (recomputed from the tracked summaries, not from prose)

| metric | `B_d21_base` (`39ea820`) | `B_d21` (`329ef3b`) |
|---|---|---|
| ticks / dirty / reset | 80/80, `false`, `true` | 80/80, `false`, `true` |
| turns / attempts / multi-attempt | 21 / 22 / 1 | 22 / 22 / 0 |
| strict `schema_repairs` | 0 | 0 |
| `truncated` / `transport_failures` / `E_EMPTY_RESPONSE` | 1 / 0 / 0 | 0 / 0 / 0 |
| `errors` | `E_CYPHER_LEAK` 1, `E_TRUNCATED` 1 | `{}` |
| `missing_fields` | `{"/rationale": 1}` | `{}` |
| `hoisted_keys` | 15 | 36 |
| `hoisted_key_histogram` | `{action.rationale: 1, dialogue: 12, rationale: 2}` | `{action.rationale: 22, dialogue: 14}` |
| `decision_rationale_missing_rejections` | 0 | 0 |
| `repetitions_blocked` / `dropped_keys` | 0 / 0 | 0 / 0 |
| `completed_tasks` | 1 | 1 |
| degeneracy (`mattr_50`) | 0.9354 | 0.8506 |

`ab-summary.json` `d21_prompt_contract` matches these values key-for-key, and its
`arm_B_d21_base_commit` / `arm_B_d21_commit` / `*_dirty` provenance fields are `39ea820…` /
`329ef3b…` / `false`. The two arm summaries are tracked (`git ls-files`); the traces are gitignored by
policy and were replayed in this worktree (§2). A4 is therefore satisfied on the treatment side
(`rationale` absent = 0) and the amendment’s stronger requirement is met as well
(`action.rationale` = 22/22 turns, i.e. ≈100 %, because `ActionBase.rationale` is
`Field(min_length=1)` on a `extra="forbid"` base and the down-hoist at `turn.py:204-211` supplies it).

---

## 4. Scope check

`git diff --stat main...HEAD` (13 files) contains exactly: `src/socius_engine/orchestrator/turn.py`
(±6 hint lines), `tests/unit/test_d21_prompt_contract.py` (new), `tests/unit/test_ab_external.py`
(2 assembler tests), `bench/ab_external.py` (D21 arm constants, trace checks, `d21_prompt_contract`
table), the three tracked `benchmarks/results/external/ab-*d21*` summaries plus the re-stamped
`benchmarks/results/{summary,ablations/summary}.{csv,json}`, `docs/thesis/ch5.md` (D21 paragraph) and
`docs/engineering/AUDIT_ANSWERS.md` (D21-R1).

Verified absent: `TASKS.md`, `BACKLOG.md`, `README.md` (status row untouched, still auditor-owned),
`orchestrator/context_builder.py`, `world/**`, `scripts/**`, `Makefile`, CI, the DOCX, and every parked
item (D22 brevity rule, D23 settleability, D21-a threshold recalibration, D24 PDF) — none was
implemented early. `git diff 6c38f12..HEAD -- docs/engineering/TASKS.md` is empty, so the branch does
not edit the contract; it simply does not carry the architect’s later amendment (§1).

One non-source path appears in `git diff 329ef3b..HEAD` (`uv.toml`, `.github/workflows/ci.yml`,
`docs/engineering/{BACKLOG,TASKS,WORKFLOW}.md`) — all of it arrives from `main` merges
(`17c2b77`, `4349f4a`, `dc38251`, `10795fe`, `9e6b7c9`, `6c38f12`), not from implementer commits.

---

## 5. Blockers

1. **The audited worktree does not contain current `main`** (`d3e3c39`, `docs/engineering/TASKS.md`,
   the D21 amendment that reconciles D21-T1.2 with the required `ActionBase.rationale`). Per
   `WORKFLOW.md` and this role’s instructions, a main-behind worktree is a FAIL and the auditor does
   not repair it. `scripts/gate-root.sh --require-clean --require-main` exits 2.

No other blocker. A1–A10 hold on the bytes audited; the mechanical gate is green; the measurement is
tracked, `dirty=false`, replay-verified and honest about its limits.

---

## 6. Required remediation for this gate

1. `git -C .worktrees/d21-prompt-contract merge main` (brings `d3e3c39`; no code conflict expected,
   the branch does not touch `TASKS.md`). Then re-run the gate from the merged tree:
   `pytest tests/unit tests/contract tests/e2e`, `pytest tests/integration`,
   `pytest tests/concurrency`, `make lint`, `make typecheck`, `make audit` — all with
   `UV_CACHE_DIR=/tmp/…` (the linked `.runtime` cache is read-only from the worktree).
2. Bring `AUDIT_ANSWERS.md` `D21-R1` in line with the amendment that is now in the tree, so the
   evidence does not contradict the contract it is attached to:
   - §6.2 currently reports the `TASKS.md` parenthetical as “factually wrong” and offers the
     implementation as a deviation. The architect has since reconciled it (`d3e3c39`); restate §6.2
     as **resolved by the amendment**, keeping the recorded coupling (the hint and the D16 down-hoist
     cannot change independently; a future narrowing of that hoist must re-advertise
     `action.rationale` first).
   - In §0/A4 and §3.3, state the amendment’s explicit numbers in the acceptance row itself:
     `hoisted_key_histogram.action.rationale` = 22/22 turns (base 1/21) and total hoists 15 → 36, with
     “the ambiguity moved, not eliminated”. The data is already in §3.3; the requirement is that A10
     says it explicitly in the acceptance table, and it currently frames A4 only as “2–3 → 0”.
   - Confirm the claim that the two arms were run **first** (base at `39ea820`, treatment at
     `329ef3b`) is still exactly true after the merge — `git diff --stat 329ef3b..HEAD` must stay free
     of `src/`, `tests/` and `bench/` changes; if the merge changes any of those, the treatment arm is
     stale and must be re-measured in one window with a fresh `B_d21_base` (D21-T3).
3. Commit only the evidence/doc changes, keep the tree clean (any untracked path outside
   `benchmarks/`, `traces/`, `.runtime/` stamps `dirty=true` and invalidates an arm — that is what
   forced the base re-run at 17:07), then request a fresh audit. The auditor will re-check the
   precondition first; the substantive checks in §3 above do not need to be redone from scratch
   unless `src/`/`tests/`/`bench/` or an artefact changes.

**Do not** rebuild the DOCX on the branch and **do not** touch the README status row in this round:
the DOCX `WARN` is the documented post-merge hand-off (`docs/thesis/DOCX_NOTES.md`) and the README row
is written by the auditor only after a passing gate.

---

## 7. Verdict

**FAIL — not ready for merge.** The gate’s technical content is complete and independently verified:
the hint advertises `rationale` exactly once (`turn.py:550-551`, `:553-561`), the six action shapes
keep their required fields, both directions of the hoist are pinned by tests that fail under mutation,
the treatment’s action→decision `rationale` hoist is 0 of 22 turns against a base of 2–3, no
repair-class regression occurs, the degeneracy block is reported as worsening rather than hidden, and
the full mechanical gate (314 + 45 + 6 tests, ruff, mypy strict, `make audit` 0 fail) is green at
`914bb8f`. The verdict is FAIL on the single precondition that the audited worktree does not contain
current `main`, and the missing commit is the architect’s binding D21 amendment. One merge, one
evidence refresh and a re-run of the gate close it.

Non-blocking observations for the next round: `E_CYPHER_LEAK` (base) and `missing_fields
{"/rationale": 1}` belong to the truncated turn, not to a schema-shape mistake — the report says so
and that reading matches the artefacts; `repetitions_blocked=0` and `E_EMPTY_RESPONSE=0` remain
test-only evidence and are disclosed as such.

The auditor’s PASS is the only thing that closes D21. There is no post-merge audit.
