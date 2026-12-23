# AUDIT_REPORT

Gate: D77
Commit: 9c754081e74822f1fd39835766731234b36cbb3c
Verdict: PARTIAL
Ready for merge: no
Waiver: none
Benchmark: measurement gate — manifest identical to D76 (no re-stamp required); recorded post arms added

> Round 145 — independent **feature audit of D77** (verification probe at protocol v2 — run-quality
> roadmap #7, measurement gate). Contract read from `main`
> (`docs/engineering/TASKS.md`: `Gate: D77`, `Lifecycle: feature`,
> `Worktree: .worktrees/d77-verification-probe`, `Branch: feature/d77-verification-probe`), resolved
> with `automation/workflow/gate-root.sh --status` → `Gate: D77`, `Lifecycle: feature`,
> `Branch: feature/d77-verification-probe`,
> `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d77-verification-probe`,
> `HEAD: 9c75408`, `Contains main: yes`, `Clean: yes`. All evidence was read from and re-tested in the
> recorded worktree; `main`'s older `AUDIT_REPORT.md` (the Round-144 cleanup-D76 report) was not
> reused. `TASKS.md` records no waiver for D77. Read-only audit: only this report was written and
> committed; no source, tests, benchmark, `AUDIT_ANSWERS.md`, `TASKS.md`, `BACKLOG.md`, `README.md`,
> thesis/DOCX, workflow, tool or Makefile was edited; nothing was merged or pushed.

---

## Verdict
PARTIAL

The D77 measurement gate is substantively sound: the two 40-tick post arms are committed with honest
flags, the D71 baseline arms are byte-untouched, the manifest is identical (no re-stamp), there is no
`src/`/harness/world/scenario change, and every substantive number in the D71-baseline → D77-post
table reproduces from the committed summaries and the worktree's gitignored `trace.jsonl` files.

One factual discrepancy in `AUDIT_ANSWERS.md` blocks PASS: the **36-tick-matched S2 skipped count is
written as `126`, but the trace recomputation gives `123`** (seed 42 `system2_skipped = 62` at tick 35
+ seed 43 `= 61`; full-arm totals `69 + 68 = 137`). All other tick-sensitive 36-tick-matched cells
(turns, closures/claims, degraded rate, `id_leakage`, `answered_lexical@5`/`answered_any@5`,
`reply_was_question@5`, `tick_distance@5`, `name_match_ratio`, `distinct_opener_ratio`,
`six_gram_reuse`, fairness, per-tick active histogram/`mean_activation_ratio`, threads,
speak/move/improv, S2 calls and produced-tick commits) were independently recomputed from the traces
and match.

## Tree audited

| Field | Value |
|---|---|
| Worktree | `/Users/marcinnisio/Repos/socius-engine/.worktrees/d77-verification-probe` (matches `TASKS.md`) |
| Branch | `feature/d77-verification-probe` |
| Audited commit (header anchor) | `9c754081e74822f1fd39835766731234b36cbb3c` (feature tip before this report) |
| `main` | `b44019fde125c7545373d2cfcc1fa76cc9561592` (`Contains main: yes`, `Clean: yes`) |
| Branch diff vs `main` | 6 files: `docs/engineering/AUDIT_ANSWERS.md`, `tests/unit/test_d77_probe_artifacts.py`, `benchmarks/results/external/d77-scale-probe/{matrix-spec.json,matrix-summary.json,B_d77_s42/summary.json,B_d77_s43/summary.json}` |
| Waiver | none |
| Benchmark | measurement gate; manifest SHA-256 `d2281d67…` identical to D76's `new.json` → `pair_required` only via `measurement_gate`; no re-stamp |

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| Contract/worktree resolution | PASS | `bash automation/workflow/gate-root.sh --status` → `Gate: D77`, `Lifecycle: feature`, `Branch: feature/d77-verification-probe`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d77-verification-probe`, `HEAD: 9c75408`, `Contains main: yes`, `Clean: yes`. `git status --short` → empty at audit start; all evidence read from this worktree. |
| D77-T1 — post arms, flags, budget, model, horizon, serial reason, untouched baseline | PASS | `benchmarks/results/external/d77-scale-probe/matrix-spec.json` has both arms (`B_d77_s42`, `B_d77_s43`; seeds 42/43, 40 ticks, `planner=true`, `s2=true`, `system2_every=5`, `cognitive_budget=8`, `database=neo4j`). Both summaries: `ticks_completed=40`/`ticks_requested=40`, `incomplete=false`, `incomplete_reason=null`, `budget_ok=true`, `declared_budget_tokens=2,600,000`, `budget_tokens_used` 1,666,493 (s42) / 1,808,482 (s43), `dirty=false`, `commit=b44019f…`, `model=deepseek-flash` → `model_resolved.name=DeepSeek-V4.1-Flash`, `batch_size=16`, `system2_every=5`, `pause_s=0.0`, `database=neo4j`, `scenario=scale-20-42/43`; command includes `--batch-size 16 --budget-tokens 2600000 --system2-every 5 --cognitive-budget 8 --pause 0 --workers 1 --database neo4j`. Serial reason is recorded in A1 (`ab_external.py:1211-1215` permits a serial matrix to share one DB because host Neo4j Community cannot `CREATE DATABASE`). `matrix-summary.json`: `workers=1`, `completed=2`, `failed=0`, both arms `status="completed"`, `incomplete=false`, `database="neo4j"`, `cognitive_budget=8`, evaluation rows seeds 42/43. Post-artefact SHA-256 matches A1 exactly (`0644760a…`, `cd28ec18…`, `38a3fe9b…`, `3f55fbd6…`). D71 baseline: `git diff --name-only main -- benchmarks/results/external/d71-scale-probe` → empty; SHA-256 matches A1/D71 pins (`30ea9e65…`, `cb7c58f5…`, `9c923d42…`, `fe773263…`); both D71 summaries `ticks_completed=36`, `incomplete=true`, `budget_ok=false`, `dirty=false`, commit `b58261c…`, `DeepSeek-V4.1-Flash`. Traces stay gitignored (`git check-ignore` → `.gitignore:43:benchmarks/results/external/*/*`) and untracked. |
| D77-T2 — close-out table + feature-firing column | **PARTIAL** | Full-horizon table values reproduce exactly from the committed summaries: turns 358/332=690 → 210/239=449; tokens 2,609,584/2,696,017=5,305,601 (73,689/tick) → 1,666,493/1,808,482=3,474,975 (43,437/tick, −41.1 %); closures/claims 49/58 (0.8448) → 42/58 (0.7241); degraded 27/690=3.91 % → 16/449=3.56 % (all `E_SCHEMA_TYPE`); `id_leakage` speech 46/231, 35/193 = 81/424=19.10 % (matches 85) → 19/117, 47/137 = 66/254=25.98 % (matches 80); S2 summaries 0/1,4/4=4/5 → 0/5,1/6=1/11; `name_match_ratio` 372/424=0.8774 → 238/254=0.9370; `answered_lexical@5` 43/82,29/101=72/183=39.34 % → 17/39,30/51=47/90=52.22 %; `answered_any@5` 85/183=46.45 % → 54/90=60.00 %; questions 183→90; `reply_was_question@5` 15→13; `tick_distance@5` `{1:77,2:4,3:2,4:2}` → `{1:50,2:1,3:1,4:1,5:1}`; horizon/answerable 39/144 → 10/80; `distinct_opener_ratio` 0.2197→0.3650; `six_gram_reuse` 0.0107→0.0265; fairness silent 0/0, utterances 231/193→117/137, share max 0.0996/0.1192→0.1197/0.1241, min 0.0216/0.0155→0.0171/0.0146, entropy 0.9731/0.9519→0.9493/0.9545; max active 20→8, ticks at cap 0/0 (cap 160) → 51/80 (cap 8), mean ratio 0.4791→0.2807; active histograms match (D71 derived `20 − routine_per_tick`; D77 from `activation_scheduler`); S2 calls 12→12, committed 5→11, skipped 127→137, committed by kind `REFLECTION 5` → `REFLECTION 10 + TASK_CREATION 1`, rejected `E_EVIDENCE_UNRESOLVED 5 + E_SCHEMA_TYPE 1` → `E_EVIDENCE_UNRESOLVED 1`; `relationship_deltas` 0/0, edges 19/19; threads 165→113, longest 20/11→9/12, both 72→50, with_commit 51→42; speak/move/improv 424/83/8 → 254/43/3. 36-tick-matched D77 values were independently recomputed from the worktree traces through `metrics_from_reports` (`benchmarks/harness/metrics.py:2977`) with `_scenario_effects` (`ab_external.py:184`): turns 178/207=385; closures/claims 17/21,20/27=37/48; degraded 7/178,5/207=12/385=3.12 %; `id_leakage` 10/97,40/119=50/216=23.15 % (matches 60); `answered_lexical@5` 15/34,28/48=43/82=52.44 %; `answered_any@5` 50/82=60.98 %; questions 82; `reply_was_question@5` 13; `tick_distance@5` `{1:46,2:1,3:1,4:1,5:1}`; horizon/answerable 11/71; `name_match` 201/216=0.9306; opener 0.4163; six-gram 0.0228; fairness 0/0, share max 0.1443/0.1261, min 0.0103/0.0168, entropy 0.9273/0.9534; active max 8, cap 43/72, mean ratio 0.2673, histograms `{0:10,3:3,4:2,5:2,7:1,8:18}` / `{0:10,7:1,8:25}`; threads 95, longest 8/12, both 46, with_commit 33; speak/move/improv 216/36/3; S2 calls 5+5=10, produced-tick commits 5+6=11, rejected 1 at s42 tick 26. **Discrepancy:** the table's 36-tick-matched S2 skipped count is `126`; the trace cumulative `system2_skipped` at tick 35 is `62` (s42) + `61` (s43) = **`123`** (`137` full minus the last-4-tick increments `7 + 7`). Feature-firing column: D73 `named_matches/addresses_checked` 238/254 (93.7 %) — the raw "names rendered" count is not available because `capture_prompts=false` (disclosed in A3/A8); D74 answers 54/90 any@5 and 47/90 lexical@5, reply-is-question 13, all 54 have a tick distance (50 at 1 tick); D75 ticks at cap 51/80, max active 8; D76 S2 committed 11 of 12 calls, kinds `REFLECTION 10`, `TASK_CREATION 1`, `RELATIONSHIP_DELTA 0` (negative). |
| D77-T3 — honest reading + roadmap close-out + open threads | PASS | A4/A5 disclose the negatives and regressions honestly: `RELATIONSHIP_DELTA` remains 0 (relationship_deltas 0, edges 19/19); speech `id_leakage` worsened pooled 19.10 %→25.98 % (seed 42 improved 19.91 %→16.24 %, seed 43 regressed 18.13 %→34.31 %, all `agent_id`); S2 summary leakage improved 4/5→1/11; pacing tradeoffs disclosed (36-matched turns −44.2 %, speak 424→216, closures 49→37, precision 0.8448→0.7708, throughput/world-day 13.33/13.89→10.5/10.5, six-gram reuse rose); fairness held; the uncapped-baseline confound (D71 cap 160 vs D77 cap 8) is explicitly disclosed; caveats (two seeds, one provider, one world, two world-days, lexical proxy, no causal claim) are stated. Open threads anchored in architect-owned `BACKLOG.md` (S2 kind choice at `:300`, id leakage at `:297`, D17 second provider at `:312`); implementer correctly did not edit `BACKLOG.md`/`README.md`/`TASKS.md`. |
| D77-T4 — evidence, manifest untouched, suites/lint/mypy/audit | PASS | `make audit` → `audit: 0 fail, 0 warn, 9 info` (both bench rows `stamped 6daf7cc…; benchmark-neutral cleanup since (tests/imports/deletions)`). `make lint` → `All checks passed!`, `285 files already formatted`. `make typecheck` → `Success: no issues found in 98 source files`. `pytest tests/unit tests/contract tests/e2e -q` → `1591 passed in 6.29s`; targeted `test_d77_probe_artifacts.py test_d71_measurement_truth.py test_d76_ab_s2_diagnostics.py test_d75_activation_pacing.py` → `33 passed in 0.27s`; `bash automation/tests/test-workflow.sh` → `All workflow script tests passed.` Manifest independently regenerated: `python tools/prompt_manifest.py manifest --s2 --out /tmp/d77-manifest-audit.json` → SHA-256 `d2281d67…` identical to `benchmarks/results/external/ab-d76-manifests/new.json`; eligibility `--base …/new.json --new … --activation-count 4 --measurement-gate` → `changed_fields: []`, `changed_hashes: []`, `digest_changed: false`, `dispatch_changed: false`, `verdict: "pair_required"`, `reasons: ["measurement_gate"]`, `manifest_pair.hashes_equal: true` — exactly as claimed. Historical arms untouched (`git diff main -- …/d71-scale-probe` empty) and pinned by `tests/unit/test_d77_probe_artifacts.py:37` (hashes at lines 21-26, flags asserted). `git diff --check main...HEAD` → clean. Integration/concurrency attempted from the worktree but blocked by the role sandbox's testcontainers loopback/Docker access (`PermissionError: [Errno 1] Operation not permitted`; integration `1 passed, 192 errors`, concurrency `6 errors`) — an environment-only artefact, not a D77 finding; the engine/harness code is byte-identical to the D76 baseline (`git diff --name-only main...HEAD -- src benchmarks/harness world scenarios` empty). |
| A7 — scope boundary | PASS | `git diff --name-only main...HEAD` → exactly the 6 files listed in the tree table; `bash automation/workflow/check-role-scope.sh implementer main` → `check-role-scope: OK (implementer, base=main)`; no `src/`, `benchmarks/harness/`, `world/`, `scenarios/`, thesis, DOCX, `TASKS.md`, `BACKLOG.md`, `README.md` edit; no parked/post-roadmap work started early. |
| A8 — tech-debt observations | PASS | Four observations recorded (prompt-capture gap for rendered-name firing, arm-total-only token usage, `produced_at_tick` vs running S2 commit counter, historical baseline lacking additive counters) — all honest, not fixed in-gate, consistent with D77-D5/out-of-scope. |

## Blockers

1. **One incorrect cell in the 36-tick-matched close-out table (`AUDIT_ANSWERS.md` A2):**
   the S2 `skipped` value is stated as `126` for the 36-tick-matched D77 arms, but the committed
   traces give `system2_skipped = 62` (seed 42) and `61` (seed 43) at tick 35 → **`123`**
   (`137` full-arm total minus the `7 + 7` skips after tick 35). The cell is not in the
   D77-D3 mandatory metric list, and no conclusion depends on it, but the gate's deliverable is an
   accurate measurement table and the file claims all tick-sensitive cells were recomputed from the
   trace. All other checked cells are correct.

## Required remediation for this gate

1. Correct `docs/engineering/AUDIT_ANSWERS.md` A2's 36-tick-matched S2 `skipped` cell from `126` to
   `123`, and state the derivation (`seed 42: 62 + seed 43: 61` cumulative `system2_skipped` at
   tick 35, or `137 − 14`), so the number is checkable from the traces. No code, harness, prompt,
   summary, trace, test, baseline or `BACKLOG.md` change is required — the committed post arms and
   the D71 baseline must stay byte-untouched.
2. Commit the `AUDIT_ANSWERS.md` correction on `feature/d77-verification-probe`; the auditor will
   re-audit and issue the closing PASS (D77-D5 stays satisfied: only `benchmarks/results/**`, the
   additive artefact test, and evidence docs).

Non-blocking observation (already disclosed in A3/A8, no remediation required): D73's firing count is
the recorded `named_matches/addresses_checked` address-validity count rather than a raw
rendered-name occurrence count, because the protocol-v2 arms ran with `capture_prompts=false`; the
disclosure is explicit, and adding a prompt sidecar/counter is out of scope for this measurement gate.
