# AUDIT_ANSWERS

Gate: D73
Round: D73-R1
Status: READY_FOR_AUDIT

> **D73 identity & naming hygiene (run-quality roadmap #3).** Worktree
> `.worktrees/d73-identity-naming`, branch `feature/d73-identity-naming`.
> Implementation commit: `7cce90dfeed8944f62a4a5efa13ef95c5a91de67`
> (`D73-T1..T3: identity & naming hygiene (names beside keys, Polish name-based summaries,
> worldgen unique names and Polish locations)`).
> Branch base code baseline: `main` `122cee4f533817165523b7b08ec88525fe5b1090`
> (gate-open docs commit `2161c00` is docs/worktree metadata only; branch contains `main`,
> `git merge main` -> `Already up to date.`).
> Evidence commit: the branch tip containing this file, the manifest pair/eligibility, the copied
> base summary, the treatment summary and the re-stamped mock benchmark summaries.
>
> Subagents used (routing table, `agentScope="both"`, `confirmProjectAgents=false`, sequential in
> this same worktree — no parallel writers):
> - **impl-simulation** — `simulation/worldgen.py` (unique Polish first names, Polish location
>   names), `simulation/scripted_inference.py` (named/bare `AGENT` parser), regenerated
>   `scenarios/scale-20.json`, added D73 tests in `tests/unit/test_d56_worldgen.py`.
> - **impl-graph** — `graph/writer.py` fallback summary names + key fallback,
>   `graph/cypher/read/arrivals.cypher` additive display-name fields.
> - **impl-orchestrator** — `orchestrator/context_builder.py` six render sites,
>   `orchestrator/gatekeeper.py` Polish/name summaries, `orchestrator/tick_engine.py` arrival
>   summary, `orchestrator/turn.py` prompt/hint clause, `orchestrator/validators.py` id-not-name
>   repair hint, `api/mock.py` parser compatibility.
> The lead implementer wrote/updated the tests, ran all suites/DB verification, manifest
> pair/eligibility, provider pair bookkeeping, mock re-stamp and this evidence file. No built-in
> `worker` or `tester` was used.
>
> Environment notes: `uv` cache was read-only in the role sandbox, so commands used
> `UV_CACHE_DIR=/tmp/uv-cache-d73` (or the worktree-local cache) with the existing `.venv`.
> Integration/concurrency and the mock benchmark re-stamp used the environment-only
> `/private/tmp/d70-shim` testcontainers shim pointing at the allowed loopback test container
> `bolt://127.0.0.1:7688` (`neo4j`/`testpass`); no repo file depends on the shim. Provider pair
> arms ran concurrently on separate Neo4j containers/databases (base `7687`, treatment `7688`,
> database `neo4j` each) after the declared-budget stop rule was fixed at 12,000,000 tokens/arm.

## A1 — Names beside keys in all six context render sites (+ key still present, fallback)

**Claim.** Every rendered agent reference in the S1/S2 context shows the display name beside the
resolvable key as `a:<key> (<display name>)`; the key stays present and is still the identifier the
model must echo. All six sites are covered:
1. core roster `AGENT` line — `context_builder.py:480-` (`AGENT a:kael (Kael)|szynkarz|...`; no
   separate duplicate name field);
2. `LOKALIZACJA` `wspolobecni` — `context_builder.py:563-569`
   (`wspolobecni=a:barris (Barris)`, comma-joined, names from the authorised node slice);
3. `_node_line` Agent branch — `context_builder.py:573-611`
   (`AGENT a:barris (Barris)|d=1|...`);
4. `DOSTĘPNE` agent offers — `context_builder.py:615-` (line `:684`,
   `AGENT a:barris (Barris)|SPEAK_TO,PAY_GOLD`);
5. `ZDARZENIA` event lines — `context_builder.py:754-780`
   (`ZDARZ t=0 a:kael (Kael) -> a:barris (Barris): "..."`; multi-target comma list; ambient
   `swiat` line unchanged; Event-node merge now copies `actor_key`/`target_key`/`location_key` at
   `:220-230`);
6. `KRAW` edge lines — `context_builder.py:783-806` (outgoing props and bare/incoming agent edges
   render both agent endpoints with names; non-agent endpoints keep raw keys, e.g.
   `KRAW a:kael (Kael)|KNOWS|f_pub`).
The shared helper is `_agent_ref` at `context_builder.py:420-429`; missing/blank/non-string names
fall back to `a:<key>` (never raise). Prompt clarification keeps the id as identifier:
`SYSTEM_PROMPT` `turn.py:221-224`, json_object structured hint `turn.py:1119-1122`, and the
`E_REF_UNKNOWN_AGENT` repair hint `validators.py:619-622` says use the agent id `(a:<key>)`, not
the display name. `simulation/scripted_inference.py:77-80` and `api/mock.py:59-63` still extract
the raw key from both named and bare `AGENT` lines.

**Where / tests.** `tests/unit/test_d73_identity_naming.py:109`
(`test_context_renders_names_beside_keys_in_all_six_sites` asserts each line, the key substring,
and `resolve_handle("a:barris")`), `:137`
(`test_missing_names_fall_back_to_keys_and_never_crash`), `:149`
(`test_model_echoing_id_still_resolves_even_with_name_in_context` asserts `a:barris` still maps to
`to_key="barris"`), `:162`
(`test_prompt_and_hint_keep_the_id_as_identifier_and_name_for_prose`). Existing pinned-string
tests updated: `test_context_builder.py`, `test_d38_render.py`, `test_d52_affordances_intent.py`,
`test_prompt_manifest.py`, `test_x2_closeout.py`, `test_d36_tick.py`, and integration
`test_d38_relationships.py`, `test_d39_character.py`, `test_d52_affordances_intent.py`,
`test_d35_memory.py`, `test_d46_stimulus.py`, `test_d51_improv_conditions.py`,
`test_d59_participant.py`.

**Command + output.**
```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit/test_d73_identity_naming.py tests/unit/test_context_builder.py tests/unit/test_d38_render.py tests/unit/test_d52_affordances_intent.py tests/unit/test_prompt_manifest.py -q -o addopts="" -p no:cacheprovider
# covered in the final 1421-test run below (9 D73 unit tests included)
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider
1421 passed in 6.19s
```

## A2 — Engine narrative summaries name-based, Polish, no raw ids / no English outcomes

**Claim.** Enumerated engine summary sites now render Polish, name-based text resolved from `ctx`
(handles stripped; fallback to key only when `ctx`/name is absent and disclosed):
- `gatekeeper.py` helper `_display_name` `:108-127`; summaries: move `:196,:214` (route names
  `Karczma -> Rynek`), improv `:244`, wait `:250` (`Kael czeka`), GIVE `:281`, settle debt `:291`
  (`Kael przekazuje nóż jako rozliczenie długu dla Barris`), DROP `:312`, USE `:330`, PAY_GOLD
  `:361` (`Kael płaci 5 grzywien Barris`), COMPLETE_TASK `:369-388` (`Zadanie Zbierz zioła:
  ukończone pomyślnie` / `ukończone częściowo` / `niepowodzenie`, missing title fallback
  `bez tytułu`).
- `graph/writer.py` fallback summaries `_name_hint` `:639-648`, `_move_params` `:679-681`,
  `_arrive_params` `:709-711`, `_transfer_gold_params` `:745-747`: use optional `agent_name`/
  `to_name` action-param hints when present, else the raw keys (the disclosed writer fallback;
  production gatekeeper/arrival paths always supply the resolved summary).
- `graph/cypher/read/arrivals.cypher:1-31` adds additive `agent_name`, `to_name`, `from_name`,
  `path_names`; `tick_engine.py:1363-1391` renders
  `Kael przybywa do Rynek: Karczma -> Rynek` from those fields (stub/key fallback when absent).

**Tests.** `tests/unit/test_d73_identity_naming.py:189`
(`test_gatekeeper_summaries_are_polish_and_name_based` pins all summaries and asserts no
`loc_`/`item_`/`agent_`/`task`/`SUCCESS`/`FAILED`/`PARTIAL` tokens), `:277`
(`test_writer_fallback_summaries_use_name_hints_with_key_fallback`), `:330`
(`test_arrival_pass_summary_uses_graph_names` pins the additive read fields), `:362`
(`test_no_narrative_summary_template_carries_raw_ids_or_english_outcomes` — an AST scan of
summary assignments/dict values in `gatekeeper.py`, `writer.py`, `tick_engine.py`; checks >=8
templates). Real-Neo4j pins: `tests/integration/test_d49_movement.py:197`
(`test_full_departure_arrival_flow_command_once_and_replay_noop` asserts exact departure
`Kael wyrusza z Karczma do Rynek: Karczma -> Rynek` at `:253` and arrival
`Kael przybywa do Rynek: Karczma -> Rynek` at `:299`), `tests/integration/test_d48_world_effects.py`
(`Barris upuszcza nóż` `:212`, `Marta używa zioła` `:403`, `Kael płaci 5 grzywien Barris` `:531`).

**Command + output.** Included in the final unit `1421 passed` and integration `199 passed` runs
below; targeted integration file `tests/integration/test_d49_movement.py -q` -> `6 passed in 1.35s`.

## A3 — Worldgen unique first names + Polish locations + RNG order + scale-20 regeneration

**Claim.** `simulation/worldgen.py`: `_FIRST` `:28-231` holds 200 distinct Polish first names;
`_first_name` `:285-289` indexes them and appends a deterministic numeric suffix beyond the pool
(unique at 210+ too); `_LOCATION_NAMES` `:233-283` holds per-kind Polish location name pools and
`_location_name` `:292-298` indexes them (unique at scale 20/200, no `Tavern/Market/Road/Room`
tokens); generated locations use `_location_name(i)` `:319` and agents use first+surname `:338`;
generated facts interpolate `loc["name"]` so they follow. No new `rng`/`extra_rng` draws were
added (`_EXTRA_STREAM_SALT` comment documents this); RNG-derived values are unchanged.
`scenarios/scale-20.json` was mechanically regenerated in the same commit (byte parity pinned);
`world/demo_v1.json` is byte-identical (`sha256 28268c89…b755…` unchanged vs `main`).

**Tests.** `tests/unit/test_d56_worldgen.py:133`
(`test_d73_first_names_unique_at_scale_20_and_200`), `:145` (210 beyond pool), `:152` (Polish and
unique location names), `:168` (facts name generated locations), `:182`
(`test_d73_rng_draw_order_preserved` pins exact pre-change RNG-derived values at 20 and 200),
`:208` (parser dual-format); existing `:99` `test_scale_20_file_matches_generator_exactly` and
`:115` `test_scale_200_count_pins` stay green.

**Artefact hashes.** `scenarios/scale-20.json` old
`428ae0bd5515497c6e9345d1d54dfb3f4f70dd0e8324d2be575e45c3f33e1c29` -> new
`59a6b2df25747b053470875079ece89473d62865725296bf446aef8067287eda`; `world/demo_v1.json`
unchanged `28268c8945fea78e61ad09e6f39ea3196df2f8e76ec0722e2c6eea29b7154855` (`main` equal).

**Command + output.**
```text
$ .venv/bin/python -m pytest tests/unit/test_d56_worldgen.py -q -o addopts="" -p no:cacheprovider
10 passed in 0.08s
```

## A4 — Recorded 80-tick pair, D71 metrics, activation count, negative results

**V3 base pre-run (implementer, recorded).** Ran by the implementer (not the architect) in a
separate local checkout `/private/tmp/d73-base` cloned from the repo and checked out at code
baseline `122cee4f533817165523b7b08ec88525fe5b1090` (clean status; `.env` copied; no worktree
created). Base output: `benchmarks/results/external/ab-armB-d73-base/summary.json` (copied from
the checkout; sha256 `155d8c03a104ba100ab3635ee9732729bd6ea5efe2782d5c9f92a4f83bb247e1`).
**Treatment arm** ran at clean implementation commit `7cce90dfeed8944f62a4a5efa13ef95c5a91de67`
(`dirty=false`, no tracked source changes) in this worktree:
`benchmarks/results/external/ab-armB-d73/summary.json` (sha256
`8f631cde41d5d87873731a02f3b7d364c46814d74958ff7646f9ed8a2caf75a0`).
Both used `scenario=scale-20-42` (the moved fixture), `seed=42`, `deepseek-flash` resolved to
`{"id":"deepseek-flash","name":"DeepSeek-V4.1-Flash","owned_by":"deepseek"}`, `--s2
--system2-every 5 --batch-size 16 --pause 0 --capture-rejections --budget-tokens 12000000
--database neo4j`, `ticks_requested=80`, `ticks_completed=80`, `incomplete=false`,
`budget_ok=true`, `reset_verified=true`, `dirty=false`. Actual invocations (summary records the
canonical `uv run python benchmarks/harness/ab_external.py ...` string):
```bash
# base (checkout at 122cee4, Neo4j 7687 database neo4j)
cd /private/tmp/d73-base && PYTHONPATH=/private/tmp/d73-base/src:/private/tmp/d73-base \
  NEO4J_URI=bolt://localhost:7687 NEO4J_USER=neo4j NEO4J_PASSWORD=sociusengine NEO4J_DATABASE=neo4j \
  $WORKTREE/.venv/bin/python benchmarks/harness/ab_external.py --arm B_d73_base --ticks 80 --seed 42 \
  --scenario scenarios/scale-20.json --s2 --system2-every 5 --batch-size 16 --pause 0 \
  --budget-tokens 12000000 --capture-rejections \
  --out benchmarks/results/external/ab-armB-d73-base --database neo4j

# treatment (implementation commit 7cce90d, Neo4j 7688 database neo4j)
cd $WORKTREE && NEO4J_URI=bolt://localhost:7688 NEO4J_USER=neo4j NEO4J_PASSWORD=testpass NEO4J_DATABASE=neo4j \
  .venv/bin/python benchmarks/harness/ab_external.py --arm B_d73 --ticks 80 --seed 42 \
  --scenario scenarios/scale-20.json --s2 --system2-every 5 --batch-size 16 --pause 0 \
  --budget-tokens 12000000 --capture-rejections \
  --out benchmarks/results/external/ab-armB-d73 --database neo4j
```
The arms ran concurrently on two separate Neo4j containers/databases (host 7687 `neo4j` and test
container 7688 `neo4j`; Neo4j 5.26 Community cannot create a second database, so separate
containers were used). A first base attempt was killed by the command wall-clock timeout at tick
57 (no summary written); its directory was removed and the fresh complete run above produced the
only committed summary. Traces are gitignored and not committed.

| Field | Base `B_d73_base` (`122cee4`) | Treatment `B_d73` (`7cce90d`) |
|---|---|---|
| ticks completed/requested | 80 / 80 | 80 / 80 |
| incomplete / budget_ok | false / true | false / true |
| declared budget / used tokens | 12,000,000 / 7,557,121 | 12,000,000 / 7,022,169 |
| usage calls / attempts | 1231 / 1237 | 1153 / 1153 |
| prompt / completion tokens | 6,460,208 / 1,096,913 | 6,159,752 / 862,417 |
| wall_s | 1981.23 | 1459.41 |
| turns / degraded / rate | 916 / 54 / 0.0590 | 903 / 40 / 0.0443 |
| degraded_reasons | `E_SCHEMA_TYPE 50, E_CYPHER_LEAK 1, E_REPEATED_DIALOGUE 1, E_TRUNCATED 1, E_UNKNOWN_ACTION 1` | `E_SCHEMA_TYPE 37, E_REF_UNKNOWN_AGENT 1, E_REPEATED_DIALOGUE 1, E_TRUNCATED 1` |
| conflict_retry | 2 | 1 |
| `id_leakage` (utterances) | 71/576 = 0.1233 (81 matches: `agent_id` 80, `location_id` 1) | 101/630 = 0.1603 (102 matches: `agent_id` 102) |
| `id_leakage.s2_summaries` | 1/2 = 0.5 (1 match `agentami 0011`) | 1/1 = 1.0 (1 match `agent 0011`) |
| `name_match_ratio` | 522/576 = 0.9062 | 561/630 = 0.8905 |
| `unresolvable_address_ratio` | 0.0 (0/576) | 0.0 (0/630) |
| `distinct_first_content_token_ratio` | 0.3941 | 0.3794 |
| claims / claims precision | 56 / 48/56 = 0.8571 | 54 / 45/54 = 0.8333 |
| verified_task_closures | 48 | 45 |
| speak_commits / move_commits / improv_commits | 576 / 113 / 3 | 630 / 97 / 0 |
| S2 calls / skipped | 15 / 143 | 15 / 144 |

**Activation count (D73-D5, count not adjective).** Over the six D71 outcomes named in D73-D4
(`id_leakage`, `name_match_ratio`, `unresolvable_address_ratio`,
`distinct_first_content_token_ratio`, degraded rate, claims precision), **1/6 moved in the
intended direction**: degraded rate fell 0.0590 -> 0.0443 (54 -> 40 degraded turns). **Negative
result / regression, stated explicitly:** the primary naming metric `id_leakage` rose 0.1233 ->
0.1603 (71/576 -> 101/630) and `id_leakage.s2_summaries` rose 0.5 -> 1.0 (1/2 -> 1/1);
`name_match_ratio` fell 0.9062 -> 0.8905; `distinct_first_content_token_ratio` fell 0.3941 ->
0.3794; `unresolvable_address_ratio` stayed at 0.0; claims precision fell 0.8571 -> 0.8333. If
restricted to the naming-specific D71 outcomes only, activation count is **0/4** (negative). No
threshold is claimed; single seed, single provider, one 80-tick run per arm.

## A5 — Manifest pair + `pair_required` verdict + `behaviour_sha256` unchanged

**Claim.** `tools/prompt_manifest.py` was not edited. Manifest pair generated at base
`122cee4` (base checkout) and at implementation commit `7cce90d` (worktree), both with
`--s2 --ticks 1 --context-budget 1200 --fixture world/demo_v1.json` (defaults in the tool):
- `benchmarks/results/external/ab-d73-manifests/base.json` sha256
  `afc77448f7588fe64ce2569eff923d2a1893c04c863fe6f45a8cf55f38edd6d7`
- `benchmarks/results/external/ab-d73-manifests/new.json` sha256
  `77fab7af5a227ecc6ece3b82e802c18721f9b6855e412b90304e39e985797832`
- `benchmarks/results/external/ab-d73-manifests/eligibility.json` sha256
  `fa2fc2f8bc6f8f33fef8b68aecfd88d6090105f89090562a8aad7c795d1fbe18`

Eligibility verdict (`--activation-count 1`, `--measurement-gate` not set because the pair is
required by the moved manifest hash, not a measurement gate): `pair_required: true`,
`verdict: "pair_required"`, `reasons: ["manifest_hash_changed"]`, `activation_count: 1`,
`measurement_gate: false`, `digest_changed: false`, `dispatch_changed: false`,
`changed_fields: []`, `manifest_pair.hashes_equal: false`, base content hash
`4faddfc84c4320c0b09c5a0cf1e449bb167cd5931ebe820e717c117c2416d8ea`, new content hash
`61864f41ce6b6157db38b723ffdba4da5d9b33d322661bb46dff58ce61074e6b`. Changed hashes:
`mock_context_sha256.{repeat_turn_0, repeat_turn_1, repeat_turn_1_repair, s2_turn_0, turn_0,
turn_0_repair}`, `structured_hint_sha256.json_object`, `system_prompt_sha256`.
**`behaviour_sha256` is unchanged** (`f2551d4cdc63069ba92a7ae168eb98d49d429afac761d6dbff2c7b9a5bb75bac`),
`fixture_sha256` is unchanged (`28268c89…4855`, `world/demo_v1.json` untouched), and S2 prompt /
contract-hint / proposal-schema / repair-text hashes are unchanged.

**Command + output.**
```text
$ .venv/bin/python tools/prompt_manifest.py manifest --s2 --out benchmarks/results/external/ab-d73-manifests/new.json
$ .venv/bin/python tools/prompt_manifest.py eligibility --base .../base.json --new .../new.json \
    --activation-count 1 --out .../eligibility.json
# {"activation_count": 1, "changed_hashes": [...8 keys...], "manifest_pair": {"hashes_equal": false, ...},
#  "pair_required": true, "reasons": ["manifest_hash_changed"], "verdict": "pair_required"}
```

## A6 — No-regression suites / lint / mypy / audit + updated pinned-string tests

**Claim.** On the final tree after `git merge main` (`Already up to date.`): ruff check/format,
strict mypy (97 files), unit/contract/e2e (1421), integration+concurrency (199) and
`tools/audit_repo.py` (`make audit` equivalent) are green; the two thesis-link FAILs and DOCX WARN
described by the role notes do not occur in this worktree (`0 fail, 0 warn`; see audit output
below). All old pinned raw-handle strings across unit and integration tests were updated for the
new name-beside-key format, and D73 adds the new pins in `test_d73_identity_naming.py` and
`test_d56_worldgen.py`. Mock scripted benchmark summaries were regenerated at clean
implementation commit `7cce90d` (`dirty=False`): all 30/30 and 40/40 rows carry
`commit=7cce90dfeed8944f62a4a5efa13ef95c5a91de67`; diff vs `main` moved only `commit`, `wall_s`,
`context_tokens_mean`, `context_tokens_max` (the names-beside-key context is slightly larger);
degraded totals remain 0 (matrix) and 10 (pre-existing activation ablation rows).

**Commands + output.**
```text
$ git merge main
Already up to date.
$ .venv/bin/ruff check .
All checks passed!
$ .venv/bin/ruff format --check .
276 files already formatted
$ MYPY_CACHE_DIR=/tmp/d73-final-mypy .venv/bin/mypy --strict src/socius_engine
Success: no issues found in 97 source files
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider
1421 passed in 6.19s
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY PYTHONPATH=/private/tmp/d70-shim UV_CACHE_DIR=$PWD/.venv/.cache/uv \
    .venv/bin/python -m pytest tests/integration tests/concurrency -q -o addopts="" -p no:cacheprovider
199 passed in 31.61s
$ .venv/bin/python tools/audit_repo.py
audit: 0 fail, 0 warn, 7 info
```
(Pre-evidence-commit audit: `HEAD` is the implementation commit stamped in both mock CSVs.
After this evidence commit the two bench rows become `INFO bench stamped 7cce90d…; only
docs/artefacts changed since` -> expected `0 fail, 0 warn, 9 info`; no waiver/re-stamp edit.)

## A7 — Honest reading (what improved, what did not; single seed/provider; instrument limits)

- **Mechanism is proven deterministically, not by the pair.** The six render sites, key
  resolvability, missing-name fallback, prompt/hint id contract, name-based Polish gatekeeper/
  writer/arrival summaries and the AST guard are pinned by unit/integration tests that fail if the
  code is removed (`A1`, `A2`). Worldgen uniqueness/localisation/RNG order and `scale-20.json`
  byte parity are pinned by `test_d56_worldgen.py` (`A3`).
- **Recorded pair is a negative result for the primary naming metrics.** In this single seed-42,
  80-tick, `DeepSeek-V4.1-Flash` sample the model still wrote raw `agent_*` keys in dialogue:
  `id_leakage` went **up** 0.1233 -> 0.1603 (71/576 -> 101/630; all 102 matches are `agent_id`
  forms, e.g. `agenta 0010`, `agenta 0015`, `agent_0011`), and the single S2 summary in each arm
  both leaked an agent id (base 1/2 summaries, treatment 1/1). `name_match_ratio` fell 0.9062 ->
  0.8905; `distinct_first_content_token_ratio` fell 0.3941 -> 0.3794; `unresolvable_address_ratio`
  stayed 0.0 in both arms; claims precision fell 0.8571 -> 0.8333 (56 -> 54 claims, 48 -> 45
  verified closures). Only degraded rate moved in the intended direction (0.0590 -> 0.0443,
  54/916 -> 40/903 turns; reasons changed from `E_SCHEMA_TYPE 50 + 4 other` to `E_SCHEMA_TYPE 37 +
  3 other`). Deactivation/regression is recorded as a negative result, not a caveat; no threshold
  or improvement claim is made.
- **D71 instrument scope.** `id_leakage` scans verbatim dialogue utterances and committed S2
  summaries only; it does **not** scan engine event summaries (`ZDARZ` text is in the context, not
  dialogue), so it cannot show the D73-T2 engine-summary fix fired. That fix is proven by the
  deterministic tests and the real-Neo4j d49/d48 assertions; the pair is observability of speech
  behaviour with the new names/fixture, not a measure of engine-summary leakage.
- **Fixture + names changed, so the two arms are not prompt-identical by design.** The roster's
  names and the four location names differ (old repeated first names/English locations vs new 20
  distinct Polish first names/Polish locations); model behaviour is stochastic and one seed/one
  provider/one run per arm cannot separate signal from sampling noise. The pair satisfies the
  V6 `pair_required` obligation for a prompt+fixture move, and carries no distribution claim;
  the deterministic suite is the acceptance proof.

## A8 — Scope boundary

**Claim.** Changes stay within the active gate's `ImplementerWrite` areas and necessary companion
test/parser edits: `src/socius_engine/orchestrator/**` (context_builder, gatekeeper, tick_engine,
turn, validators), `src/socius_engine/graph/**` (writer, arrivals.cypher),
`src/socius_engine/simulation/**` (worldgen, scripted_inference), `scenarios/scale-20.json`,
`benchmarks/results/**` (mock re-stamp CSVs/JSON, provider pair summaries, manifest pair),
`tests/**`, and `docs/engineering/AUDIT_ANSWERS.md`. `src/socius_engine/api/mock.py` is a necessary
3-line parser-compatibility companion (`AGENT a:<key> (<name>)` extraction, same rule as
`simulation/scripted_inference.py`) because the API mock parses the context line; disclosed here
as a cross-domain companion change. No `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`,
`TECH_DEBT.md`, `README.md`, `world/**` (demo untouched), `docs/thesis/**`, DOCX, `tools/**`,
`automation/**`, `pyproject.toml`, `uv.lock` or `Makefile` change; no new dependencies; no D74+
scope; no new action/effect/schema; no digest/dispatch semantics change.

**Command + output.**
```text
$ bash automation/workflow/check-role-scope.sh implementer main
check-role-scope: OK (implementer, base=main)
$ git diff --name-only main...HEAD -- docs/engineering/TASKS.md docs/engineering/BACKLOG.md \
    docs/engineering/AUDIT_REPORT.md docs/engineering/TECH_DEBT.md README.md world docs/thesis .pi \
    pyproject.toml uv.lock Makefile tools automation
(no output)
```

## A9 — Digest / back-compat (what moved, what did not)

**Claim.** Prompt-affecting hashes moved by design: `system_prompt_sha256`,
`structured_hint_sha256.json_object`, and all six `mock_context_sha256` entries (name-beside-key
rendering changes `AGENT`/`LOKALIZACJA`/`DOSTĘPNE`/`ZDARZ`/`KRAW` context lines). `behaviour_sha256`
(D72) is unchanged; `fixture_sha256` (`world/demo_v1.json`) is unchanged; S2 prompt/contract
hint/proposal schema and repair-text hashes are unchanged. `action_schema_sha256` is unchanged
(no schema change). `deterministic_digest()`/dispatch semantics are untouched; existing digest
tests and the D71/D72 manifest tests remain green. Historical provider arms, traces and
`world/demo_v1.json` were not modified; `scenarios/scale-20.json` is regenerated from the new
worldgen in the implementation commit. `scenarios/scale-20.json` and `world/demo_v1.json` hashes
are recorded in A3. The legacy `write`/`arrivals` row fields are additive only (`agent_name`,
`to_name`, `from_name`, `path_names`); existing fields and order are unchanged.

## A10 — Tech-debt observations (not fixed in-gate)

1. **`tick_engine.py:1657` improv stimulus payload** still formats its summary as
   `f"{actor}: {action.what}"` using the internal actor key. It is a stimulus payload outside the
   D73-D2 enumerated narrative-summary sites (and the recorded pair had 0 `IMPROVISE` commits in
   treatment); a follow-up could resolve the actor display name there too.
2. **`domain/day_clock.py:292,297`** deterministic planner task titles interpolate fixture target
   keys (`Porozmawiaj z agent_0011`, `Odwiedź loc_0003` when refs are agent/location keys); this
   can surface raw keys in `ZADANIE` lines. Not a D73 narrative-summary site; candidate for a
   naming follow-up without moving planner RNG order.
3. **`worldgen.py`** now carries a manually maintained 200-name pool and simple `do <name>`
   phrasing without Polish case declension (`do Rynek`); comprehensible/name-based but a future
   linguistic polish could add locative forms and a generated-pool strategy.
4. **`id_leakage` instrument** measures dialogue + S2 summaries, not engine event summaries; if
   engine-summary id leakage should become a measured metric, add a separate instrument key in a
   later measurement gate rather than changing the D71 definition mid-roadmap.
5. **Treatment recorded sample still leaks ids in model speech** (negative result in A4/A7); the
   prompt asks for names in prose but does not forbid ids (and the model may echo keys by habit),
   so prompt/hint iteration or later roadmap gates (not D73) should be based on their own pairs.
