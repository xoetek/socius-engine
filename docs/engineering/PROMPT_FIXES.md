# Prompt / context correctness — proposed changes

Evidence source: the 99-tick `traces/demo-42/trace.jsonl` run and the reconstructed prompt for Kael at tick 99. These are the concrete defects behind the repair rate, the time confabulation and the speech loop.

Priority: **P0** = correctness/grounding, **P1** = behaviour, **P2** = observability. Each task needs a test that fails if the change is reverted.

---

## P0-1. Send the decision contract in `json_object` mode

**Problem.** `TurnRunner` calls `generate(json_schema=AgentDecision.model_json_schema())`, but the negotiated mode is `json_object`. `InferenceClient._payload` then sends only `response_format={"type":"json_object"}`; the schema never reaches DeepSeek. The system prompt merely says “zgodnym ze schematem AgentDecision”. Result: 49 × `E_UNKNOWN_ACTION` and missing/extra fields in 99 ticks.

**Change.**

- In `json_object` mode, put a **compact contract** into the prompt, e.g.:

  ```
  SCHEMA (must match exactly):
  {"schema_version":"1.0","decision_id":"uuid","session_id":str,"tick_id":int,
   "agent_id":str,"context_id":"uuid","action":{...},"rationale":str, ...}
  ACTION TYPES: MOVE_TO | SPEAK_TO | INTERACT_WITH | BEGIN_TASK | COMPLETE_TASK | WAIT
  REQUIRED: action (object with "type"), rationale (<=600 chars)
  ```
  plus **one valid example** (a `WAIT` or `SPEAK_TO` decision).
- Keep the schema as the API `response_format` for providers that support `json_schema`; do not send `json_schema` to DeepSeek.
- The prompt must contain the word `json` (DeepSeek requirement) — keep it in the schema block.

**Tests.**
- `test_json_object_prompt_contains_contract`: the rendered system/user message contains `action`, every action name, and `rationale`.
- Mock provider that only supports `json_object`; assert the request has no `json_schema` and the prompt contains the contract.
- Real pilot: schema-error rate < 5 % over 20 ticks (currently ~79 % of turns need repair).

## P0-2. Context truncation must keep the **newest** events

**Problem.** At tick 99, Kael’s prompt still contains events from ticks 12–62 and has dropped Barris’s partial-payment lines at 71/83/95. The model repeats the ultimatum because it cannot see the concession. Events are appended in storage/key order and the budget then drops the tail.

**Change.**

- Select events explicitly, newest first (`ORDER BY e.tick DESC, e.key`), and reserve the latest **N=8** before any other event.
- In `ContextBuilder`, truncate the oldest first; never drop an event newer than one that is kept.
- Expose `events_kept`, `events_dropped`, `truncated` on `BuiltContext` and in `AgentTurnReport`/trace.

**Tests.**
- At tick 99, the prompt contains the latest event (tick 98/95) and does not contain tick-12 events when the budget is tight.
- Property test: for any budget, the minimum tick among kept events is ≥ the minimum tick among dropped events.
- `prompt_hash` changes when a new event is added; no silent staleness.

## P0-3. Fix the scripted scenario’s time contradiction

**Problem.** `scripted.py` fires “Termin spłaty długu mija” at tick 20, while `t_seed_debt.due_tick = 60`. The model then invents “koniec tygodnia” with no calendar.

**Change.**

- Either move the event to tick 60 (and keep `due_tick=60`), or change the event text to “Zbliża się termin spłaty długu” at tick 20.
- Add a scenario-consistency test: every scripted event that mentions a deadline must match the corresponding task’s `due_tick` (or be explicitly `soft`).

## P0-4. Add an explicit time model (or forbid calendar words)

**Problem.** The state has ticks only; the prompt has `due_tick=60` but no day/hour. “Tydzień” is invented, and the run is 99 ticks ≈ 4 days at the plan’s 24 ticks/day.

**Change (choose one):**

1. **Minimal:** render `due_in_ticks = due_tick - tick` and add a system rule: “Używaj wyłącznie ticków i wartości due_tick; nie wymyślaj dni, tygodni ani godzin.”
2. **Full:** add `calendar: {ticks_per_day, days_per_week}` to the scenario/`_WorldState`, render `CZAS day=… hour=… (t=…)`, and align `due_tick` with it.

**Tests.** Prompt contains `due_in_ticks`; a response mentioning “tydzień” when the calendar is absent is not grounded (assert by prompt rule + a scripted model check). If the calendar is enabled, `due_tick=60` renders as the configured week/day.

## P1-5. Break the speech loop

**Problem.** Kael speaks every tick from 58–99 (40 speeches), Barris answers twice; there is no cooldown and no requirement to react to the latest utterance.

**Change.**

- Prompt: include the agent’s **last own utterance** and the **latest utterance addressed to it**, plus “nie powtarzaj ostatniej wypowiedzi; odnieś się do najnowszej wypowiedzi rozmówcy”.
- Activation: after a `SPEAK_TO`, set `next_think_tick = tick + cooldown` (e.g. 2–3) unless a new event targets the agent or the interlocutor replies.
- Validator (policy): reject an exact duplicate dialogue by the same agent within the last 5 ticks, with a repair hint.

**Tests.** Unit: duplicate dialogue → `E_REPEATED_DIALOGUE`; integration: 20-tick conversation has no exact repeats and both sides speak; activation test: cooldown defers the speaker unless addressed.

## P1-6. Make task closure possible

**Problem.** No turn ever issues `COMPLETE_TASK`; Barris’s “three coins” is only dialogue. `gold` is on the agent, but there is no transfer action, so the debt cannot be resolved; the scenario loops by design.

**Change (decide and document):**

- **Option A (recommended):** add a minimal `TRANSFER` action (`from_agent`, `to_agent`, `amount`), a static template that atomically debits/credits and emits an event, and validator rules (`amount > 0`, `amount <= from.gold`, both agents visible). `COMPLETE_TASK` becomes possible when the amount is paid.
- **Option B:** declare economic transfer out of scope; add a prompt rule “nie obiecuj zapłaty; dostępne są tylko akcje X” and change the scenario so the debt is resolved by a task status, not money.

**Tests.** A: transfer 3 coins → balances and ledger event; overdraft rejected; debt task completes after payment; replay deterministic. B: no payment language in generated dialogue for N ticks.

## P2-7. Trace the prompt facts

Record per turn in `AgentTurnReport`/trace:

- `structured_mode`, `prompt_hash`, `context_tokens`, `context_truncated`, `events_kept`/`events_dropped`;
- `inference_attempts` (the client’s 3 attempts) separately from repair `attempts`;
- the last transport error class for degraded turns (currently only “failed after 3 attempts”).

**Tests.** JSONL schema snapshot; a degraded turn exposes the cause; `prompt_hash` matches a rebuilt prompt.

---

## Evaluation (must be shown before/after)

Run the same 40–99 tick scenario with mock and DeepSeek and report:

| Metric | Current (99 ticks) | Target |
|---|---|---|
| Turns needing repair | 44/62 (~71 %) | < 10 % |
| `E_UNKNOWN_ACTION` | 49 | 0 |
| Exact repeated dialogue (same agent, ≤5 ticks) | many (Kael 72–99) | 0 |
| Latest event present in prompt at t=99 | no (stops at 62) | yes |
| Task completion (`COMPLETE_TASK`) | 0 | ≥1 (debt/herbs) |
| Context tokens | mean 978, max 1200 | ≤1200, truncation recorded |

Commit order: P0-1 + P0-2 first (they change behaviour most), then P0-3/P0-4, then P1-5/P1-6. Rebuild the DOCX only if ch. 4.5/4.7 text changes.


---

## Round 29 verification (commits `66bdf7d`…`bfd2d0e`)

P0-1, P0-3, P0-4, P1-5 (cooldown/duplicate gate), P1-6 (option B) and P2-7 are implemented and tested; 210 unit/44 integration/6 concurrency pass, audit 0 fail.

**P0-2 is not done.** `ContextBuilder` replaces the `ZDARZENIA` section with the `events` argument, and `TurnRunner.prepare()` never passes it. Every turn in the 30-tick run has `events_kept=0`, so agents see **no** prior dialogue or event text. The recency test passes only because it supplies events directly. Fix: merge `:Event` nodes from the graph slice with adapter events, sort `(-tick, key)`, pass them from the tick pipeline, and add a turn-level test that a committed dialogue is present in the next prompt.

**Update:** done in `4386cac`; `ContextBuilder` merges slice events with `repository.recent_events()`, dedupes by key, sorts newest first, and the integration test `test_committed_dialogue_reaches_the_next_turn` asserts `events_kept > 0` plus the exact spoken line. Re-run the 30-tick provider test after regenerating benchmark artefacts.
