# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D59
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d59
Branch: chore/d59
Branch base: f216277 (D59 merge d0a4224 + merge record f216277)
Cleanup commit: 73027d98c3f9e4d24e8e0c27754f052cdbb95f6b
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D59** (after the Round-125 feature PASS at `f6876ca` after Round-124
FAIL remediation, implementation `aab4312` + mock re-stamp `fc642f7`, branch tip `ce5b83d`, merge
`d0a4224`). Worktree `.worktrees/chore-d59`, branch `chore/d59`, based on current `main` (`f216277`,
which carries the D59 merge record and opens cleanup-D59). `bash automation/workflow/gate-root.sh
--status` reports `Gate: D59`, `Lifecycle: cleanup`, `Branch: chore/d59`,
`Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d59`, `Contains main: yes`;
`git merge main` reports `Already up to date.`

The merged D59 diff (`d0a4224^1..d0a4224`, feature audited Round-125 PASS at `f6876ca`) implements
participant mode:

- T1/D1 `Player` identity/authority: `Player` bound-client record (`api/binding.py`),
  deterministic `player_key_for` (`domain/ontology.py`), never an `:Entity:Agent`; human speaker
  uses the minimal `:Entity:Player` node in `T23_player_speak.cypher`.
- T2/D2 talk: `submit_player_message` queues a validated dialogue `:Event` committed at the next
  tick boundary through the normal validator -> gatekeeper -> Writer path, public witnesses by
  default, deterministic ids, digest-covered command and replay.
- T3/D3 possession: `submit_player_action` validates the ordinary action union through the full
  validator chain, atomic admission reservations across the await, distinct `player` namespace /
  `player-worker` lease owner, replaces the bound agent's S1 turn, typed receipts, one outcome per
  drained turn, refusal parity and replay.
- T4/D4 private speech: `Visibility.PRIVATE` + `owner_id` listener, no witness edges,
  listener-only stimulus, third-party retrieval exclusion, authoritative trace disclosure.
- T5/D5 spectator + evidence: unbound read-only `TraceView`; identical manifest pair
  (`ab-d59-manifests`, `mock_restamp`) and mock summary re-stamp moving only `commit`/`wall_s`;
  new D59 unit/integration tests and `docs/engineering/API.md`.

## Clarification / architect decisions

The cleaner attempted the required blocking approval-queue request before any source or test edit:

```bash
node automation/workflow/approvals.mjs request --role cleaner --gate cleanup-D59 --id C-1 \
  --blocking --question "Cleanup-D59 source candidates: ... Approve delete/refactor/keep/defer for any
  of these?" --options "defer,delete,refactor,keep" --default "defer"
```

The sandbox denied the write to `.runtime/approvals/cleanup-D59.jsonl` (`EPERM`, the same constraint
recorded for cleanup-D37/D47/D53..D58):

```text
Error: EPERM: operation not permitted, open
  '/Users/marcinnisio/Repos/socius-engine/.runtime/approvals/cleanup-D59.jsonl'
```

`node automation/workflow/approvals.mjs pending --gate cleanup-D59` reports no pending approvals for
D59. **No answer is recorded**, so per cleaner policy **no source, test, benchmark or harness
deletion/refactor was applied**. Every new candidate stays `candidate` in `TECH_DEBT.md`.

| Candidate | Question intended for the architect | Decision | Rationale |
|---|---|---|---|
| TD-124 `domain/decision.py:380`, `API.md:486-489` | remove/keep/defer: unused `PlayerReceiptStatus` `"duplicate"` literal + API status-list mismatch | **candidate — not removed** | Public exported literal and docs alignment need an explicit API decision. |
| TD-125 `api/engine.py:434-485` | refactor/keep/defer: `_player_binding` duplicates `binding._validate_ids` client-id rules | **candidate — not refactored** | Shared predicate must preserve receipt-vs-exception split; source refactor needs approval. |
| TD-126 `api/engine.py:487-621,623-819` | refactor/keep/defer: talk/action admission duplication | **candidate — not consolidated** | Shared helper must preserve distinct duplicate/conflict rules; source refactor needs approval. |
| TD-127 `api/engine.py:654-701`, `tick_engine.py:1077-1102` | refactor/keep/defer: duplicate `ValidationError` mapping + private-`SPEAK_TO` guard at submission and boundary | **candidate — not consolidated** | Source refactor needs approval; boundary copy is defense-in-depth. |
| TD-128 `api/engine.py:1075-1088` | delete/keep/defer: redundant `_tick_in_flight`/`_in_flight_tick` reset in `except` before `finally` | **candidate — not removed** | Source deletion needs approval. |
| TD-129 `tick_engine.py:853-864` | refactor/keep/defer: `_player_location` duplicates `_active_edge`/`_location_of` | **candidate — not consolidated** | Source refactor needs approval; malformed-props behaviour differs. |
| TD-130 `tick_engine.py:1004-1012` | simplify/keep/defer: unused `replay` parameter on `_run_player_action_turn` | **candidate — not changed** | Private helper signature change needs approval. |
| TD-131 `tick_engine.py:883` | fix/keep/defer: `"dialogue dialogue"` docstring typo | **candidate — not changed** | A `src/` docstring edit is not benchmark-neutral; defer with other comment fixes. |
| TD-132 `api/engine.py:346-352,1049-1059` | persist/keep/defer: pending player input not crash-durable (audit A10 #1) | **candidate — not changed** | Durability/restart semantics are behavioural/API gate work. |
| TD-133 `api/engine.py:487-819`, `tick_engine.py:432-461,878-1002,1004-1172` | keep/change/defer: two-phase receipt shape (audit A10 #3) | **candidate — not changed** | Documented API semantics; future API/code-gate decision. |
| TD-134 `T23_player_speak.cypher:7-10`, `domain/ontology.py:98-112` | enrich/keep/defer: minimal `:Entity:Player` metadata (audit A10 #2) | **candidate — not changed** | Presence/contact metadata is future feature work, not cleanup. |

TD-060 was extended in place to record the fifth `_player_gatekeeper` helper; TD-120 cross-references
TD-132 for the same in-memory durability limitation. All prior decisions for existing candidates
stand; D59 did not provide new approval to change them.

## Removed / changed

- `docs/engineering/TECH_DEBT.md`: added TD-124..TD-134 (`candidate` rows); updated TD-060 to five
  near-identical `_*_gatekeeper` helpers and refreshed D59-shifted line references for TD-005,
  TD-011, TD-030, TD-033, TD-035, TD-040, TD-045, TD-046, TD-047, TD-048, TD-051, TD-052, TD-054,
  TD-056, TD-057, TD-059, TD-060, TD-061, TD-062, TD-063, TD-072, TD-074, TD-077, TD-079, TD-081,
  TD-083, TD-090, TD-092, TD-093, TD-094, TD-095, TD-103, TD-106, TD-107, TD-110, TD-112, TD-117,
  TD-120, TD-121 and TD-122; appended the cleanup-D59 review section.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the cleanup-D58 handoff with this cleanup-D59
  review and READY evidence.
- **No source, test, benchmark, harness, generated artefact, scenario fixture, thesis/DOCX, contract
  (`TASKS.md`, `BACKLOG.md`), `README.md`, `API.md` or audit file changed.** The cleanup delta is
  register/evidence-only.

## Why safe

The cleanup delta is documentation-only: it changes no Python statement, runtime behaviour, test
expectation, schema, public API, dependency, Cypher query, scenario fixture or benchmark artefact.
`tools/audit_repo.py` reports both bench rows at
`INFO bench stamped aab43129f86d1ddb3245a68e1d5d9b39b9b8ffcd; only docs/artefacts changed since`
(mock stamp stays valid; no re-stamp or waiver). TD-124..TD-134 are recorded without touching code;
the D59 tests continue to pin Player identity/binding, public/private talk, possession through the
validator/gatekeeper/Writer path, atomic admission, refusal parity, replay, session bundle
`player_turns`, spectator read-only access and default digest compatibility.
`docs/engineering/TASKS.md`, `BACKLOG.md`, `AUDIT_ANSWERS.md` and `AUDIT_REPORT.md` were not edited
by the cleaner.

## Tests / audit

Run in `.worktrees/chore-d59` on the cleanup tree. `.venv/bin` provides Python 3.11, ruff and mypy.

| Command | Output |
|---|---|
| `bash automation/workflow/gate-root.sh --status` | `Gate: D59`, `Lifecycle: cleanup`, `Branch: chore/d59`, worktree matches, `Contains main: yes` |
| `git merge main` | `Already up to date.` (`rc=0`) |
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `269 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/chore-d59-mypy .venv/bin/mypy --strict src/socius_engine` | `Success: no issues found in 96 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` | `1334 passed in 12.13s` (`rc=0`) |
| `make audit` (`tools/audit_repo.py`) | `audit: 0 fail, 1 warn, 9 info` (`rc=0`); WARN is the documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO bench stamped aab43129f86d1ddb3245a68e1d5d9b39b9b8ffcd; only docs/artefacts changed since ...` |
| `git diff --check` | clean (`rc=0`) |

Environment notes: `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY` is used because the sandbox/dev
environment exports provider keys and `tests/unit/test_provider_keys.py::test_settings_defaults_to_no_key`
otherwise fails only on that env artefact. `vulture`, `deptry` and `pip-audit` are not installed in
`.venv` and the sandbox blocks pypi (same as cleanup-D53..D58), so they were not run; `rg` plus AST
unused-import/local/new-symbol inspection found no dead imports, unused new helpers or unused test
locals in D59. No Python statement changed relative to the audited D59 tree, so integration and
concurrency were not re-run; the Round-125 feature audit ran the same tree's integration+concurrency
suite green (`197 passed`) and CI remains verifier.

## Remaining candidates

- New in cleanup-D59: TD-124 unused `PlayerReceiptStatus` `"duplicate"` literal + API status-list
  mismatch; TD-125 `_player_binding` duplicates `binding._validate_ids`; TD-126 talk/action admission
  duplication; TD-127 duplicate schema-error mapping + private-`SPEAK_TO` guard; TD-128 redundant
  in-flight flag reset; TD-129 `_player_location` duplication; TD-130 unused `replay` parameter;
  TD-131 `"dialogue dialogue"` docstring typo; TD-132 pending player input not crash-durable (audit
  A10 #1); TD-133 two-phase receipt shape (audit A10 #3); TD-134 minimal `:Entity:Player` metadata
  (audit A10 #2) — all `candidate`, queue write denied `EPERM`.
- Existing candidates unchanged: TD-008, TD-010, TD-014, TD-015, TD-022, TD-030, TD-031, TD-032,
  TD-033, TD-034, TD-036, TD-037, TD-038, TD-040, TD-041, TD-042, TD-043, TD-044, TD-045, TD-046,
  TD-047, TD-048, TD-049, TD-050, TD-051, TD-052, TD-053, TD-054, TD-056, TD-057, TD-058, TD-059,
  TD-060, TD-061, TD-062, TD-063, TD-064, TD-065, TD-066, TD-067, TD-068, TD-069, TD-070, TD-071,
  TD-072, TD-073, TD-074, TD-075, TD-076, TD-077, TD-078, TD-079, TD-080, TD-081, TD-082, TD-083,
  TD-084, TD-085, TD-086, TD-087, TD-088, TD-089, TD-090, TD-091, TD-092, TD-093, TD-094, TD-095,
  TD-096, TD-097, TD-098, TD-099, TD-100, TD-101, TD-102, TD-103, TD-104, TD-105, TD-106, TD-107,
  TD-108, TD-109, TD-110, TD-111, TD-112, TD-113, TD-114, TD-115, TD-116, TD-117, TD-118, TD-119,
  TD-120, TD-121, TD-122, TD-123.
- TD-010 remains the documented DOCX checkout-mtime check-design WARN (not a repo finding).

## Handoff

CLEANUP READY — commit 73027d98c3f9e4d24e8e0c27754f052cdbb95f6b (evidence SHA recorded in the follow-up commit); audit against TECH_DEBT.md and CLEANUP_ANSWERS.md.
