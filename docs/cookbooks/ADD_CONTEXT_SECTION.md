# Cookbook — add a context section within the budget

The agent prompt is rendered from the retrieval snapshot: an admitted subset of nodes/edges, grouped
into fixed sections, trimmed to a token budget. A new section is a new `SECTION_ORDER` name, a
builder that returns deterministic lines, and a truncation test proving it cannot crowd out the core.

## 1. The section contract

- Section names and their fixed order live in `src/socius_engine/domain/prompts_pl.py:139`
  (`CONTEXT_SECTION_ORDER`: `AGENT`, `PYTANIA`, `RELACJE`, `PRAWDA`, `PRZEKONANIA`, `ZADANIA`,
  `DOSTĘPNE`, `ZDARZENIA`). `context_builder.py` re-exports it as `SECTION_ORDER` (`:83`).
- Legend/label constants sit right below (`domain/prompts_pl.py:150-158`):
  `SECTION_DOSTEPNE` (`:150`), `AFFORDANCE_LEGEND` (`:151`), `LEGEND_PRAWDA` (`:156`),
  `LEGEND_PRZEKONANIA` (`:157`), `TASK_RULE_LINE` (`:158`). Add a `LEGEND_<SECTION>` constant here if
  the section needs a one-line legend, and register the header in `_assemble`'s `legends` map.
- Line renderers are deterministic f-string templates in the same module (e.g.
  `QUESTION_LINE_TEMPLATE` `:167`, `DAY_HEADER_TEMPLATE` `:166`) — never build prompt text inside
  `orchestrator/` ad hoc.

## 2. The renderer

`ContextBuilder` (`src/socius_engine/orchestrator/context_builder.py:150`):

- `build` (`:173`) admits nodes/edges, buckets the lines, and calls `_assemble`. Admission is
  **fail-closed**: `_admission_map` (`:329`) returns only nodes the agent is admitted to (visibility
  + belief provenance) and edges are filtered to admitted endpoints — never render a node the agent
  is not admitted to.
- Per-section line builders return ordered `list[str]`:
  - `_affordance_lines` (`:690`) — the `DOSTĘPNE` block (TAKE/DROP/USE/GIVE, SPEAK_TO/PAY_GOLD, …);
  - `_task_lines` (`:780`) — `ZADANIA` including the condition status labels;
  - `_question_lines` (`:872`) — `PYTANIA` (unanswered directed questions);
  - `_event_lines` (`:944`) — `ZDARZENIA` (world + recent events).
  Add `_<name>_lines(...)` next to these and wire it into the `sections` dict (`:200`).
- `_assemble` (`:380`) enforces the budget in a fixed priority:
  1. `AGENT` (mandatory core: day/phase header, agent line, location line) is always kept, even if it
     alone overflows;
  2. the remaining sections in the fixed loop order `PYTANIA`, `ZADANIA`, `DOSTĘPNE`, `RELACJE`,
     `PRAWDA`, `PRZEKONANIA`, `ZDARZENIA` — `RELACJE` (ring-1) is rendered before `PRAWDA`/facts;
  3. `DALSZE` (hop-2) and `KRAWEDZIE` (edges) are appended last and are dropped first when the budget
     runs out. A line is accepted only if `estimate_tokens(...) <= budget` (`:423`/`:438`/`:449`).

## 3. The budget

- `Budget` (`src/socius_engine/graph/budget.py:28`): `max_nodes = 120`, `max_edges = 200`,
  `max_tokens = 1200` for the S1 default; `select` (`:62`) trims the retrieval snapshot
  deterministically (hop asc, score desc, label, key) before rendering.
- The token estimator is `estimate_tokens` from `src/socius_engine/graph/serializer.py:48`, imported by
  `context_builder.py` (`:53`). The context budget is resolved per mode by `budget_for` (`:168`) —
  System 2 gets the larger budget.
- `Budget` caps nodes/edges; `_assemble` caps tokens. If your section can add unbounded lines, give it
  its own cap (as events and questions have) rather than relying on truncation.

## 4. Pins and tests

- `tests/unit/test_context_builder.py` is the home of the section tests:
  - `test_sections_and_provenance` (`:96`) — section order and provenance lines;
  - `test_s1_budget_enforced` (`:72`) — context stays within the S1 token budget;
  - `test_truncation_drops_farthest_first` (`:207`) — what is dropped first;
  - `test_secret_nodes_never_rendered` (`:224`) and
    `test_edge_to_withheld_node_never_appears_in_raw_text` (`:371`) — fail-closed admission;
  - `test_every_rendered_line_prefix_is_allowlisted` (`:623`) — **add the new section header** to the
    allowlist or this test fails.
- Prompt-contract pins: `tests/unit/test_prompt_fixes.py` (prompt wording/recency/grounding) and
  `tests/unit/test_prompt_manifest.py` (manifest determinism + eligibility). The workflow-side check
  `automation/tests/test-prompt-consistency.mjs` verifies role prompts and `WORKFLOW.md` command
  routing, not context sections — do not expect it to catch a context change.
- A context change moves the prompt manifest: `tools/prompt_manifest.py` (`evaluate_eligibility`
  `:691`) reports `pair_required` when a hash moves; record the pair per the V6 rule
  ([`../engineering/WORKFLOW.md`](../engineering/WORKFLOW.md) § V6).

## 5. Budget assertion / truncation test (finish line)

Add **both** assertions for a new section:

1. **Budget assertion** — build a context with your section populated and assert
   `built.tokens <= builder.budget_for("S1")` and that the section header is present
   (model on `test_s1_budget_enforced`, `:72`).
2. **Truncation test** — shrink the budget until your section no longer fits and assert *what* is
   dropped, in order: your section (or its overflow lines) before `AGENT`/`DZIEN`, and `DALSZE`/
   `KRAWEDZIE` before any numbered section (model on `test_truncation_drops_farthest_first`, `:207`,
   and `test_dzien_line_is_mandatory_core_and_survives_tiny_budget`, `:562`).

Then run `make test-fast`, `make test-full`, `make audit`.
