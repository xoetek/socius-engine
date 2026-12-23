// T7 item claim — first-valid-claim on the open OWNS edge via CAS (B §4.5).
// D48-T2/E3: an item placed at a Location (active LOCATED_IN) may only be taken by an actor at
// that location; the co-location check reads the committed graph. Unplaced items keep the old
// placement behaviour. A co-location mismatch returns ok=false only after the version CAS
// passed, so a stale version still surfaces as E_STALE_SNAPSHOT. D62-D4: every successful claim
// sets owner_key, owner_id and visibility='OWNER' consistently with T10_transfer_item and the
// seed (placed and unplaced items alike).
MATCH (i:Entity:Item {key: $item_key})
WHERE NOT EXISTS { MATCH (:Agent)-[o:OWNS]->(i) WHERE o.valid_to_tick IS NULL }
MATCH (a:Entity:Agent {key: $agent_key})
SET i.version = i.version + 1
WITH i, a
WHERE i.version = $expected_version + 1
OPTIONAL MATCH (i)-[il:LOCATED_IN]->(iloc:Location)
  WHERE il.valid_to_tick IS NULL
OPTIONAL MATCH (a)-[al:LOCATED_IN]->(aloc:Location)
  WHERE al.valid_to_tick IS NULL
WITH i, a, il, iloc,
     CASE WHEN il IS NULL OR (aloc IS NOT NULL AND iloc.key = aloc.key) THEN true ELSE false END AS ok
FOREACH (_ IN CASE WHEN ok AND il IS NOT NULL THEN [1] ELSE [] END |
  SET il.valid_to_tick = $tick, il.updated_tick = $tick,
      il.version = coalesce(il.version, 1) + 1
)
FOREACH (_ IN CASE WHEN ok THEN [1] ELSE [] END |
  SET i.owner_key = $agent_key,
      i.owner_id = $agent_key,
      i.visibility = 'OWNER',
      i.updated_tick = $tick
  MERGE (a)-[r:OWNS]->(i)
    ON CREATE SET r.since_tick = $tick, r.valid_from_tick = $tick, r.version = 1
  SET r.valid_to_tick = NULL, r.updated_tick = $tick
)
RETURN i.version AS version, ok AS ok;
