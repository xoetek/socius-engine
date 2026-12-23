# Cookbook — add an action (model + Cypher template + validator + gatekeeper mapping)

An LLM action is a *proposal*: the domain model declares it, the prompt advertises it, the validators
gate it, the gatekeeper maps it to a `ValidatedAction`, and one static Cypher template writes it.
Nothing is interpolated — no inline Cypher, no dynamic query names. Plan the change as a normal gate:
it moves `action_schema_sha256` and therefore **requires a `tools/prompt_manifest.py` pair** (V6,
[`../engineering/WORKFLOW.md`](../engineering/WORKFLOW.md) § V6, `:755`).

## 1. Domain model

- `src/socius_engine/domain/actions.py`: subclass `ActionBase` (`:45`) with a `Literal["TYPE"]`
  discriminator — see the existing models `MoveTo` (`:51`), `SpeakTo` (`:56`), `InteractWith` (`:63`),
  `PayGold` (`:69`), `BeginTask` (`:95`), `CompleteTask` (`:101`), `WaitAction` (`:109`),
  `Improvise` (`:114`), `IntentAction` (`:162`).
- Add the class to the `AgentAction` union (`domain/actions.py:167`), which is what
  `AgentDecision.action` (`domain/decision.py:368`) parses with the `type` discriminator.
- Export it from `src/socius_engine/domain/__init__.py` (`:8-24` imports, `__all__` around `:198`).
- If the new action writes a new kind, add the kind literal to `WriteActionKind`
  (`src/socius_engine/domain/writes.py:23`).

## 2. Static write template + Writer mapping

- Create `src/socius_engine/graph/cypher/write/T<n>_<name>.cypher`. It is loaded **verbatim** at
  import time by `src/socius_engine/graph/queries.py` (`WRITE_QUERIES` `:47`, `write_query` `:64`).
  Bind parameters only (`$agent_key`, `$tick`, …); never format strings into the query.
- Map the kind to the template in `TEMPLATE_BY_KIND` (`src/socius_engine/graph/writer.py:35`).
- Declare the guard contract:
  - `_VERSION_GUARDED` (`graph/writer.py:67`) — the template asserts the node version and returns no
    row on mismatch (`Conflict`);
  - `_LEASE_GUARDED` (`:88`) — agent-scoped writes that take a per-agent lease;
  - `_GUARD_BY_KIND` (`:103`) — which node label/key the guard reports
    (`("Agent", "agent")`, `("Task", "task_key")`, …).
- Bind the params in a `_*_params` helper next to `Writer._change_relation_params` (`:490`); the
  dispatcher is `Writer._params` (`:801`).
- No inline Cypher anywhere: `tests/unit/test_d37_graph_units.py::test_no_inline_cypher_string_literals`
  and `test_inline_cypher_literals_match_repo_allowlist` fail if a query literal appears in `src/`.

## 3. Validators

- `GrammarValidator.validate` (`src/socius_engine/orchestrator/validators.py:439`) — parse, schema,
  context match.
- `SemanticValidator.validate` (`:546`) — references exist, self-target, Cypher leak, write-set
  confinement, predicate whitelist, task/physics rules. Add the new action's semantic preconditions
  here and return a typed `ErrorCode` from `src/socius_engine/domain/errors.py:53`
  (e.g. `E_SCHEMA_MISSING_FIELD` `:55`, `E_VERB_UNSUPPORTED` `:61`).
- `KNOWN_ACTION_TYPES` (exported from `validators.py`) must include the action type.

## 4. Gatekeeper mapping

- `_base_actions` (`src/socius_engine/orchestrator/gatekeeper.py:177`) turns the validated decision
  into `ValidatedAction(kind=…, params=…)` (`src/socius_engine/domain/writes.py:50`); the public
  entry is `to_validated_actions` (`gatekeeper.py:137`).
- `params` must be resolved, whitelisted values only — keys/labels copied from the retrieval snapshot
  or the context, never free-form model text.
- The commit entry is `TransactionGatekeeper.commit_turn` (`gatekeeper.py:494`); it hands the
  `ValidatedTurn` to `Writer.commit_turn` (`graph/writer.py:131`).

## 5. Digest and replay

- `TickReport.deterministic_digest()` (`src/socius_engine/domain/decision.py:604`) hashes replay
  state; diagnostics (`TurnDiagnostics`, `stage_ms`, `conflicts`) are excluded by construction. Do not
  add a digest-varying field casually — an action that changes replay state moves the pinned digests
  and is declared in the gate evidence.

## 6. Prompt + manifest

- Prompt text lives in `src/socius_engine/domain/prompts_pl.py` (`SYSTEM_PROMPT` `:21`,
  `STRUCTURED_HINT_TEXT` `:45`). A new action is usually advertised by the JSON schema, so check
  whether prose needs a clause.
- `tools/prompt_manifest.py` fingerprints the schema and prompts; `evaluate_eligibility` (`:691`)
  reports `pair_required` when a hash moves. Record the manifest pair and verdict in the gate
  evidence (`../engineering/AUDIT_ANSWERS.md`).

## 7. Tests that must fail if the action is removed

- **Unit — validators:** `tests/unit/test_validators.py` — a valid decision passes
  (`test_semantic_valid_passes`, `:142`) and the new refusal returns its typed `ErrorCode`
  (pattern: `test_semantic_unknown_reference`, `:92`).
- **Unit — gatekeeper mapping:** assert `_base_actions` produces the `ValidatedAction(kind=…, params=…)`
  (next to `tests/unit/test_d43_memory_proposals.py` / `tests/unit/test_d35_memory.py`).
- **Unit — registry:** `tests/unit/test_queries.py::test_all_query_files_load` (`:22`) pins the
  template set; add the template name there (and keep the check count at 14).
- **Integration — Neo4j write:** `tests/integration/test_writer.py` — a committed turn bumps
  `graph_version` (`test_idle_commit_bumps_graph_version`, `:32`), a stale version conflicts (`:50`)
  and leaves no partial write (`:65`). Add a commit of the new action here.
- Run `make test-fast`, then `make test-full` (integration needs Docker), then `make audit`.
