# AUDIT_REPORT

Gate: D73
Commit: 3da590eedfd93a7f265a109c2161da5655f67ca0
Verdict: PASS
Ready for merge: yes
Waiver: none

> Round 135 — independent **feature audit of D73** (identity & naming hygiene, run-quality roadmap #3).
> Contract read from `main` (`docs/engineering/TASKS.md`: `Gate: D73`, `Worktree:
> .worktrees/d73-identity-naming`, `Branch: feature/d73-identity-naming`, `Lifecycle: feature`),
> resolved with `automation/workflow/gate-root.sh --status` → `Gate: D73`, `Lifecycle: feature`,
> `Branch: feature/d73-identity-naming`, `Worktree:
> /Users/marcinnisio/Repos/socius-engine/.worktrees/d73-identity-naming`, `HEAD: 3da590e`,
> `Contains main: yes`, `Clean: yes`. All evidence was read from the recorded worktree; `main`'s
> older `AUDIT_REPORT.md` (cleanup-D72) was not audited or reused. `TASKS.md` records no waiver for
> this gate. `docs/engineering/AUDIT_ANSWERS.md` is at `Round: D73-R1`, `Status: READY_FOR_AUDIT`.
>
> Audited branch HEAD `3da590eedfd93a7f265a109c2161da5655f67ca0`: implementation commit
> `7cce90dfeed8944f62a4a5efa13ef95c5a91de67` (D73-T1..T3) + evidence commit `3da590e` (D73-T4/T5).
> `main` is `2161c0086787a09605f754d903c14f14469a2541` (gate open on baseline `122cee4`), an
> ancestor of HEAD (`git merge-base main HEAD` = `2161c00`). Read-only audit: only this report was
> written and committed; no source, tests, benchmarks, scenarios, world, automation, tools, Makefile,
> DOCX, thesis, README, TASKS, BACKLOG, TECH_DEBT or AUDIT_ANSWERS was edited; nothing was merged or
> pushed.

---

## Verdict
PASS

D73-T1–T5 hold on the audited tree. The six context render sites show a display name beside the
resolvable agent key with a key-only fallback; the prompt/hints keep the key as the identifier the
model must echo. The engine narrative summaries are Polish, name-based and id/English-outcome-free
on the enumerated sites, with the writer key fallback disclosed. Worldgen has unique first names at
20/200/210, Polish location names, unchanged RNG-derived fields versus `main`, a regenerated
`scenarios/scale-20.json`, and an untouched `world/demo_v1.json`. The recorded 80-tick pair is present
with the declared budget/model/batch/pause/`dirty=false` metadata, the manifest pair is reproducible
from `main` and from HEAD and yields `pair_required` naming the changed hashes, `behaviour_sha256` is
unchanged, and the D71 metric table and activation count are reported honestly (including the
negative naming result). Lint, format, strict mypy, unit/contract/e2e, integration/concurrency,
`make audit` and the implementer role-scope guard are green.

## Tree audited

| Field | Value |
|---|---|
| Worktree | `/Users/marcinnisio/Repos/socius-engine/.worktrees/d73-identity-naming` (matches `TASKS.md`) |
| Branch | `feature/d73-identity-naming` |
| HEAD (audited) | `3da590eedfd93a7f265a109c2161da5655f67ca0` (`7cce90d` implementation + `3da590e` evidence) |
| `main` | `2161c0086787a09605f754d903c14f14469a2541` (contains main; merge-base `2161c00`) |
| Worktree status | clean (`git status --porcelain` empty); contains `main` |
| Diff vs `main` | 40 files: source (10), tests (20), `scenarios/scale-20.json`, benchmark artefact/manifest pair (8), `AUDIT_ANSWERS.md`; no out-of-scope file |
| Waiver | none (`TASKS.md` has no `Waiver:` header) |

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| Contract/worktree resolution | PASS | `automation/workflow/gate-root.sh --status` → `Gate: D73`, `Lifecycle: feature`, `Branch: feature/d73-identity-naming`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d73-identity-naming`, `HEAD: 3da590e`, `Contains main: yes`, `Clean: yes`. `git merge-base main HEAD` → `2161c00`; `git merge-base --is-ancestor main HEAD` → exit 0. |
| A1 names beside keys in all six render sites (+ resolvable key, fallback) | PASS | `src/socius_engine/orchestrator/context_builder.py:420` `_agent_ref` renders `a:<key> (<name>)` with `a:<key>` fallback; wired at `_agent_line:480`, `_location_line:532` (`wspolobecni`), `_node_line:573`, `_affordance_lines:615`, `_event_lines:754` (via `_event_ref:454`), `_edge_line:783` (via `_edge_endpoint:470`); event-node merge copies actor/target/location keys at `:220-230`. Prompt/hints keep the id as identifier: `turn.py:221-224` SYSTEM_PROMPT, `turn.py:1119-1122` structured hint, `validators.py:619-622` repair hint. Parser compatibility at `simulation/scripted_inference.py:77-80` and `api/mock.py:59-63`. Tests `tests/unit/test_d73_identity_naming.py:109` (`test_context_renders_names_beside_keys_in_all_six_sites`), `:137` (missing-name fallback), `:149` (echoing `a:barris` still validates/resolves), `:162` (prompt/hint contract); updated pinned strings in `test_context_builder.py`, `test_d38_render.py`, `test_d52_affordances_intent.py`, `test_prompt_manifest.py`, `test_x2_closeout.py`, integration tests. Full unit run green (`1421 passed`). |
| A2 narrative summaries Polish/name-based/no ids/no English | PASS | `gatekeeper.py:108` `_display_name` resolves node `name`/Task `title` from `ctx` with disclosed key fallback; summaries updated at `:196,214` move, `:244` improv, `:250` `f"{actor_name} czeka"`, `:281,292` GIVE/debt, `:312` DROP, `:330` USE, `:361` PAY_GOLD, `:369-388` Task `Zadanie <title>: ukończone pomyślnie/ukończone częściowo/niepowodzenie` (`bez tytułu` fallback). `graph/writer.py:639-747` uses optional name hints with disclosed key fallback; `graph/cypher/read/arrivals.cypher:1-31` adds `agent_name/to_name/from_name/path_names`; `tick_engine.py:1362-1391` renders `Kael przybywa do Rynek: ...`. Tests `test_d73_identity_naming.py:189` (pins all summaries + forbidden-token regex), `:277` (writer hints + key fallback), `:330` (arrival query fields), `:362` (AST scan of summary templates, ≥8 checked). Real-Neo4j pins `tests/integration/test_d49_movement.py:253,299` and `tests/integration/test_d48_world_effects.py:212,403,531`; integration suite green (`199 passed`). |
| A3 worldgen unique first names, Polish locations, RNG preserved, scale-20 regenerated, demo untouched | PASS | `simulation/worldgen.py:28` `_FIRST` has 200 distinct Polish first names (checked `len=200, distinct=200`); `:285` `_first_name` indexes/suffixes beyond the pool; `:233` `_LOCATION_NAMES`, `:292` `_location_name` per-kind Polish pools; `:319` locations use `_location_name(i)`, `:338` agents use `_first_name(i)`, facts interpolate `loc["name"]`; `:25` salt comment documents no RNG draw changes. Independent check: distinct first names at 20/200/210, full names unique at 20/200, location names unique at 20/200; non-name fixture data equal to `main` at 20 and 200 (`RNG-derived fixtures equal main vs branch: True`); `scenarios/scale-20.json` new hash `59a6b2df…87eda`, non-name JSON equal to `main` (`True`), `world/demo_v1.json` byte-identical (`28268c89…b7554855`, no diff). Tests `test_d56_worldgen.py:133,145,152,168,182,208` plus existing byte-parity `:99` and `test_scale_200_count_pins:115`; `pytest tests/unit/test_d56_worldgen.py -q` → `10 passed`. |
| A4 recorded 80-tick pair + D71 metric tables + activation count + negative results | PASS | Committed summaries `benchmarks/results/external/ab-armB-d73-base/summary.json` (sha256 `155d8c03…247e1`, `commit=122cee4…`, `dirty=false`) and `ab-armB-d73/summary.json` (sha256 `8f631cde…f75a0`, `commit=7cce90d…`, `dirty=false`). Both: `ticks_requested/completed=80/80`, `incomplete=false`, `budget_ok=true`, `declared_budget_tokens=12000000`, used `7557121`/`7022169`, `model=deepseek-flash`, `model_resolved={id:deepseek-flash,name:DeepSeek-V4.1-Flash}`, `batch_size=16`, `pause_s=0.0`, `system2_every=5`, `s2.enabled=true`, `reset_verified=true`, scenario `scale-20-42`, seed `42`; recorded command includes `--batch-size 16 --pause 0 --budget-tokens 12000000 --capture-rejections`. V3 pre-run recorded as implementer-run in separate clean checkout `/private/tmp/d73-base` at `122cee4`; arms ran concurrently on separate Neo4j containers (`7687`/`7688`). Independently read from summaries: base `id_leakage` 71/576=0.1233 (81 matches: 80 agent_id, 1 location_id), S2 1/2=0.5; treatment 101/630=0.1603 (102 matches, all agent_id), S2 1/1=1.0; `name_match_ratio` 0.9062→0.8905; `unresolvable_address_ratio` 0.0→0.0; `distinct_first_content_token_ratio` 0.3941→0.3794; degraded 54/916=0.0590→40/903=0.0443 (reasons base `E_SCHEMA_TYPE 50 + 4 others`, treatment `E_SCHEMA_TYPE 37 + 3 others`); claims precision 48/56=0.8571→45/54=0.8333; verified closures 48→45; speak/move/improv commits 576/113/3→630/97/0. Activation count recorded as **1/6** (degraded rate only) and **0/4** on naming-specific metrics; regressions stated as negative results, no thresholds. Summary JSON parses cleanly and numbers match `AUDIT_ANSWERS.md` A4/A7. |
| A5 manifest pair + `pair_required` + `behaviour_sha256` unchanged | PASS | `ab-d73-manifests/base.json` sha256 `afc77448…dd6d7`, `new.json` sha256 `77fab7af…97832`, `eligibility.json` sha256 `fa2fc2f8…e18`. Independently regenerated from `main` (`PYTHONPATH=src tools/prompt_manifest.py manifest --s2 --out /tmp/d73-main-manifest.json`) → byte-identical to committed `base.json`; regenerated from HEAD → byte-identical to committed `new.json`; re-ran `eligibility --activation-count 1` → output equals committed `eligibility.json` (`pair_required: true`, `verdict: "pair_required"`, `reasons: ["manifest_hash_changed"]`, `activation_count: 1`, `digest_changed: false`, `dispatch_changed: false`, `changed_hashes` = 6 `mock_context_sha256.*` + `structured_hint_sha256.json_object` + `system_prompt_sha256`). `behaviour_sha256` unchanged `f2551d4c…5bb75bac`; `fixture_sha256` unchanged `28268c89…b7554855`; `world/demo_v1.json` unchanged; S2/contract/repair hashes unchanged; historical arms untouched (`git diff` only adds D73 dirs and re-stamps mock CSVs). |
| A6 no-regression suites/lint/mypy/audit + updated pinned strings | PASS | `make audit` → `audit: 0 fail, 0 warn, 9 info` (both bench rows `INFO bench stamped 7cce90d…; only docs/artefacts changed since`). `make lint` → `All checks passed!`, `276 files already formatted`. `make typecheck` → `Success: no issues found in 97 source files`. `pytest tests/unit tests/contract tests/e2e -q` → `1421 passed in 6.14s`. `pytest tests/integration tests/concurrency -q` with the environment-only testcontainers shim and repo UV cache → `199 passed in 29.35s` (note: an initial integration run with the worktree-local `UV_CACHE_DIR` failed only `test_d53_packaging` because offline `uv build` could not find `hatchling`; rerunning that test with `UV_CACHE_DIR=/Users/marcinnisio/Repos/socius-engine/.runtime/cache` passed, and the full integration/concurrency run then passed 199/199 — environment-only cache, no code change). Updated pinned-string tests in `test_context_builder.py`, `test_d38_render.py`, `test_d52_affordances_intent.py`, `test_prompt_manifest.py`, `test_x2_closeout.py`, `test_d36_tick.py`, `test_d49_movement.py`, `test_d51_improv_conditions.py` and integration counterparts all green. Mock benchmark CSVs independently diffed vs `main`: only `commit`, `wall_s`, `context_tokens_mean`, `context_tokens_max` changed; all 30/30 and 40/40 rows `commit=7cce90d…`, `dirty=False`; degraded totals unchanged (0 matrix / 10 ablation). |
| A7 honest reading | PASS | `AUDIT_ANSWERS.md` A7 explicitly records the pair as a negative result for primary naming metrics (`id_leakage` up 0.1233→0.1603; S2 leakage 1/2→1/1; `name_match_ratio` down; `distinct_first_content_token_ratio` down; unresolvable 0→0; precision down; only degraded rate improved), states single seed/single provider/one 80-tick run per arm cannot separate signal from noise, notes fixture+names changed by design, and notes D71 `id_leakage` scans dialogue + S2 summaries (not engine event summaries), so engine-summary fix is proven by deterministic tests not the pair. No threshold or improvement claim is made. |
| A8 scope boundary | PASS | `bash automation/workflow/check-role-scope.sh implementer main` → `check-role-scope: OK (implementer, base=main)`. `git diff --name-only main...HEAD -- docs/engineering/TASKS.md docs/engineering/BACKLOG.md docs/engineering/AUDIT_REPORT.md docs/engineering/TECH_DEBT.md README.md world docs/thesis .pi pyproject.toml uv.lock Makefile tools automation` → empty. Cross-domain companion `src/socius_engine/api/mock.py` (3-line parser compatibility, disclosed in A8) is an allowed `src/socius_engine/**` write and has a parser test. No D74+ scope, no new action/effect/schema, no new dependency. |
| A9 digest/back-compat | PASS | Moves disclosed and verified: `system_prompt_sha256`, `structured_hint_sha256.json_object`, all six `mock_context_sha256` entries; unchanged: `behaviour_sha256`, `fixture_sha256`, `action_schema_sha256`, S2/contract/repair hashes. `deterministic_digest`/dispatch semantics untouched; no digest/dispatch tests failed. `world/demo_v1.json` and historical provider arms untouched; `arrivals.cypher` changes are additive fields only (existing fields/order preserved; integration movement test green). |
| A10 tech-debt observations | PASS | Recorded in `AUDIT_ANSWERS.md` A10, not fixed in-gate: `tick_engine.py:1657` improv stimulus payload still formats `f"{actor}: {action.what}"`; `domain/day_clock.py:292,297` planner task titles can interpolate raw refs; worldgen name pool/phrasing (`do Rynek`) could be linguistically polished; `id_leakage` instrument does not scan engine summaries; model speech still leaks ids in the treatment sample. All are outside the enumerated D73 sites/out-of-scope list in `TASKS.md`. |

## Blockers

None.

## Required remediation for this gate

None. D73 meets its definition of done; the recorded pair is carried honestly with its negative
naming result and no threshold claim. Only this `docs/engineering/AUDIT_REPORT.md` was committed on
the feature branch; the worktree is clean for `merge-gate`. The README milestone/status row remains
architect-owned and was not edited.
