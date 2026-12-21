// T18 move — D49-K3 departure: close the open LOCATED_IN, record the deterministic journey
// state on the Agent (with moving_path) and emit one PUBLIC movement Event at the origin.
// Optimistic CAS: increment version first, then verify it equals expected+1.
MATCH (a:Entity:Agent {key: $agent_key})
SET a.version = a.version + 1
WITH a
WHERE a.version = $expected_version + 1
MATCH (a)-[old:LOCATED_IN]->(origin:Location) WHERE old.valid_to_tick IS NULL
SET old.valid_to_tick = $tick, old.version = coalesce(old.version, 1) + 1, old.updated_tick = $tick
WITH a, origin
MATCH (dest:Entity:Location {key: $to_key})
SET a.moving_to = $to_key,
    a.moving_from = origin.key,
    a.arrival_tick = $tick + $travel_ticks,
    a.travel_ticks = $travel_ticks,
    a.moving_path = $path,
    a.updated_tick = $tick
MERGE (e:Entity:Event {key: 'e_' + $turn_id + ':move'})
ON CREATE SET e.id = $event_id, e.label = 'Event', e.visibility = 'PUBLIC', e.kind = 'movement',
  e.tick = $tick, e.summary = $summary, e.actor_key = $agent_key, e.location_key = origin.key,
  e.source = $source, e.dispatch_state = 'pending', e.version = 1
MERGE (a)-[p:PARTICIPATED_IN {role: 'actor'}]->(e)
ON CREATE SET p.valid_from_tick = $tick
MERGE (e)-[:OCCURRED_AT]->(origin)
WITH a, e, origin
OPTIONAL MATCH (w:Entity:Agent)-[wloc:LOCATED_IN]->(origin)
WHERE w.key <> $agent_key AND wloc.valid_to_tick IS NULL
WITH a, e, collect(DISTINCT w) AS ws
FOREACH (w IN [x IN ws WHERE x IS NOT NULL] |
  MERGE (w)-[:PARTICIPATED_IN {role: 'witness'}]->(e))
RETURN a.version AS version;
