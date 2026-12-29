// T31 decline partnership — D99-D3: decline a pending courtship proposal. A decline is a normal
// committed outcome (no E_* refusal, no PARTNER edge). Only actor liveness and an open proposal
// from the target within the window are required; the actor's current location is optional.
MATCH (a:Entity:Agent {key: $agent_key})
MATCH (b:Entity:Agent {key: $target_key})
WHERE b.key <> a.key
SET a.version = a.version + 1
WITH a, b
WHERE a.version = $expected_version + 1

CALL {
  WITH a
  OPTIONAL MATCH (a)-[al:LOCATED_IN]->(cand:Location)
  WHERE coalesce(al.valid_from_tick, 0) <= $tick
    AND (al.valid_to_tick IS NULL OR al.valid_to_tick > $tick)
  WITH cand ORDER BY cand.key ASC LIMIT 1
  RETURN cand AS loc
}

WITH a, b, loc,
     EXISTS {
       MATCH (prop:Entity:Event)
       WHERE prop.kind = 'courtship'
         AND prop.actor_key = $target_key
         AND prop.target_key = $agent_key
         AND prop.tick <= $tick
         AND prop.tick >= $tick - $courtship_window_ticks
         AND NOT EXISTS {
           MATCH (later:Entity:Event)
           WHERE later.kind IN ['partnership', 'courtship_declined']
             AND later.key <> prop.key
             AND later.tick >= prop.tick
             AND (
               (later.actor_key = $agent_key AND later.target_key = $target_key)
               OR (later.actor_key = $target_key AND later.target_key = $agent_key)
             )
         }
     } AS has_proposal

WITH a, b, loc,
     CASE
       WHEN coalesce(a.status, 'alive') <> 'alive' OR a.died_tick IS NOT NULL
         OR coalesce(b.status, 'alive') <> 'alive' OR b.died_tick IS NOT NULL
         THEN 'E_AGENT_DEAD'
       WHEN NOT has_proposal THEN 'E_NO_PROPOSAL'
       ELSE 'OK'
     END AS status

WITH a, b, loc, status, 'e_' + $turn_id + ':decline' AS event_key
FOREACH (_ IN CASE WHEN status = 'OK' THEN [1] ELSE [] END |
  MERGE (e:Entity:Event {key: event_key})
  ON CREATE SET e.id = $event_id, e.label = 'Event', e.visibility = 'PUBLIC',
    e.kind = 'courtship_declined', e.tick = $tick, e.summary = $summary,
    e.actor_key = $agent_key, e.target_key = $target_key,
    e.location_key = CASE WHEN loc IS NULL THEN null ELSE loc.key END,
    e.source = $source, e.dispatch_state = 'pending', e.version = 1
  MERGE (a)-[:PARTICIPATED_IN {role: 'actor'}]->(e)
  MERGE (b)-[:PARTICIPATED_IN {role: 'target'}]->(e)
  FOREACH (_ IN CASE WHEN loc IS NULL THEN [] ELSE [1] END |
    MERGE (e)-[:OCCURRED_AT]->(loc)
  )
  SET a.updated_tick = $tick
)

WITH a, b, loc, status, event_key
OPTIONAL MATCH (e:Entity:Event {key: event_key})
WITH a, b, loc, status, e
OPTIONAL MATCH (w:Entity:Agent)-[wloc:LOCATED_IN]->(loc)
WHERE status = 'OK' AND e IS NOT NULL AND loc IS NOT NULL
  AND w.key <> $agent_key AND w.key <> $target_key
  AND coalesce(w.status, 'alive') = 'alive' AND w.died_tick IS NULL
  AND coalesce(wloc.valid_from_tick, 0) <= $tick
  AND (wloc.valid_to_tick IS NULL OR wloc.valid_to_tick > $tick)
WITH a, status, e, collect(DISTINCT w) AS ws
FOREACH (w IN [x IN ws WHERE x IS NOT NULL] |
  MERGE (w)-[:PARTICIPATED_IN {role: 'witness'}]->(e)
)
RETURN a.version AS version, status AS status;
