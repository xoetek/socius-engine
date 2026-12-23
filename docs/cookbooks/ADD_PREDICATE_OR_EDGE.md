# Cookbook — add a predicate or an edge (and a consistency check)

Predicates are a closed whitelist; edges are typed by the ontology. Adding either one touches the
domain whitelist, the fixture/seed path, the retrieval scope and — if it can corrupt state — a
consistency rule. Cypher stays static everywhere: no inline queries in `src/`
(`tests/unit/test_d37_graph_units.py::test_no_inline_cypher_string_literals`).

## 1. Whitelist a predicate

- `src/socius_engine/domain/predicates.py` is the single source:
  `PREDICATES` (`:43`) is the tuple of allowed predicates, `normalize_predicate` (`:95`) folds
  diacritics/case, `is_whitelisted` (`:105`) is the gate. Only whitelisted predicates may reach
  Cypher (INV-06).
- The Polish surface labels are constants in `src/socius_engine/domain/prompts_pl.py` —
  `MA_DLUG` (`:224`) and `PREDICATES_PL` (`:225`); the diacritics maps are at `:229`/`:249`.
- What writes it: `Writer._change_relation_params` (`src/socius_engine/graph/writer.py:490`) validates
  and normalises a `change_relation` action's params before `T8_change_relation.cypher` runs. Beliefs
  go through `T13_knows_about.cypher` (`Writer` maps the `knows_about` kind in `TEMPLATE_BY_KIND`,
  `graph/writer.py:35`).
- The whitelist is checked live by `src/socius_engine/graph/cypher/checks/C06_predicate_whitelist.cypher`
  (`WHERE NOT f.predicate IN $whitelist`, rule C6 in `src/socius_engine/orchestrator/consistency.py:20`).

## 2. Add a label, edge type or fixture row

- `src/socius_engine/domain/ontology.py`: keys are validated by `KEY_RE` (`:53`); seeded edges are
  `EdgeSeed` (`:145`); a whole fixture is a `WorldFixture` (`:371`).
- A world fixture lives in `world/` (e.g. `world/demo_v1.json`); the loader is
  `load_fixture` in `src/socius_engine/graph/seed.py:253`.
- Schema changes are immutable migration files under `migrations/` (`V001_constraints.cypher` …
  `V008_turn_idempotency.cypher`). `src/socius_engine/graph/migrations.py` checksums each file with
  SHA-256 (`:77`) and raises a hard error if an **already-applied** migration's checksum changed
  (`:80-82`); never edit an applied migration — add a new `V00<n>_*.cypher`.
- Retrieval scope is declared by the hop constants in `src/socius_engine/domain/predicates.py`
  (`HOP1_TYPE_LIST` `:67`, `HOP_TYPE_LISTS_BY_LABEL` `:69`, `DIRECTIONAL_TYPE_LIST` `:79`,
  `EXPANDABLE_LABELS` `:81`) consumed by `src/socius_engine/graph/queries.py`, and in
  the read templates `src/socius_engine/graph/cypher/read/ego_vis_d1.cypher`,
  `ego_vis_d2.cypher`, `ego_vis_d3.cypher`. A new edge type that should be visible must be added
  there, not only to the whitelist.

## 3. Add a consistency check (C<nn>)

- Write a static check template `src/socius_engine/graph/cypher/checks/C<nn>_<name>.cypher`. It is
  auto-loaded by `src/socius_engine/graph/queries.py` (`CHECK_QUERIES` `:46`, `check_query` `:57`);
  return the offending keys with a `LIMIT` (see `C01_dangling_refs.cypher`).
- Register the rule id and its one-line description in `RULES`
  (`src/socius_engine/orchestrator/consistency.py:20`) and note the invariant it defends
  (`src/socius_engine/domain/invariants.py`). The sweep is `ConsistencyChecker` (`:84`);
  `select_rules` only runs templates whose id prefix is in `RULES`.
- Pin it in tests:
  - **unit:** `tests/unit/test_queries.py` pins the registry — `test_all_query_files_load` (`:22`)
    asserts `len(CHECK_QUERIES) == 14` and `test_checks_cover_c01_to_c14` (`:151`) lists the ids; bump
    both with the new rule.
  - **integration (live):** `tests/integration/test_consistency_check.py` — seed a clean world
    (`test_clean_graph_has_no_violations`, `:22`), corrupt it and assert the rule id is reported
    (`test_corruption_is_reported_with_rule_id`, `:30`).

## 4. Visibility, budget and rendering

- Admission is fail-closed: `ContextBuilder._admission_map`
  (`src/socius_engine/orchestrator/context_builder.py:329`) drops any node the agent is not admitted
  to, and the `ego_vis_d{1,2,3}` templates filter `visibility` at every hop. A new edge that exposes
  a `SECRET`/`OWNER` node must respect the same filter.
- Rendering is `src/socius_engine/graph/serializer.py` (`estimate_tokens` `:48`); trimming is
  `graph/budget.py` (`Budget` `:28`, `select` `:62`) with label weights `TYPE_W` (`:18`) — a new
  label's weight decides how fast it is dropped when the budget bites.

## 5. Finish line

- `tests/unit/test_queries.py` green (registry + static-parameterisation `:123`).
- `tests/unit/` rule test + `tests/integration/test_consistency_check.py` live check green.
- `make test-fast`, `make test-full`, `make audit`. If the predicate/edge changes prompts, run
  `tools/prompt_manifest.py` and record the V6 verdict
  ([`../engineering/WORKFLOW.md`](../engineering/WORKFLOW.md) § V6).
