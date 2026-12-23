# Documentation

Three top-level folders; each has one job.

| Folder | Use it for |
|---|---|
| [`engineering/`](engineering/README.md) | Active work contract, backlog, architecture, audit trail, workflow, tech debt |
| [`thesis/`](thesis/README.md) | Thesis DOCX, chapter sources, revision plan, conversion notes |
| [`guides/`](guides/RUN_GUIDE.md) | `socius-engine` run/build instructions |

Start here:

- **New here?** [`ONBOARDING.md`](ONBOARDING.md) — what this is, the layered view, how a tick flows,
  how to run the fast suites, good first changes
- **Contributing / reporting a security problem?** [`CONTRIBUTING.md`](CONTRIBUTING.md),
  [`SECURITY.md`](SECURITY.md)
- **How do I add an action / predicate / context section?** [`cookbooks/`](cookbooks/ADD_AN_ACTION.md) —
  three short how-to pages with real anchors
- **What are we doing now?** [`engineering/TASKS.md`](engineering/TASKS.md)
- **What is parked?** [`engineering/BACKLOG.md`](engineering/BACKLOG.md)
- **How does the system work?** [`engineering/ARCHITECTURE.md`](engineering/ARCHITECTURE.md)
- **How do the agents work together?** [`engineering/WORKFLOW.md`](engineering/WORKFLOW.md)
- **What was decided and when?** [`engineering/DECISIONS.md`](engineering/DECISIONS.md) — gate log and
  ADR-lite records (`ARCHITECTURE.md` §1.4 / §3.8 hold D1–D12 and ADR-01..ADR-10)
- **Where does tooling/code/state live?** [`REPO_MAP.md`](REPO_MAP.md)
- **What did the audit say?** [`engineering/AUDIT_REPORT.md`](engineering/AUDIT_REPORT.md)
- **What did the implementer answer?** [`engineering/AUDIT_ANSWERS.md`](engineering/AUDIT_ANSWERS.md)
- **How to run it?** [`guides/RUN_GUIDE.md`](guides/RUN_GUIDE.md)
- **Programmatic API?** [`engineering/API.md`](engineering/API.md) — the embedding API reference (`socius_engine.api`, 52 pinned names; the package docstring in `src/socius_engine/api/__init__.py` is the live index)

Do not add a second `TODO.md`, `NOTES.md` or `AUDIT_*.md`. Update the owner file named in
[`engineering/WORKFLOW.md`](engineering/WORKFLOW.md).
