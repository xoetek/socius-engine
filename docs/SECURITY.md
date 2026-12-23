# Security policy

`socius-engine` is a local, single-user orchestration core (`version = "0.1.0"` in `pyproject.toml`).
This page says what is in scope, what is a vulnerability, and how to report one.

## How to report

- Open a **private security advisory** on the repository (or, if advisories are unavailable, an issue
  with no exploit details): `https://github.com/xoetek/socius-engine`.
- Maintainer contact: no personal maintainer contact is published; use the private GitHub security advisory on `xoetek/socius-engine` (sole maintainer) above.
- Please include the commit SHA, the command or script you ran, the observed behaviour and a minimal
  reproduction. Do not paste real API keys, real `.env` contents or private traces.

## Scope

**In scope:** the `socius_engine` library, the `socius` CLI, the bundled adapters
(`src/socius_engine/simulation/`, `src/socius_engine/adapters/`), the deterministic tooling
(`tools/`), and the workflow scripts (`automation/`).

**Out of scope:** third-party LLM providers and the Neo4j server itself (report those upstream), and
any deployment the project does not ship. The optional trace viewer is a read-only consumer of a
trace file, included only as tooling.

## What counts as a vulnerability

- **Prompt/model output reaching Cypher or the filesystem** outside the single write path
  `src/socius_engine/graph/writer.py`. The design claim is that LLM output is only a proposal, static
  Cypher templates are loaded verbatim by `src/socius_engine/graph/queries.py`, and only
  `TransactionGatekeeper` (`src/socius_engine/orchestrator/gatekeeper.py:476`) + `Writer`
  (`src/socius_engine/graph/writer.py:122`) mutate the graph. Any path that lets model output inject
  Cypher, a query name, a template name or a file path is a bug.
- **Context/visibility leakage across agents** — an agent seeing a node, fact, belief, private speech
  or event it is not admitted to (the fail-closed admission map is
  `src/socius_engine/orchestrator/context_builder.py:329`; the invariants are enforced by
  `src/socius_engine/orchestrator/consistency.py:84`).
- **Secret leakage** — a credential, `.env` value or provider key written into a trace, a log, an
  error message, a committed file or a benchmark artefact.
- **Sandbox / workflow script path escapes** — a workflow or sandbox script under `automation/` or
  `.pi/extensions/` escaping its declared root, reading or writing outside the worktree, or bypassing
  the role scope guard.

## What is not a vulnerability

- **Model misbehaviour.** A model that hallucinates, repeats itself, leaks an internal id into its own
  dialogue or refuses a request is *measured* by the evaluation harness (metrics such as
  `id_leakage`, `answered_lexical@5`), not a security bug. Report it as a quality finding with a
  trace reference.
- **Missing authentication or multi-tenancy.** The core is a local single-user system; auth beyond a
  local bearer token and multi-tenancy are explicitly out of scope for the product
  (see [`engineering/ARCHITECTURE.md`](engineering/ARCHITECTURE.md) §1.3).
- **The optional viewer.** It is read-only and only reads trace files you point it at.

## No secrets in the repo

- `.env` and `*.local.env` are gitignored and must **never** be tracked. Keys come from the
  environment; `.env.example` documents the variable names with local placeholder values.
- `tools/audit_repo.py::check_secrets` (`:872`) scans tracked files for provider-key and PEM
  patterns (and fails if a local secrets file is tracked); `make audit` fails on a hit.
- Never paste a real key into an issue, a commit message, a test fixture or a doc.

## Supported versions and disclosure

- Only the current development tree on `main` is supported (0.1.0 dev; no released versions yet).
- This is a best-effort, one-maintainer project: there is **no bounty** and no formal SLA. Reports are
  acknowledged as soon as practical, fixed on a gate branch, and credited in the fix unless you ask
  otherwise.
- Please allow a reasonable window for a fix before public disclosure.
