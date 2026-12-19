// T13 knows_about — belief edge write only (D35-T1): (agent)-[:KNOWS_ABOUT]->(target).
// MERGE on the pair makes re-assertion idempotent (single edge, no version increment);
// learned_tick is refreshed to the current tick. No objective node is created here.
MATCH (a:Entity:Agent {key: $agent_key})
SET a.version = a.version + 1
WITH a
WHERE a.version = $expected_version + 1
MATCH (t:Entity {key: $target_key})
MERGE (a)-[r:KNOWS_ABOUT]->(t)
ON CREATE SET r.learned_tick = $tick, r.source = $source, r.confidence = $confidence,
  r.stance = $stance, r.valid_from_tick = $tick, r.version = 1
ON MATCH SET r.learned_tick = $tick, r.source = $source, r.confidence = $confidence,
  r.stance = $stance, r.version = 1
SET a.updated_tick = $tick
RETURN a.version AS version;
