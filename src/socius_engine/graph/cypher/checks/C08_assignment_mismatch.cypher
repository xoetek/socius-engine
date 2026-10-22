// C8 — Task.assignee_key equals the open ASSIGNED_TO agent (INV-10).
MATCH (t:Task)
OPTIONAL MATCH (a:Agent)-[r:ASSIGNED_TO]->(t) WHERE r.valid_to_tick IS NULL
WITH t, collect(a.key) AS assignees
WHERE (t.assignee_key IS NOT NULL AND NOT t.assignee_key IN assignees)
   OR (t.assignee_key IS NULL AND size(assignees) > 0)
   OR size(assignees) > 1
RETURN t.key, t.assignee_key, assignees LIMIT 50;
