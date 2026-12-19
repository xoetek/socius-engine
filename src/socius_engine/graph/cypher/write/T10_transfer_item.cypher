// T10 transfer_item — move an owned item to a co-located agent (D23-T1).
// This is the only payment channel: INTERACT_WITH/GIVE. Co-location is checked against the
// committed graph, not trusted from the snapshot, and the optimistic Item version is the CAS guard.
MATCH (i:Entity:Item {key: $item_key})
MATCH (from:Entity:Agent {key: $agent_key})-[o:OWNS]->(i)
WHERE o.valid_to_tick IS NULL
MATCH (to:Entity:Agent {key: $to_key})
WHERE to.key <> from.key
MATCH (from)-[fl:LOCATED_IN]->(loc:Location)<-[tl:LOCATED_IN]-(to)
WHERE fl.valid_to_tick IS NULL AND tl.valid_to_tick IS NULL
SET i.version = i.version + 1
WITH i, from, to, o, loc
WHERE i.version = $expected_version + 1
SET o.valid_to_tick = $tick, o.updated_tick = $tick, o.version = coalesce(o.version, 1) + 1
MERGE (to)-[n:OWNS {since_tick: $tick}]->(i)
  ON CREATE SET n.valid_from_tick = $tick, n.version = 1
SET n.valid_to_tick = NULL, n.updated_tick = $tick
SET i.owner_key = $to_key, i.owner_id = $to_key, i.visibility = 'OWNER', i.updated_tick = $tick
MERGE (e:Entity:Event {key: 'e_' + $turn_id + ':give:' + $item_key})
ON CREATE SET e.id = $event_id, e.label = 'Event', e.visibility = 'PUBLIC', e.kind = 'trade',
  e.tick = $tick, e.summary = $summary, e.actor_key = $agent_key, e.source = $source,
  e.dispatch_state = 'pending', e.version = 1
MERGE (from)-[:PARTICIPATED_IN {role: 'actor'}]->(e)
MERGE (to)-[:PARTICIPATED_IN {role: 'target'}]->(e)
MERGE (e)-[:OCCURRED_AT]->(loc)
RETURN i.key AS key;
