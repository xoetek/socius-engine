// Q-B/d — visibility-filtered ego subgraph, depth 3 (A §1.2.9(d), §1.5(b)).
MATCH (root:Entity:Agent {key: $agent_key})
MATCH (root)-[r1]-(n1:Entity)
WHERE type(r1) IN $hop1_types
  AND coalesce(r1.valid_from_tick, 0) <= $tick
  AND (r1.valid_to_tick IS NULL OR r1.valid_to_tick > $tick)
  AND (NOT type(r1) IN $directional OR startNode(r1) = root)
  AND (n1.visibility IN $allowed_visibility
       OR (n1.visibility = 'OWNER' AND n1.owner_id = $agent_key)
       OR (n1.visibility = 'GROUP' AND n1.owner_id IN $group_keys)
       OR EXISTS { MATCH (root)-[b:KNOWS_ABOUT|PERCEIVED]->(n1) WHERE b.learned_tick <= $tick })
  AND (NOT n1:Fact OR (n1.status = 'active' AND n1.observed_tick <= $tick
       AND (n1.valid_to_tick IS NULL OR n1.valid_to_tick > $tick)
       AND (n1.visibility = 'PUBLIC' OR n1.owner_id = $agent_key
            OR EXISTS { MATCH (root)-[b2:KNOWS_ABOUT|PERCEIVED]->(n1) WHERE b2.learned_tick <= $tick })))
  AND (NOT n1:Event OR (n1.tick <= $tick
       AND (n1.visibility IN $allowed_visibility
            OR EXISTS { MATCH (root)-[:PARTICIPATED_IN|PERCEIVED]->(n1) })))
OPTIONAL MATCH (n1)-[r2]-(n2:Entity)
WHERE n1.label IN $expandable
  AND type(r2) IN $hop2_types[n1.label]
  AND coalesce(r2.valid_from_tick, 0) <= $tick
  AND (r2.valid_to_tick IS NULL OR r2.valid_to_tick > $tick)
  AND (NOT type(r2) IN $directional OR startNode(r2) = n1)
  AND (n2.visibility IN $allowed_visibility
       OR (n2.visibility = 'OWNER' AND n2.owner_id = $agent_key)
       OR (n2.visibility = 'GROUP' AND n2.owner_id IN $group_keys)
       OR EXISTS { MATCH (root)-[b:KNOWS_ABOUT|PERCEIVED]->(n2) WHERE b.learned_tick <= $tick })
  AND (NOT n2:Fact OR (n2.status = 'active' AND n2.observed_tick <= $tick
       AND (n2.valid_to_tick IS NULL OR n2.valid_to_tick > $tick)
       AND (n2.visibility = 'PUBLIC' OR n2.owner_id = $agent_key
            OR EXISTS { MATCH (root)-[b2:KNOWS_ABOUT|PERCEIVED]->(n2) WHERE b2.learned_tick <= $tick })))
  AND (NOT n2:Event OR (n2.tick <= $tick
       AND (n2.visibility IN $allowed_visibility
            OR EXISTS { MATCH (root)-[:PARTICIPATED_IN|PERCEIVED]->(n2) })))
OPTIONAL MATCH (n2)-[r3]-(n3:Entity)
WHERE n2.label IN $expandable
  AND type(r3) IN $hop3_types[n2.label]
  AND coalesce(r3.valid_from_tick, 0) <= $tick
  AND (r3.valid_to_tick IS NULL OR r3.valid_to_tick > $tick)
  AND (NOT type(r3) IN $directional OR startNode(r3) = n2)
  AND (n3.visibility IN $allowed_visibility
       OR (n3.visibility = 'OWNER' AND n3.owner_id = $agent_key)
       OR (n3.visibility = 'GROUP' AND n3.owner_id IN $group_keys)
       OR EXISTS { MATCH (root)-[b:KNOWS_ABOUT|PERCEIVED]->(n3) WHERE b.learned_tick <= $tick })
  AND (NOT n3:Fact OR (n3.status = 'active' AND n3.observed_tick <= $tick
       AND (n3.valid_to_tick IS NULL OR n3.valid_to_tick > $tick)
       AND (n3.visibility = 'PUBLIC' OR n3.owner_id = $agent_key
            OR EXISTS { MATCH (root)-[b2:KNOWS_ABOUT|PERCEIVED]->(n3) WHERE b2.learned_tick <= $tick })))
  AND (NOT n3:Event OR (n3.tick <= $tick
       AND (n3.visibility IN $allowed_visibility
            OR EXISTS { MATCH (root)-[:PARTICIPATED_IN|PERCEIVED]->(n3) })))
RETURN root, r1, n1, r2, n2, r3, n3 LIMIT $raw_limit;
