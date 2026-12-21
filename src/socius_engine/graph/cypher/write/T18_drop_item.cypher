// T18 drop_item — place an owned item at the actor's location (D48-T2/E2).
MATCH (i:Entity:Item {key: $item_key})
MATCH (a:Entity:Agent {key: $agent_key})-[o:OWNS]->(i)
WHERE o.valid_to_tick IS NULL
MATCH (a)-[al:LOCATED_IN]->(loc:Location)
WHERE al.valid_to_tick IS NULL
SET i.version = i.version + 1
WITH i, a, o, loc
WHERE i.version = $expected_version + 1
OPTIONAL MATCH (i)-[il:LOCATED_IN]->(oldloc:Location)
  WHERE il.valid_to_tick IS NULL
WITH i, a, o, loc, collect(il) AS old_links
SET o.valid_to_tick = $tick, o.updated_tick = $tick,
    o.version = coalesce(o.version, 1) + 1
SET i.owner_key = NULL, i.owner_id = NULL, i.visibility = 'PUBLIC', i.updated_tick = $tick
FOREACH (old IN old_links |
  SET old.valid_to_tick = $tick, old.updated_tick = $tick,
      old.version = coalesce(old.version, 1) + 1
)
CREATE (i)-[nl:LOCATED_IN]->(loc)
SET nl.since_tick = $tick, nl.valid_from_tick = $tick, nl.valid_to_tick = NULL,
    nl.updated_tick = $tick, nl.source = $source, nl.version = 1
MERGE (e:Entity:Event {key: 'e_' + $turn_id + ':drop:' + $item_key})
ON CREATE SET e.id = $event_id, e.label = 'Event', e.visibility = 'PUBLIC', e.kind = 'trade',
  e.tick = $tick, e.summary = $summary, e.actor_key = $agent_key, e.source = $source,
  e.dispatch_state = 'pending', e.version = 1
MERGE (a)-[:PARTICIPATED_IN {role: 'actor'}]->(e)
MERGE (e)-[:OCCURRED_AT]->(loc)
WITH i, a, e, loc
OPTIONAL MATCH (w:Entity:Agent)-[wloc:LOCATED_IN]->(loc)
WHERE w.key <> $agent_key AND wloc.valid_to_tick IS NULL
WITH i, a, e, collect(DISTINCT w) AS ws
FOREACH (w IN [x IN ws WHERE x IS NOT NULL] |
  MERGE (w)-[:PARTICIPATED_IN {role: 'witness'}]->(e))
RETURN i.version AS version;
