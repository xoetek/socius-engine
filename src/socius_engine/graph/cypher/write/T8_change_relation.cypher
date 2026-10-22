// T8 change_relation — trust/affinity delta merge; deltas commute, no lost update (B §4.5).
MATCH (a:Entity:Agent {key: $agent_key})
MATCH (b:Entity:Agent {key: $target_key})
MERGE (a)-[r:KNOWS]->(b)
  ON CREATE SET r.since_tick = $tick, r.valid_from_tick = $tick, r.trust = 0.0, r.affinity = 0.5, r.version = 0
WITH r, $tick AS tick, $trust_delta AS td, $affinity_delta AS ad,
     coalesce(r.trust, 0.0) AS cur_trust, coalesce(r.affinity, 0.5) AS cur_aff
SET r.trust = CASE WHEN cur_trust + td > 1.0 THEN 1.0 WHEN cur_trust + td < -1.0 THEN -1.0 ELSE cur_trust + td END,
    r.affinity = CASE WHEN cur_aff + ad > 1.0 THEN 1.0 WHEN cur_aff + ad < 0.0 THEN 0.0 ELSE cur_aff + ad END,
    r.last_interaction_tick = tick, r.valid_to_tick = NULL, r.version = coalesce(r.version, 0) + 1
RETURN r.version AS version;
