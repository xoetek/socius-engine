// T6 task claim — first-valid-claim: atomic CAS via increment-then-verify (B §4.5).
MATCH (t:Entity:Task {key: $task_key})
WHERE t.status = 'open'
SET t.version = t.version + 1
WITH t
WHERE t.version = $expected_version + 1
SET t.status = 'in_progress', t.assignee_key = $agent_key, t.updated_tick = $tick
MERGE (a:Entity:Agent {key: $agent_key})
MERGE (a)-[r:ASSIGNED_TO]->(t)
  ON CREATE SET r.role = 'assignee', r.assigned_tick = $tick, r.valid_from_tick = $tick, r.version = 1
RETURN t.version AS version;
