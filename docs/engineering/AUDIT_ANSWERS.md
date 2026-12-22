# AUDIT_ANSWERS

Gate: D72
Round: D72-R1
Status: READY_FOR_AUDIT

> **D72 manifest gap closure (run-quality roadmap #2).** Worktree `.worktrees/d72-manifest-gap`,
> branch `feature/d72-manifest-gap`, merge-base/current `main`
> `620fe1853800d735b8a84cf4413b042a6f45d6b2` (`git merge main` → `Already up to date.`; this is
> the recorded `31d5aa5` baseline plus the docs-only archive-link commit `620fe18`, identical
> `src/`). Tooling + tests + the new-tool manifest pair only: **no `src/` change, no prompt text
> change, no fixture/schema change, no provider pair, no mock re-stamp**.
>
> Subagents used (all `agentScope="both"`, `confirmProjectAgents=false`, sequential in this
> worktree — no parallel writers): **`impl-tooling`** edited `tools/prompt_manifest.py` and
> `tests/unit/test_prompt_manifest.py` for D72-T1/T2. The lead implementer reviewed the diff,
> added the mock-context-only eligibility assertions, generated the D72 manifest pair, ran the
> final suites/audit/scope and wrote this evidence file. No other subagent was dispatched.
>
> Changed paths: `tools/prompt_manifest.py`, `tests/unit/test_prompt_manifest.py`,
> `benchmarks/results/external/ab-d72-manifests/{base,new,eligibility}.json`, and this
> `docs/engineering/AUDIT_ANSWERS.md`.

## A1 — `behaviour_sha256` + manifest version 2 (what is hashed, where, determinism, monkeypatch moves)

**Claim.** `MANIFEST_VERSION = 2` (`tools/prompt_manifest.py:63`) and `build_manifest()` emits
`behaviour_sha256` (`tools/prompt_manifest.py:620`, computed by `_behaviour_hash` at `:233` as
SHA-256 of canonical JSON of `_behaviour_payload` at `:200`). `manifest_hashes()` picks it up as a
root `*_sha256` field (`:639-653`). The payload hashes exactly the gate's named behaviour knobs,
read at call time from their defining modules:

- **Activation** (`tools/prompt_manifest.py:205-215`, source `src/socius_engine/orchestrator/activation.py`):
  `SIGNAL_WEIGHTS` (`:28-34`), `DEFAULT_THRESHOLD` (`:26`), `NEED_WEIGHT` (`:37`), and the
  `ActivationScheduler.__init__` keyword defaults `cognitive_budget = 160` and
  `max_silence_ticks = 10` (`:69-70`), read through `inspect.signature` by `_signature_default`
  (`tools/prompt_manifest.py:135-140`).
- **S2 cadence** (`tools/prompt_manifest.py:222-229`, source
  `src/socius_engine/orchestrator/synthesizer.py`): `MemorySynthesizer.__init__` defaults
  `every_n_ticks = 10` and `facts_threshold = 20` (`:151-152`) via the same signature reader.
- **Think clock** (`tools/prompt_manifest.py:159-197`, source
  `src/socius_engine/orchestrator/gatekeeper.py:529`): the inline `think_every` speak/idle
  literals (`3` / `5`) extracted by AST from the module's own `__file__` in
  `_gatekeeper_think_every()`; missing/ambiguous/non-integer extraction raises an explicit
  `RuntimeError` (no duplicated hardcoded source of truth for the value).
- **Settings wiring for the same `cognitive_budget` knob** (`tools/prompt_manifest.py:219-221`,
  source `src/socius_engine/config/settings.py:154`): `Settings.model_fields["cognitive_budget"].default`.

No other constants are hashed; no new hash field was added beyond the documented
`behaviour_sha256`.

**Tests.** `tests/unit/test_prompt_manifest.py::test_behaviour_hash_is_sha256_deterministic_and_listed`
(`:158`) pins version 2, 64-hex shape, determinism and `manifest_hashes()` discovery.
`::test_activation_constant_moves_only_behaviour_hash` (`:176`, parametrized over
`SIGNAL_WEIGHTS`/`DEFAULT_THRESHOLD`/`NEED_WEIGHT`),
`::test_activation_constructor_default_moves_only_behaviour_hash` (`:190`,
`max_silence_ticks`/`cognitive_budget`),
`::test_synthesizer_constructor_default_moves_only_behaviour_hash` (`:210`,
`every_n_ticks`/`facts_threshold`),
`::test_settings_cognitive_budget_default_moves_only_behaviour_hash` (`:226`) and
`::test_gatekeeper_think_every_change_moves_only_behaviour_hash` (`:240`, both speak and idle
literals; uses a temp copy of `gatekeeper.py` and monkeypatches `gatekeeper_module.__file__`)
all assert via `_assert_only_behaviour_hash_moved` (`:91-105`) that exactly `behaviour_sha256`
moves while every other manifest hash/field is unchanged. `::test_gatekeeper_think_every_extraction_failure_is_explicit`
(`:261`) pins the explicit failure.

**Commands + output.**
```text
$ .venv/bin/python -m pytest tests/unit/test_prompt_manifest.py -q -o addopts="" -p no:cacheprovider
34 passed in 0.83s
```

## A2 — Event-node mock context + `recent_events` stub + KRAW-with-props + render-moves-hash tests

**Claim.** `_mock_context` now adds one `Event` node (`key="e_manifest_dialogue"`, `kind="dialogue"`,
summary `"Kael wita Barrisa."`, `tick`, `actor_key="kael"`, `target_key="barris"`,
`location_key`, `visibility="PUBLIC"`) at `tools/prompt_manifest.py:349-361`; the target `barris`
is an existing Agent node with roster `name="Barris"` (`:324-328`). `_StubRepository.recent_events`
returns the matching row from `_mock_event_row` (`:259-263`, `:301-311`). The mock also adds one
outgoing `KNOWS` edge `kael -> barris` with `trust=0.3`, `affinity=0.4` (`:368-373`), so the
`KRAW`-with-props render path is fingerprinted. `ContextBuilder` renders the mock prompt as a
valid under-budget prompt containing both lines:
`ZDARZ t=0 kael->barris: "Kael wita Barrisa."` and
`KRAW kael|KNOWS|a:barris|trust=0.3|aff=0.4`. No new hash key was added to `mock_context_sha256`.

**Tests.** `tests/unit/test_prompt_manifest.py::test_mock_context_has_event_node_and_matching_recent_events_row`
(`:293`) checks the node, roster name, `KNOWS` props and matching `recent_events` row.
`::test_rendered_mock_prompt_includes_event_and_knows_lines` (`:333`) asserts the real
`TurnRunner.prepare` mock prompt is not truncated and contains both rendered lines.
`::test_event_line_format_change_moves_mock_context_hash` (`:342`) monkeypatches
`ContextBuilder._event_lines` and asserts `mock_context_sha256.turn_0` moves (closing the old
Event-render blind spot), while all changed hashes are `mock_context_sha256.*` and
`evaluate_eligibility` names them. `::test_edge_line_format_change_moves_mock_context_hash`
(`:372`) monkeypatches the `KRAW` edge renderer and asserts the mock-context hash moves while
`behaviour_sha256`/`action_schema_sha256`/`system_prompt_sha256` stay equal. The schema-only
no-move pin `::test_schema_only_change_moves_action_schema_hash_and_requires_pair`
(`:509`, especially its `mock_context_sha256 ==` assertion) stays green.

**Commands + output.** Same targeted run as A1 (34 passed), including the pre-existing schema-only
and mock-context pins.

## A3 — Eligibility honesty (behaviour move → changed hash; schema-only pin; mock-context pin)

**Claim.** `evaluate_eligibility` already diffs every hash returned by `manifest_hashes`
(`tools/prompt_manifest.py:666-707`); because `behaviour_sha256` is part of that set, a
behaviour-only change yields `pair_required: true`, `changed_hashes == ["behaviour_sha256"]` and
`reasons == ["manifest_hash_changed"]` (with `activation_count > 0`) instead of `mock_restamp`.
No V6 verdict semantics were changed beyond including the new hash.

**Tests.** `tests/unit/test_prompt_manifest.py::test_behaviour_only_manifest_diff_requires_pair`
(`:272`) monkeypatches `DEFAULT_THRESHOLD`, asserts `pair_required`, `verdict == "pair_required"`,
`changed_hashes == ["behaviour_sha256"]`, `changed_fields == []`, `manifest_hash_changed`, and that
every other hash is equal. `::test_event_line_format_change_moves_mock_context_hash` (`:342`)
pins that a mock-context-only change leaves all non-`mock_context_sha256` hashes equal and names
the moved mock-context hashes. `::test_schema_only_change_moves_action_schema_hash_and_requires_pair`
(`:509`) keeps the schema-only verdict exact (`changed_hashes == ["action_schema_sha256"]`) and
`mock_context_sha256` equal. `::test_eligibility_rule_cases` (`:558`) stays green.

**Commands + output.** Same targeted run as A1 (34 passed).

## A4 — New-tool manifest pair (base vs new identical) + tooling-change disclosure vs D71

**Claim.** Both `base.json` and `new.json` were generated with the **new** tool
(`tools/prompt_manifest.py`): `base.json` ran the new tool against the branch-base source
extracted from `main` `620fe18` (git archive of `src/socius_engine` + `world/demo_v1.json`,
`PYTHONPATH=<extracted>/src`), and `new.json` ran against the implementation tree. The pair is
byte-identical (`mock_restamp`, no provider pair):

```text
$ sha256sum benchmarks/results/external/ab-d72-manifests/{base,new}.json
afc77448f7588fe64ce2569eff923d2a1893c04c863fe6f45a8cf55f38edd6d7  .../base.json
afc77448f7588fe64ce2569eff923d2a1893c04c863fe6f45a8cf55f38edd6d7  .../new.json
$ .venv/bin/python tools/prompt_manifest.py eligibility \
    --base benchmarks/results/external/ab-d72-manifests/base.json \
    --new benchmarks/results/external/ab-d72-manifests/new.json \
    --activation-count 2 \
    --out benchmarks/results/external/ab-d72-manifests/eligibility.json
```

`eligibility.json` (`benchmarks/results/external/ab-d72-manifests/eligibility.json:2-15`):
`activation_count = 2`, `changed_fields = []`, `changed_hashes = []`, `pair_required = false`,
`verdict = "mock_restamp"`, `reasons = []`, canonical base/new manifest sha256
`4faddfc84c4320c0b09c5a0cf1e449bb167cd5931ebe820e717c117c2416d8ea` (`hashes_equal: true`).

**Tooling-change disclosure vs D71's manifest bytes.** D71's manifest artefacts are untouched
(`benchmarks/results/external/ab-d71-manifests/{base,new}.json` sha256
`4cac7b21e525c33e6b9266d4ef64735b85c34997850fc6b495910cae4da72222`). D72's manifest bytes
differ from D71's only because of this tooling gate: `manifest_version` 1 → 2
(`new.json:5`), the added `behaviour_sha256` (`new.json:3`,
`f2551d4cdc63069ba92a7ae168eb98d49d429afac761d6dbff2c7b9a5bb75bac`), and the changed
`mock_context_sha256` rows caused by the new Event node + `recent_events` row + `KNOWS` edge.
Every other prompt hash is byte-identical to D71's: `action_schema_sha256` `70768d3b…`,
`fixture_sha256` `28268c89…`, `repair_texts_sha256.*`, `s2_contract_hint_sha256`,
`s2_system_prompt_sha256`, `s2_proposal_schema_sha256`, `structured_hint_sha256.*`, and
`system_prompt_sha256` `f31a4ca6…`.

## A5 — No `src/` change / no re-stamp; suites, lint, mypy, audit, scope

**Claim.** No `src/` (or `world/`, thesis/DOCX, dependency lock, or contract/audit-report) file
changed: `git diff --name-only main -- src world pyproject.toml uv.lock docs/thesis
docs/engineering/TASKS.md docs/engineering/BACKLOG.md docs/engineering/AUDIT_REPORT.md README.md`
is empty. Only `tools/prompt_manifest.py`, `tests/unit/test_prompt_manifest.py`, the new
`benchmarks/results/external/ab-d72-manifests/` pair, and this evidence file changed. `make audit`
reports `0 fail, 0 warn, 9 info`; both benchmark rows are accepted as `benchmark-neutral cleanup
since (tests/imports/deletions)` (the only executable-looking diff since the stamp is additive
tests, no `src/`/harness change), so **no mock re-stamp is needed** and no provider pair was run.

**Commands + output (run after `git merge main` → `Already up to date.` on this tree).**
```text
$ .venv/bin/ruff check . && .venv/bin/ruff format --check .
All checks passed!
275 files already formatted
$ MYPY_CACHE_DIR=/tmp/d72-mypy .venv/bin/mypy --strict src/socius_engine
Success: no issues found in 97 source files
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider
1406 passed in 5.98s
$ PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY \
    NEO4J_DATABASE=neo4j NEO4J_URI=bolt://127.0.0.1:7688 \
    .venv/bin/python -m pytest tests/integration tests/concurrency -q -o addopts="" -p no:cacheprovider
199 passed in 27.07s
$ make audit
audit: 0 fail, 0 warn, 9 info
INFO bench  stamped b58261c911fdbad1a9b4c04c58f35c951f336f99; benchmark-neutral cleanup since (tests/imports/deletions) benchmarks/results/summary.csv
INFO bench  stamped b58261c911fdbad1a9b4c04c58f35c951f336f99; benchmark-neutral cleanup since (tests/imports/deletions) benchmarks/results/ablations/summary.csv
$ bash automation/workflow/check-role-scope.sh implementer main
check-role-scope: OK (implementer, base=main)
```
Environment note: a direct `pytest tests/integration tests/concurrency` without the shim fails
at testcontainers' Ryuk Reaper socket connect (`PermissionError: [Errno 1] Operation not
permitted`) inside the role sandbox; the re-run above used the existing environment-only
`/private/tmp/d70-shim` pointing at loopback Neo4j `7688`, as D71 did. No repo file depends on
the shim.

## A6 — Activation count (2 new fields) and zero/None keys

**Claim.** The D72 eligibility record uses `--activation-count 2` per the gate decision
(`benchmarks/results/external/ab-d72-manifests/eligibility.json:2`): the two new fingerprint
surfaces are populated — `behaviour_sha256` is a valid non-empty SHA-256 (`new.json:3`) and the
Event/KRAW mock-context rows are present in every `mock_context_sha256` entry (`new.json:8-14`).
Every named behaviour knob resolves to a concrete non-null value (`SIGNAL_WEIGHTS` all numeric,
`DEFAULT_THRESHOLD=1.0`, `NEED_WEIGHT=1.0`, `max_silence_ticks=10`, `cognitive_budget=160`,
`every_n_ticks=10`, `facts_threshold=20`, `think_every={speak:3, idle:5}`). **Zero/None keys:
none — no negative-result key to record**; the gate's own activation count is 2, not zero.

## A7 — Honest reading

**Claim.** D72 strengthens the **classifier**: a behaviour-only change now moves
`behaviour_sha256` and V6 reports `pair_required` naming that hash, and the `ZDARZ`/`KRAW`
Event rendering path is now inside `mock_context_sha256`. It does **not** measure any quality,
behaviour, or provider effect, and it adds no prompt text, product behaviour, or provider run.
D72's own manifest pair is identical (`mock_restamp`, no provider pair) because this is a
tooling gate; a future behaviour-only gate that moves `behaviour_sha256` still gets the choice
the V6 rule records — measure it with a recorded pair or declare it `--measurement-gate`.

## A8 — Scope boundary

**Claim.** All changes stay inside D72's `ImplementerWrite: tools, benchmarks/results, tests,
docs/engineering`; no `src/`, `world/**`, `docs/thesis/**`, DOCX, `.pi/**`, `pyproject.toml`,
`uv.lock`, `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `TECH_DEBT.md`, `README.md` change, no
D73+ scope, no new dependency, no provider pair. `git diff --check` is clean (rc 0);
`bash automation/workflow/check-role-scope.sh implementer main` →
`check-role-scope: OK (implementer, base=main)` (rc 0). Changed paths: `tools/prompt_manifest.py`,
`tests/unit/test_prompt_manifest.py`, `benchmarks/results/external/ab-d72-manifests/{base,new,eligibility}.json`,
`docs/engineering/AUDIT_ANSWERS.md`.

## A9 — Back-compat (existing manifest pins green; D71 manifest artefact untouched)

**Claim.** The existing manifest pins remain green: field-set subset assertions
(`tests/unit/test_prompt_manifest.py:116`), schema-only verdict
`changed_hashes == ["action_schema_sha256"]` with equal `mock_context_sha256` (`:509`),
S2 prompt/hint movement (`:481`, `:495`), neutral-refactor no-move (`:533`), socket-blocked
no-write run (`:568`) and CLI manifest/eligibility outputs (`:592`) all pass in the 34-test
targeted run. The field list is add-only with only the documented `behaviour_sha256`/version 2
change; no new hash keys were introduced. D71's manifest artefacts are byte-unchanged
(`git diff --name-only main -- benchmarks/results/external/ab-d71-manifests` empty; base/new
sha256 `4cac7b21e525c33e6b9266d4ef64735b85c34997850fc6b495910cae4da72222`), and D71/D70 manifest
prompt hashes other than the deliberately changed mock-context hashes and new behaviour hash are
identical (A4).
