// L4 — persist the think clock so activation signals are real (M6-T1).
// Without this, last_think_tick never advances and anti-starvation saturates the budget.
MATCH (a:Entity:Agent {key: $agent_key})
SET a.last_think_tick = $tick,
    a.next_think_tick = $tick + $think_every,
    a.updated_tick = $tick
RETURN a.last_think_tick AS last_think_tick;
