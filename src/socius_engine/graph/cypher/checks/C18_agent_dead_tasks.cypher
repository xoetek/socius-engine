// C18 — D98 dead-agent tasks (INV-19): no open (open/in_progress/blocked) task may keep an
// open ASSIGNED_TO edge to a dead Agent (T28_death closes the edge and reassigns or fails it).
MATCH (a:Entity:Agent {status: 'dead'})-[r:ASSIGNED_TO]->(t:Entity:Task)
WHERE r.valid_to_tick IS NULL AND t.status IN ['open', 'in_progress', 'blocked']
RETURN t.key AS task, a.key AS agent, t.status AS status LIMIT 50;
