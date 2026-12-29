// T28 death — D98-D4/D98-T3 engine-driven old-age death write (one transaction).
// Agent version CAS (NOT lease-guarded). In one pass:
//  (a) status='dead', died_tick=$tick, gold=0;
//  (b) close the open LOCATED_IN edge of the dead agent;
//  (c) clear the five journey props (moving_from/moving_to/arrival_tick/travel_ticks/moving_path);
//  (d) write a PUBLIC 'death' Event at the death location (current open LOCATED_IN, else the
//      last known moving_from location, else the most recent closed LOCATED_IN by valid_to_tick)
//      with the dead agent as actor, co-located living agents as witnesses and OCCURRED_AT loc;
//  (e) close open OWNS edges and drop every owned item at the death location (T18_drop_item body);
//  (f) reassign open tasks to the deterministic co-located living adult (lowest key) or fail
//      them when no heir exists (INV-10/C08 and INV-19/C18 stay green);
//  (g) KNOWS, CALLS and family ties are deliberately untouched (memory).
MATCH (a:Entity:Agent {key: $agent_key})
SET a.version = a.version + 1
WITH a
WHERE a.version = $expected_version + 1
SET a.status = 'dead', a.died_tick = $tick, a.gold = 0, a.updated_tick = $tick
WITH a

// Death location resolution (deterministic): open LOCATED_IN, else moving_from, else the
// most recent closed LOCATED_IN (valid_to_tick DESC, key ASC).
CALL {
  WITH a
  OPTIONAL MATCH (a)-[openrel:LOCATED_IN]->(openloc:Location)
  WHERE openrel.valid_to_tick IS NULL
  WITH openloc ORDER BY openloc.key ASC LIMIT 1
  RETURN openloc AS open_loc
}
CALL {
  WITH a
  OPTIONAL MATCH (transitloc:Location)
  WHERE a.moving_from IS NOT NULL AND transitloc.key = a.moving_from
  RETURN transitloc AS transit_loc
}
CALL {
  WITH a
  OPTIONAL MATCH (a)-[closedrel:LOCATED_IN]->(closedloc:Location)
  WHERE closedrel.valid_to_tick IS NOT NULL
  WITH closedrel, closedloc ORDER BY closedrel.valid_to_tick DESC, closedloc.key ASC LIMIT 1
  RETURN closedloc AS last_loc
}
WITH a, coalesce(open_loc, transit_loc, last_loc) AS loc

// (b) close any open LOCATED_IN stay of the dead agent.
OPTIONAL MATCH (a)-[openstay:LOCATED_IN]->(:Location)
WHERE openstay.valid_to_tick IS NULL
WITH a, loc, collect(openstay) AS open_stays
FOREACH (stay IN open_stays |
  SET stay.valid_to_tick = $tick, stay.updated_tick = $tick,
      stay.version = coalesce(stay.version, 1) + 1
)

// (c) clear the five journey props so C05 stays green.
SET a.moving_from = NULL, a.moving_to = NULL, a.arrival_tick = NULL,
    a.travel_ticks = NULL, a.moving_path = NULL

// (d) witnessed death Event at the death location.
MERGE (e:Entity:Event {key: 'e_' + $turn_id + ':death'})
ON CREATE SET e.id = $event_id, e.label = 'Event', e.visibility = 'PUBLIC', e.kind = 'death',
  e.tick = $tick, e.summary = $summary, e.actor_key = $agent_key,
  e.location_key = CASE WHEN loc IS NULL THEN null ELSE loc.key END,
  e.source = 'system', e.dispatch_state = 'pending', e.version = 1
MERGE (a)-[actorpart:PARTICIPATED_IN {role: 'actor'}]->(e)
ON CREATE SET actorpart.valid_from_tick = $tick
FOREACH (_ IN CASE WHEN loc IS NULL THEN [] ELSE [1] END |
  MERGE (e)-[:OCCURRED_AT]->(loc)
)
WITH a, e, loc
OPTIONAL MATCH (w:Entity:Agent)-[wstay:LOCATED_IN]->(loc)
WHERE loc IS NOT NULL
  AND w.key <> $agent_key
  AND w.status = 'alive'
  AND wstay.valid_to_tick IS NULL
WITH a, e, loc, collect(DISTINCT w) AS witnesses
FOREACH (w IN witnesses |
  MERGE (w)-[:PARTICIPATED_IN {role: 'witness'}]->(e)
)
WITH a, e, loc

// (e) close open OWNS edges and drop every owned item at the death location.
OPTIONAL MATCH (a)-[owns:OWNS]->(owned:Entity:Item)
WHERE owns.valid_to_tick IS NULL
WITH a, e, loc, collect(DISTINCT owns) AS owns_rels,
     collect(DISTINCT owned) AS owned_items
FOREACH (o IN owns_rels |
  SET o.valid_to_tick = $tick, o.updated_tick = $tick,
      o.version = coalesce(o.version, 1) + 1
)
WITH a, e, loc, owned_items
CALL {
  WITH loc, owned_items
  UNWIND owned_items AS item
  OPTIONAL MATCH (item)-[oldstay:LOCATED_IN]->(:Location)
  WHERE oldstay.valid_to_tick IS NULL
  WITH loc, item, collect(oldstay) AS old_stays
  SET item.owner_key = NULL, item.owner_id = NULL, item.visibility = 'PUBLIC',
      item.updated_tick = $tick, item.version = coalesce(item.version, 1) + 1
  FOREACH (ol IN old_stays |
    SET ol.valid_to_tick = $tick, ol.updated_tick = $tick,
        ol.version = coalesce(ol.version, 1) + 1
  )
  FOREACH (_ IN CASE WHEN loc IS NULL THEN [] ELSE [1] END |
    CREATE (item)-[nl:LOCATED_IN]->(loc)
    SET nl.since_tick = $tick, nl.valid_from_tick = $tick, nl.valid_to_tick = NULL,
        nl.updated_tick = $tick, nl.source = 'system', nl.confidence = 1.0, nl.version = 1
  )
  RETURN count(*) AS item_count
}
WITH a, e, loc, item_count

// (f) deterministic heir: co-located living ADULT at the death location (lowest key wins).
CALL {
  WITH loc
  OPTIONAL MATCH (heir:Entity:Agent)-[hstay:LOCATED_IN]->(loc)
  WHERE loc IS NOT NULL
    AND heir.key <> $agent_key
    AND heir.status = 'alive'
    AND hstay.valid_to_tick IS NULL
    AND heir.birth_tick IS NOT NULL
    AND ($tick - heir.birth_tick) >= $adult_age_days * $ticks_per_day
    AND ($tick - heir.birth_tick) < $elder_age_days * $ticks_per_day
  WITH heir ORDER BY heir.key ASC LIMIT 1
  RETURN heir
}
OPTIONAL MATCH (a)-[openassign:ASSIGNED_TO]->(open_task:Entity:Task)
WHERE openassign.valid_to_tick IS NULL
  AND open_task.status IN ['open', 'in_progress', 'blocked']
WITH a, heir, collect(DISTINCT open_task) AS open_tasks
CALL {
  WITH a, heir, open_tasks
  UNWIND open_tasks AS task
  OPTIONAL MATCH (a)-[assign:ASSIGNED_TO]->(task)
  WHERE assign.valid_to_tick IS NULL
  WITH task, heir, collect(assign) AS assign_rels
  FOREACH (r IN assign_rels |
    SET r.valid_to_tick = $tick, r.updated_tick = $tick,
        r.version = coalesce(r.version, 1) + 1
  )
  FOREACH (_ IN CASE WHEN heir IS NULL THEN [1] ELSE [] END |
    SET task.status = 'failed', task.assignee_key = NULL,
        task.updated_tick = $tick, task.version = coalesce(task.version, 1) + 1
  )
  FOREACH (_ IN CASE WHEN heir IS NULL THEN [] ELSE [1] END |
    SET task.assignee_key = heir.key, task.updated_tick = $tick,
        task.version = coalesce(task.version, 1) + 1
    MERGE (heir)-[newassign:ASSIGNED_TO {assigned_tick: $tick}]->(task)
    ON CREATE SET newassign.role = 'assignee', newassign.assigned_tick = $tick,
      newassign.valid_from_tick = $tick, newassign.valid_to_tick = NULL,
      newassign.source = 'system', newassign.version = 1, newassign.updated_tick = $tick
    ON MATCH SET newassign.role = 'assignee', newassign.assigned_tick = $tick,
      newassign.valid_from_tick = $tick, newassign.valid_to_tick = NULL,
      newassign.source = 'system', newassign.version = 1, newassign.updated_tick = $tick
  )
  RETURN count(*) AS task_count
}
RETURN a.version AS version;
