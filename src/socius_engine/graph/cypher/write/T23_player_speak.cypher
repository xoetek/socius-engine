// T23 player_speak — human player dialogue Event (D59-D2/D4). The actor is a minimal
// :Entity:Player node (never :Agent); target and bound agents must already exist (no phantom
// target Agent). Location follows the bound agent's open LOCATED_IN; public speech snapshots
// co-located Agent witnesses at $tick, private speech creates no witness edges.
// D94-D3: the Player carries its current client binding (bound_agent_key) so T26/T2 can resolve
// a Player's location from the bound agent's open stay; a re-bound client refreshes it ON MATCH.
MATCH (t:Entity:Agent {key: $target_key})
MATCH (b:Entity:Agent {key: $bound_agent_key})
MERGE (p:Entity:Player {key: $player_key})
ON CREATE SET p.id = $player_id, p.label = 'Player', p.name = $player_name,
  p.visibility = 'PUBLIC', p.source = $source, p.confidence = 1.0, p.schema_version = 1,
  p.created_tick = $tick, p.updated_tick = $tick, p.version = 1,
  p.bound_agent_key = $bound_agent_key
ON MATCH SET p.bound_agent_key = $bound_agent_key
MERGE (e:Entity:Event {key: 'e_' + $turn_id + ':speak:' + $idx})
ON CREATE SET e.id = $event_id, e.label = 'Event', e.visibility = $visibility,
  e.owner_id = $owner_id, e.kind = 'dialogue', e.tick = $tick, e.summary = $summary,
  e.actor_key = $player_key, e.location_key = $location_key, e.source = $source,
  e.dispatch_state = 'pending', e.version = 1, e.created_tick = $tick, e.updated_tick = $tick
MERGE (p)-[pa:PARTICIPATED_IN {role: 'actor'}]->(e)
ON CREATE SET pa.valid_from_tick = $tick
MERGE (t)-[pl:PARTICIPATED_IN {role: 'listener'}]->(e)
ON CREATE SET pl.valid_from_tick = $tick
WITH t, b, p, e
OPTIONAL MATCH (b)-[bloc:LOCATED_IN]->(loc:Entity:Location)
WHERE coalesce(bloc.valid_from_tick, 0) <= $tick
  AND (bloc.valid_to_tick IS NULL OR bloc.valid_to_tick > $tick)
WITH t, b, p, e, loc
ORDER BY loc.key
LIMIT 1
FOREACH (_ IN CASE WHEN loc IS NULL THEN [] ELSE [1] END |
  MERGE (e)-[:OCCURRED_AT]->(loc))
WITH t, b, p, e, loc
OPTIONAL MATCH (w:Entity:Agent)-[wloc:LOCATED_IN]->(loc)
WHERE loc IS NOT NULL
  AND $private = false
  AND w.key <> $target_key
  AND coalesce(wloc.valid_from_tick, 0) <= $tick
  AND (wloc.valid_to_tick IS NULL OR wloc.valid_to_tick > $tick)
WITH t, b, p, e, collect(DISTINCT w) AS all_witnesses
WITH t, b, p, e, [w IN all_witnesses WHERE w IS NOT NULL] AS witnesses
FOREACH (w IN witnesses |
  MERGE (w)-[:PARTICIPATED_IN {role: 'witness'}]->(e))
RETURN e.key AS event_key, p.key AS player_key;
