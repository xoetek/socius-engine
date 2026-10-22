// T7 item claim — first-valid-claim on the open OWNS edge via CAS (B §4.5).
MATCH (i:Entity:Item {key: $item_key})
WHERE NOT EXISTS { MATCH (:Agent)-[o:OWNS]->(i) WHERE o.valid_to_tick IS NULL }
SET i.version = i.version + 1
WITH i
WHERE i.version = $expected_version + 1
MERGE (a:Entity:Agent {key: $agent_key})
MERGE (a)-[r:OWNS]->(i)
  ON CREATE SET r.since_tick = $tick, r.valid_from_tick = $tick, r.version = 1
SET r.valid_to_tick = NULL
SET i.owner_key = $agent_key, i.updated_tick = $tick
RETURN i.version AS version;
