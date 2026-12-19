Gate: D34
Round: D34-R1
Status: READY_FOR_AUDIT

# D34-R1 — System 2 reflection identity and honest commit

Implementer handoff for D34 (`docs/engineering/TASKS.md`, contract `main` @ `cb4467b`).
This gate makes the System 2 (`MemorySynthesizer`) commit real, observable and honestly counted.
It does not add S2 kind dispatch, long-term relations, subjective memory or any other D35/D38
behaviour.

## Chosen design (D34-T1/T2/T3)

| Decision | Choice | Location |
|---|---|---|
| S2 turn-key namespace | `f"{session}:s2:{tick}:{agent}"` (via `turn_id_for`); S1 stays byte-identical `f"{session}:{tick}:{agent}"` | `src/socius_engine/orchestrator/gatekeeper.py:62-73` |
| S2 `lease_owner` | `s2-worker` (S1 default stays `worker-0`) | `gatekeeper.py:49-52`, `src/socius_engine/cli/commands/run.py:86-91` |
| T3 graph-version policy | Fresh snapshot taken inside the S2 task before inference, commit with `strict_graph_version=False` (`writer` guard becomes `>=`); per-node optimistic `expected_versions` guards are untouched | `src/socius_engine/orchestrator/synthesizer.py:230-243` |
| T3 digest policy | Option (c): exclude all cumulative `system2_*` counters (`calls/committed/rejected/errors/skipped/replayed`) from `TickReport.deterministic_digest()`; keep them on the report as observability; add `system2_replayed` | `src/socius_engine/domain/decision.py:294-295`, `:348-360` |
| Honest replay accounting | `replayed=True` -> increment `synth.replayed`, record `last_outcome`, return `None`, never append `committed`, never set `last_committed`, never add to `rejected`/`errors`; `replayed=False` -> `VALIDATED`, `committed`, `last_committed`, plus `commit_outcomes`/`last_outcome` audit evidence | `synthesizer.py:136-141`, `:249-263`, `:304-319` |

Subagents used (both dispatched with `agentScope="both"`, `confirmProjectAgents=false`):
**`impl-graph`** (`src/socius_engine/domain/decision.py` only) and **`impl-orchestrator`**
(`orchestrator/{gatekeeper,synthesizer,tick_engine}.py`, `cli/commands/run.py`, the two new test
files). The lead implementer reviewed every diff, ran all tests/lint/mypy/audit, ran the real
Neo4j verification, ran the mock re-stamp and wrote this evidence file.

## Tree state

| Field | Value |
|---|---|
| Worktree | `.worktrees/d34-s2-reflection-identity` |
| Branch | `feature/d34-s2-reflection-identity` |
| Contract | `main` @ `cb4467b` (`Gate: D34`, `ImplementerWrite: benchmarks/results`) |
| Contains `main` | yes (`git merge main` -> Already up to date; `git merge-base --is-ancestor main HEAD` rc=0) |
| Implementation commit (bench stamp anchor) | `6c296ad7e8227489492c12fe72b6edf1a37c2b06` |
| Evidence + mock re-stamp commit | this commit (four `benchmarks/results` summaries + `AUDIT_ANSWERS.md`) |

```text
$ git show --stat --oneline 6c296ad
6c296ad D34-T1..T4: distinct S2 reflection identity, honest replay accounting, digest stability
 src/socius_engine/cli/commands/run.py         |   8 +-
 src/socius_engine/domain/decision.py          |  11 +
 src/socius_engine/orchestrator/gatekeeper.py  |  57 +++-
 src/socius_engine/orchestrator/synthesizer.py |  50 +++-
 src/socius_engine/orchestrator/tick_engine.py |  11 +-
 tests/integration/test_d34_s2_reflection.py   | 249 +++++++++++++++++
 tests/unit/test_d34_s2_reflection.py          | 370 ++++++++++++++++++++++++++
 7 files changed, 743 insertions(+), 13 deletions(-)
```

## Acceptance evidence (A1–A8)

### A1 — The S2 reflection is really written

- **Claim:** with S2 enabled, `MemorySynthesizer` commits a real `Event {kind:'reflection'}` with
  the proposal summary, `actor_key` and `tick`; `WriteOutcome.replayed is False`; the commit path is
  recorded as audit evidence (`commit_outcomes`/`last_outcome`); a unit test pins both replay and
  real-commit accounting.
- **Code:** `src/socius_engine/orchestrator/synthesizer.py:230-263` (real commit call +
  replay/real accounting), `:304-319` (`_commit_outcome`), `:136-141`
  (`replayed`/`last_outcome`/`commit_outcomes`), `src/socius_engine/orchestrator/gatekeeper.py:292-313`
  (validated turn keeps `expected_versions`).
- **Tests:** `tests/integration/test_d34_s2_reflection.py:106`
  (`test_s2_reflection_commits_with_distinct_identity_and_replays`) asserts one reflection Event
  with `summary == SUMMARY`, `actor_key == "kael"`, `tick == 0`, and `last_outcome.replayed is False`;
  `tests/unit/test_d34_s2_reflection.py:218` (`test_real_commit_is_validated_and_outcome_recorded`)
  asserts `VALIDATED`, `committed`, `last_committed`, `commit_outcomes[0].replayed is False`.
- **Command/output (real Neo4j 5.26, mapped loopback 7687):**

```text
$ uv run pytest tests/integration/test_d34_s2_reflection.py -o addopts="" -q -p no:cacheprovider
..                                                                       [100%]
2 passed in 0.46s
```

### A2 — S2 and S1 identities never collide; same-turn idempotency preserved

- **Claim:** an S1 turn and an S2 turn for the same `(session, tick, agent)` produce different
  `_TurnAudit.turn_key`s; committing the same S2 turn key twice yields one write and one
  `replayed=True`.
- **Code:** `gatekeeper.py:62-73` (`turn_id_for`; S1 old form unchanged, S2 inserts `:s2:`),
  `gatekeeper.py:306` (`_to_validated_turn`); `synthesizer.py:249-254` (replayed path);
  `writer.py:122-128` (unchanged replay check).
- **Tests:** `tests/unit/test_d34_s2_reflection.py:77`
  (`test_s1_s2_turn_identities_and_lease_owners_are_distinct`) asserts S1 is exactly
  `session:tick:agent`, S2 differs and contains the `s2` namespace; integration
  `tests/integration/test_d34_s2_reflection.py:106` asserts both
  `run:34:0:kael` and `run:34:s2:0:kael` exist in `_TurnAudit`, then a second `synth.run(0, ...)`
  returns `None`, `synth.replayed == 1`, `last_committed` unchanged, graph_version unchanged and
  the reflection Event count still 1.
- **Command/output:**

```text
$ uv run pytest tests/unit/test_d34_s2_reflection.py tests/unit/test_synthesizer.py tests/unit/test_tick_engine.py tests/unit/test_x2_closeout.py -o addopts="" -q -p no:cacheprovider
38 passed in ...
$ uv run pytest tests/integration/test_d34_s2_reflection.py -o addopts="" -q -p no:cacheprovider
2 passed in 0.46s
```

### A3 — Honest counters

- **Claim:** `replayed=True` -> not in `committed`, `last_committed is None`, `system2_committed`
  unchanged/counts real writes only; `replayed=False` -> counted. Rejections/conflicts keep existing
  `rejected`/`errors` accounting and never count as committed.
- **Code:** `synthesizer.py:249-263` (replay vs real commit), `tick_engine.py:205-209`
  (`system2_committed = len(synthesizer.committed)`, `system2_replayed`), `tick_engine.py:220-231`
  (counters copied onto report), `domain/decision.py:288-295` (`system2_replayed` field).
- **Tests:** `tests/unit/test_d34_s2_reflection.py:196`
  (`test_replayed_commit_is_not_counted_as_committed`) asserts `committed == []`, `replayed == 1`,
  `last_committed is None`, `commit_outcomes == []`, `rejected == []`, `errors == []`;
  `:218` (`test_real_commit_is_validated_and_outcome_recorded`) is the complement.
- **Command/output:** same focused unit run -> `38 passed` (see A2); integration run above asserts
  `synth.replayed == 0` on the real write and `synth.replayed == 1` after replay.

### A4 — Lease split

- **Claim:** S2 gatekeeper `lease_owner` (`s2-worker`) differs from S1's (`worker-0`); no lease
  conflict between S1 and S2 for the same agent/tick.
- **Code:** `gatekeeper.py:49-52` (`S1_LEASE_OWNER`/`S2_LEASE_OWNER`), `gatekeeper.py:219-232`
  (constructor `lease_owner`/`turn_namespace`), `synthesizer.py:241-243` (commit passes S2 owner +
  namespace explicitly), `cli/commands/run.py:86-91` (S2 product wiring gets its own
  `TransactionGatekeeper` with both S2 constants), S1 construction unchanged at `run.py:102`.
- **Tests:** `tests/unit/test_d34_s2_reflection.py:77` asserts
  `s2_gate.lease_owner == "s2-worker" != s1_gate.lease_owner == "worker-0"`;
  `tests/unit/test_d34_s2_reflection.py:130`
  (`test_commit_turn_honours_per_call_namespace_and_lease_override`) asserts the writer receives
  the S2 owner; integration `test_s2_reflection_commits_with_distinct_identity_and_replays` commits
  S1 kael tick 0 and S2 kael tick 0 in the same seeded world and both audit keys exist with no
  lease conflict.
- **Command/output:** focused unit `38 passed`; D34 integration `2 passed in 0.46s`.

### A5 — Digest independent of S2 timing

- **Claim:** two identical mock sessions produce the same `TickReport.deterministic_digest()` with
  the synthesizer enabled regardless of when the S2 task completes; the chosen mechanism is option
  (c) — all `system2_*` counters are excluded from the digest while still stored on the report.
- **Code:** `src/socius_engine/domain/decision.py:348-360` (exclusions),
  `src/socius_engine/orchestrator/tick_engine.py:214-231` (counters recorded before digest stamp).
- **Tests:** `tests/unit/test_d34_s2_reflection.py:258`
  (`test_system2_counters_are_excluded_from_the_deterministic_digest`) asserts identical digests
  for different counters and that counters remain on the report;
  `:337` (`test_digest_is_independent_of_s2_task_completion_timing`) runs two identical mock
  sessions with a real `MemorySynthesizer` + `MockInference`, one S2 task completed before tick 1
  and one held pending by an `asyncio.Event`, asserts tick-1 `system2_committed` differs (1 vs 0)
  while `deterministic_digest()` is identical.
- **Command/output:** focused unit `38 passed`; full unit/contract/e2e run below
  `381 passed` (plus the excluded pre-existing D25 failure).

### A6 — Mechanical gates

```text
$ uv run ruff check .
All checks passed!

$ uv run ruff format --check .
172 files already formatted

$ uv run mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference
Success: no issues found in 48 source files

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY uv run pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider
1 failed, 381 passed in 2.71s
# sole failure: tests/unit/test_d25_measurement.py::test_tracked_table_is_reproducible_and_labels_indistinguishable
```

Pre-existing D25 failure reproduced identically on `main` @ `cb4467b`:

```text
$ cd /Users/marcinnisio/Repos/socius-engine
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit/test_d25_measurement.py::test_tracked_table_is_reproducible_and_labels_indistinguishable -o addopts="" -q -p no:cacheprovider
1 failed in 0.13s
# same generator-string mismatch: "bench/measurement_v2.py" vs "benchmarks/harness/measurement_v2.py"
```

`benchmarks/results/measurement-v2.json` is untouched; this failure is excluded by D34 A6/A8.

Integration / concurrency:

- In the role sandbox, the default testcontainers fixture cannot bind its random reaper loopback
  port. Exact error:

```text
$ uv run pytest tests/integration/test_d34_s2_reflection.py -o addopts="" -q -p no:cacheprovider
2 errors in 26.94s
# tests/conftest.py:36 -> testcontainers/core/container.py:371
# PermissionError: [Errno 1] Operation not permitted
```

  CI `integration` and `concurrency` jobs are the verifier for the default testcontainers path.
- The same sandbox allows loopback ports 7474/7687/7688, so the D34 integration tests were also
  run against a real Neo4j 5.26 community container mapped to `127.0.0.1:7687` (temporary
  out-of-repo sitecustomize shim mapping `Neo4jContainer` to that port; removed afterwards, no repo
  files changed):

```text
$ uv run pytest tests/integration/test_d34_s2_reflection.py -o addopts="" -q -p no:cacheprovider
..                                                                       [100%]
2 passed in 0.46s

$ uv run pytest tests/concurrency -o addopts="" -q -p no:cacheprovider
......                                                                   [100%]
6 passed in 6.03s

$ uv run pytest tests/integration/test_turn_pipeline.py tests/integration/test_writer.py tests/integration/test_retrieval.py tests/integration/test_scale_world.py -o addopts="" -q -p no:cacheprovider
.........................                                                [100%]
25 passed in 2.83s
```

Audit:

```text
$ make audit UV_CACHE_DIR=/tmp/uv-d34-audit RUFF_CACHE_DIR=/tmp/ruff-d34-audit MYPY_CACHE_DIR=/tmp/mypy-d34-audit
audit: 0 fail, 1 warn, 6 info
WARN thesis             DOCX is older than its sources; rebuild it docs/thesis/praca inzynierska Marcin Nisio.docx
INFO budget             values: {'settings.max_context_tokens': 1200, 'settings.cognitive_budget': 160, 'graph.budget.max_tokens': 1200, 'thesis.context': 1200}
INFO cli                registered commands: bench, conflict-test, consistency-check, db, gen-world, init-world, replay, run, view
INFO compose            models is user-supplied (reference provider) docker-compose.yml
INFO compose            prompts/grammar is user-supplied (reference provider) docker-compose.yml
INFO stub               1 NotImplementedError src/socius_engine/graph/writer.py
INFO stub               1 NotImplementedError src/socius_engine/orchestrator/gatekeeper.py
```

The DOCX `WARN` is the documented fresh-worktree checkout-mtime artefact: on `main` @ `cb4467b`
`.venv/bin/python tools/audit_repo.py` reports `audit: 0 fail, 0 warn, 8 info`. No `docs/thesis`
link FAIL was present in this worktree or on `main`.

### A7 — Mock re-stamp

`make bench bench-ablations` was run on the clean implementation commit `6c296ad` (`dirty=false`)
with the same out-of-repo loopback shim for the testcontainers Neo4j port (no source edit). All
rows are `provider=mock`, `model=scripted-inference`, `commit=6c296ad7e8227489492c12fe72b6edf1a37c2b06`,
`dirty=False`; no provider calls and no external arms ran.

```text
$ git diff --stat
 benchmarks/results/ablations/summary.csv  |  80 +++++++--------
 benchmarks/results/ablations/summary.json | 160 +++++++++++++++---------------
 benchmarks/results/summary.csv            |  60 +++++------
 benchmarks/results/summary.json           | 120 +++++++++++-----------
 4 files changed, 210 insertions(+), 210 deletions(-)
```

Only `commit` and `wall_s` changed in the 30 + 40 rows; every behavioural/accounting column
(`active_turns`, `context_tokens_*`, `degraded`, `activation_ratio`, `provider`, `model`, ...) is
byte-identical. Because `socius bench` does not construct a `MemorySynthesizer`, the
behavioural diff is empty (expected); only the commit stamp and wall-clock timings moved.
`benchmarks/results/ablations/traces/**` are gitignored and not tracked.

```text
$ git diff --name-only -- benchmarks/results/measurement-v2.json benchmarks/results/external
(empty)
```

`benchmarks/results/measurement-v2.json` is byte-identical and no `benchmarks/results/external/**`
file changed.

### A8 — Scope boundary

`git diff --name-status main...HEAD` for the implementation commit:

```text
M	docs/engineering/AUDIT_ANSWERS.md          (this evidence commit)
M	benchmarks/results/ablations/summary.csv    (re-stamp)
M	benchmarks/results/ablations/summary.json   (re-stamp)
M	benchmarks/results/summary.csv              (re-stamp)
M	benchmarks/results/summary.json             (re-stamp)
M	src/socius_engine/cli/commands/run.py
M	src/socius_engine/domain/decision.py
M	src/socius_engine/orchestrator/gatekeeper.py
M	src/socius_engine/orchestrator/synthesizer.py
M	src/socius_engine/orchestrator/tick_engine.py
A	tests/integration/test_d34_s2_reflection.py
A	tests/unit/test_d34_s2_reflection.py
```

No prompt/world/migration change, no S2 kind dispatch or relationship writes, no `action` schema
change, no thesis/DOCX change, no `automation/**`, no `README.md`/`TASKS.md`/`BACKLOG.md`/
`AUDIT_REPORT.md` change. The only extra files are the four declared mock summaries and this
evidence file.

## Open questions / notes

- The digest function change (option (c), mandated by D34-T3) is intentional. Historical tracked
  traces under `benchmarks/evidence/**` are out of D34's write scope and were not re-stamped; no
  test or `make audit` check in this gate reads their `recorded_digest`.
- Integration verification used a real Neo4j 5.26 container via the sandbox-allowed loopback port
  because testcontainers' random reaper port is blocked by the role sandbox; CI `integration` and
  `concurrency` remain the default-harness verifiers.
