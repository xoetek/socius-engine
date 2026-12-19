// T5 update_task — versioned SET, UPDATES Event (A §1.6).
// D23-T2: the settlement predicate for a SUCCESS closure is a separate read-only guard
// (`T12_task_settled_guard`) applied by the writer before this template, so a stale version here
// is still E_STALE_SNAPSHOT (not misclassified as an illegal transition).
MATCH (t:Entity:Task {key: $task_key})
SET t.version = t.version + 1
WITH t
WHERE t.version = $expected_version + 1
SET t.status = $status, t.progress = $progress, t.updated_tick = $tick
MERGE (e:Entity:Event {key: 'e_' + $turn_id + ':task:' + $task_key})
ON CREATE SET e.id = $event_id, e.label = 'Event', e.visibility = 'PUBLIC', e.kind = 'task_update', e.tick = $tick,
  e.summary = $summary, e.actor_key = $agent_key, e.source = $source, e.dispatch_state = 'pending', e.version = 1
MERGE (e)-[u:UPDATES]->(t)
ON CREATE SET u.from_status = $from_status, u.to_status = $to_status
MERGE (a:Entity:Agent {key: $agent_key})
MERGE (a)-[p:PARTICIPATED_IN {role: 'actor'}]->(e)
RETURN t.version AS version;
