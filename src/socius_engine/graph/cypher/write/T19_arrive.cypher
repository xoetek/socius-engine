// T19 arrive — D49-K4 engine arrival step: close any open LOCATED_IN and open a NEW stay edge
// at the destination (D91-D4: a return trip must not reopen an earlier closed stay), clear the
// journey properties, emit the deterministic arrival movement Event (key
// e_move:<agent>:<tick>:arrive) at the destination and add co-located witnesses. Agent version
// CAS guards replay/staleness.
MATCH (a:Entity:Agent {key: $agent_key})
SET a.version = a.version + 1
WITH a
WHERE a.version = $expected_version + 1
MATCH (dest:Entity:Location {key: $to_key})
OPTIONAL MATCH (a)-[old:LOCATED_IN]->(:Location) WHERE old.valid_to_tick IS NULL
WITH a, dest, collect(old) AS olds
FOREACH (o IN olds |
  SET o.valid_to_tick = $tick, o.version = coalesce(o.version, 1) + 1, o.updated_tick = $tick
)
CREATE (a)-[r:LOCATED_IN]->(dest)
SET r.since_tick = $tick, r.valid_from_tick = $tick, r.version = 1,
    r.valid_to_tick = NULL, r.source = 'system', r.confidence = 1.0
SET a.moving_to = NULL, a.moving_from = NULL, a.arrival_tick = NULL,
    a.travel_ticks = NULL, a.moving_path = NULL, a.updated_tick = $tick
MERGE (e:Entity:Event {key: $arrive_event_key})
ON CREATE SET e.id = $event_id, e.label = 'Event', e.visibility = 'PUBLIC', e.kind = 'movement',
  e.tick = $tick, e.summary = $summary, e.actor_key = $agent_key, e.location_key = $to_key,
  e.source = $source, e.dispatch_state = 'pending', e.version = 1
MERGE (a)-[p:PARTICIPATED_IN {role: 'actor'}]->(e)
ON CREATE SET p.valid_from_tick = $tick
MERGE (e)-[:OCCURRED_AT]->(dest)
WITH a, e, dest
OPTIONAL MATCH (w:Entity:Agent)-[wloc:LOCATED_IN]->(dest)
WHERE w.key <> $agent_key AND wloc.valid_to_tick IS NULL
WITH a, e, collect(DISTINCT w) AS ws
FOREACH (w IN [x IN ws WHERE x IS NOT NULL] |
  MERGE (w)-[:PARTICIPATED_IN {role: 'witness'}]->(e))
RETURN a.version AS version;
