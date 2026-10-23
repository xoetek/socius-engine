# Workflow — architect, implementer, auditor, cleaner

This is the operating contract for multi-agent work on `socius-engine`. The active product contract is
still [`next-gate.md`](next-gate.md); this file defines **who may write what** and how the roles hand
off. If the two disagree about scope, `next-gate.md` wins; if they disagree about ownership, this file
wins.

The repo already uses a two-role audit loop (`docs/audit-answer.md` by the implementer,
`docs/implementation-audit.md` by the auditor). This workflow adds an explicit architect and an
event-driven cleaner, without duplicating the existing state files.

## Roles

| Role | Agent file | Writes | Never writes |
|---|---|---|---|
| **Architect** | `.pi/agents/architect.md` | `docs/next-gate.md`, `docs/backlog.md`, `docs/workflow.md`, `docs/tech-debt.md` (review only) | source, tests, benchmark artefacts, the DOCX |
| **Implementer** | `.pi/agents/implementer.md` | feature branch code/tests, `docs/audit-answer.md` | `docs/next-gate.md`, `docs/implementation-audit.md`, `docs/backlog.md` |
| **Auditor** | `.pi/agents/auditor.md` | `docs/implementation-audit.md`, README status row | source, tests, `docs/next-gate.md`, `docs/backlog.md`; **never merges** |
| **Cleaner** | `.pi/agents/cleaner.md` | `docs/tech-debt.md`, chore branch code/tests | generated docs/benchmarks, `docs/next-gate.md`, `docs/implementation-audit.md` |

The human owner is the final authority. The architect agent is a planning assistant with read access
to the code; it is not allowed to “just fix” source.

## Blackboard files — one writer each

Do not add `TASKS.md`, `AUDIT_REPORT.md` or `ARCHITECTURE.md`; they would duplicate these:

| File | Owner | Purpose |
|---|---|---|
| `docs/next-gate.md` | Architect | Active gate, acceptance criteria, evidence format |
| `docs/backlog.md` | Architect | Parked ideas; not authorized for implementation |
| `docs/audit-answer.md` | Implementer | Claim → `file:line` → test → command/output |
| `docs/implementation-audit.md` | Auditor | PASS/FAIL verdicts, evidence, remediation for the current gate |
| `docs/tech-debt.md` | Cleaner | Dead code, structural smells, cleanup candidates |
| `README.md` status rows | Auditor | Only after a gate passes |

The implementer reads `next-gate.md` and must not edit it. If a requirement is wrong or impossible,
say so in `docs/audit-answer.md`; the architect reconciles. The auditor never creates new feature
work; it only verifies the current gate and reports remediation.

## The loop

```text
[Architect]
  reads code/tests/audit, updates next-gate + backlog
        │
        ▼
[Implementer]  feature worktree
  implements, tests, commits, writes audit-answer
        │
        ▼
[Auditor]  read-only audit; runs make audit + tests
  PASS? ── no ──► remediation in implementation-audit ──► Implementer
  │ yes
  ▼
[Implementer] merges after PASS; Auditor re-runs the gate on main
        │
        ▼
[Cleaner]  post-merge chore branch, deterministic tools, then merge + audit
```

**Merge authority:** only the implementer (or the human owner) merges, after the auditor has issued
PASS. The auditor’s PASS is not a merge command. After merge, the auditor re-runs `make audit` and
the relevant tests on `main`.

**Cleanup is event-driven:** never run the cleaner while a feature worktree is active. It starts only
after the feature is merged and audited, in its own chore worktree.

## Worktrees and isolation

Use one worktree per feature/cleanup branch:

```bash
scripts/worktree.sh x2-s2-contract
cd .worktrees/x2-s2-contract
# implement here, run tests here
```

- `.worktrees/` is gitignored.
- `.env` is not copied automatically because it contains secrets. Use the same `.env` values via
  explicit environment variables, or symlink it yourself if you accept the risk.
- Use a **unique `NEO4J_DATABASE` per worktree** for live `socius run`/`socius bench` runs. Integration
  tests use testcontainers and are isolated; live runs against the shared `neo4j` database are not.
- Never run two live benchmark/provider runs against the same Neo4j database at once.
- `.runtime` is symlinked by the script when present.

## Subagents under the implementer

The implementer may dispatch the domain subagents in `.pi/agents/`:

- `impl-graph` — `domain/`, `graph/`, Cypher, migrations, related tests.
- `impl-orchestrator` — `orchestrator/`, context, validation, tick/commit, CLI.
- `impl-inference` — `inference/`, provider/config/factory, external-provider bench.
- `impl-simulation` — `simulation/`, benchmark/evidence scripts, world fixtures.
- `impl-docs` — docs/thesis sources and conversion tools; not source code.

Rules:

1. **One writer per file at a time.** Subagents may run in parallel only when their file sets are
   disjoint and they operate in separate worktrees. Otherwise run them sequentially.
2. Domain subagents may edit only their directory and its tests. They must not touch `next-gate.md`,
   `implementation-audit.md`, `backlog.md`, generated benchmarks, or the DOCX.
3. A domain subagent that needs a cross-domain change reports it to the implementer; it does not
   “helpfully” edit another domain.
4. The implementer is responsible for the final diff, test run and commit. Subagent output is not a
   commit.

## Cleaner rules

Agent 3 runs after merge and only on deterministic hygiene:

- `ruff check`, `ruff format --check`, `mypy --strict`, `pytest`, `make audit`;
- optional `vulture`, `deptry`, `pip-audit` where available;
- no behavioural refactors, no API/schema changes, no deleting “unused” Cypher keys or public
  functions without a human decision;
- never rewrite `benchmarks/results/**`, `traces/**`, `world/**`, `docs/*.docx`, or the thesis sources;
- every cleanup PR must state what was removed, why it is safe, and how tests cover it.

## Evidence format

Every claim:

```text
claim
file:line
test name
command + output
```

“Implemented” without a test that fails if the code is removed is not accepted. A benchmark number
without a stamped artifact is not accepted. A PASS without a command is not accepted.

## When to use all four roles

Use the full loop for multi-file features, provider/benchmark work, schema changes, and thesis-visible
behaviour. For a one-line typo or a docs-only fix, the architect + implementer + auditor loop is
enough; do not pay the coordination cost for ceremony.

## Existing pointers

- Active gate: [`next-gate.md`](next-gate.md)
- Parked ideas: [`backlog.md`](backlog.md)
- Implementer response: [`audit-answer.md`](audit-answer.md)
- Audit verdicts: [`implementation-audit.md`](implementation-audit.md)
- Cleanup register: [`tech-debt.md`](tech-debt.md)
