// T14 character_tick — deterministic mood/energy/needs update (D39-T2, C3; D45 N2).
// Updates only the agent's character fields under the optimistic version guard; writes no
// Event, no Fact and does not touch traits. Missing social/purpose default to 0.5.
MATCH (a:Entity:Agent {key: $agent_key})
SET a.version = a.version + 1
WITH a
WHERE a.version = $expected_version + 1
SET a.mood = $mood, a.energy = $energy, a.mood_delta = $mood_delta, a.updated_tick = $tick,
    a.social = coalesce($social, 0.5), a.purpose = coalesce($purpose, 0.5)
RETURN a.version AS version;
