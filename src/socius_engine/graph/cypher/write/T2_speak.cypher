// T2 speak — dialogue Event + PARTICIPATED_IN for speaker and listener(s) (A §1.6).
MATCH (a:Entity:Agent {key: $agent_key})
SET a.version = a.version + 1
WITH a
WHERE a.version = $expected_version + 1
MERGE (e:Entity:Event {key: 'e_' + $turn_id + ':speak:' + $idx})
ON CREATE SET e.id = $event_id, e.label = 'Event', e.visibility = 'PUBLIC', e.kind = 'dialogue', e.tick = $tick,
  e.summary = $summary, e.actor_key = $agent_key, e.location_key = $location_key,
  e.source = $source, e.dispatch_state = 'pending', e.version = 1
MERGE (a)-[p:PARTICIPATED_IN {role: 'actor'}]->(e)
FOREACH (target_key IN $targets |
  MERGE (t:Entity:Agent {key: target_key})
  MERGE (t)-[l:PARTICIPATED_IN {role: 'listener'}]->(e))
SET a.updated_tick = $tick
RETURN a.version AS version;
