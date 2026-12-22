// Q-C — open assigned tasks (A §1.5(c)).
MATCH (a:Entity:Agent {key: $agent_key})-[r:ASSIGNED_TO]->(t:Task)
WHERE r.valid_to_tick IS NULL AND t.status IN $statuses
RETURN t{.key, .title, .status, .priority, .progress, .due_tick, .location_key, .deliver_item, .created_by, .condition_kind, .condition_agent, .condition_item, .condition_location, .condition_fact, .condition_amount} AS task
ORDER BY t.priority DESC, coalesce(t.due_tick, 1000000), t.created_tick
LIMIT $limit;
