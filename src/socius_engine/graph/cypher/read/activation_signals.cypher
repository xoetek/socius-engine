// M6-T1 — per-agent activation signals in one pass (bounded result set).
// last decision tick, nearest task due, co-located agent count.
MATCH (a:Entity:Agent {key: $agent_key})
OPTIONAL MATCH (a)-[r:ASSIGNED_TO]->(t:Task)
  WHERE r.valid_to_tick IS NULL AND t.status IN ['open', 'in_progress', 'blocked']
OPTIONAL MATCH (a)-[loc:LOCATED_IN]->(l:Location) WHERE loc.valid_to_tick IS NULL
OPTIONAL MATCH (l)<-[ol:LOCATED_IN]-(other:Agent) WHERE ol.valid_to_tick IS NULL AND other <> a
WITH a, min(coalesce(t.due_tick, 1000000)) AS nearest_due, count(DISTINCT other) AS co_located
RETURN a.key AS agent,
       coalesce(a.last_think_tick, 0) AS last_think_tick,
       coalesce(a.next_think_tick, 0) AS next_think_tick,
       CASE WHEN nearest_due = 1000000 THEN null ELSE nearest_due - $tick END AS task_due_in,
       coalesce(a.mood_delta, 0.0) AS mood_delta,
       coalesce(a.social, 0.5) AS social,
       coalesce(a.purpose, 0.5) AS purpose,
       co_located AS co_located,
       CASE WHEN a.moving_to IS NOT NULL AND a.arrival_tick IS NOT NULL
            THEN true ELSE false END AS in_transit;
