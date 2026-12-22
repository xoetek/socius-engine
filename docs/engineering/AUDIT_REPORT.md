# AUDIT_REPORT

Gate: D72
Commit: f262671dc6955328099c65cd490f1148e79e3e09
Verdict: PASS
Ready for merge: yes
Waiver: none

> Round 133 — independent **feature audit of D72** (manifest gap closure, run-quality roadmap #2) on
> branch `feature/d72-manifest-gap`. Contract read from `main` (`docs/engineering/TASKS.md`:
> `Gate: D72`, `Worktree: .worktrees/d72-manifest-gap`, `Branch: feature/d72-manifest-gap`,
> `Lifecycle: feature`, `Baseline: main 31d5aa5`), resolved with
> `automation/workflow/gate-root.sh --status` → `Gate: D72`, `Lifecycle: feature`,
> `Branch: feature/d72-manifest-gap`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d72-manifest-gap`,
> `HEAD: f262671`, `Contains main: yes`, `Clean: yes`. Evidence (`AUDIT_ANSWERS.md`, tests, manifest
> pair, `make audit`) was read and re-run from the recorded worktree, not from `main`.
> `TASKS.md` records no `Waiver:` header for D72.
>
> Audited branch HEAD `f262671dc6955328099c65cd490f1148e79e3e09` (single gate commit). `main` is
> `620fe1853800d735b8a84cf4413b042a6f45d6b2` (the recorded `31d5aa5` baseline plus the docs-only
> archive-link commit `620fe18`), an ancestor of HEAD (`git merge-base --is-ancestor main HEAD` →
> exit 0). Read-only audit: only this report was written and committed; no source, tests,
> benchmarks, world, automation, tools, Makefile, DOCX, thesis, README, TASKS, BACKLOG,
> TECH_DEBT or AUDIT_ANSWERS was edited; nothing was merged or pushed.

---

## Verdict
PASS

D72 is a tooling + tests + evidence gate with no `src/` change, no prompt text change, no fixture or
schema change and no provider pair. The branch diff is six files: `tools/prompt_manifest.py`,
`tests/unit/test_prompt_manifest.py`, the new
`benchmarks/results/external/ab-d72-manifests/{base,new,eligibility}.json` pair and
`docs/engineering/AUDIT_ANSWERS.md`. Every D72 task (T1–T4, evidence A1–A9) is satisfied and
independently re-verified: `MANIFEST_VERSION = 2` with a deterministic `behaviour_sha256` over
exactly the named activation/S2-cadence/think-clock knobs read from their defining modules; the
mock context gains an Event node, an outgoing `KNOWS`-with-props edge and a matching
`recent_events` row, so both the `ZDARZ`/`_event_lines` and `KRAW` render paths move
`mock_context_sha256` (old blind spot closed); `evaluate_eligibility` reports a moved
`behaviour_sha256` as `pair_required` naming the hash while existing schema-only and
mock-context pins stay green; the new-tool manifest pair is byte-identical (`mock_restamp`) and the
tooling-change disclosure vs D71 holds (only `manifest_version` 1→2, the added `behaviour_sha256`
and the six `mock_context_sha256` rows moved; every other prompt hash is byte-identical). Ruff,
format, strict mypy, unit/contract/e2e (1406), integration/concurrency (199), `make audit`
(`0 fail, 0 warn, 9 info`) and `check-role-scope.sh implementer main` are green from the worktree.

## Tree audited

| Field | Value |
|---|---|
| Worktree | `/Users/marcinnisio/Repos/socius-engine/.worktrees/d72-manifest-gap` (matches `TASKS.md`) |
| Branch | `feature/d72-manifest-gap` |
| HEAD | `f262671dc6955328099c65cd490f1148e79e3e09` |
| `main` (merge-base) | `620fe1853800d735b8a84cf4413b042a6f45d6b2` (`31d5aa5` baseline + docs-only `620fe18`) |
| Worktree status | clean (`git status --porcelain` empty at handoff); contains `main` |
| Diff vs `main` | 6 files: `M tools/prompt_manifest.py`, `M tests/unit/test_prompt_manifest.py`, `A benchmarks/results/external/ab-d72-manifests/{base,new,eligibility}.json`, `M docs/engineering/AUDIT_ANSWERS.md` |
| Waiver | none (TASKS.md has no `Waiver:` header) |
| Benchmark | identical new-tool manifest pair (`mock_restamp`), no provider pair; no mock re-stamp |

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| Contract/worktree resolution | PASS | `bash automation/workflow/gate-root.sh --status` → `Gate: D72`, `Lifecycle: feature`, `Branch: feature/d72-manifest-gap`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d72-manifest-gap`, `HEAD: f262671`, `Contains main: yes`, `Clean: yes`. `git merge-base --is-ancestor main HEAD` → exit 0. |
| Scope (D72-T4, A8) | PASS | `git diff --name-only main...HEAD` → exactly the 6 files above; no `src/`, `world/`, `automation/`, `Makefile`, `pyproject.toml`, `uv.lock`, `docs/thesis/`, DOCX, `README.md`, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, `AUDIT_REPORT.md` path. `git diff --check main...HEAD` → rc 0. `bash automation/workflow/check-role-scope.sh implementer main` → `check-role-scope: OK (implementer, base=main)` (rc 0). No D73+ scope, no new dependency, no provider pair. |
| D72-T1 / A1: `behaviour_sha256` + version 2, what is hashed and where | PASS | `tools/prompt_manifest.py:63` `MANIFEST_VERSION = 2`; `:200` `_behaviour_payload`, `:233` `_behaviour_hash`, `:620` emits `behaviour_sha256`; `manifest_hashes` (`:639`) picks it up as a root `*_sha256` field. Knobs read from their defining modules at call time: `orchestrator/activation.py:26` `DEFAULT_THRESHOLD=1.0`, `:28-34` `SIGNAL_WEIGHTS`, `:37` `NEED_WEIGHT=1.0`, `:69-70` `__init__` defaults `cognitive_budget=160`/`max_silence_ticks=10` (via `inspect.signature`, `tools/prompt_manifest.py:135`); `orchestrator/synthesizer.py:151-152` defaults `every_n_ticks=10`/`facts_threshold=20`; `orchestrator/gatekeeper.py:529` `think_every = 3 … else 5` extracted by AST (`tools/prompt_manifest.py:159`, explicit `RuntimeError` on missing/ambiguous source); plus `config/settings.py:154` `cognitive_budget` default 160 (same knob, disclosed). No other constants hashed, no extra hash key. |
| D72-T1 / A1: determinism + monkeypatch movement tests | PASS | `tests/unit/test_prompt_manifest.py::test_behaviour_hash_is_sha256_deterministic_and_listed` (`:158`) pins version 2, 64-hex, determinism and discovery; `::test_activation_constant_moves_only_behaviour_hash` (`:176`, 3 params), `::test_activation_constructor_default_moves_only_behaviour_hash` (`:190`, 2), `::test_synthesizer_constructor_default_moves_only_behaviour_hash` (`:210`, 2), `::test_settings_cognitive_budget_default_moves_only_behaviour_hash` (`:226`), `::test_gatekeeper_think_every_change_moves_only_behaviour_hash` (`:240`, 2) all assert exactly `behaviour_sha256` moves and every other manifest field/hash is unchanged (`_assert_only_behaviour_hash_moved`, `:91`); `::test_gatekeeper_think_every_extraction_failure_is_explicit` (`:261`) pins fail-closed. `pytest tests/unit/test_prompt_manifest.py -q` → `34 passed in 0.86s` (rc 0). |
| D72-T2 / A2: Event node + `recent_events` stub + KRAW edge | PASS | `tools/prompt_manifest.py:301-311` `_mock_event_row` (key `e_manifest_dialogue`, kind `dialogue`, summary `"Kael wita Barrisa."`, tick, `actor_key=kael`, `target_key=barris`, location); `:349-361` Event node in `_mock_context`; target `barris` is an Agent with roster `name="Barris"` (`:324-328`); `:259-263` `_StubRepository.recent_events` returns the matching row; `:368-373` adds `KNOWS kael->barris` with `trust=0.3|affinity=0.4` so the `KRAW`-with-props path is fingerprinted. `::test_mock_context_has_event_node_and_matching_recent_events_row` (`:293`) checks node/roster/edge/row equality; `::test_rendered_mock_prompt_includes_event_and_knows_lines` (`:333`) asserts the real `TurnRunner.prepare` mock prompt is under budget (`truncated is False`) and contains `ZDARZ t=0 kael->barris: "Kael wita Barrisa."` and `KRAW kael\|KNOWS\|a:barris\|trust=0.3\|aff=0.4`. No new hash key; field list stays add-only. |
| D72-T2 / A2: Event/KRAW render change moves the hash (blind spot closed) | PASS | `::test_event_line_format_change_moves_mock_context_hash` (`:342`) monkeypatches `ContextBuilder._event_lines` and asserts `mock_context_sha256.turn_0` moves, every changed hash is `mock_context_sha256.*`, and `evaluate_eligibility` names them; `::test_edge_line_format_change_moves_mock_context_hash` (`:372`) monkeypatches the edge renderer and asserts the hash moves while `behaviour_sha256`/`action_schema_sha256`/`system_prompt_sha256` stay equal. Both fail if the Event/KRAW node/edge or render path is removed. |
| D72-T3 / A3: eligibility honesty + existing verdicts stay | PASS | `evaluate_eligibility` (`tools/prompt_manifest.py:656`) diffs every hash from `manifest_hashes`; `::test_behaviour_only_manifest_diff_requires_pair` (`:272`) monkeypatches `DEFAULT_THRESHOLD` and asserts `pair_required is True`, `verdict == "pair_required"`, `changed_hashes == ["behaviour_sha256"]`, `changed_fields == []`, `manifest_hash_changed`, all other hashes equal. Existing pins stay green: `::test_schema_only_change_moves_action_schema_hash_and_requires_pair` (`:509`) pins `changed_hashes == ["action_schema_sha256"]` and `mock_context_sha256` equality; `::test_neutral_refactor_does_not_move_manifest_or_verdict` (`:533`); `::test_eligibility_rule_cases` (`:558`); S2 prompt/hint movement (`:481`, `:495`). All in the 34-test run above. |
| D72-T3 / A4: the new-tool manifest pair + tooling-change disclosure | PASS | `benchmarks/results/external/ab-d72-manifests/base.json` and `new.json` are byte-identical (`sha256 afc77448f7588fe64ce2569eff923d2a1893c04c863fe6f45a8cf55f38edd6d7` both); `eligibility.json` → `activation_count: 2`, `changed_fields: []`, `changed_hashes: []`, `pair_required: false`, `verdict: "mock_restamp"`, `hashes_equal: true`, manifest sha `4faddfc84c4320c0b09c5a0cf1e449bb167cd5931ebe820e717c117c2416d8ea`. Independently regenerated `build_manifest(ticks=1, s2=True, context_budget=1200)` from the current tree → equals committed `new.json` exactly. Independently regenerated with the new `tools/prompt_manifest.py` against the extracted `main` source (`git archive main src world/demo_v1.json`) → equals committed `base.json` exactly. Independent diff of D71's `new.json` vs D72's `new.json`: only `behaviour_sha256` (added), `manifest_version` 1→2 and the six `mock_context_sha256` rows changed; `action_schema_sha256`, `fixture_sha256`, `repair_texts_sha256.*`, S2 hashes, `structured_hint_sha256.*`, `system_prompt_sha256` byte-identical, exactly the disclosed tooling change. |
| D72-T4 / A5: no `src/` change, no re-stamp, suites/lint/mypy/audit | PASS | `git diff --name-only main -- src world pyproject.toml uv.lock docs/thesis README.md docs/engineering/TASKS.md docs/engineering/BACKLOG.md benchmarks/results/external/ab-d71-manifests` → empty. `.venv/bin/ruff check .` → `All checks passed!`; `.venv/bin/ruff format --check .` → `275 files already formatted`. `MYPY_CACHE_DIR=/tmp/d72-audit-mypy .venv/bin/mypy --strict src/socius_engine` → `Success: no issues found in 97 source files`. `pytest tests/unit tests/contract tests/e2e -q -o addopts=""` → `1406 passed in 6.06s`. `PYTHONPATH=/private/tmp/d70-shim … NEO4J_URI=bolt://127.0.0.1:7688 pytest tests/integration tests/concurrency -q` → `199 passed in 30.79s` (environment shim points at loopback Neo4j 7688, no repo dependency). `make audit` → `audit: 0 fail, 0 warn, 9 info`, both bench rows `benchmark-neutral cleanup since (tests/imports/deletions)` → no mock re-stamp needed; no provider pair. |
| D72-T4 / A6: activation count 2, zeros as negative results | PASS | `eligibility.json:2` `activation_count: 2` (the two new fingerprint surfaces: `behaviour_sha256` populated with a hex SHA-256 and the Event/KRAW rows present in every `mock_context_sha256` entry). Every hashed knob resolves to a concrete non-null value in `behaviour_sha256` (`SIGNAL_WEIGHTS` all numeric, `DEFAULT_THRESHOLD=1.0`, `NEED_WEIGHT=1.0`, `max_silence_ticks=10`, `cognitive_budget=160`, `every_n_ticks=10`, `facts_threshold=20`, `think_every={speak:3, idle:5}`). No zero/None key to record as a negative result; the gate's own activation count is 2. |
| D72-T4 / A7: honest reading | PASS | `AUDIT_ANSWERS.md` A7 states D72 strengthens the classifier only (behaviour-only diff → `pair_required` naming `behaviour_sha256`; `ZDARZ`/`KRAW` now inside `mock_context_sha256`) and measures no quality/behaviour/provider effect, adds no prompt text and runs no provider pair. Consistent with the tree (only `tools/`, tests and the manifest pair changed). |
| D72-T4 / A9: back-compat, existing pins, D71 artefact untouched | PASS | `benchmarks/results/external/ab-d71-manifests/{base,new}.json` unchanged vs `main` (sha256 `4cac7b21e525c33e6b9266d4ef64735b85c34997850fc6b495910cae4da72222`); D70/D71 manifest prompt hashes other than the disclosed mock-context rows/new behaviour hash are identical (verified by direct diff above). Existing manifest pins (`:116` field-set subset, `:509` schema-only, `:481`/`:495` S2, `:533` neutral refactor, `:568` socket-blocked no-write, `:592` CLI) all pass in the 34-test run. |

## Blockers

None.

## Non-blocking observations

1. **Sandbox approval from the auditor's own `git fetch` attempt:** the auditor ran a read-only
   `git fetch origin` which the sandbox proxy denied and recorded as pending sandbox approval
   `A-sbx-mxz8of0r-8f48` (`role=sandbox`, `proxy:github.com:443`, `blocking:false`) in the shared
   `.runtime/approvals/D72.jsonl`. No fetch was needed (local `main` `620fe18` already contains the
   recorded `31d5aa5` baseline); the architect should answer it `deny` (same ruling as
   `A-sbx-mxv01syf-611b` and `A-sbx-mxxmoy2g-2cd9`) so `merge-gate` sees no pending approval for
   D72. This is operational, not a gate defect.
2. **Line-ref nit in A3:** `AUDIT_ANSWERS.md` cites `evaluate_eligibility` at
   `tools/prompt_manifest.py:666-707`; the function starts at `:656` and the changed-hash loop sits inside that
   cited range — the referenced code is correct, only the start line is loose.
3. **Settings `cognitive_budget` duplicate:** `_behaviour_payload` hashes both the
   `ActivationScheduler.__init__` `cognitive_budget` default and
   `Settings.model_fields["cognitive_budget"].default` (same named knob, both disclosed in A1).
   That is within D72-D1's named knobs and keeps the settings-wired default fingerprinted; no new
   knob was added.

## Required remediation for this gate

None. The `feature/d72-manifest-gap` branch (HEAD `f262671`, plus this audit-report commit) is ready
for the architect to request merge approval; this report is a verdict, not a merge command. No
`src/` change, no prompt text change, no fixture/schema change, no new dependency, no provider pair;
manifest pair identical (`mock_restamp`) with the tooling change disclosed.
