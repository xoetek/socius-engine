// T24 relation_note — D91-D5.2 deterministic acquaintance delta note on the actor→target KNOWS
// edge (same semantics as T8_change_relation): trust clamps to [-1,1], affinity clamps to [0,1],
// version bumps on every apply, and the reason persists as last_reason. No expected_version guard
// and no Event: deltas commute, so there is no lost update by design.
MATCH (a:Entity:Agent {key: $agent_key})
MATCH (b:Entity:Agent {key: $target_key})
MERGE (a)-[r:KNOWS]->(b)
  ON CREATE SET r.since_tick = $tick, r.valid_from_tick = $tick, r.trust = 0.0, r.affinity = 0.5, r.version = 0
WITH r, $tick AS tick, $trust_delta AS td, $affinity_delta AS ad,
     coalesce(r.trust, 0.0) AS cur_trust, coalesce(r.affinity, 0.5) AS cur_aff
SET r.trust = CASE WHEN cur_trust + td > 1.0 THEN 1.0 WHEN cur_trust + td < -1.0 THEN -1.0 ELSE cur_trust + td END,
    r.affinity = CASE WHEN cur_aff + ad > 1.0 THEN 1.0 WHEN cur_aff + ad < 0.0 THEN 0.0 ELSE cur_aff + ad END,
    r.last_interaction_tick = tick, r.valid_to_tick = NULL, r.version = coalesce(r.version, 0) + 1,
    r.last_reason = $reason
RETURN r.version AS version;
