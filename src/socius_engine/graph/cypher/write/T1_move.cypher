// T1 move — close the open LOCATED_IN, open the new one, emit a movement Event (A §1.6).
// Optimistic CAS: increment version first, then verify it equals expected+1 (Neo4j re-reads the
// property under the write lock, so the WHERE is evaluated on the post-increment value).
MATCH (a:Entity:Agent {key: $agent_key})
SET a.version = a.version + 1
WITH a
WHERE a.version = $expected_version + 1
MATCH (a)-[old:LOCATED_IN]->(:Location) WHERE old.valid_to_tick IS NULL
SET old.valid_to_tick = $tick, old.version = old.version + 1, a.updated_tick = $tick
WITH a
MATCH (l:Entity:Location {key: $to_key})
MERGE (a)-[r:LOCATED_IN]->(l)
ON CREATE SET r.since_tick = $tick, r.valid_from_tick = $tick, r.version = 1
ON MATCH SET r.version = r.version + 1
SET r.valid_to_tick = NULL, r.source = $source, r.confidence = $confidence
MERGE (e:Entity:Event {key: 'e_' + $turn_id + ':move'})
ON CREATE SET e.id = $event_id, e.label = 'Event', e.visibility = 'PUBLIC', e.kind = 'movement', e.tick = $tick,
  e.summary = $summary, e.actor_key = $agent_key, e.location_key = $to_key,
  e.source = $source, e.dispatch_state = 'pending', e.version = 1
MERGE (e)-[:OCCURRED_AT]->(l)
MERGE (a)-[p:PARTICIPATED_IN {role: 'actor'}]->(e)
RETURN a.version AS version;
