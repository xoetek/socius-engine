// T17 improv — improvised action Event only (D51 I2). Records a PUBLIC action event with the
// actor, location and co-located witnesses via the D35-T2 witness rule; writes only this Event
// and its participation/location edges. Agent version CAS mirrors T2.
MATCH (a:Entity:Agent {key: $agent_key})
SET a.version = a.version + 1
WITH a
WHERE a.version = $expected_version + 1
MERGE (e:Entity:Event {key: 'e_' + $turn_id + ':improv'})
ON CREATE SET e.id = $event_id, e.label = 'Event', e.visibility = 'PUBLIC', e.kind = 'action',
  e.tick = $tick, e.summary = $summary, e.actor_key = $agent_key, e.location_key = $location_key,
  e.source = $source, e.dispatch_state = 'pending', e.version = 1
MERGE (a)-[p:PARTICIPATED_IN {role: 'actor'}]->(e)
ON CREATE SET p.valid_from_tick = $tick
WITH a, e
OPTIONAL MATCH (a)-[sloc:LOCATED_IN]->(loc:Entity:Location)
WHERE coalesce(sloc.valid_from_tick, 0) <= $tick
  AND (sloc.valid_to_tick IS NULL OR sloc.valid_to_tick > $tick)
WITH a, e, loc
ORDER BY loc.key
LIMIT 1
FOREACH (_ IN CASE WHEN loc IS NULL THEN [] ELSE [1] END |
  MERGE (e)-[:OCCURRED_AT]->(loc))
WITH a, e, loc
OPTIONAL MATCH (w:Entity:Agent)-[wloc:LOCATED_IN]->(loc)
WHERE loc IS NOT NULL
  AND w.key <> $agent_key
  AND coalesce(wloc.valid_from_tick, 0) <= $tick
  AND (wloc.valid_to_tick IS NULL OR wloc.valid_to_tick > $tick)
WITH a, e, collect(DISTINCT w) AS all_witnesses
WITH a, e, [w IN all_witnesses WHERE w IS NOT NULL] AS witnesses
FOREACH (w IN witnesses |
  MERGE (w)-[:PARTICIPATED_IN {role: 'witness'}]->(e))
SET a.updated_tick = $tick
RETURN a.version AS version;
