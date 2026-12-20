// T14 character_tick — deterministic mood/energy update (D39-T2, C3).
// Updates only the agent's character fields under the optimistic version guard; writes no
// Event, no Fact and does not touch traits.
MATCH (a:Entity:Agent {key: $agent_key})
SET a.version = a.version + 1
WITH a
WHERE a.version = $expected_version + 1
SET a.mood = $mood, a.energy = $energy, a.mood_delta = $mood_delta, a.updated_tick = $tick
RETURN a.version AS version;
