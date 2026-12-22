// T24 condition_item_owned guard — read-only predicate for COMPLETE_TASK SUCCESS (D51 I5).
// Returns a row when an item_owned(item, agent) condition is unmet at $tick; an empty result
// lets the normal versioned T5 update run.
MATCH (t:Entity:Task {key: $task_key})
WHERE t.condition_kind = 'item_owned'
OPTIONAL MATCH (a:Entity:Agent {key: t.condition_agent})-[r:OWNS]->(i:Entity:Item {key: t.condition_item})
  WHERE coalesce(r.valid_from_tick, 0) <= $tick
    AND (r.valid_to_tick IS NULL OR r.valid_to_tick > $tick)
WITH t, count(r) AS met
WHERE met = 0
RETURN t.key AS key LIMIT 1;
