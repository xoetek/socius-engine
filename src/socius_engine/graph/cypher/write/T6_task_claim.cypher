// T6 task claim — first-valid-claim: atomic `WHERE t.status='open' AND t.version=$v` (B §4.5).
MATCH (t:Entity:Task {key: $task_key})
WHERE t.status = 'open' AND t.version = $expected_version
SET t.status = 'in_progress', t.assignee_key = $agent_key, t.version = t.version + 1, t.updated_tick = $tick
MERGE (a:Entity:Agent {key: $agent_key})
MERGE (a)-[r:ASSIGNED_TO]->(t)
  ON CREATE SET r.role = 'assignee', r.assigned_tick = $tick, r.valid_from_tick = $tick, r.version = 1
RETURN t.version AS version;
