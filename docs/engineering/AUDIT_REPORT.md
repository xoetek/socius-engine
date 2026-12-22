# AUDIT_REPORT

Gate: D59
Commit: 2f1d6daa976124e67c9291301a09b4eb09b96963
Verdict: FAIL
Ready for merge: no
Waiver: none

> Round 124 — independent **feature audit of D59** (participant mode: human as first-class
> participant). Contract read from `main` (`docs/engineering/TASKS.md`: `Gate: D59`,
> `Lifecycle: feature`, `Worktree: .worktrees/d59-participant-mode`,
> `Branch: feature/d59-participant-mode`), resolved with
> `automation/workflow/gate-root.sh --status` and
> `automation/workflow/gate-root.sh --require-clean --require-main --status` (rc=0).
> All evidence was read from the recorded worktree; `main`'s older `AUDIT_REPORT.md` was not
> audited. `TASKS.md` records no waiver for this gate. Read-only audit: only this report was
> written and committed; no source, tests, benchmarks, world, automation, tools, Makefile, DOCX,
> thesis, README, TASKS, BACKLOG or AUDIT_ANSWERS was edited; nothing was merged or pushed.

## Verdict
FAIL

The D59 implementation is largely present and the normal suites, lint, strict mypy, scope guard and
audit are green, and the manifest pair is identical (`mock_restamp`) with only `commit`/`wall_s`
moved. However an independent probe reproduces a real one-actor-per-agent-per-tick invariant
violation: two concurrent `submit_player_action` calls for the same bound agent/tick both return
`accepted`, then the tick boundary silently drops the second action (it appears in neither
`player_outcomes` nor `commands`). This contradicts D59-D3 / T3 (“one actor per agent per tick”,
“no double action, no silent no-op”, typed receipts/outcomes). In addition, two tests explicitly
required by T3 are missing: possession replay, and an actual player-vs-agent refusal parity
comparison (the test named `..._matches_agent_refusal` never exercises an agent refusal).

## Tree audited

| Field | Value |
|---|---|
| Worktree | `/Users/marcinnisio/Repos/socius-engine/.worktrees/d59-participant-mode` (matches `TASKS.md`) |
| Branch | `feature/d59-participant-mode` (matches `TASKS.md`) |
| Audited HEAD | `2f1d6daa976124e67c9291301a09b4eb09b96963` |
| Implementation commit | `d7f636c4471cb2cf6abfefaf33f0fa291cf4b9dc` |
| Mock re-stamp commit | `69ea1979b2c6071a3210afbc5ca0b55b17e71836` |
| `main` | `e6dfe60` (merge-base; ancestor of HEAD) |
| Worktree state | clean (`git status --short` empty) before audit commands |

```text
$ automation/workflow/gate-root.sh --require-clean --require-main --status
Gate: D59
Lifecycle: feature
Branch: feature/d59-participant-mode
Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d59-participant-mode
HEAD: 2f1d6da
Contains main: yes
Clean: yes
Contract: /Users/marcinnisio/Repos/socius-engine/docs/engineering/TASKS.md
Evidence: /Users/marcinnisio/Repos/socius-engine/.worktrees/d59-participant-mode (write AUDIT_ANSWERS/AUDIT_REPORT/CLEANUP_ANSWERS/TECH_DEBT here)
```

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| **Contract / worktree resolution** | PASS | `gate-root.sh --require-clean --require-main --status` rc=0 with `Gate: D59`, `Lifecycle: feature`, recorded worktree, `HEAD: 2f1d6da`, `Contains main: yes`, `Clean: yes`. `git merge-base main HEAD` = `main` (`e6dfe60`). |
| **D59-T1 Player identity + authority boundary** | PASS | `Player(player_id, agent_id)` derived from `ClientBindingRegistry` (`api/binding.py:38-50,162-177`), `engine.player_for_client`/`players` (`api/engine.py:416-423`), deterministic `player_key_for` (`domain/ontology.py:98-112`). Human speaker choice is the allowed smallest non-Agent node `:Entity:Player` created by `T23_player_speak.cypher:7-10`; `AgentKind.PLAYER` is inert/documented (`domain/enums.py:71-75`; only live references are the enum and `Agent.kind` default). Integration test verifies no `AGENT a:player:...` prompt line and only `{kael,barris,marta}` Agents, plus `ConsistencyChecker` green (`tests/integration/test_d59_participant.py:238-345`); unit test covers binding derivation/key determinism (`tests/unit/test_d59_participant.py:93-125`). |
| **D59-T2 Talk via normal validator path** | PASS | `submit_player_message` (`api/engine.py:484-607`) enforces binding, validates with `GrammarValidator` + `SemanticValidator` (`orchestrator/turn.py:816-893`), queues to next boundary, commits via `gatekeeper.commit_turn` → `T23_player_speak.cypher` (`tick_engine.py:428-440,857-981`, `writer.py:380-463,812-813`). Tests cover accepted public event actor/listener/witness set, prompt `ZDARZ` naming `player:alice`, deterministic decision id, digest-covered command, save/rewind replay equality and single event (`tests/integration/test_d59_participant.py:238-355`); rejected empty/oversize/Cypher-leak/unbound payloads write nothing (`:358-409`); cooldown wake + in-flight queueing to `tick+1` (`:411-508`). |
| **D59-T3 Possession via same validator/gatekeeper** | **FAIL** | Normal path, distinct namespace/lease owner, action types, refusals, S1 replacement and sequential pending conflict are present (`api/engine.py:609-796`; `orchestrator/turn.py:732-813`; `orchestrator/gatekeeper.py:77-79,108-124,148-211,427-532`; `tick_engine.py:565-672,983-1151`; tests `:510-659`, `:661-771`). **Blocker 1:** the pending-conflict check (`api/engine.py:716-729`) happens before `await validator(...)` (`:755`) and the append (`:784`), so concurrent submissions race: two `asyncio.gather(submit_player_action(...), submit_player_action(...))` calls for the same agent/tick both return `accepted`; `tick_engine.py:436-437` then keeps only the first action and silently discards the second (no receipt in `TickReport.player_outcomes`, no command). Reproduced with distinct actions (`WAIT` + `SPEAK_TO`) and with duplicate `WAIT`; output: `r1 accepted None`, `r2 accepted None`, `pending 2`, `outcomes [('action','accepted')]`, only the first `WAIT` in commands. This violates one-actor-per-agent-per-tick / no-silent-no-op / typed-outcome guarantees. **Blocker 2:** T3 requires a test that “replay reproduces the tick” for possession; the only save/rewind assertions are on talk (`tests/integration/test_d59_participant.py:331-350`). An independent probe shows current possession replay (`WAIT`, `BEGIN_TASK`, `MOVE_TO`) does reproduce digests/commands/graph, but no committed test protects it. **Blocker 3:** `test_possession_validator_refusals_writes_nothing_and_matches_agent_refusal` (`:661`) never runs an agent refusal for comparison; it only asserts player refusal codes twice (`:735-771`), so “an action the agent could not take is refused the same way” is not actually tested. |
| **D59-T4 Private speech + leak audit** | PASS | `Visibility.PRIVATE` (`domain/enums.py:43-50`), model guard requires `owner_id` (`domain/models.py:77-80,190-193`), C12 includes PRIVATE (`C12_visibility_null.cypher:1-9`), retrieval owner-only (`ego_vis_d{1,2,3}.cypher`), `ContextBuilder` owner admission (`context_builder.py:306,399`), T2/T23 suppress witnesses when private (`T2_speak.cypher:28-34`, `T23_player_speak.cypher:30-39`, `writer.py:358-377,380-463`). Test verifies private talk + private possession leave no witness edges, listener-only next-tick stimulus, listener prompt has line, third-party retrieval/prompts exclude it, C12 catches missing owner, and public witness set unchanged (`tests/integration/test_d59_participant.py:773-929`); existing D35/D46 witness/stimulus pins remain green. Authoritative trace disclosure is recorded in `AUDIT_ANSWERS.md` A4/A7 and `docs/engineering/API.md:454-465`; `event_participants`, `context_builder`, `recent_events` leak points are closed, `TickReport.commands`/`socius view` retained and disclosed, `external_events` not used by player speech. |
| **D59-T5 Spectator + manifest/evidence** | PASS (except T3 test blockers above) | Spectator refusal/no-binding/no-participant-write and full authoritative `TraceView` read tested (`tests/integration/test_d59_participant.py:931-993`), documented (`docs/engineering/API.md:466-474`). Manifest pair byte-identical: `sha256sum` base/new both `4cac7b21e525c33e6b9266d4ef64735b85c34997850fc6b495910cae4da72222`; a fresh `tools/prompt_manifest.py manifest --s2` also hashes `4cac7b21…` and diffs empty against `new.json`. `eligibility.json` SHA-256 `baafc884…`, `changed_hashes: []`, `changed_fields: []`, `pair_required: false`, `verdict: "mock_restamp"`, `activation_count: 2`. Mock re-stamp parser diff over both CSVs: 30 + 40 rows, moved fields `['commit','wall_s']` only, zero other metric movement, all commits `d7f636c…`, all `dirty=False`. |
| **A8 scope boundary** | PASS | `automation/workflow/check-role-scope.sh implementer main` → `check-role-scope: OK (implementer, base=main)` (rc=0). `git diff --name-only main...HEAD` contains only allowed `src/socius_engine/**`, `tests/{unit,integration}/test_d59_participant.py`, `docs/engineering/{API,AUDIT_ANSWERS}.md`, and `benchmarks/results/**` artefacts. No `TASKS.md`/`BACKLOG.md`/`README.md`/`TECH_DEBT.md`/`world/**`/DOCX/thesis/`tools/**`/`automation/**`/`Makefile` edit, no new dependency, no D60/parked scope. (`git diff --check` reports CR on modified CSV lines, but `main` and branch `summary.csv` are both CRLF on all 31 lines — pre-existing file format, not a D59 finding.) |
| **A9 digest/back-compat** | PASS | `TickReport.player_outcomes` is additive and digest-excluded (`domain/decision.py:454-459,561-565`); unit test pins digest equality with/without receipts (`tests/unit/test_d59_participant.py:158-196`). Session bundle `player_turns` is additive with old-row default (`api/session.py:129-159,298-337,409-433`; unit roundtrip/old-record test `:198-251`). All existing pins pass in full suites below. |
| **Lint / format / typecheck** | PASS | `.venv/bin/ruff check .` → `All checks passed!` (rc=0); `.venv/bin/ruff format --check .` → `269 files already formatted` (rc=0); `MYPY_CACHE_DIR=/tmp/d59-audit-mypy .venv/bin/mypy --strict src/socius_engine` → `Success: no issues found in 96 source files` (rc=0). |
| **Unit / contract / e2e** | PASS | `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` → `1334 passed in 5.29s` (rc=0). |
| **Integration / concurrency** | PASS | `PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/integration tests/concurrency -q -o addopts="" -p no:cacheprovider` → `195 passed in 30.23s` (rc=0). Shim is environment-only (loopback Neo4j `bolt://127.0.0.1:7688`); no repo file depends on it. |
| **`make audit`** | PASS | From worktree: `audit: 0 fail, 1 warn, 9 info` (rc=0). The single WARN is the documented DOCX checkout-mtime artefact (`DOCX is older than its sources`). Same tool from `main` (root `.venv`): `audit: 0 fail, 0 warn, 9 info` (rc=0), confirming the WARN is worktree-mtime noise, not a D59 finding. Both bench rows report `stamped d7f636c…; only docs/artefacts changed since …`. |

## Blockers

1. **Concurrent player submissions bypass the one-actor-per-agent-per-tick guard and can be
   silently dropped (T3 / D59-D3).** `submit_player_action` checks `pending_conflict` before an
   `await`, then appends after validation (`src/socius_engine/api/engine.py:716-784`); two
   concurrent calls for the same agent/tick both receive `accepted`, and
   `src/socius_engine/orchestrator/tick_engine.py:436-437` keeps only the first while the second
   disappears with no rejection/outcome. Reproduced independently against real Neo4j:
   `asyncio.gather` of `WAIT` + `SPEAK_TO` → both `accepted`, `pending 2`, tick `player_outcomes`
   only `[('action','accepted')]`, commands only `WAIT`. The same race exists for duplicate
   dialogue/action submissions and queue-limit checks because they share the check-before-await
   pattern (`engine.py:528-542,566-597,716-731,755-784`).
2. **Missing required T3 possession replay test.** T3 explicitly requires “replay reproduces the
   tick”; only talk replay is asserted (`tests/integration/test_d59_participant.py:331-350`). An
   independent probe confirms current possession replay works (three ticks `WAIT`/`BEGIN_TASK`/
   `MOVE_TO`: live vs replayed digests equal, commands equal, graph task/move state preserved), but
   no committed regression test exists.
3. **Missing required T3 agent-refusal parity test.** T3 requires a test that “an action the agent
   could not take is refused the same way”; the test named
   `test_possession_validator_refusals_writes_nothing_and_matches_agent_refusal`
   (`tests/integration/test_d59_participant.py:661-771`) only exercises player refusals and never
   runs the same invalid action as an agent turn to compare the typed reason code.

## Required remediation for this gate

- Make player-queue admission atomic across its `await` (e.g. reserve the per-agent/tick slot or
  duplicate/queue-capacity entry before awaiting validation, and roll back on failure/exception) so
  concurrent submissions deterministically return `pending_conflict` / `duplicate_pending` /
  `deferred` instead of both being accepted. Ensure every drained `PlayerTurn` produces exactly one
  entry in `TickReport.player_outcomes`; never silently discard an accepted turn at
  `tick_engine.py:436-437`. Add a regression test using concurrent `submit_player_action` (and
  duplicate dialogue) calls that pins the typed rejection and single tick outcome.
- Add an integration test that saves a session containing a possession tick and rewinds, asserting
  replay digest equality, identical commands, and identical graph effect (T3 replay).
- Add a real player-vs-agent refusal parity test (run the same invalid action through a normal
  agent turn and through possession, or otherwise genuinely exercise both paths) and keep the
  rejection writes-nothing assertions.
- Re-run unit/contract/e2e, integration/concurrency, ruff, format, strict mypy, `make audit` and
  `check-role-scope.sh`, and record D59-R2 evidence in `AUDIT_ANSWERS.md` before requesting the
  next audit. (The auditor did not edit source/tests; this FAIL is not ready for merge.)
