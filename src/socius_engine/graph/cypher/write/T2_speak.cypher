// T2 speak — dialogue Event + PARTICIPATED_IN for speaker, listeners and co-located witnesses
// (A §1.6; D35-T2). Witnesses are snapshotted deterministically at commit from agents sharing
// the speaker's location valid at $tick; no retroactive or duplicate edges are written.
MATCH (a:Entity:Agent {key: $agent_key})
SET a.version = a.version + 1
WITH a
WHERE a.version = $expected_version + 1
MERGE (e:Entity:Event {key: 'e_' + $turn_id + ':speak:' + $idx})
ON CREATE SET e.id = $event_id, e.label = 'Event', e.visibility = $visibility,
  e.owner_id = $owner_id, e.kind = 'dialogue', e.tick = $tick,
  e.summary = $summary, e.actor_key = $agent_key, e.location_key = $location_key,
  e.source = $source, e.dispatch_state = 'pending', e.version = 1
MERGE (a)-[p:PARTICIPATED_IN {role: 'actor'}]->(e)
ON CREATE SET p.valid_from_tick = $tick
FOREACH (target_key IN $targets |
  MERGE (t:Entity:Agent {key: target_key})
  MERGE (t)-[l:PARTICIPATED_IN {role: 'listener'}]->(e))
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
  AND $private = false
  AND w.key <> $agent_key
  AND NOT w.key IN coalesce($targets, [])
  AND coalesce(wloc.valid_from_tick, 0) <= $tick
  AND (wloc.valid_to_tick IS NULL OR wloc.valid_to_tick > $tick)
WITH a, e, collect(DISTINCT w) AS all_witnesses
WITH a, e, [w IN all_witnesses WHERE w IS NOT NULL] AS witnesses
FOREACH (w IN witnesses |
  MERGE (w)-[:PARTICIPATED_IN {role: 'witness'}]->(e))
SET a.updated_tick = $tick
RETURN a.version AS version;
