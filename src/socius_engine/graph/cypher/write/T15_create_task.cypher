// T15 create_task — planner-authored task creation (D44-T3, A4).
// MERGE-create: a task key is deterministic (`daily:<day>:<agent>:<slot>`), so re-running the
// same planner turn is idempotent and writes no duplicate. No optimistic version guard is
// needed for a MERGE-create (there is no prior node version to compare against); the ON CREATE
// clause sets version = 1. Writes no Event and no Fact.
MATCH (a:Entity:Agent {key: $assignee})
MERGE (t:Entity:Task {key: $task_key})
ON CREATE SET t.id = 'task_' + $task_key, t.label = 'Task', t.title = $title,
  t.description = $description, t.status = 'open', t.priority = $priority,
  t.assignee_key = $assignee, t.created_by = $created_by, t.due_tick = $due_tick,
  t.progress = 0.0, t.location_key = $location_key, t.source = $source,
  t.confidence = $confidence, t.visibility = 'PUBLIC', t.schema_version = 1,
  t.created_tick = $tick, t.updated_tick = $tick, t.version = 1
MERGE (a)-[r:ASSIGNED_TO]->(t)
ON CREATE SET r.role = 'assignee', r.assigned_tick = $tick, r.valid_from_tick = $tick,
  r.valid_to_tick = NULL, r.source = $source, r.version = 1
RETURN t.key AS key, t.version AS version;
