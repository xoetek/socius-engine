Gate: D77
Round: D77-R2
Status: READY_FOR_AUDIT

> **D77 — Verification probe at protocol v2 (run-quality roadmap #7, measurement gate).**
> Worktree `.worktrees/d77-verification-probe`, branch `feature/d77-verification-probe`.
> Branch base/`main` at run time: `b44019fde125c7545373d2cfcc1fa76cc9561592`
> (`git merge main` → `Already up to date.`; code baseline `c74b68a` = cleanup-D76).
> The two provider arms ran on that clean tree (`dirty=false`, recorded commit
> `b44019f...`); this evidence commit contains the recorded post arms, an additive artefact-shape
> test, and this file. No `src/`, prompt, harness, world, scenario, contract, DOCX or baseline arm
> was edited.
>
> **Subagents used:** none. D77 is measurement-only; the recorded provider run and the pure
> replay/prefix analysis ran in the parent session against the host loopback Neo4j/provider, and
> no source-domain edit was required (no built-in `worker`/`tester` dispatched).
>
> Environment note: `source automation/runtime/use-runtime.sh`; shared `.runtime/cache` is
> read-only in the role sandbox, so the run used
> `UV_CACHE_DIR="$PWD/.venv/.cache/uv" uv run --no-sync python benchmarks/harness/ab_external.py ...`.
> The harness writes its own command string (`ab_external.py:1012`) as `uv run python ...` with the
> same arguments; that string is preserved in both summaries. Provider: `deepseek-flash` resolved
> to `DeepSeek-V4.1-Flash`; Neo4j `bolt://localhost:7687`, database `neo4j`, serial use (no
> concurrent run). The gitignored per-arm `trace.jsonl` files are not committed.

**D77-R2 remediation (Round 145 blocker 1):** corrected only the 36-tick-matched S2 `skipped` cell
in A2 from `126` to `123`, with its trace derivation; no code, harness, prompt, summary, trace,
test, baseline or other evidence changed. Subagents used in this round: none (a single evidence
cell correction in implementer-owned `AUDIT_ANSWERS.md`; no domain edit). Trace recheck from the
committed gitignored `trace.jsonl` files: `B_d77_s42` tick 35 `system2_skipped=62` (full 69),
`B_d77_s43` tick 35 `system2_skipped=61` (full 68) → tick-35 sum **123**, full sum 137 − last-4-tick
increments 14 = **123**. Re-run in this round: `make lint` → `All checks passed!` / `285 files
already formatted`; `make typecheck` → `Success: no issues found in 98 source files`; targeted
`pytest` (`test_d77_probe_artifacts.py`, `test_d71_measurement_truth.py`,
`test_d76_ab_s2_diagnostics.py`, `test_d75_activation_pacing.py`) → `33 passed in 0.27s`;
`pytest tests/unit tests/contract tests/e2e` → `1591 passed in 6.29s`; `make audit` →
`audit: 0 fail, 0 warn, 9 info`.

## A1 — Post arms (D77-T1 / D1), flags, budget, model, horizon, serial reason; untouched baseline

**Command actually run** (identical arguments to the recorded `command` field, with `--no-sync`
and the per-worktree cache override only):

```bash
source automation/runtime/use-runtime.sh
UV_CACHE_DIR="$PWD/.venv/.cache/uv" uv run --no-sync python benchmarks/harness/ab_external.py \
  --matrix benchmarks/results/external/d77-scale-probe/matrix-spec.json \
  --scenario scenarios/scale-20.json --batch-size 16 --budget-tokens 2600000 \
  --system2-every 5 --cognitive-budget 8 --capture-rejections --pause 0 --workers 1 \
  --database neo4j --matrix-out benchmarks/results/external/d77-scale-probe
```

Matrix spec: `benchmarks/results/external/d77-scale-probe/matrix-spec.json`
(`B_d77_s42`, `B_d77_s43`; 20-agent `scenarios/scale-20.json`, seeds 42/43, 40 ticks, `planner=true`,
`s2=true`, `system2_every=5`, `cognitive_budget=8`, `database=neo4j`). This matches `TASKS.md:101-109`
(D77-D1): `--batch-size 16`, `--pause 0`, `--system2-every 5`, `--cognitive-budget 8`, declared
budget ≤ 2.6 M/arm, serial `--workers 1`. Serial reason recorded: host Neo4j 5.26 Community cannot
`CREATE DATABASE`; the harness explicitly permits a serial matrix to share one database
(`benchmarks/harness/ab_external.py:1211-1215`), so both seeds ran one after the other on `neo4j`.

| Arm | Ticks | `incomplete` / `budget_ok` | Tokens used / declared | `dirty` | Commit | Model resolved | Wall |
|---|---|---|---|---|---|---|---|
| `B_d77_s42` | **40/40** | false / true | 1,666,493 / 2,600,000 | false | `b44019f...` | `deepseek-flash` → `DeepSeek-V4.1-Flash` | 450.24 s |
| `B_d77_s43` | **40/40** | false / true | 1,808,482 / 2,600,000 | false | `b44019f...` | `deepseek-flash` → `DeepSeek-V4.1-Flash` | 566.16 s |

Matrix summary `benchmarks/results/external/d77-scale-probe/matrix-summary.json`:
`workers=1`, `completed=2`, `failed=0`, both arms `status="completed"`, `incomplete=false`,
`cognitive_budget=8`. Both arms ran with D75 pacing (D75 default 8): the D71 cap-160 burst is gone,
and both 40-tick arms fit under the 2.6 M cap (`budget_ok=true`).

Committed post-arm artefact hashes (SHA-256, working tree):

```text
0644760ac692e7560ed74201aecfeea6144a9b39f8e8c9a2f4315d7f6525dc5f  benchmarks/results/external/d77-scale-probe/matrix-spec.json
cd28ec182061c049687533e049ec0df01924c3bb258e6d9f3cf731ff378d917e  benchmarks/results/external/d77-scale-probe/matrix-summary.json
38a3fe9b1e64edd573e653d394e1dfc7df1a3aaea0a685207c6712cfdf54a869  benchmarks/results/external/d77-scale-probe/B_d77_s42/summary.json
3f55fbd66ae0cd2ea63dbc2cf5c8978ae47c4dc93fbafe9df96c6596ede10c5f  benchmarks/results/external/d77-scale-probe/B_d77_s43/summary.json
```

**Baseline arms reused untouched (D77-D2).** `git diff --name-only main -- benchmarks/results/external/d71-scale-probe`
is empty, and the additive test `tests/unit/test_d77_probe_artifacts.py:37`
(`test_d71_baseline_arms_are_untouched`, lines 21-26 pin hashes) fails if any baseline byte moves:

```text
30ea9e656e9a14d2e3a9422b9b36f4ef054f04a9cbb2336696b8b1a3148aaa77  benchmarks/results/external/d71-scale-probe/matrix-spec.json
cb7c58f5f329a456cf3ff4b1d8691a5d89fb01eb6afa393bd65a438f228cadcf  benchmarks/results/external/d71-scale-probe/matrix-summary.json
9c923d42728a16e0bfce4e030883c0106e39823b6b90a283ec4a1bb491a0d068  benchmarks/results/external/d71-scale-probe/B_d71_s42/summary.json
fe77326397a6bf0fd5fd6ccc954b758ea0fcf953e54ee090e195736cd59fcc22  benchmarks/results/external/d71-scale-probe/B_d71_s43/summary.json
```

Baseline flags: both D71 arms `ticks_completed=36` / `ticks_requested=40`, `incomplete=true`,
`budget_ok=false`, `dirty=false`, commit `b58261c...`, `DeepSeek-V4.1-Flash` (asserted in the same
test). No D71–D76 arm was re-run or edited.

## A2 — D71 baseline → D77 post close-out table (D77-T2 / D2–D3)

**36-tick-matched method.** D71 arms stopped at 36 ticks, D77 arms completed 40. For tick-sensitive
metrics, the D77 first-36-tick values were recomputed from the committed run's gitignored
`trace.jsonl` through the same harness metric functions (`metrics_from_reports` at
`benchmarks/harness/metrics.py:2977`, using the same `_scenario_effects` descriptor); the
reconstruction was first validated against the committed full-40 summary and matched every checked
metric/evaluation/degeneracy/answerhood/society value exactly. Provider token usage is an arm total
only (no per-tick token series exists), so tokens are compared as **tokens per tick** (the D71
per-tick rate option in D77-D2). S2 `committed` uses the summary's `produced_at_tick` list; the
trace's cumulative `system2_committed` at tick 35 is 4 (s42) / 5 (s43) because a tick-35 proposal
lands a tick later (disclosed as an observation in A8). S2 `skipped` at 36-tick match is the trace's
cumulative `system2_skipped` at tick 35: 62 (s42) + 61 (s43) = **123**, which also equals the full
40-tick total 137 (69 + 68) minus the last-4-tick increments (7 + 7 = 14). This corrects the
D77-R1 cell that read `126` (Round 145 blocker).

Values are `seed 42 / seed 43` and `pooled` where a pooled ratio is honest.

| Metric | D71 baseline (36/40 ticks) | D77 post (40/40 ticks) | D77 36-tick matched |
|---|---|---|---|
| **Turns** | 358 / 332; **690** | 210 / 239; **449** | 178 / 207; **385** |
| **Tokens** (`usage.total_tokens`; per-tick) | 2,609,584 / 2,696,017; **5,305,601** (**73,689/tick**) | 1,666,493 / 1,808,482; **3,474,975** (**43,437/tick**) | arm-total usage only → per-tick **43,437/tick** vs **73,689/tick** (−41.1 %) |
| **Closures / claims** (`verified_task_closures` / `claims_completed_tasks`; precision) | 24/29, 25/29; **49/58** (0.8448) | 21/27, 21/31; **42/58** (0.7241) | 17/21, 20/27; **37/48** (0.7708) |
| **Degraded** (all `E_SCHEMA_TYPE`) | 9/358, 18/332; **27/690 = 3.91 %** | 8/210, 8/239; **16/449 = 3.56 %** | 7/178, 5/207; **12/385 = 3.12 %** |
| **`id_leakage` speech** (`utterances_with_id/scanned`; matches) | 46/231, 35/193; **81/424 = 19.10 %** (matches 85) | 19/117, 47/137; **66/254 = 25.98 %** (matches 80) | 10/97, 40/119; **50/216 = 23.15 %** (matches 60) |
| **`id_leakage` S2 summaries** (`with_id/scanned`) | 0/1, 4/4; **4/5** | 0/5, 1/6; **1/11** | same produced-tick split: **1/11** |
| **`name_match_ratio`** (`named_matches/addresses_checked`) | 0.9004 (208/231), 0.8497 (164/193); **372/424 = 0.8774** | 0.9487 (111/117), 0.9270 (127/137); **238/254 = 0.9370** | 0.9485 (92/97), 0.9160 (109/119); **201/216 = 0.9306** |
| **`answered_lexical@5`** | 43/82, 29/101; **72/183 = 39.34 %** | 17/39, 30/51; **47/90 = 52.22 %** | 15/34, 28/48; **43/82 = 52.44 %** |
| **`answered_any@5`** | 49/82, 36/101; **85/183 = 46.45 %** | 21/39, 33/51; **54/90 = 60.00 %** | 19/34, 31/48; **50/82 = 60.98 %** |
| **Questions** (`answerhood.questions`) | 82 / 101; **183** | 39 / 51; **90** | 34 / 48; **82** |
| **`reply_was_question@5`** | 8 / 7; **15** | 4 / 9; **13** | 4 / 9; **13** |
| **`tick_distance@5`** | `{1:77, 2:4, 3:2, 4:2}` | `{1:50, 2:1, 3:1, 4:1, 5:1}` | `{1:46, 2:1, 3:1, 4:1, 5:1}` |
| **`questions_in_horizon_window@5` / `answerable@5`** | 21/18; **39 / 144** | 6/4; **10 / 80** | 6/5; **11 / 71** |
| **`distinct_opener_ratio`** | 0.2165 / 0.2228 (avg 0.2197) | 0.3504 / 0.3796 (avg 0.3650) | 0.4124 / 0.4202 (avg 0.4163) |
| **`six_gram_reuse`** (`reused_ratio`) | 0.0155 / 0.0059 (avg 0.0107) | 0.0234 / 0.0296 (avg 0.0265) | 0.0184 / 0.0272 (avg 0.0228) |
| **`agents_silent` / fairness** | 0/0; utterances 231/193; share max 0.0996/0.1192, min 0.0216/0.0155; entropy 0.9731/0.9519 | 0/0; utterances 117/137; share max 0.1197/0.1241, min 0.0171/0.0146; entropy 0.9493/0.9545 | 0/0; utterances 97/119; share max 0.1443/0.1261, min 0.0103/0.0168; entropy 0.9273/0.9534 |
| **Per-tick active** (`max_active`; `ticks_at_cap`; mean ratio) | max **20/20**; cap 160 → 0/0; mean ratio **0.4972 / 0.4611** (avg 0.4791) | max **8/8**; cap 8 → **22/29 (51/80)**; mean ratio **0.2625 / 0.2988** (avg 0.2807) | max 8/8; cap 8 → **18/25 (43/72)**; mean ratio 0.2472 / 0.2875 (avg 0.2673) |
| **Active histogram** | s42 `{0:10, 7:3, 8:3, 9:3, 10:1, 14:1, 15:1, 16:5, 17:3, 18:2, 20:4}`; s43 `{0:10, 6:2, 7:4, 8:2, 10:1, 12:3, 14:1, 15:6, 16:2, 17:1, 18:1, 19:1, 20:2}` | s42 `{0:10, 3:3, 4:2, 5:2, 7:1, 8:22}`; s43 `{0:10, 7:1, 8:29}` | s42 `{0:10, 3:3, 4:2, 5:2, 7:1, 8:18}`; s43 `{0:10, 7:1, 8:25}` |
| **S2 calls / committed / skipped** | 6/6 = **12** calls; **5** committed (1+4); 127 skipped | 6/6 = **12** calls; **11** committed (5+6); 137 skipped | 5+5 = **10** calls (running at tick 35); **11** committed by produced tick; **123** skipped (s42 62 + s43 61 at tick 35; = 137 − 14) |
| **S2 committed by kind** | `REFLECTION` **5** (1+4) | `REFLECTION` **10** (5+5), `TASK_CREATION` **1** (0+1), `RELATIONSHIP_DELTA` **0** | `REFLECTION` **10**, `TASK_CREATION` **1**, `RELATIONSHIP_DELTA` **0** |
| **S2 rejected reasons** | `E_EVIDENCE_UNRESOLVED` **5**, `E_SCHEMA_TYPE` **1** (6 total) | `E_EVIDENCE_UNRESOLVED` **1** (s42 only; s43 0), 1 total | 1 (`E_EVIDENCE_UNRESOLVED` at s42 tick 26; s43 0) |
| **`relationship_deltas` / trust-graph edges** | **0 / 0**; edges 19 / 19 | **0 / 0**; edges 19 / 19 | **0 / 0** |
| **Threads** (`count`; `longest`; `both`; `with_commit`) | 82/83 (165); 20/11; 41/31 (72); 26/25 (51) | 54/59 (113); 9/12; 23/27 (50); 22/20 (42) | 43/52 (95); 8/12; 21/25 (46); 14/19 (33) |
| **Speak / move / improv commits** | 231/193 (424) / 34/49 (83) / 8/0 (8) | 117/137 (254) / 23/20 (43) / 1/2 (3) | 97/119 (216) / 19/17 (36) / 1/2 (3) |

Citations: field definitions live in `benchmarks/harness/metrics.py:651` (`id_leakage_from_texts`),
`:1053` (`degeneracy_from_reports`), `:1133` (`answerhood_from_reports`), `:2174`
(`evaluation_from_reports`), `:2573` (`society_from_reports`), `:2977` (`metrics_from_reports`);
activation/S2 summary blocks in `benchmarks/harness/ab_external.py:602-634`; budget/incomplete flags
in `:405-469`; `dirty`/command in `:1000-1012`.

## A3 — Feature-firing column for D73–D76 (counts; zero = negative result)

D77's own activation count (per D77-D5, features that fired) = **4 of 4 roadmap features have a
non-zero firing count**, with D76's `RELATIONSHIP_DELTA` sub-feature at **0** (negative).

| Feature | Fires? | Count in the recorded D77 sample (s42 / s43 / pooled) |
|---|---|---|
| **D73** names beside keys | **yes** | Named target addresses (`named_matches/addresses_checked`): **111/117**, **127/137**, **238/254 (93.7 %)**. Prompt bodies were not captured (`capture_prompts=false`), so the committed artefacts expose the D73 address-validity/naming count, not a raw rendered-name occurrence count (A8). |
| **D74** question follow-through | **yes** | Questions **21+33 = 54/90** answered any@5, **17+30 = 47/90** answered lexical@5; `reply_was_question@5` **13**; `tick_distance@5` `{1:50, 2:1, 3:1, 4:1, 5:1}` (all 54 have a distance, 50 at 1 tick). |
| **D75** staggered activation | **yes** | Active cap 8 hit on **22/40** (s42) + **29/40** (s43) = **51/80 ticks at cap**; `max_active=8/8`; active histogram above. |
| **D76** S2 short-horizon social updating | **yes (partial; negative sub-feature)** | S2 committed **5/6 = 11** proposals across **2 kinds**: `REFLECTION` **10**, `TASK_CREATION` **1**; `RELATIONSHIP_DELTA` **0** (negative); S2 rejected **1** (`E_EVIDENCE_UNRESOLVED`, s42). S2 calls 12. |

## A4 — Negatives, regressions, and the uncapped-baseline confound

1. **`RELATIONSHIP_DELTA` remains 0** — both baseline (0/0) and post (0/0), `relationship_deltas=0`
   on both seeds. D76's negative persists as expected; the new S2 commits were `REFLECTION` (10) and
   one `TASK_CREATION` (the first non-`REFLECTION` S2 commit in the probe), not relationship deltas.
2. **`id_leakage` in speech is worse pooled** — 81/424 = 19.10 % → 66/254 = 25.98 % at full horizon
   (50/216 = 23.15 % at 36-tick match; matches 85 → 80). Seed 42 improved 19.91 % → 16.24 %
   (matches 48 → 19), but seed 43 regressed 18.13 % → 34.31 % (matches 37 → 61). Every speech leak
   is `agent_id` (e.g. `agenta_0008`, `agent_0012`); D73's names did not remove id strings from
   speech. S2 id leakage improved sharply: 4/5 → 1/11 S2 summaries leak (the remaining one is
   `item_0000` in s43).
3. **Pacing tradeoff (D75) is real and visible** — 36-tick-matched turns fell 690 → 385 (−44.2 %),
   speak commits 424 → 216, verified closures 49 → 37 (−24.5 %), claims 58 → 48,
   `task_claim_precision` 0.8448 → 0.7708 (full 40-tick: 42 closures / 58 claims, precision 0.7241);
   throughput per world-day 13.33/13.89 → 10.5/10.5. Tokens per tick fell 73,689 → 43,437 (−41.1 %),
   and total tokens fell 5.31 M (36 ticks) → 3.47 M (40 ticks). Degraded rate was slightly lower
   pooled (3.91 % → 3.56 % full; 3.12 % 36-tick matched; all `E_SCHEMA_TYPE`), but seed 42 was
   higher than its baseline (2.51 % → 3.81 %).
4. **Question follow-through moved up as a ratio, not as raw count** — answered lexical@5
   39.34 % → 52.22 % pooled (36-matched 52.44 %; +13.1 pp), answered any@5 46.45 % → 60.00 %
   (36-matched 60.98 %). Raw answered questions fell (lexical 72 → 47; any 85 → 54; questions
   183 → 90) because pacing reduced total turns. `distinct_opener_ratio` rose (0.2197 → 0.3650 avg),
   `six_gram_reuse` also rose (0.0107 → 0.0265 avg) — a mixed dialogue-quality signal.
5. **Fairness held** — `agents_silent=0` on every arm/seed; speech entropy 0.9731/0.9519 →
   0.9493/0.9545; max share 0.0996/0.1192 → 0.1197/0.1241 (slightly less even, no silent agent).
6. **Confound disclosed (D77-D4).** The D71 baseline ran the old uncapped activation budget (160:
   15–20 active per tick after 10 routine-only ticks), while D77 runs the cap-8 scheduler (D75).
   The pooled delta therefore confounds D75's pacing with D73/D74/D76; it cannot attribute the
   deltas to individual features. Also: two seeds (42/43), one provider (`DeepSeek-V4.1-Flash`),
   one world (`scale-20`), 40 ticks = 2 world-days (baseline 36 ticks = 1.8 world-days);
   `answered_lexical` is a disclosed lexical proxy, not comprehension; D71's old summary has no
   `activation_scheduler` block, so baseline active counts are derived as `20 - routine_per_tick`
   (consistent with D77 trace where `cognitive_active + routine_count == 20` on every tick).

## A5 — Honest reading + roadmap close-out + open threads (D77-T3 / D4)

**What moved.** The D74 question-follow-through ratio is higher on both seeds and in both pooled
views (36-tick matched `answered_lexical@5` +13.1 pp, `answered_any@5` +14.5 pp) — an observed
association under the new tree, not a causal claim because the pacing cap is also in. D75 pacing
held under the old protocol: max active 20 → 8, tokens/tick −41 %, tokens/task lower and both
40-tick arms fit the 2.6 M cap; no silent agents and no new degradation class. D73 naming raised
`name_match_ratio` 0.877 → 0.937 pooled. D76's S2 contract raised commits 5 → 11 and cut S2
rejections 6 → 1, with one non-reflection `TASK_CREATION` commit; S2 summary id leakage fell
4/5 → 1/11. Progress on `answered_*`, fairness, pacing and S2 commits is real in this sample.

**What did not move / regressed.** `RELATIONSHIP_DELTA` stayed 0 (negative persists). Speech
`id_leakage` worsened pooled (seed 43 drove it; seed 42 improved) despite names beside keys — D73's
naming hypothesis is not enough. Pacing cut raw turns/closures/claims (closures 37 vs 49 at
36-tick match; precision 0.771 vs 0.845) and throughput per world-day (13.3/13.9 → 10.5);
`six_gram_reuse` rose. These are tradeoffs to keep visible, not hidden by the token win.

**What the roadmap proved and did not prove.** The roadmap built truthful instruments (D71),
closed the manifest blind spot (D72), and tested four behaviour changes end-to-end (D73 naming,
D74 question follow-through, D75 pacing, D76 S2 contract) on recorded provider pairs; D77 is the
two-seed, 40-tick verification that the signs mostly carry over: D74 and D75 hold, D73/D76
negatives persist. It did **not** prove causality between features and the pooled deltas (uncapped
baseline + confound), nor a threshold/distribution claim: two seeds, one provider, one world, two
world-days, lexical question proxy, no second provider. The D77 close-out therefore claims
observed movement and explicitly names the confounded and negative results.

**Open threads for the future** (already anchored in architect-owned `BACKLOG.md`; this implementer
did not edit `BACKLOG.md` per the role rules — the architect's housekeeping should add/refresh the
D77 close-out entry):
- **S2 kind choice** — the model still picks `REFLECTION` even with the contract visible;
  `RELATIONSHIP_DELTA` 0 in D76 and D77 (anchor: `BACKLOG.md:300`, D76 negative).
- **Id leakage persisting in speech** despite names beside keys (anchor: `BACKLOG.md:297`, D73
  negative; D77 confirms pooled 19.1 % → 26.0 %).
- **D17 second provider still parked** (`BACKLOG.md:312`, `BACKLOG.md:1128-1130`).
- D77 itself remains a measurement gate: the post arms and the 36-tick-matched analysis are
  evidence, not a new product behaviour; the post-roadmap queue (D62 → D63 → D64 → D68 → D69 →
  D67) resumes in architect housekeeping.

## A6 — No `src/`/harness change, manifest untouched, suites/lint/mypy/audit, historical arms untouched

- **Diff scope (D77-D5):** only `benchmarks/results/external/d77-scale-probe/{matrix-spec.json,
  matrix-summary.json,B_d77_s42/summary.json,B_d77_s43/summary.json}`,
  `tests/unit/test_d77_probe_artifacts.py` and `docs/engineering/AUDIT_ANSWERS.md`. No `src/`,
  `benchmarks/harness/`, `world/`, `scenarios/`, `docs/thesis/`, DOCX, `TASKS.md`, `BACKLOG.md`,
  `AUDIT_REPORT.md`, `README.md`, or baseline arm edit; traces stay gitignored and uncommitted.
  `git diff --name-only main...HEAD -- src benchmarks/harness world scenarios docs/thesis` is empty.
- **Manifest audit:** `tools/prompt_manifest.py manifest --s2 --out /tmp/d77-manifest.json`
  produced bytes identical to the current tree's recorded D76 manifest
  `benchmarks/results/external/ab-d76-manifests/new.json` (both SHA-256
  `d2281d675ed23a31de81e041e6d42cece3ea1dacd043f4b9568a11e40399c130`). Eligibility against that
  base with `--activation-count 4 --measurement-gate`:

```json
{"activation_count": 4, "changed_fields": [], "changed_hashes": [],
 "digest_changed": false, "dispatch_changed": false,
 "manifest_pair": {"base_manifest_sha256": "c346fe6a...", "hashes_equal": true,
                   "new_manifest_sha256": "c346fe6a..."},
 "measurement_gate": true, "pair_required": true, "reasons": ["measurement_gate"],
 "verdict": "pair_required"}
```

  The only reason is the gate's `measurement_gate` flag; no prompt/behaviour/digest/dispatch hash
  moved, so no mock re-stamp is required (no `src/`/harness change; D77's recorded pair is the D71
  baseline vs D77 post arms). The D71–D76 prompt pairs remain the prompt evidence.
- **Historical arms untouched:** `git diff --name-only main -- benchmarks/results/external/d71-scale-probe`
  → empty; baseline hashes pinned by `tests/unit/test_d77_probe_artifacts.py:37`.
- **Additive test:** `tests/unit/test_d77_probe_artifacts.py` (4 tests: baseline hashes/flags,
  matrix spec, post-arm flags/budget/dirty/model, matrix summary serial aggregation).
- **Commands + outputs (from this worktree, clean-branch tree with the new test/artefacts):**

```text
$ make lint
All checks passed!
285 files already formatted
$ make typecheck
Success: no issues found in 98 source files
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY uv run --no-sync python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider
1591 passed in 6.31s
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY uv run --no-sync python -m pytest \
    tests/unit/test_d77_probe_artifacts.py tests/unit/test_d71_measurement_truth.py \
    tests/unit/test_d76_ab_s2_diagnostics.py tests/unit/test_d75_activation_pacing.py \
    -q -o addopts="" -p no:cacheprovider
33 passed in 0.28s
$ make audit
audit: 0 fail, 0 warn, 9 info
INFO bench stamped 6daf7cce97953845dcefe3204a7a114a7aa37138; benchmark-neutral cleanup since (tests/imports/deletions) benchmarks/results/summary.csv
INFO bench stamped 6daf7cce97953845dcefe3204a7a114a7aa37138; benchmark-neutral cleanup since (tests/imports/deletions) benchmarks/results/ablations/summary.csv
```

  `make audit` is 0 fail / 0 warn (the DOCX freshness check now uses the D61 digest and the thesis
  link rows are clean in this worktree); both summary rows remain `benchmark-neutral cleanup since
  (tests/imports/deletions)` at the existing `6daf7cc` stamp (no `src/`/harness change, no re-stamp
  needed). Integration/concurrency were not re-run because the engine/harness code is byte-identical
  to the audited D76 baseline; the unit/contract/e2e suite includes the new artefact checks.

## A7 — Scope boundary (`check-role-scope.sh`)

```text
$ bash automation/workflow/check-role-scope.sh implementer main
check-role-scope: OK (implementer, base=main)
$ git merge main
Already up to date.
$ git diff --name-only main...HEAD
benchmarks/results/external/d77-scale-probe/B_d77_s42/summary.json
benchmarks/results/external/d77-scale-probe/B_d77_s43/summary.json
benchmarks/results/external/d77-scale-probe/matrix-spec.json
benchmarks/results/external/d77-scale-probe/matrix-summary.json
docs/engineering/AUDIT_ANSWERS.md
tests/unit/test_d77_probe_artifacts.py
```

Nothing outside the D77 `ImplementerWrite` paths (`benchmarks/results`, `tests`,
`docs/engineering`) and the allowed D77-D5 evidence/test scope was touched; no parked item or
post-roadmap queue work was started. In D77-R2 the only working-tree change before commit is
`docs/engineering/AUDIT_ANSWERS.md` (11 insertions, 3 deletions); `check-role-scope.sh implementer
main` now reports only `docs/engineering/AUDIT_REPORT.md`, which is the auditor's Round 145
commit already on the branch, not an implementer edit.

## A8 — Tech-debt observations (not fixed in this gate)

1. **Prompt-capture gap for rendered-name firing** — `capture_prompts` is false on the protocol-v2
   arms, so D73's "names rendered" cannot be counted directly from committed artefacts; A3 uses
   the recorded `named_matches/addresses_checked` address-validity instrument as its firing count.
   A future probe could enable the gitignored prompt sidecar or emit a rendered-name counter (TD
   candidate, not changed here).
2. **Token usage is arm-total only** — `usage` has no per-tick series in trace/summary, so the
   36-tick-matched token comparison must use per-tick rates (`73,689` vs `43,437` tokens/tick).
   A per-tick usage accumulator would make prefix-matched token totals exact (TD candidate).
3. **S2 async commit tick vs running counter** — `s2.committed[].tick` is `produced_at_tick`, while
   the trace's cumulative `system2_committed` at tick 35 is 4/5 versus 5/6 produced-tick entries
   because a tick-35 proposal commits after a tick boundary. Prefix slicing by stored tick includes
   that proposal; future instruments should make the S2 commit horizon explicit (TD candidate).
4. **Historical baseline lacks additive counters (confirmed TD-175 policy)** — the D71 summaries
   predate `activation_scheduler`/`committed_by_kind`; D77 derives baseline active counts from
   `society.activation_routine.routine_per_tick` (validated against D77 trace `cognitive_active +
   routine == 20`) and does not edit the pinned baseline. TD-166's stale `COGNITIVE_BUDGET=160`
   examples were avoided by passing `--cognitive-budget 8` explicitly (no fix in D77).
