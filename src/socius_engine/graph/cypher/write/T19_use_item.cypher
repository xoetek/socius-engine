// T19 use_item — observable bounded effect (D48-T2/E4): last_used_tick/last_used_by + one Event.
// Precondition: actor is co-located with the item (owned/carried or placed at actor's location).
MATCH (i:Entity:Item {key: $item_key})
MATCH (a:Entity:Agent {key: $agent_key})
SET i.version = i.version + 1
WITH i, a
WHERE i.version = $expected_version + 1
OPTIONAL MATCH (a)-[al:LOCATED_IN]->(loc:Location)
  WHERE al.valid_to_tick IS NULL
WITH i, a, loc,
     CASE WHEN loc IS NOT NULL AND (
       EXISTS { MATCH (a)-[o:OWNS]->(i) WHERE o.valid_to_tick IS NULL }
       OR (NOT EXISTS { MATCH (:Agent)-[oa:OWNS]->(i) WHERE oa.valid_to_tick IS NULL }
           AND EXISTS { MATCH (i)-[il:LOCATED_IN]->(loc) WHERE il.valid_to_tick IS NULL })
     ) THEN true ELSE false END AS ok
FOREACH (_ IN CASE WHEN ok THEN [1] ELSE [] END |
  SET i.last_used_tick = $tick, i.last_used_by = $agent_key, i.updated_tick = $tick
  MERGE (e:Entity:Event {key: 'e_' + $turn_id + ':use:' + $item_key})
  ON CREATE SET e.id = $event_id, e.label = 'Event', e.visibility = 'PUBLIC',
    e.kind = 'observation', e.tick = $tick, e.summary = $summary, e.actor_key = $agent_key,
    e.source = $source, e.dispatch_state = 'pending', e.version = 1
  MERGE (a)-[:PARTICIPATED_IN {role: 'actor'}]->(e)
  MERGE (e)-[:OCCURRED_AT]->(loc)
)
WITH i, a, loc, ok, 'e_' + $turn_id + ':use:' + $item_key AS event_key
OPTIONAL MATCH (e:Entity:Event {key: event_key})
WITH i, a, loc, ok, e
OPTIONAL MATCH (w:Entity:Agent)-[wloc:LOCATED_IN]->(loc)
WHERE ok AND e IS NOT NULL AND w.key <> $agent_key AND wloc.valid_to_tick IS NULL
WITH i, ok, e, collect(DISTINCT w) AS ws
FOREACH (w IN [x IN ws WHERE x IS NOT NULL] |
  MERGE (w)-[:PARTICIPATED_IN {role: 'witness'}]->(e))
RETURN i.version AS version, ok AS ok;
