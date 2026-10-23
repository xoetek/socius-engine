# Plan documents

Master plan: [`../ARCHITECTURE.md`](../ARCHITECTURE.md) — scope, requirements, architecture, concurrency/scale, milestones, risks, thesis integration.

Detailed appendices (referenced from the master plan; section numbers are local to each file):

| Appendix | File | Scope |
|---|---|---|
| A | [`part1-data-layer.md`](part1-data-layer.md) | LPG ontology, truth/belief/visibility, DDL and indexes, Cypher library, single write path, serialization, migrations, data tests |
| B | [`part2-orchestrator.md`](part2-orchestrator.md) | Deterministic core, tick engine, activation/batching, concurrency and ACID, contracts, validation, gatekeeper, API, config, observability |
| C | [`part3-inference-ft.md`](part3-inference-ft.md) | Inference abstraction and provider selection (local server or remote OpenAI-compatible), System 1/2, context builder, grammar-constrained decoding, batched/cached inference, prompts, evaluation harness |
| D | [`part4-sim-eval.md`](part4-sim-eval.md) | Adapter contract, demo/scaled worlds, CLI, optional viewer, scale and concurrency validation, testing/CI, benchmark protocol, consistency checker, schedule |

Source material:

- [`../archive/HISTORY.md`](../archive/HISTORY.md) — the original 5-phase roadmap.
- `docs/thesis/praca inzynierska Marcin Nisio.pages` — thesis draft (chapters 1–2). **Archival, not tracked**: the
  `.pages` bundle and the PDF below are large binaries kept out of git (see `.gitignore`); the
  edited chapter sources live in `docs/thesis/*.md` and the deliverable is the tracked DOCX.
- `docs/thesis/Architektura agentów oparta na bazie grafowej - Google Gemini.pdf` — supervision session that
  finalised scope (headless core, gatekeeper, S1/S2, zero-player, scale, no fine-tuning). **Archival,
  not tracked** for the same reason.

Naming and requirement-ID conventions are defined in the master plan §2; where an appendix disagrees, the master plan wins.
