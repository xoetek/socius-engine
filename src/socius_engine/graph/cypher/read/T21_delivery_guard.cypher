// T21 delivery guard — read-only predicate for COMPLETE_TASK SUCCESS (D48-T3/E5).
// A task carrying deliver_item requires that item to have an active LOCATED_IN to the task's
// location. Returns a row when the requirement is unmet (the writer maps it to
// E_TASK_REQUIREMENT_UNMET); an empty result lets the normal versioned T5 update run, so a stale
// task version still surfaces as E_STALE_SNAPSHOT.
MATCH (t:Entity:Task {key: $task_key})
WHERE t.deliver_item IS NOT NULL
OPTIONAL MATCH (i:Entity:Item {key: t.deliver_item})-[il:LOCATED_IN]->(l:Location {key: t.location_key})
  WHERE il.valid_to_tick IS NULL
WITH t, count(il) AS placed
WHERE t.location_key IS NULL OR placed = 0
RETURN t.key AS key LIMIT 1;
