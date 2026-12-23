# Contributing

`socius-engine` is a one-maintainer project; there is **no `CODEOWNERS`** and no CLA. The rules below
are the ones the tree actually enforces (`make audit`, the workflow scope guard and the pinned tests).

## Evidence format

Every claim in a gate answer is evidence, not prose: **claim → `file:line` → test name → the command
you ran and its output**. “Implemented” without a test that fails if the code is removed is not
accepted, and a number without a stamped artefact is not accepted. Round labels in
[`engineering/AUDIT_ANSWERS.md`](engineering/AUDIT_ANSWERS.md) use the `<gate>-R<n>` form (for example
`D67-R1`, `D67-R2`) — the auditor's `Round N` namespace is separate and must not be reused. Every
gate's evidence states whether the gate's own feature actually fired in the recorded sample, as a
count; **a zero is a negative result, not a caveat**. Diagnostics and timings are digest-neutral by
design, so they never move a `deterministic_digest()`.

## Role and ownership boundaries

[`engineering/WORKFLOW.md`](engineering/WORKFLOW.md) is the operating contract. One writer per file,
one gate at a time; no role edits another role's file, and parked ideas in
[`engineering/BACKLOG.md`](engineering/BACKLOG.md) are **not** authorization to implement anything.

| File | Owner |
|---|---|
| [`engineering/TASKS.md`](engineering/TASKS.md) | Architect — active gate, acceptance criteria, gate-history index |
| [`engineering/BACKLOG.md`](engineering/BACKLOG.md) | Architect — parked ideas; not authorized for implementation |
| [`engineering/ARCHITECTURE.md`](engineering/ARCHITECTURE.md), [`engineering/WORKFLOW.md`](engineering/WORKFLOW.md) | Architect |
| [`engineering/AUDIT_ANSWERS.md`](engineering/AUDIT_ANSWERS.md) | Implementer — claims and responses |
| [`engineering/AUDIT_REPORT.md`](engineering/AUDIT_REPORT.md) | Auditor — PASS/FAIL/PARTIAL verdicts; the auditor never edits source and never merges |
| [`engineering/TECH_DEBT.md`](engineering/TECH_DEBT.md) | Cleaner — cleanup candidates; not a feature backlog |
| `README.md` milestone/status row | Architect — written in housekeeping with the gate's merge record |
| [`engineering/DECISIONS.md`](engineering/DECISIONS.md) | Shared decision log — maintained by the roles at gate close |

If a requirement is wrong or impossible, say so in the answer file; the architect reconciles. Do not
edit another role's register to “fix” it.

## Local loop

```bash
make bootstrap     # sync runtime/venv; create .env from .env.example only if absent
make doctor        # OK/MISSING lines with the fix; nonzero exit only on required misses
make test-fast     # tests/unit + tests/contract + tests/e2e — no Docker, no Neo4j
make test-full     # + integration + concurrency (testcontainers) + workflow/prompt/sandbox scripts
make lint
make typecheck
make audit
```

`uv run <cmd>` works too (the Makefile just wraps it and points caches at per-worktree gitignored
paths). `.venv` is per-worktree; the bundled runtime at `.runtime/bin/uv` is picked up automatically.
`make test-fast` is the everyday loop; `make test-full` needs Docker for the Neo4j testcontainers and
Node for the `automation/tests/` script suites. `make coverage-ratchet` checks the coverage baseline
in `tests/coverage_baseline.json`. See [`guides/RUN_GUIDE.md`](guides/RUN_GUIDE.md) for running the
product itself.

## Where tests and evidence go

| Path | What belongs there |
|---|---|
| `tests/unit/` | fast, no I/O: domain rules, validators, context builder, gatekeeper/writer units, audit-tool tests |
| `tests/contract/` | the adapter contract (`tests/contract/test_adapter_contract.py`) and other cross-module contracts |
| `tests/e2e/` | end-to-end determinism (`tests/e2e/test_determinism.py`) with the `NullAdapter`, no Neo4j |
| `tests/integration/` | Neo4j-backed tests (testcontainers): writers, retrieval, migrations, consistency, per-gate features |
| `tests/concurrency/` | the race/conflict suite (`tests/concurrency/test_conflict_suite.py`) |
| `tests/fixtures/` | committed fixtures (e.g. the D64 cassettes); no generated output |

Evidence goes in [`engineering/AUDIT_ANSWERS.md`](engineering/AUDIT_ANSWERS.md); cross-gate decisions
go in [`engineering/DECISIONS.md`](engineering/DECISIONS.md); cleanup candidates go in
[`engineering/TECH_DEBT.md`](engineering/TECH_DEBT.md) (cleaner-owned — propose, do not edit).
Prompt-or-prompt-schema changes require a `tools/prompt_manifest.py` pair and a V6 eligibility
verdict (see [`engineering/WORKFLOW.md`](engineering/WORKFLOW.md) § V6).

## Keeping the tree clean

- Never commit `.env`, `*.local.env`, traces (`traces/`), caches (`.venv/`, `.runtime/`,
  `.pytest_cache/`), generated scenarios (`scenarios/generated/`) or untracked benchmark/provider
  output. They are gitignored for a reason; `tools/audit_repo.py::check_secrets` (`:872`) fails
  `make audit` if a local secrets file is tracked or a provider-key/PEM pattern appears in a tracked
  file.
- Do not hand-edit tracked benchmark artefacts or the thesis DOCX; rebuild the DOCX with
  `tools/pages_to_docx.py` only when a gate requires it.
- Report security problems privately where possible — see [`SECURITY.md`](SECURITY.md).
