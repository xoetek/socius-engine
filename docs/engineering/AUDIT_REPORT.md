# AUDIT_REPORT

Gate: D20
Commit: f8f4645f21f354cdce6cf4145d0ad83c965c0420
Verdict: PASS
Ready for merge: yes
Waiver: none
Benchmark: fresh D20 arms measured at `0062d2dc4c7890be04dafe2ea7de4941a2efd5aa` (`dirty=false`); mock bench stamped `0062d2dc4c7890be04dafe2ea7de4941a2efd5aa` (`dirty=False`)

> Round 46 — re-audit of `feature/d20-repair` after the D20-R2 remediation (docs-only) of the
> round-45 PARTIAL. Evidence read from this worktree: `AUDIT_ANSWERS.md` `D20-R2` (line 3122
> onward), `D20-R1`, `TASKS.md` §D20, the branch diff `main...HEAD`, the tracked summaries/artefacts
> and the untracked traces. Read-only: no `src/**`, `tests/**`, `bench/**`, `benchmarks/**`,
> `world/**`, `scripts/**`, `Makefile`, DOCX, `TASKS.md` or `BACKLOG.md` was edited. Only this file
> was written; nothing was merged or pushed.

**Phase (actual).** Feature audit, re-audit of D20-R2. `TASKS.md` carries `Gate: D20`,
`Worktree: .worktrees/d20-repair`, `Branch: feature/d20-repair`, `Lifecycle: implementing`
(advisory per `WORKFLOW.md` “State model”); the implementer’s state is
`AUDIT_ANSWERS.md` → `Status: READY_FOR_AUDIT`, `Round: D20-R2`.

---

## 1. Tree audited

| Field | Value |
|---|---|
| Worktree | `.worktrees/d20-repair` (resolved by `scripts/gate-root.sh --status`) |
| Branch | `feature/d20-repair` |
| Audited commit (branch HEAD) | `f8f4645f21f354cdce6cf4145d0ad83c965c0420` |
| Measured commit (both fresh arms) | `0062d2dc4c7890be04dafe2ea7de4941a2efd5aa` (`dirty=false`) |
| Round-45 audited commit | `6dd1bdb736ab785afd71ac710078d1cfe74eb0c9` (PARTIAL, attribution only) |
| Remediation commit | `f8f4645` — `docs/engineering/AUDIT_ANSWERS.md`, `docs/thesis/ch5.md` only |
| `main` | `648de2ce3ff7dc6fd776c70f4648d13ec2fe3b07` — **contained** (`git merge-base --is-ancestor main HEAD` rc=0) |
| `git status --porcelain` | empty at start and before this report was written |
| `scripts/gate-root.sh --status` | `Gate: D20`; `Contains main: yes`; `Clean: yes` |

**The remediation is docs-only and the technical tree is unchanged.** Independent checks:

```text
$ git diff --stat 6dd1bdb..HEAD -- src tests bench benchmarks scripts world Makefile \
    'docs/thesis/praca inzynierska Marcin Nisio.docx'
(empty)
$ git show --stat --oneline f8f4645
f8f4645 D20-R2: correct the A12 attribution (docs only)
 docs/engineering/AUDIT_ANSWERS.md | 100 ++++++++++++++++++++++++++++++++++++--
 docs/thesis/ch5.md                |   2 +-
 2 files changed, 96 insertions(+), 6 deletions(-)
$ git diff --name-only 6dd1bdb..HEAD
docs/engineering/AUDIT_ANSWERS.md
docs/engineering/AUDIT_REPORT.md   # round-45 auditor report (metadata)
docs/thesis/ch5.md
```

The only difference between the measured tree and HEAD for `src`/`tests`/`bench`/artefacts is still
none, so the round-45 measurement and its replay-verified traces describe HEAD.

---

## 2. Commands run (exact, at `f8f4645`)

Run from `.worktrees/d20-repair`; caches redirected to `/tmp` because the worktree `.runtime` cache
is not writable (environment workaround only).

| Command | Output |
|---|---|
| `UV_CACHE_DIR=/tmp/d20r3-uv uv run pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `308 passed in 2.36s` |
| `DOCKER_HOST=tcp://localhost:2375 TESTCONTAINERS_HOST_OVERRIDE=localhost … pytest tests/integration …` | `45 passed in 15.50s` |
| `DOCKER_HOST=… … pytest tests/concurrency …` | `6 passed in 28.09s` |
| `RUFF_CACHE_DIR=/tmp/d20r3-ruff make UV_CACHE_DIR=/tmp/d20r3-uv lint` | `All checks passed!` / `147 files already formatted` |
| `MYPY_CACHE_DIR=/tmp/d20r3-mypy make UV_CACHE_DIR=/tmp/d20r3-uv typecheck` | `Success: no issues found in 47 source files` |
| `make UV_CACHE_DIR=/tmp/d20r3-uv audit` | `audit: 2 fail, 1 warn, 8 info` — the two documented fresh-worktree link FAILs + the DOCX WARN (§6) |
| `uv run python tools/audit_repo.py` (from `main`) | `audit: 0 fail, 0 warn, 8 info` |
| `uv run socius replay …/ab-armB-d20/trace.jsonl --verify-checksums` | `replay ok 80 ticks (80 COMMIT, 0 degraded), digests verified` |
| `uv run socius replay …/ab-armB-s2-d20/trace.jsonl --verify-checksums` | `replay ok 80 ticks (80 COMMIT, 4 degraded), digests verified` |

Round-45 mutation evidence remains valid because the `src` bytes are identical: removing the repeat
wiring (`turn.py:767`) kills 5 named tests; disabling the hoist loop (`turn.py:197`) kills 11 tests
(scratch copy, no repository file edited).

---

## 3. The round-45 blocker — resolved

**Finding (round 45).** `ch5.md` and `AUDIT_ANSWERS.md` §3.3 claimed the 17 hoists caused the
`E_SCHEMA_MISSING_FIELD` 6→0 drop and the attempt-1 acceptance of the fresh B arm. That was false:
decision-level `dialogue` is optional (`decision.py:230`) while `rationale` is required (`:233`),
D16 recorded `missing_dialogue_rejections = 0`, and only 2 rationale hoists occurred in `B_d20`.

**Correction (D20-R2).** The causal clauses are gone; the corrected text states the measured facts
and the bound:

- `docs/thesis/ch5.md:209` — “odrzucenia `E_SCHEMA_MISSING_FIELD` w tej próbce **nie wystąpiły**
  (w D16: sześć). Normalizator przeniósł na poziom decyzji 2 wartości `rationale` (3 w B+S2) i 15
  wartości `dialogue` (16 w B+S2), ale tylko przeniesienie `rationale` może zmienić wynik walidacji:
  poziom decyzji `dialogue` jest opcjonalny … Brak tych odrzuceń dotyczy innej próbki (23 tury wobec
  25 w D16), więc nie jest przypisywany samym przeniesieniom; górna granica wpływu przeniesień
  `rationale` na naprawy to 2 z 23 tur.”
- `AUDIT_ANSWERS.md:2989-2999` (§3.3) — same correction: only `rationale` can change validation, the
  dialogue hoists are telemetry, the upper bound is 2 of 23 turns, the 6→0 difference is a different
  sample and is **not attributed** to the 17 hoists; `multi_attempt_turns = 0` is a fact about the
  sample, not a consequence of the dialogue hoists.

**Independent verification of every corrected number** (from the tracked summaries, not the prose):

| claim | verified value | source |
|---|---|---|
| D16 `E_SCHEMA_MISSING_FIELD` count | `6` (`missing_fields = {"rationale": 6}`; `missing_dialogue_rejections = 0`) | `ab-armB-d16/summary.json` |
| `B_d20` rationale / dialogue hoists | `2` / `15` (total 17) in 23 turns | `ab-armB-d20/summary.json` |
| `B_d20_with_s2` rationale / dialogue hoists | `3` / `16` (total 19) in 25 turns | `ab-armB-s2-d20/summary.json` |
| `E_SCHEMA_MISSING_FIELD` in both fresh arms | `0` | both arm summaries (recomputed from traces in round 45) |
| decision-level `dialogue` optional / `rationale` required | `Field(None, …)` at `decision.py:230` / `Field(min_length=1)` at `:233` | source |

The replacement sentence is a chronological + bound statement, not a causal claim; the measured
numbers are unchanged. The `D20-R2` section also records that no re-measurement was performed or
needed. This resolves the round-45 blocker.

---

## 4. Acceptance — D20

All items were verified in round 45 on the same `src`/`tests`/`bench`/artefact bytes; the suite,
lint, typecheck, integration, concurrency, audit, replay and provenance checks were re-run at
`f8f4645` in §2. Summary:

| # | Requirement | Verdict | Evidence |
|---|---|---|---|
| A1 | Action→decision `rationale` hoist | **pass** | `turn.py:197-205`, call `:745`; `test_d20_repair.py:168`; mutation kills it |
| A2 | …and `dialogue` | **pass** | `turn.py:197-205`; `test_d20_repair.py:188`; mutation kills it |
| A3 | Never invents or overwrites | **pass** | `turn.py:196-205`; tests `:209,228` |
| A4 | One pass, idempotent; X2 de-dup green | **pass** | test `:250`; `test_x2_closeout.py:421-436` fixture-only adjustment; 308-test suite green |
| A5 | Hoists visible and digest-neutral | **pass** | `decision.py:157-160,339-341`; test `:270` |
| A6 | Parse failures attributable | **pass** | `client.py:493-521`; `turn.py:702-720,728`; tests `:291,310`; live B+S2 has 3 `E_TRUNCATED`, all recovered on attempt 2 |
| A7 | Empty responses retried, then named | **pass** | `errors.py:73`; `turn.py:632-666`; tests `:340,353`; `E_EMPTY_RESPONSE = 0` in both arms (test-only evidence, disclosed) |
| A8 | Repair message actionable | **pass** | `turn.py:223,293-310` (model-derived field list); test `:371` (WAIT + SPEAK_TO); prompts byte-identical to `main` |
| A9 | Repeat-dialogue gate wired and counted | **pass** | `turn.py:430-455`, call `:767`; 7 tests; independent mutation → 5 tests fail; traces show max in-window similarity 0.615 (< 0.85), so `repetitions_blocked = 0` is consistent, not dead code |
| A10 | Telemetry and degeneracy block | **pass** | `bench/metrics.py:240-317,417-428,473`; `test_ab_metrics.py:536`; keys in both arm summaries and `ab-summary.json` |
| A11 | Fresh measurement | **pass** | both arms 80/80, `commit = 0062d2d`, `dirty=false`, `reset_verified=true`, same resolved `DeepSeek-V4.1-Flash`, baseline `B_d16` not re-sampled; both traces replay 80/80 with digests verified |
| A12 | Honest reporting | **pass** | corrected §3 (round-45 blocker); zero rationale-class rejections, 2 rationality-relevant hoists in B / 3 in B+S2, dialogue hoists classified as telemetry, upper bound 2/23, different-sample caveat, transport separate, degeneracy reported as non-improving, no `< 10 %` claim |
| A13 | Mechanical gate | **pass (documented artefacts)** | §2: 308 + 45 + 6 tests, ruff/mypy clean, audit 2 fresh-worktree link FAILs + DOCX WARN (`main 0/0`), benchmark stamp `0062d2d` valid |

Measurement (tracked `d20_repair`, unchanged): `B_d20` 23 turns / 23 attempts / 0 multi-attempt /
0 strict schema repairs / 0 transport failures / 17 hoists (2 rationale, 15 dialogue) / 0 repeats
blocked / 0 `E_EMPTY_RESPONSE` / 0 truncated, 1 task completed, 123/24 events kept/dropped, TTFT
p50/p95 2806/6788 ms; `B_d20_with_s2` 25 / 29 / 4 / **1** (`E_REF_UNKNOWN_NODE`) / 0 / 19 / 0 / 0 /
3 `E_TRUNCATED` (all recovered on attempt 2), 4 `E_STALE_SNAPSHOT` degraded, 120/27 events, TTFT
3366/8535 ms. Degeneracy: no verbatim duplicates, but 6-gram reuse rises (2.88 % → 15.97 % in B,
3.89 % → 6.27 % in B+S2) and opener diversity falls — reported, not claimed as improvement.

---

## 5. Scope check

`git diff --name-only main...HEAD` contains `src/**` (normaliser, repeat gate, `E_EMPTY_RESPONSE`,
stream reason/usage, plus the bench-only scripted fixture), `tests/**`, `bench/metrics.py`,
`bench/ab_external.py`, generated `benchmarks/results/**` + `benchmarks/evidence/**`,
`docs/thesis/ch5.md`, `AUDIT_ANSWERS.md` and the auditor’s `AUDIT_REPORT.md`. It does **not** contain
`TASKS.md`, `BACKLOG.md`, `README.md`, the DOCX, `world/**`, `scripts/**`, `Makefile` or CI, and no
parked D15/D17/D18/D19 item was implemented. The two disclosed adjacent changes remain justified:
the deterministic `scripted_inference.py` fixture (bench-only, no product path, re-stamped mock
artefacts) and the `test_x2_closeout.py:421-436` payload fixture (assertion unchanged). The D16
baseline summary changes are additive only; `commit = d95d966`, `dirty=false` and all original
values are preserved.

---

## 6. Environment/known artefacts — not findings

- **`FAIL link` ×2** (`docs/thesis/README.md` → `praca … .pages`, `Architektura … .pdf`): the
  targets are gitignored/untracked and exist only in the main checkout, so a fresh worktree’s
  filesystem link check fails; `main` reports `0 fail, 0 warn` because those files are present
  there. Documented fresh-worktree artefact (TD-010 / WORKFLOW), unchanged by D20.
- **`WARN thesis` (DOCX older than sources):** expected — `docs/thesis/ch5.md` changed in this
  gate. The DOCX is outside the implementer/auditor write surface; rebuild it on `main` after merge
  (`docs/thesis/DOCX_NOTES.md`). **Do not** change it on the branch after this audited commit.
- **Benchmark stamp:** both CSVs stamped `0062d2dc…`, `dirty=False`; no `src`/`tests`/`bench` change
  since, so the audit reports “only docs/artefacts changed since” (INFO).
- The CI `audit` job runs `tools/audit_repo.py` on a fresh checkout, where the same two link FAILs
  occur for the same pre-existing reason (TD-010), not because of this branch.

---

## 7. Verdict

**PASS — ready for merge.** The round-45 blocker is remediated exactly as required: the false causal
attribution is removed from `docs/thesis/ch5.md:209` and `AUDIT_ANSWERS.md` §3.3, replaced by the
measured facts and the 2/23 upper bound, with the different-sample caveat; every corrected number
was independently checked against the tracked summaries. The remediation is docs-only
(`6dd1bdb..HEAD -- src tests bench benchmarks` empty), the full mechanical gate is green at
`f8f4645` (308 unit/contract/e2e, 45 integration, 6 concurrency, ruff, mypy), both fresh traces
replay 80/80 with verified digests, and A1–A13 hold. A12 is now accurate.

Non-blocking follow-ups (not merge prerequisites): rebuild the DOCX on `main` after merge; the
README status row remains auditor-owned and may be added as an allowed post-audit metadata change
(the task instruction here was to commit only `AUDIT_REPORT.md`, so it was not touched).

The auditor’s PASS is the only thing that closes D20. There is no post-merge audit.
