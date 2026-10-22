// T9 idle / reflect — Event only (A §1.6).
MATCH (a:Entity:Agent {key: $agent_key})
SET a.version = a.version + 1
WITH a
WHERE a.version = $expected_version + 1
MERGE (e:Entity:Event {key: 'e_' + $turn_id + ':idle'})
ON CREATE SET e.id = $event_id, e.label = 'Event', e.visibility = 'PUBLIC', e.kind = 'reflection', e.tick = $tick,
  e.summary = $summary, e.actor_key = $agent_key, e.source = $source, e.dispatch_state = 'pending', e.version = 1
MERGE (a)-[p:PARTICIPATED_IN {role: 'actor'}]->(e)
SET a.updated_tick = $tick
RETURN a.version AS version;
