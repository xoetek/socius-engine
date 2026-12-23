# AUDIT_ANSWERS — D80 speech id leakage (state-rating roadmap #2)

Gate: D80
Round: D80-R1
Status: READY_FOR_AUDIT

Base: `main` @ `1651e2b` (`merge: cleanup-D79 (register-only: TD-216/TD-217, 19 shifted refs, D78 review archived; audit Round 165 PASS, 52f8863)`; gate metadata commits `287bc00`/`896b574` are docs-only).
Branch: `feature/d80-id-leakage`; worktree `.worktrees/d80-id-leakage`.
Implementation commit: `c1c13f1ec49b2b8106d46837f2f73788c9ef9223` (`D80-T1/T2: name-based planner titles and FAKT refs (root-cause fix) + manifest fact coverage`).
Evidence commit: the branch tip containing this file, the recorded provider arms, the manifest pair and the re-stamped mock benchmark summaries.

Domain subagents used (`agentScope="both"`, `confirmProjectAgents=false`; no built-in `worker`/`tester`):
- **impl-graph** — `src/socius_engine/domain/day_clock.py`, `tests/unit/test_d44_day_clock.py`.
- **impl-orchestrator** — `src/socius_engine/orchestrator/tick_world.py`, `src/socius_engine/orchestrator/context_builder.py`, `tests/unit/test_d80_speech_naming.py`, `tests/unit/test_d44_tick.py`, `tests/integration/test_d44_planner.py`.
- **impl-tooling** — `tools/prompt_manifest.py`, `tests/unit/test_prompt_manifest.py`.
The impl-graph and impl-orchestrator dispatches ran in parallel on disjoint files; impl-tooling ran after the context rendering landed. The lead implementer reviewed the full diff, fixed two mypy issues in `day_clock.py`, updated the D79 manifest pin and D57 integration title expectation, generated the manifest pair, ran the fresh base and treatment provider arms, re-stamped the mock benchmarks, ran the suites/lint/mypy/audit/coverage, and wrote this evidence file.

**Feature firing in the recorded treatment sample:** speech `id_leakage` matches **0 / 351** utterances (base **20 / 337**), S2 summary `id_leakage` **0 / 14** (base **1 / 14**). The feature fired; this is not a negative activation. The shape of the change is removal of the raw-key source, so the expected firing is the disappearance of the leaking utterances.

## A1 — Root-cause table from the recorded arms (D80-D1)

**Claim.** Every speech `id_leakage` match in the four recorded arms (D79 base, D79 treatment, D77 s42, D77 s43) is an `agent_id`, a bare/inflected `agent_00XX` key (never an `a:`/`l:`/`i:`/`t:` handle and never an `a:<key> (<Name>)` ref), used for a **third-party** (0 self-references), and **155 / 155** of those agent targets are exactly the deterministic daily-planner `talk`-task targets (`Porozmawiaj z <target>`) for the seeds/days those arms covered; **0 / 155** fall outside that target set. The planner template rendered the raw key into the task title; the title travelled in the `ZADANIA` context line and in `task_complete` event summaries (`gatekeeper._display_name` resolves the Task title), and the model copied it as a name into dialogue. The secondary S2-summary matches are raw `s=`/`o=` fields on `FAKT` lines (`loc_0000`, `agenta 0010`) and one `item_0000` from a task-condition line.

Source lines (at the gate baseline):
- `src/socius_engine/domain/prompts_pl.py:300` — `DAILY_TALK_TITLE_TEMPLATE = "Porozmawiaj z %(target)s"`; `:301` visit template.
- `src/socius_engine/domain/day_clock.py:298,303` (baseline) — `title = DAILY_*_TITLE_TEMPLATE % {"target": target}` with the raw target key.
- `src/socius_engine/orchestrator/context_builder.py:783` — `_task_lines` renders the title into `ZADANIE …`; `src/socius_engine/orchestrator/gatekeeper.py:405-419` — task-completion summary uses the Task title.
- Secondary: `src/socius_engine/orchestrator/context_builder.py:661-664` (baseline) — `FAKT …|s={subject_key}|p=…|o={object_key}` raw keys; `src/socius_engine/domain/conditions.py:95-96` — task condition DSL still renders raw `item_owned(item_..., agent_...)` keys (left untouched, see A5/A8).

**Extraction command** (run from this worktree with `.venv/bin/python`; reads the four recorded `summary.json` files and reconstructs the deterministic talk-target sets with `plan_daily_task`):

```python
import json, re
from collections import Counter
from socius_engine.domain.day_clock import plan_daily_task
fix = json.load(open("scenarios/scale-20.json"))
refs = {"agents": [a["key"] for a in fix["agents"]], "locations": [l["key"] for l in fix["locations"]]}
def talk_targets(seed, days):
    out = set()
    for day in days:
        for a in refs["agents"]:
            p = plan_daily_task(seed, day, a, refs)
            if p and p.archetype == "talk": out.add(p.target)
    return out
arms = [
    ("D79 base", "benchmarks/results/external/ab-armB-d79-base/summary.json", 42, 4),
    ("D79 treat", "benchmarks/results/external/d79-scale-probe/B_d79_s42/summary.json", 42, 4),
    ("D77 s42", "benchmarks/results/external/d77-scale-probe/B_d77_s42/summary.json", 42, 2),
    ("D77 s43", "benchmarks/results/external/d77-scale-probe/B_d77_s43/summary.json", 43, 2),
]
for label, p, seed, days in arms:
    d = json.load(open(p)); il = d["metrics"]["degeneracy"]["id_leakage"]
    targets = talk_targets(seed, range(1, days + 1))
    hit = miss = selfc = third = 0; cls = Counter(); norm = Counter()
    for sp, v in d["metrics"]["degeneracy"]["by_speaker"].items():
        blk = v.get("id_leakage") or {}
        for m, c in blk.get("matched", {}).items():
            digits = "".join(re.findall(r"\d+", m)); spd = "".join(re.findall(r"\d+", sp))
            selfc += c if digits and digits == spd else 0
            third += c if not (digits and digits == spd) else 0
            cls["handle" if m.startswith(("a:","l:","i:","t:")) else "ref" if "(" in m else "bare"] += c
            key = "agent_" + digits if digits else m
            hit += c if key in targets else 0; miss += c if key not in targets else 0
            norm[key] += c
    print(label, il["with_id_leakage"], il["scanned"], il["leakage_ratio"], il["by_category"],
          dict(cls), selfc, third, hit, miss, il["s2_summaries"]["with_id_leakage"],
          il["s2_summaries"]["scanned"], il["s2_summaries"]["by_category"], il["s2_summaries"]["matched"])
```

**Output (counts).**

| Arm | Speech leaking utts / scanned | Ratio | Matches | Categories | Class (bare / ref / handle) | Self / third-party | Talk-target hit / miss | S2 leaking / scanned (matched) |
|---|---:|---:|---:|---|---|---|---:|---|
| D79 base (`ab-armB-d79-base`) | 44 / 347 | 0.1268 | 44 | `agent_id` 44 | 44 / 0 / 0 | 0 / 44 | 44 / 0 | 4 / 13 (`agenta 0010` 2, `loc_0000` 2) |
| D79 treat (`d79-scale-probe/B_d79_s42`) | 31 / 347 | 0.0893 | 31 | `agent_id` 31 | 31 / 0 / 0 | 0 / 31 | 31 / 0 | 0 / 13 |
| D77 s42 (`d77-scale-probe/B_d77_s42`) | 19 / 117 | 0.1624 | 19 | `agent_id` 19 | 19 / 0 / 0 | 0 / 19 | 19 / 0 | 0 / 5 |
| D77 s43 (`d77-scale-probe/B_d77_s43`) | 47 / 137 | 0.3431 | 61 | `agent_id` 61 | 61 / 0 / 0 | 0 / 61 | 61 / 0 | 1 / 6 (`item_0000` 1) |
| **Total** | **141 / 948** | — | **155** | **`agent_id` 155** | **155 / 0 / 0** | **0 / 155** | **155 / 0** | **5 / 37** |

Normalised leaked targets across the four arms: `agent_0001` 33, `agent_0012` 31, `agent_0011` 23, `agent_0008` 23, `agent_0010` 22, `agent_0019` 11, `agent_0004` 6, `agent_0002` 5, `agent_0015` 1.

**Examples (up to 20; from `metrics.degeneracy.by_speaker[*].id_leakage.examples`).**

| Arm | Speaker | Match | Excerpt |
|---|---|---|---|
| D79 base | `agent_0001` | `agenta 0010` | Aldono, przyszłaś dopiero z Rynku — widziałaś tam dziś albo po drodze agenta 0010? |
| D79 base | `agent_0001` | `agenta 0010` | Zofio, agenta 0010 dziś nie widziałem — ale jeśli go spotkam, powtórzę mu, że czekasz tu w karczmie. |
| D79 base | `agent_0001` | `agentem 0010` | Zofio, skoro i tak wracam do pracy na Rynku, rozejrzę się tam za agentem 0010 i dam ci znać, gdyby ktoś go widział. |
| D79 base | `agent_0001` | `agenta 0010` | Albercie, Aldona zaniesie Zofii, że wciąż wypatruję agenta 0010 — powiedz mi więc, co sam chcesz jej przez nią przekazać, a pójdzie jednym tchem. |
| D79 base | `agent_0004` | `agenta 0010` | Sprawa jest krótka: mam dziś znaleźć agenta 0010 i przekazać mu, że czekam tu w karczmie — jeśli wiesz, którędy chodzi, wskaż mi drogę. |
| D79 treat | `agent_0001` | `agent_0019` | Andrzeju, agent_0019 dziś na Rynku nie widziałem — pytaj Alberta, on z karczmy przyszedł. |
| D79 treat | `agent_0009` | `agent_0011` | Andrzeju, szukasz kogoś z karczmy — a nie wiesz przypadkiem, gdzie dziś przebywa agent_0011? |
| D79 treat | `agent_0009` | `agent_0011` | Albercie, tyś z karczmy — widziałeś dziś agent_0011 na oczy? |
| D79 treat | `agent_0009` | `agent_0011` | Andrzeju, sam wypytuję o agent_0011 od rana i dotąd nie mam wieści — Albert wspomniał jeno o Adrianie z Kuźni. |
| D79 treat | `agent_0010` | `agent_0011` | Panie Aleksandrze, prawdę mówiąc, dziś człeka zwanego agent_0011 nie widziałem — pytajcie raczej na Trakcie Królewskim, bo tam stoję przy młynie. |
| D77 s42 | `agent_0000` | `agenta_0010` | Nie wiem, gdzie dziś znaleźć agenta_0010 — ale Ambroży stoi tuż obok, jego spytaj. |
| D77 s42 | `agent_0001` | `agenta_0011` | Mikołaju, agenta_0011 dziś na Rynku nie widziałem — pytaj raczej w Karczmie pod Lipą. |
| D77 s42 | `agent_0004` | `agenta_0010` | Mikołaju, wybierasz się do karczmy — nie widziałeś tam dziś agenta_0010? Mam z nim sprawę do omówienia. |
| D77 s42 | `agent_0004` | `agenta_0010` | Ambroży, pilna sprawa — czy wiesz, gdzie dziś mogę znaleźć agenta_0010? |
| D77 s42 | `agent_0007` | `agenta_0010` | Dzięki, Kael — spytam Ambrożego o agenta_0010. |
| D77 s43 | `agent_0003` | `agent_0004` | Adrian stoi obok, ale ja podpowiem: agent_0004 to Zofia z Młyna, którą znam z Traktu. |
| D77 s43 | `agent_0003` | `agent_0012` | Alfredzie, szczerze mówiąc nie znam nikogo o imieniu agent_0012 i nie wiem, gdzie go szukać — pytaj innych, może ktoś z Rynku go widział. |
| D77 s43 | `agent_0004` | `agent_0008` | Adamie, jak strażniczka z Młyna mówię ci szczerze: gdzie agent_0008 nocą przebywa, tego nie wiem — pytaj Aleksego, bo to jego trakt. |
| D77 s43 | `agent_0009` | `agenta 0011` | Barrisie, szukam agenta 0011 — nie widziałeś go dziś na Rynku? |
| D77 s43 | `agent_0019` | `agent_0004` | Adrian, nie wiesz przypadkiem, gdzie mogę znaleźć agenta zwanego agent_0004? |

**Verdict on the source line.** The primary speech source is the planner task title (`Porozmawiaj z agent_0011`), generated raw at baseline `day_clock.py:298` from `prompts_pl.py:300` and copied into dialogue as if it were a name. The secondary S2/context source is the raw `FAKT …|s=…|o=…` rendering at baseline `context_builder.py:661-664` (the D79-base S2 summary literally says `(fact_0000, loc_0000)` and `agenta 0010`); `item_0000` in D77 s43 S2 is the same raw-key class in a task-condition line (`conditions.py:95-96`).

## A2 — The minimal fix (D80-D2/D80-T2)

**Claim.** The smallest fix that removes the measured root cause is two rendering changes, with no change to any structured action field, key, regex, metric, or S2 contract:

1. **Planner titles use display names, target stays the raw key.** `FixtureRefs` now carries optional `agent_names`/`location_names` `(key, display name)` tuples (`src/socius_engine/domain/day_clock.py:167-177`), `coerce_fixture_refs` extracts non-empty stripped names from mapping/object items and preserves them through re-coercion (`day_clock.py:188-271`), and `plan_daily_task` renders `Porozmawiaj z <display name>` / `Odwiedź <display name>` while `DailyPlan.target` remains the raw key (`day_clock.py:344-357`). The adapter snapshot supplies names: `tick_world._snapshot_entry_name` / `_planner_ref` (`src/socius_engine/orchestrator/tick_world.py:388-406`) and `_daily_fixture_refs` turns snapshot mappings into `{"key": ..., "name": ...}` refs, preserving explicit refs, replay cache and failure fallback (`tick_world.py:408-466`). Unnamed/unsupported adapters fall back to the raw key (no crash, no invented name).
2. **FAKT subject/object render names from authorised nodes.** `ContextBuilder.build` builds a fail-closed `display_names` map from authorised Agent/Location/Item nodes (`src/socius_engine/orchestrator/context_builder.py:192-200`), and `_node_line` renders `s=`/`o=` through `_display_ref` (`context_builder.py:659-695`); `FAKT {node.key}` and every other field stay unchanged, and an absent/unauthorised name falls back to the raw key.

**What was rejected and why.**
- **Strengthening the `dialogue` prompt clause** (`prompts_pl.py:67-69` unchanged): the arms contain **0** handle matches (`a:`/`l:`/`i:`/`t:`) and **0** `a:<key> (<Name>)` ref echoes — the model echoed raw ids that were genuinely present in rendered task titles/FAKT lines. A prompt-only change would be unmeasured prompt tuning (D80-D5 discourages tuning loops) and would not remove the source.
- **Changing `ID_LEAKAGE_RE` / metric definitions**: explicitly out of scope (D80-D2/Out of scope) — the instrument is unchanged.
- **Rewriting arbitrary rendered keys / handles** (e.g. `ZADANIE daily:…:agent_…`, `LOKALIZACJA l:…`, condition DSL `item_owned(item_…, agent_…)`): D80-D6 keeps structured keys as keys; task keys and condition DSL are required for structured actions and D51 pins `format_condition`. The recorded speech leakage had **0** self-id, **0** location, **0** item and **0** task-key matches, so touching them would be scope creep. The residual risk is disclosed in A5.
- **Changing the S2 contract / `recent_events.cypher` / adding a dependency**: forbidden by D80-D6 and untouched (`git diff 1651e2b..c1c13f1 -- src/socius_engine/orchestrator/synthesizer.py src/socius_engine/domain/prompts_pl.py src/socius_engine/graph/cypher` is empty).

**Tests that fail if the fix is reverted.**
- `tests/unit/test_d80_speech_naming.py::test_fakt_line_renders_display_names_in_subject_and_object_fields` (`:82`) — asserts `s=Kael`, `o=Karczma pod Lipą`, and no `agent_0000`/`loc_0000` in the FAKT line.
- `tests/unit/test_d80_speech_naming.py::test_fakt_line_falls_back_to_raw_keys_when_names_are_absent` (`:94`) — key fallback.
- `tests/unit/test_d80_speech_naming.py::test_fakt_line_never_resolves_an_unauthorised_node_name` (`:103`) — fail-closed SECRET name not resolved.
- `tests/unit/test_d80_speech_naming.py::test_snapshot_names_reach_planner_titles_not_raw_keys` (`:201`) — snapshot names reach `Porozmawiaj z Marta` / `Odwiedź Rynek` / `Porozmawiaj z Barris` and no raw keys appear in titles.
- `tests/unit/test_d44_day_clock.py::test_coerce_fixture_refs_extracts_display_names_and_preserves_them` (`:181`), `::test_planner_titles_use_display_names_when_present_and_keys_otherwise` (`:225`), `::test_plan_target_is_raw_key_and_rng_selection_unchanged_with_names` (`:263`) — names used in title only, raw target and RNG preserved.
- Existing D44 snapshot expectation updated: `tests/unit/test_d44_tick.py:641-668` now expects `Odwiedź Rynek`/`Odwiedź Karczma` from snapshot names; D57 integration expectation updated `tests/integration/test_d57_clock_granularity.py:22-33`; D44 integration expectation updated `tests/integration/test_d44_planner.py:290-330`.

**D80-D4 manifest gap closure.** `tools/prompt_manifest.py:366-378` adds one deterministic public Fact node (`f_manifest_work`, `subject_key=kael`, `object_key=karczma`) to `_mock_context` so the FAKT rendering path is part of the manifest; tests `tests/unit/test_prompt_manifest.py::test_mock_context_includes_public_fact_node` (`:349`) and `::test_rendered_mock_prompt_renders_fact_with_display_names` (`:371`) pin it. The D79 S2-contract manifest pin was updated only to separate its recorded D79 pair from the D80 mock-context movement (`tests/unit/test_d79_s2_contract.py:256-288`): D79's recorded pair still asserts the exact two D79 hashes, and the current tree asserts the D79 S2 prompt hash is preserved plus the six D80 mock-context hashes.

## A3 — Manifest (`pair_required`, moved hashes, `behaviour_sha256`) (D80-D4/D80-T3)

**Claim.** The changes move the prompt manifest only in the six `mock_context_sha256` entries (the S1 mock run now renders the FAKT Fact node by display name; planner title generation is not exercised by the manifest's TurnRunner mock, so that path is covered by the unit/integration tests above rather than a separate manifest hash); `system_prompt_sha256`, `action_schema_sha256`, `s2_system_prompt_sha256`, `s2_contract_hint_sha256`, `s2_proposal_schema_sha256`, `structured_hint_sha256`, `repair_texts_sha256.*` and `behaviour_sha256` are unchanged. V6 classifies the pair as `pair_required`.

- Base manifest: `benchmarks/results/external/ab-d80-manifests/base.json` — byte-identical to `benchmarks/results/external/ab-d79-manifests/new.json`, the recorded manifest at baseline `1651e2b`; `git diff --name-only 2759021 1651e2b -- src tools world scenarios` → empty (`DIFF_COUNT:0`), so the D79 manifest is the baseline manifest.
- New manifest: `benchmarks/results/external/ab-d80-manifests/new.json` (`.venv/bin/python tools/prompt_manifest.py manifest --s2 --out ...`).
- Eligibility: `benchmarks/results/external/ab-d80-manifests/eligibility.json`:

```json
{
  "activation_count": 0,
  "changed_fields": [],
  "changed_hashes": [
    "mock_context_sha256.repeat_turn_0",
    "mock_context_sha256.repeat_turn_1",
    "mock_context_sha256.repeat_turn_1_repair",
    "mock_context_sha256.s2_turn_0",
    "mock_context_sha256.turn_0",
    "mock_context_sha256.turn_0_repair"
  ],
  "manifest_pair": {
    "base_manifest_sha256": "fda2c2221a5cdf4bd64d5e503a6bfd2b0b83b64d433b413ebfd50cd980349630",
    "hashes_equal": false,
    "new_manifest_sha256": "24544d8859d15fbc3c36f64aacc1394dcaacb6540ed642b4bf99aa2e42d9e91f"
  },
  "pair_required": true,
  "reasons": ["manifest_hash_changed", "no_prior_activation"],
  "verdict": "pair_required"
}
```

`behaviour_sha256` is `268b0d62c2ce9c63dafda1bac09772f8f17b428c3b352666e5e530e3cd4e110e` in both base and new (unchanged); `s2_system_prompt_sha256` is `23cead...e53` in both (D79 contract preserved). The mock benchmark re-stamp is at implementation commit `c1c13f1` (`benchmarks/results/summary.{csv,json}` and `benchmarks/results/ablations/summary.{csv,json}`); comparing to the pre-gate files, only `commit`, `wall_s` and `context_tokens_mean`/`context_tokens_max` moved (the latter two because FAKT lines now render names rather than raw keys); all functional benchmark metrics are byte-identical. `make audit` then reports `audit: 0 fail, 0 warn, 10 info` with both bench rows matching the current code commit.

## A4 — Recorded 80-tick pair (D80-D4/D80-T3)

**Protocol.** Both arms used the D75/D79 protocol command (80 ticks, seed 42, `scenarios/scale-20.json`, `--s2`, `--system2-every 5`, `--batch-size 16`, `--pause 0`, `--budget-tokens 12000000`, `--cognitive-budget 8`, `--capture-rejections`, `--workers 1`, `--database neo4j`), provider `deepseek` / endpoint `https://api.deepseek.com`, model `deepseek-flash`, resolved model id **`DeepSeek-V4.1-Flash`** (`id=deepseek-flash`, `owned_by=deepseek`), `dirty=false`, `reset_verified=true`, `planner=true`, `incomplete=false`, `budget_ok=true`; 80/80 ticks in both arms; 4,001,286 tokens (base) and 4,270,018 tokens (treatment), both under the declared 12,000,000 stop budget. `--workers 1` reason: the host Neo4j Community server cannot `CREATE DATABASE`; both arms must run serially against the single `neo4j` database (same D71/D79 precedent); the recorded database is `neo4j`.

**Fresh base verification.** The D79 base arm was recorded at commit `e540cbd`; the D80 baseline is `1651e2b`, and the `src`/harness diff between them is non-empty, so a fresh base was required and run rather than reused:

```
$ git diff --stat e540cbdeef062e7166356470c16a2d9546906833..1651e2b -- src benchmarks/harness
 benchmarks/harness/ab_external.py             | 11 ++++-
 src/socius_engine/domain/prompts_pl.py        | 15 +++++--
 src/socius_engine/orchestrator/synthesizer.py | 59 +++++++++++++++++-----
 3 files changed, 71 insertions(+), 14 deletions(-)
```

- Fresh base: [`benchmarks/results/external/ab-armB-d80-base/summary.json`](../../benchmarks/results/external/ab-armB-d80-base/summary.json) — `commit=1651e2b638d46896ee9ced0d8d0345ba219f4870`, `dirty=false`, arm `B_d80_base`, command `... --arm B_d80_base ... --out /tmp/d80-base-arm`; wall `1221.29 s`; degraded `11/548` (`E_CYPHER_LEAK` 1, `E_SCHEMA_TYPE` 10).
- Treatment: [`benchmarks/results/external/d80-scale-probe/B_d80_s42/summary.json`](../../benchmarks/results/external/d80-scale-probe/B_d80_s42/summary.json) — `commit=c1c13f1ec49b2b8106d46837f2f73788c9ef9223`, `dirty=false`, arm `B_d80_s42`, command `... --arm B_d80_s42 ... --out benchmarks/results/external/d80-scale-probe/B_d80_s42`; wall `1414.70 s`; degraded `22/553` (`E_REPEATED_DIALOGUE` 1, `E_SCHEMA_TYPE` 21).

**Metrics (one seed, seed 42; no thresholds claimed; pooled = the single recorded seed for this pair).**

| Metric | Base `B_d80_base` | Treatment `B_d80_s42` | Change |
|---|---:|---:|---:|
| **Primary: speech `id_leakage`** | **20 / 337 (5.93 %)** | **0 / 351 (0.00 %)** | **−5.93 pp; 20 → 0** |
| `agent_id` class share of speech matches | 100 % (20) | — (0 matches) | eliminated |
| Speech matches by all other classes | 0 | 0 | unchanged |
| Secondary: S2 summary `id_leakage` | 1 / 14 (7.14 %, `item_0000`) | 0 / 14 (0.00 %) | −1 match |
| `name_match_ratio` (addresses checked / named) | 0.8249 (337 / 278) | 0.8632 (351 / 303) | +0.0383 |
| `unresolvable_address_ratio` | 0.0 | 0.0 | unchanged |
| `answered_lexical@5` | 65 / 92 = 0.7065 | 87 / 138 = 0.6304 | **−7.61 pp (negative)** |
| `answered_any@5` | 70 / 92 = 0.7609 | 97 / 138 = 0.7029 | **−5.80 pp (negative)** |
| `six_gram_reuse.reused_ratio` | 0.0229 (95/4157) | 0.0241 (104/4311) | +0.0012 (worse) |
| turns / speech utterances | 548 / 337 | 553 / 351 | +5 / +14 |
| total tokens | 4,001,286 | 4,270,018 | +268,732 (+6.7 %) |
| degraded turns / rate | 11 / 548 = 2.01 % | 22 / 553 = 3.98 % | +1.97 pp (worse) |
| verified task closures / claims / precision | 45 / 56 / 0.8036 | 42 / 56 / 0.7500 | −3 closures / 0 claims / −0.0536 |
| questions (answerhood predicate) | 92 | 138 | +46 |
| tick duration p50 / p95 (ms) | 13370 / 38280 | 15872 / 35386 | p50 worse, p95 better |
| max active / ticks at cap 8 | 8 / 62 | 8 / 66 | unchanged cap |
| `context_tokens_mean` | 1174.8 | 1173.7 | −1.1 |

**Feature firing count in the recorded sample.** Speech `id_leakage` matches: base 20, treatment 0; leaking utterances base 20/337, treatment 0/351; S2 summary matches base 1/14, treatment 0/14. The treatment trace contains no raw `agent_`/`loc_` id in planner task titles (the 118 sampled title fragments are all display-name forms such as `Adrian z Kuźni`, `Trakt Królewski`, `Izba Gościnna`); the task key `daily:1:agent_…:0` and `l:loc_…` handles remain in structured/rationale lines as disclosed in A5.

## A5 — Negative-result and residual record (D80-D5)

- **Primary result is positive**: speech `id_leakage` fell from 5.93 % (20/337) to 0.00 % (0/351) in the one seed-42 pair; S2 summary leakage fell 7.14 % → 0.00 %. This is a single-seed, single-provider measurement, not a rate claim.
- **Negatives disclosed**: `answered_lexical@5` fell 70.65 % → 63.04 % and `answered_any@5` fell 76.09 % → 70.29 % (more questions were generated: 92 → 138, so the answered count rose 65 → 87 while the ratio fell); degraded rate rose 2.01 % → 3.98 % (mainly `E_SCHEMA_TYPE` 10 → 21); closures 45 → 42; precision 0.8036 → 0.7500; tokens +6.7 %; `six_gram_reuse` slightly worse 0.0229 → 0.0241. No threshold was set or claimed.
- **D79 `RELATIONSHIP_DELTA` count is a negative shift**: base 5 committed / 5 `relationship_deltas`, treatment 1 committed / 1 applied (D79 treatment was 4/4); S2 still commits and applies relationship deltas (nonzero), and the D80-D6 S2 guard (≥13 committed, ≥2 kinds, ≤1 rejection) holds at 14 / 3 / 0. No S2 contract or prompt change was made to force the count (D80-D5/D80-D6); this is recorded honestly for the auditor.
- **Residual raw-key surfaces (not speech in the sample, not changed by D80)**: (1) `_task_lines` condition DSL still renders `item_owned(item_0000, agent_0000)` via `conditions.py:95-96` (`tests/unit/test_d51_improv_conditions.py:768,826,844` pin the DSL); the recorded speech leakage had 0 item/agent-condition matches, but D77 s43 S2 leaked `item_0000` once in the pre-fix arms and the D81+ roadmap can revisit it. (2) Structured task keys `daily:<day>:agent_<key>:0` remain in `ZADANIE` lines because `BEGIN_TASK` needs them; the recorded speech had 0 self-id matches. (3) `LOKALIZACJA l:loc_…` and `MIEJSCE l:…` handles remain in context (D73/D80-D6 keys-stay-keys); the treatment trace shows them in rationale lines but the speech metric scans only committed speech and counted 0.
- **No waiver or BLOCKED request is needed**: the gate's changes and pair succeeded; no server/provider/network blocker occurred.

## A6 — D79/D76 regression guards (D80-D6/D80-D7)

| Guard | D79 treatment (recorded) | D80 base (fresh) | D80 treatment | Verdict |
|---|---:|---:|---:|---|
| S2 committed (calls) | 13 (14) | 14 (14) | 14 (14) | no collapse; ≥13 |
| S2 kinds committed | 2 (REFLECTION 9, RELATIONSHIP_DELTA 4) | 3 (7, 5, 2) | 3 (10, 1, 3) | ≥2 kinds |
| S2 rejected | 1 (`E_EVIDENCE_UNRESOLVED`) | 0 | 0 | ≤1 |
| `RELATIONSHIP_DELTA` committed | 4 | 5 | **1** | nonzero but lower (disclosed A5) |
| `society.trust_graph.relationship_deltas` | 4 | 5 | **1** | same; nonzero but lower |
| `relationship_deltas` vs D79 guard | 4 | 5 | 1 | D79 guard wording “must not collapse” — 1 is a decrease, not a zero; recorded honestly for the auditor |

D79's recorded S2 pair remains pinned by `tests/unit/test_d79_s2_contract.py:256-288` (recorded D79 pair → `[mock_context_sha256.s2_turn_0, s2_system_prompt_sha256]`); the current tree keeps `s2_system_prompt_sha256` identical to the D79 value (`23cead...`) and `behaviour_sha256` identical (`268b0d...`). D76's S2 contract tests (`tests/unit/test_d76_s2_contract.py`) are unchanged and green in the full suite. No S2 payload/schema/dispatch file changed: `git diff --name-only 1651e2b..c1c13f1 -- src/socius_engine/orchestrator/synthesizer.py src/socius_engine/domain/prompts_pl.py src/socius_engine/graph/cypher/read/recent_events.cypher` is empty.

## A7 — Non-speech neutrality + suites/lint/typecheck/audit/prompt consistency (D80-T4)

**Non-speech neutrality.**
- Structured fields are unchanged: `DailyPlan.target` stays the raw key (`tests/unit/test_d80_speech_naming.py:201` and `tests/unit/test_d44_day_clock.py:263`); `DailyPlan.params` keys are unchanged; `action_schema_sha256` is unchanged (`70768d...40149`); `behaviour_sha256` unchanged (`268b0d...110e`).
- Only speech-facing text changes: planner `title` (name instead of raw key) and `FAKT` `s=`/`o=` display text (name instead of raw key); no action payload, validator, gatekeeper conflict tuple, graph write, Cypher file, or S2 contract changes. `recent_events.cypher` untouched; no new dependency (`uv.lock`/`pyproject.toml` untouched); `prompts_pl.py` unchanged (the D73 clause remains at `:67-69`).
- Manifest movement is restricted to `mock_context_sha256.*` (A3); the fact rendering path is now covered by the manifest mock (`tools/prompt_manifest.py:366-378`).

**Commands and outputs (all from this worktree at the final code state; `git merge main` → `Already up to date.`).**
- Full Docker-free suite: `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts='' -p no:cacheprovider` → `1765 passed, 1 xfailed in 19.00s` (pre-existing strict D64-OBS-1 xfail).
- Focused D80/D44/D73/D79/manifest tests: `... pytest tests/unit/test_d80_speech_naming.py tests/unit/test_d44_day_clock.py tests/unit/test_d44_tick.py tests/unit/test_context_builder.py tests/unit/test_d73_identity_naming.py tests/unit/test_d79_s2_contract.py tests/unit/test_prompt_manifest.py -q -o addopts='' -p no:cacheprovider` → `162 passed in 1.07s`.
- Coverage ratchet: `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY make coverage-ratchet` → `PASS: all 5 modules at or above recorded baseline` (budget 100.0 / serializer 72.685 / writer 53.237 / gatekeeper 87.5 / validators 85.425; total coverage 72.48 %).
- `make lint` → `All checks passed!`; `320 files already formatted`.
- `make typecheck` → `Success: no issues found in 115 source files`; `Success: no issues found in 2 source files`.
- `make audit` → `audit: 0 fail, 0 warn, 10 info` (both bench rows stamped `c1c13f1...`; gate-status README block matches 110 closed gates).
- `node automation/tests/test-prompt-consistency.mjs` → `PASS  prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)`.
- `bash automation/tests/test-workflow.sh` → `All workflow script tests passed.`
- `bash automation/workflow/check-role-scope.sh implementer main` → `check-role-scope: OK (implementer, base=main)`.
- Integration attempt: `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/integration/test_d44_planner.py tests/integration/test_d57_clock_granularity.py -q -o addopts='' -p no:cacheprovider` could not start containers in this sandbox: `PermissionError: [Errno 1] Operation not permitted` on the testcontainers reaper socket (`.../testcontainers/core/container.py:371`), the documented child/sandbox network limitation; no assertion ran. The two integration expectations were updated only for the new name-based titles, and the equivalent behaviour is exercised by the Docker-free `test_d80_speech_naming.py` snapshot test.
- Benchmark re-stamp: `make bench`/`make bench-ablations` initially hit the same testcontainers reaper socket in this sandbox; regenerated at implementation commit `c1c13f1` through the repo's CLI against the already-running local Neo4j 5.26-community container (`bolt://localhost:7688`, `NEO4J_AUTH=neo4j/testpass`) using a temporary runner that only replaced the `Neo4jContainer` URL provider. Result: `socius ... bench` 30 runs → `benchmarks/results/summary.csv`; ablations 40 runs → `benchmarks/results/ablations/summary.csv`; `commit=c1c13f1...`, `dirty=false`; `make audit` 0 fail. No source/harness file was changed by the re-stamp.

## A8 — Scope boundary and candidates (D80-T4)

**Files changed on the branch (vs `main` `896b574`; implementation + evidence):**
- Source: `src/socius_engine/domain/day_clock.py`, `src/socius_engine/orchestrator/context_builder.py`, `src/socius_engine/orchestrator/tick_world.py`.
- Tests: `tests/unit/test_d80_speech_naming.py` (new), `tests/unit/test_d44_day_clock.py`, `tests/unit/test_d44_tick.py`, `tests/unit/test_d79_s2_contract.py`, `tests/unit/test_prompt_manifest.py`, `tests/integration/test_d44_planner.py`, `tests/integration/test_d57_clock_granularity.py`.
- Tooling: `tools/prompt_manifest.py`.
- Recorded artefacts/evidence: `benchmarks/results/external/ab-armB-d80-base/summary.json`, `benchmarks/results/external/d80-scale-probe/B_d80_s42/summary.json`, `benchmarks/results/external/ab-d80-manifests/{base,new,eligibility}.json`, the re-stamped `benchmarks/results/summary.{csv,json}` and `benchmarks/results/ablations/summary.{csv,json}`, and this `docs/engineering/AUDIT_ANSWERS.md`.
- Not edited: `docs/engineering/TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `TECH_DEBT.md`, README, world fixtures, DOCX/thesis, migrations, `recent_events.cypher`, `prompts_pl.py`, `synthesizer.py`, `validators.py`, `gatekeeper.py`. `make audit` 0 fail; scope guard OK.

**Candidates for the architect/cleaner (not edited here, as the implementer must not edit `TECH_DEBT.md`):**
1. Residual raw-key surfaces after D80: task-condition DSL in `context_builder._task_lines` / `conditions.format_condition` still emits raw `item_`/`agent_` keys in `ZADANIA` (`conditions.py:89-97`); a later naming pass could render names in context while keeping the DSL in validator repair hints. D77 s43 S2 leaked `item_0000` once pre-fix; D80's pair had 0 S2 matches.
2. `ID_LEAKAGE_RE` counts `daily:1:agent_0011:0` (structured task key) as `agent_id` if a model ever copies a task key into speech; D80 deliberately kept structured keys (D80-D6). A future instrument could distinguish structured `daily:...` keys from prose, but metric definitions were out of scope for D80.
3. Re-running the pair with more seeds would separate the primary 0-leakage result from the single-seed answerhood/degraded-rate negatives; D80's contract explicitly limited this gate to one seed-42 pair.

No open questions or blockers; the gate is ready for the auditor.
