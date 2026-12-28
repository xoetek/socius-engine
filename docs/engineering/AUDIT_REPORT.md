# AUDIT_REPORT

Gate: D93
Commit: eeee91f3c48efea1eb023133dd00b639b2646fbf
Verdict: PARTIAL
Ready for merge: no
Waiver: none

> Round D93-R1 — independent audit of **D93** (speech truth: addressee on the prompt path,
> departure-mid-speech repairable refusal `E_TARGET_LEFT`, identity learned only through dialogue
> introductions with `SPEAK_TO.introduces_as`, per-observer `CALLS` name claims, lies allowed,
> strangers rendered as `nieznajomy` with the key intact, engine-authored text name-free).
> Contract read from `main` (`docs/engineering/TASKS.md`: `Gate: D93`,
> `Worktree: .worktrees/d93-speech-truth`, `Branch: feature/d93-speech-truth`,
> `Lifecycle: implementing`, `ImplementerWrite: benchmarks/results`, no `Waiver:` header),
> resolved with `automation/workflow/gate-root.sh --status` → `Gate: D93`,
> `Lifecycle: implementing`, `Branch: feature/d93-speech-truth`, `Worktree:
> /Users/marcinnisio/Repos/socius-engine/.worktrees/d93-speech-truth`, `HEAD: eeee91f`,
> `Contains main: yes`, `Clean: yes`. All evidence was read and all commands were run from this
> worktree, not from `main`'s older `AUDIT_REPORT.md`. Read-only audit: only this report was
> written and committed on `feature/d93-speech-truth`; no source, test, benchmark, world,
> automation, tool, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, `README.md`, DOCX or thesis file
> was edited; nothing was merged or pushed.

---

## Verdict
**PARTIAL**

All seven acceptance criteria A1–A7 hold substantively: the addressee is on the S1 prompt path
and D74 `PYTANIA` works again from graph rows; a departed target is refused with typed,
repairable `E_TARGET_LEFT` before any write (unit + Neo4j zero-write proof); `SpeakTo.introduces_as`
writes witness-scoped per-observer `CALLS` claims (listener + public witnesses, PRIVATE
listener-only), lying is free, re-introduction supersedes in place, `CALLS` is orthogonal to
`KNOWS` and never a `KRAW` line, and C15/INV-16 keeps the graph consistent; observer-scoped
display names render `(nieznajomy)` with the key intact across the audited render sites and the
leak sweep passes; the manifest pair is independently reproducible and `pair_required`; the
recorded 80-tick pair and the mock re-stamp are present and stamped at `e763484`; `make audit`,
`make lint`, `make typecheck`, `make test-prompts`, `make test-fast`, integration and concurrency
are green; scope is inside D93-D1.

Two remediable defects block PASS:

1. **`make coverage-ratchet` FAILS** — the CI-enforced D64-D3/D83 ratchet in
   `tests/coverage_baseline.json` records `src/socius_engine/graph/writer.py` at **100.0**; D93
   drops it to **97.44 %** because its new `writer.py` code (the T26 `speak`/`player_speak` guard
   block and two `_introduce_params` error branches) is exercised only by
   `tests/integration`, not by the `tests/unit + tests/contract + tests/e2e` suite the ratchet
   measures.
2. **Two stale manifest `sha256` values in `AUDIT_ANSWERS.md` A5** — the quoted `new.json`
   (`efe8680d…`) and `eligibility.json` (`5a6e9e01…`) hashes are from the superseded `b4d0d77`
   manifests, not the committed HEAD files (`6406cf2b…` and `f4b3948e…`). The manifest content,
   the `pair_required` classification and the old→new key hashes in A5 are correct.

Both are fixable without any source/behaviour change (unit tests + evidence correction) and a
re-audit (Round D93-R2).

## Tree audited

| Field | Value |
|---|---|
| Worktree | `/Users/marcinnisio/Repos/socius-engine/.worktrees/d93-speech-truth` (matches `TASKS.md`) |
| Branch | `feature/d93-speech-truth` |
| HEAD (audited) | `eeee91f3c48efea1eb023133dd00b639b2646fbf` (`D93: recorded 80-tick pair, manifest pair, mock re-stamp and D93-R1 evidence`) |
| Main at audit | `f38ea927ee5c3aeb3ecfd1dadd3ec876f3913dce` |
| `Contains main` | **yes** (`gate-root.sh --status`; `git merge-base --is-ancestor main HEAD` rc=0) |
| Worktree status | clean (`git status --porcelain` empty; `Clean: yes`) |
| Branch diff vs `main` (`main...HEAD`) | 75 files: `src/socius_engine/**`, `tests/**`, `benchmarks/results/**` (pair + manifest pair + re-stamped `summary`/`ablations`), `docs/engineering/AUDIT_ANSWERS.md` (+43,398/−960; 40k of that is the two `summary.json` pair artefacts) |
| Forbidden / sensitive-path diff | `examples/**`, `world/**`, `scenarios/**`, `migrations/**`, `automation/**`, `.pi/**`, `tools/**`, `benchmarks/harness/**`, `Makefile`, lockfiles, `README.md`, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, thesis/DOCX → empty |
| Waiver | none |

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| Gate preconditions: gate resolves to this worktree, clean, contains `main` | **PASS** | `automation/workflow/gate-root.sh --status` → `Gate: D93`, `Lifecycle: implementing`, `Branch: feature/d93-speech-truth`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d93-speech-truth`, `HEAD: eeee91f`, `Contains main: yes`, `Clean: yes`. `git status --porcelain` empty; `git merge-base --is-ancestor main HEAD` rc=0. |
| **D93-T1 / A1** — addressee on the S1 prompt path + D74 `PYTANIA` from graph rows | **PASS** | Code: `src/socius_engine/graph/cypher/read/recent_events.cypher:1-12` projects `visibility`, `owner_id` and `collect(DISTINCT t.key) AS targets` from `PARTICIPATED_IN {role IN ['listener','target']}` (the old `recent_events_targets.cypher` is deleted; `recent_events_with_targets` reuses `recent_events`, one source of truth, `graph/repository.py:230-260`, normalising `targets`/`target`/`private`); `orchestrator/context_builder.py:291-331` merges slice+caller rows preserving visibility/targets; `_event_lines` (`:1181-1226`) renders `ZDARZ t=… [key=… ]<actor> -> <target>: "<summary>"` vs `ZDARZ t=… <actor> (do wszystkich): "<summary>"`; `_row_targets` (`:1069-1099`); `_question_lines` (`:1106-1179`) filters `actor != me and me in targets`, skips PRIVATE, closes on a later reply to the asker. Tests: `tests/unit/test_d93_speech_truth.py:165::test_graph_only_recent_event_row_renders_directed_addressee_and_no_addressee_marker`, `:192::test_pytania_from_graph_rows_witness_scope_and_private_hidden`, `tests/unit/test_queries.py:39,82,131`; integration path `tests/integration/test_d93_speech_truth_graph.py:391::test_context_renders_claim_per_observer_placeholder_and_no_leak`. **Baseline verified independently** (`9f4de348` tree + branch tests, `PYTHONPATH=/tmp/d93-base-tree/src`): `tests/unit/test_d93_speech_truth.py` `11 failed`; `tests/unit/test_queries.py` `5 failed, 9 passed`. Recorded post prompts (666 S1 prompts): **4,697** directed `ZDARZ … -> …` and **1,185** `(do wszystkich)` line occurrences; `PYTANIA` in **201/666** prompts, **243** lines. |
| **D93-T2 / A2** — `E_TARGET_LEFT` commit-time departure refusal | **PASS** | Code: `src/socius_engine/domain/errors.py:73-74,110-117` (`ErrorCode.E_TARGET_LEFT`, `TARGET_LEFT_REPAIR_HINT`, `REPAIR_HINTS`, exported via `domain/__init__.py:86-87,345-346`); `orchestrator/validators.py:680-698` semantic snapshot refusal with pointer `/action/target_agent_id` and repair hint (shared by S1 and player dialogue); `graph/cypher/read/T26_speak_target_present.cypher:1-11` open-stay coverage check; `graph/writer.py:273-299` runs T26 **before** any action template for `speak`/`player_speak` and raises `Conflict(E_TARGET_LEFT, REGENERATE, equal/actual/guard/node)`; rollback leaves actor version/graph version/Event/participant edges untouched. Tests: `tests/unit/test_d93_speech_truth.py:475::test_e_target_left_semantic_refusal_pointer_hint_and_present_target_pass`, `:519::test_player_dialogue_to_departed_target_is_typed_e_target_left`; `tests/integration/test_d93_speech_truth_graph.py:148::test_e_target_left_commit_guard_refuses_departed_target_with_zero_writes` (present target commits, same-tick departure → Conflict with guard/node/expected/actual, actor version + graph version + Event/participant counts unchanged, C01/C05/C07/C15 clean). **Baseline verified:** integration `7 failed` on `9f4de348`. Recorded post pair: **4** `E_TARGET_LEFT` refusals (ticks 19, 29, 50, 70; per-turn `rejected_attempts` error_code `E_TARGET_LEFT`, guard `speak_target_present`, `conflict_retry=4`; turns recovered, not degraded — the tick-level `degraded=true` on those ticks is `E_SCHEMA_TYPE` from other agents). |
| **D93-T3 / A3** — `introduces_as`, `CALLS` claims, supersede, consistency, prompt clause | **PASS** | Code: `domain/actions.py:56-69` optional `introduces_as` (1..40, stripped non-blank) + leak validation (`orchestrator/validators.py:287-322`, pointer `/action/introduces_as`); `domain/writes.py` `'introduce'`; `graph/writer.py:40` `TEMPLATE_BY_KIND['introduce'] = 'T25_introduce'`, `_introduce_params` (`:577-594`), optional params (`:909-913`); `orchestrator/gatekeeper.py:237-278` appends `ValidatedAction(kind='introduce')` after `speak` in the same turn commit only when co-located; `graph/cypher/write/T25_introduce.cypher:1-14` matches the speech Event's `listener`/`witness` participants (`o.key <> actor`), `MERGE (o)-[r:CALLS]->(a)` and `ON MATCH` in-place supersede with version bump; `graph/cypher/checks/C15_calls_integrity.cypher:1-17`, `domain/invariants.py:125-133` (INV-16 → C15, `CHECKS` 15), `orchestrator/consistency.py:35`; `domain/predicates.py:75-77` `CALLS` in `DIRECTIONAL_TYPES`, `prompts_pl.py:255-257` in `HOP1_TYPES`; `context_builder.py:340-345` excludes `CALLS` from `KRAW`, `_observer_name_map` (`:551-599`) reads only `edge.source == agent_key`; pinned prompt clause + `introduces_as` hint at `domain/prompts_pl.py:21-50,59-60`. Tests: `tests/unit/test_d93_speech_truth.py:118`, `:449`, `:562`; `tests/integration/test_d93_speech_truth_graph.py:222` (listener+witness only, non-witness `dorian` excluded, no `KNOWS` edge, no claim without `introduces_as`), `:277` (replay no-op), `:306` (PRIVATE listener-only), `:334` (lie per observer + re-introduction supersedes in place, version=2), `:430` (C15 clean then flags duplicate/future `learned_tick`/missing evidence; `ConsistencyChecker` ok). All green in integration (`220 passed`). Recorded post trace: **113** `introduces_as` commands across 20 speakers, 28 distinct claimed strings, 0 `E_TARGET_LEFT` degradation. |
| **D93-T4 / A4** — observer-scoped display names + name-free engine text + leak sweep | **PASS** | Code: `_observer_name_map` (`context_builder.py:551-599`: self true name, outgoing active `CALLS` `learned_tick <= tick`, else `PLACEHOLDER_UNKNOWN_AGENT`); `_redactor` (`:601-665`) replaces other agents' true names (full / first token / Polish feminine variant) in free text with the observer's claim or `nieznajomy`, driven by the world-wide `GraphRepository.agent_names` directory (`repository.py:144-155`, static `read/agent_names.cypher`) wired into S1 (`orchestrator/turn.py:203-219`) and S2 (`orchestrator/synthesizer.py:302-310`); `_agent_ref`/`_lookup_agent_name` (`:667-690`); render sites use the observer map/redactor: `AGENT` self line unchanged (`:731-733`), `LOKALIZACJA wspolobecni`, `DOSTĘPNE`, `RELACJE` agent/`FAKT s=/o=`, `ZDARZENS` directed/`do wszystkich`, slice Event, `PYTANIA`, `ZADANIA` title + condition agent (`domain/conditions.py` `format_condition(agent_label=…)`), `KRAWEDZIE`, `MIEJSCE`/`ITEM`/`DALSZE`, S2 contract keys-only. Engine-authored stored text name-free: `EVENT_SUMMARY_TEMPLATES` (`prompts_pl.py:339-359`), `DAILY_TALK_TITLE_TEMPLATE = "Porozmawiaj z kimś"` (`prompts_pl.py:322-324`, `day_clock.py:347-351`), writer fallbacks (`graph/writer.py:777-844`), `arrival_summary` (`orchestrator/tick_prompts.py:9-15`, `tick_arrivals.py`), prompt examples neutralised (`prompts_pl.py:25-27,149`). Tests: `tests/unit/test_d93_speech_truth.py:296::test_observer_claim_placeholder_lie_and_leak_sweep_across_render_sites`, `:384::test_agent_directory_renders_absent_references_and_redacts_stranger_names`, `:629::test_engine_summaries_and_planner_titles_carry_no_agent_names`, `:700::test_system_prompt_and_hint_carry_observer_identity_contract`; integration `:391`. Independent recompute from the gitignored post `prompts.jsonl` (still present in this worktree): **5,319** `a:<key> (nieznajomy)` refs in **604/666** prompts, **25,877** named refs, **0** bare agent-ref tokens; **0** cross-agent true-name labels (a label of one agent's true name never appears for another key). |
| **D93-T5 / A5** — manifest classification, recorded pair, mock re-stamp | **PARTIAL** | **Verified correct:** manifest pair reproduced independently — regenerating `tools/prompt_manifest.py manifest --ticks 1 --s2` at pre-gate `9f4de348` (archived tree, `PYTHONPATH=/tmp/d93-base-tree/src`) equals `ab-d93-manifests/base.json` (`diffs: 0`), and at HEAD equals `ab-d93-manifests/new.json` (`True`); `eligibility.json` content is `verdict: "pair_required"`, `pair_required: true`, `activation_count: 0`, `reasons: ["manifest_hash_changed","no_prior_activation"]`, `changed_fields: []`, `digest_changed: false`, `dispatch_changed: false`, 12 changed hashes (including `system_prompt`, `action_schema`, `s2_contract_hint`, `structured_hint.json_object`, `repair_texts`, six `mock_context`), `behaviour_sha256` unchanged (`354508c1…` both). Pair: `benchmarks/results/external/d93-pair/{base,post}/{summary.json,trace.jsonl}` — base commit `9f4de3482f55…`, post `e76348461f19…`, both `dirty=false`, `reset_verified=true`, 80/80 ticks, `incomplete=false`, `model_resolved.name = DeepSeek-V4.1-Flash`, seed 42, `batch_size 16`, `pause_s 0.0`, `system2_every 5`, scenario `scale-20-42`, `cognitive_budget 8`, declared budget 12,000,000, used 3,862,451 / 4,258,568; post `--capture-prompts` sidecar disclosed; trace rows 80 each. Counts recomputed from the committed pair artefacts: `introduces_as` **113**, `E_TARGET_LEFT` **4**, prompts 666 S1 + 14 S2, placeholder/PYTANIA/ZDARZ counts as in A1/A4, `KNOWS`/S2/degradation/negatives match the table (degraded 4/0.71 % → 28/5.32 % `E_SCHEMA_TYPE`, S2 id leakage 0/14 → 2/14, `name_match_ratio` 0.9434 → 0.7492, six-gram 0.0214 → 0.0334). Mock re-stamp: `benchmarks/results/summary.csv` 30 rows and `ablations/summary.csv` 40 rows all stamped `e76348461f19985268d9a00d43cacd1db78b6339`, `dirty=False`; `make audit` reports `only docs/artefacts changed since` the stamp. **Defect:** A5 quotes file `sha256` for `new.json` as `efe8680d4d01…` and `eligibility.json` as `5a6e9e014ac8…`; actual committed HEAD files are `6406cf2b4dd7…` and `f4b3948ec7b4…` (the quoted values are the superseded `b4d0d77` manifests; canonical manifest hashes are `1d7a0326… → 9372de0c…`). `base.json` `6002e18a…` is correct. |
| **D93-T6 / A6** — baseline fails, green gates, scope proof | **PARTIAL** | **Baseline fails verified independently** in `/tmp/d93-base-tree` (`git archive 9f4de348` + branch tests): `tests/unit/test_d93_speech_truth.py` **11 failed**; `tests/unit/test_queries.py` **5 failed, 9 passed**; `tests/integration/test_d93_speech_truth_graph.py` **7 failed**. **Green gates from this worktree:** `make audit` → `audit: 0 fail, 0 warn, 12 info` (rc=0; bench stamps `e7634846…` with only docs/artefacts changed); `make lint` → `All checks passed!`, `339 files already formatted` (rc=0); `make typecheck` → `Success: no issues found in 116 source files` / `Success: no issues found in 2 source files` (rc=0); `make test-prompts` → `PASS  prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)` (rc=0); `make test-fast` rc=0 (`pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` → **2121 passed, 1 skipped in 18.45s**, named loopback-bind skip); integration `PYTHONPATH=/tmp/audit-d91-shim … pytest tests/integration -o addopts="" -q -p no:cacheprovider` → **220 passed in 34.32s**; concurrency → **6 passed in 4.82s**. Environment note: raw testcontainers integration errors with `PermissionError: [Errno 1]` on Reaper's host port (sandbox), so integration/concurrency were run against the existing local Neo4j `bolt://localhost:7688` via the out-of-repo `/tmp/audit-d91-shim` (same constraint the implementer recorded); no repo file was changed. **Defect:** `make coverage-ratchet` rc=2 — `src/socius_engine/graph/writer.py` baseline `100.0` vs actual `97.43589743589743` **FAIL** (1 module dropped); the other four modules PASS. Missing lines are D93's new `writer.py` code: `273-291` (the T26 `speak`/`player_speak` guard block, entirely uncovered in unit+contract+e2e) and `584`, `590` (`_introduce_params` non-str `introduces_as` and invalid-`evidence_event_id` error branches). Scope: `bash automation/workflow/check-role-scope.sh implementer main` → `check-role-scope: OK (implementer, base=main)`; forbidden-path diff empty; `tools/prompt_manifest.py` and `benchmarks/harness/ab_external.py` untouched as disclosed. |

## Findings (blocking)

1. **Coverage ratchet regression (CI-enforced gate fails).** `make coverage-ratchet` exits 2:
   `src/socius_engine/graph/writer.py` drops from the recorded **100.0** baseline
   (`tests/coverage_baseline.json`, set by D83) to **97.43589743589743** because D93's new writer
   code is not covered by `tests/unit + tests/contract + tests/e2e`:
   - `src/socius_engine/graph/writer.py:273-291` — the `if action.kind in {"speak","player_speak"}`
     T26 guard block (all statements 274, 279–284, 290–291 and its condition branches are
     unexecuted at unit/contract/e2e level; only `tests/integration` hits it);
   - `src/socius_engine/graph/writer.py:584,590` — `_introduce_params` non-`str` `introduces_as`
     and invalid/empty `evidence_event_id` error branches.
   This is enforced by the dispatched CI `coverage-ratchet` job (D86-b) and would fail post-merge.
2. **Stale manifest file `sha256` values in `AUDIT_ANSWERS.md` A5.** The A5 text quotes
   `new.json` sha256 `efe8680d4d01219cff1c549bdceb34aaad87faaf6e0f163ccfdbdf0cb9c0414c` and
   `eligibility.json` sha256 `5a6e9e014ac85ae5eb1f7efb8e0ab9679bba8b28a991c41e57f1d4d00c716198`;
   both are the superseded `b4d0d77` blobs. The committed HEAD blobs are
   `new.json` = `6406cf2b4dd7a2acdc6585b2f4bafb816810d8149118f42577c3628b1c5ae07d` and
   `eligibility.json` = `f4b3948ec7b4c01cae177e35bb0aff20d3477162789e379de8941113961d74fb`
   (canonical manifest hashes `1d7a0326…` → `9372de0c…`). `base.json` (`6002e18a…`) and all
   old→new key hashes are correct.

## Findings (non-blocking)

- **Generated CSV line endings / `git diff --check`.** `benchmarks/results/summary.csv` and
  `ablations/summary.csv` use CRLF on both `main` and the branch (csv default), so the re-stamp
  diff reports trailing whitespace under `git diff --check`; `git diff --check` is clean for all
  other changed paths. Pre-existing generated-file format, not a D93 defect.
- **Secondary counts depend on gitignored/ephemeral state.** The committed `trace.jsonl` +
  `summary.json` reproduce the primary counts (introduction commits, `E_TARGET_LEFT`, protocol
  flags, degradation, S2, evaluation); the placeholder/PYTANIA/ZDARZ and leak counts were
  independently recomputed from the gitignored `prompts.jsonl` sidecar (present in this worktree),
  and the final active-`CALLS`-graph figures (215 edges, 25 distinct claimed strings across 20
  targets, 5 targets with two variants) come from the post-run Neo4j graph (not committed; the
  prompt union over time shows 28 strings / 8 two-variant targets because superseded claims are
  included). Disclose as reproducibility caveat, not a defect.
- **`AUDIT_ANSWERS.md` lists "25 distinct claimed names / 5 two-variant targets"** while the
  trace shows 28 distinct introduction strings across 8 speakers with two variants over the run;
  consistent with supersede-reduced final active claims, but the evidence should keep the
  "final active graph" vs "over-run introductions" distinction explicit when correcting A5.

## Blockers

- `make coverage-ratchet` fails (`graph/writer.py` 100.0 → 97.44 %).
- Two stale manifest `sha256` claims in `docs/engineering/AUDIT_ANSWERS.md` A5.

## Required remediation for this gate

1. **Restore the coverage ratchet (no source/behaviour change).** Add unit tests under
   `tests/unit/` (the D83 fake-driver pattern in `tests/unit/test_d83_writer_depth.py` is the
   natural home, plus the `_introduce_params` validation in `tests/unit/test_d93_speech_truth.py`)
   covering:
   - `Writer._apply` T26 guard for `speak`: present target passes (guard row returned), departed
     target raises `Conflict(E_TARGET_LEFT)` with `guard='speak_target_present'`,
     `node=<target>`, `expected='co_located'`, `actual='target_left'`, and the `targets`-list
     fallback deriving `target_key` when `target_key` is absent and `action.kind == 'speak'`;
   - `Writer._apply` T26 guard for `player_speak` using `bound_agent_key` (including the
     fallback to `turn.agent_key`) and its target resolution;
   - `_introduce_params` non-`str` `introduces_as` → `E_SCHEMA_TYPE` (line 584) and invalid/empty
     `evidence_event_id` → `E_SCHEMA_TYPE` (line 590).
   Then re-run `make coverage-ratchet` → all five modules PASS (writer.py back to 100.0).
2. **Correct the evidence file.** Update `docs/engineering/AUDIT_ANSWERS.md` A5 to quote the
   committed HEAD file hashes (`new.json` `6406cf2b…`, `eligibility.json` `f4b3948e…`, and
   optionally the canonical manifest hashes `1d7a0326… → 9372de0c…`), and disambiguate the over-run
   (28 strings / 8 speakers with two variants) vs final active-claim (25 / 5) counts.
3. Commit the added unit tests + corrected `AUDIT_ANSWERS.md` on `feature/d93-speech-truth` (the
   recorded pair and mock re-stamp stay valid — no `src/` or `benchmarks/harness/` change is
   required, so no re-stamp or new provider run is needed) and request a re-audit (Round D93-R2).

Out of scope (unchanged): D94 player-as-contactable-speaker, third-party name gossip, trust
effects of introductions, `examples/**` GM UI, D95 dispatch/schema health, worldgen/fixture
changes, multi-proposal S2, thesis/DOCX, D90, auth, new dependencies.
