// Q-B/d — visibility-filtered ego subgraph, depth 3 (A §1.2.9(d), §1.5(b)).
MATCH (root:Entity:Agent {key: $agent_key})
MATCH (root)-[r1]-(n1:Entity)
WHERE type(r1) IN $hop1_types
  AND coalesce(r1.valid_from_tick, 0) <= $tick
  AND (r1.valid_to_tick IS NULL OR r1.valid_to_tick > $tick)
  AND (NOT type(r1) IN $directional OR startNode(r1) = root)
  AND (
       (n1.visibility = 'LOCATION' AND EXISTS { MATCH (root)-[loc1:LOCATED_IN]->(lnode1:Location) WHERE lnode1.key = n1.location_key AND coalesce(loc1.valid_from_tick, 0) <= $tick AND (loc1.valid_to_tick IS NULL OR loc1.valid_to_tick > $tick) })
       OR (n1.visibility <> 'LOCATION' AND (
            n1.visibility IN $allowed_visibility
            OR (n1.visibility IN ['OWNER', 'PRIVATE'] AND n1.owner_id = $agent_key)
            OR (n1.visibility = 'GROUP' AND n1.owner_id IN $group_keys)
            OR EXISTS { MATCH (root)-[b:KNOWS_ABOUT|PERCEIVED]->(n1) WHERE b.learned_tick <= $tick }
       ))
  )
  AND (NOT n1:Fact OR (n1.status = 'active' AND n1.observed_tick <= $tick
       AND (n1.valid_to_tick IS NULL OR n1.valid_to_tick > $tick)
       AND (n1.visibility IN ['PUBLIC', 'LOCATION'] OR n1.owner_id = $agent_key
            OR EXISTS { MATCH (root)-[b2:KNOWS_ABOUT|PERCEIVED]->(n1) WHERE b2.learned_tick <= $tick })))
  AND (NOT n1:Event OR (n1.tick <= $tick
       AND (EXISTS { MATCH (root)-[:PARTICIPATED_IN|PERCEIVED]->(n1) }
            OR (n1.kind = 'ambient'
                AND EXISTS { MATCH (root)-[eloc1:LOCATED_IN]->(elocnode1:Location)<-[:OCCURRED_AT]-(n1)
                             WHERE coalesce(eloc1.valid_from_tick, 0) <= $tick
                               AND (eloc1.valid_to_tick IS NULL OR eloc1.valid_to_tick > $tick) }))))
OPTIONAL MATCH (n1)-[r2]-(n2:Entity)
WHERE n1.label IN $expandable
  AND type(r2) IN $hop2_types[n1.label]
  AND coalesce(r2.valid_from_tick, 0) <= $tick
  AND (r2.valid_to_tick IS NULL OR r2.valid_to_tick > $tick)
  AND (NOT type(r2) IN $directional OR startNode(r2) = n1
       OR (type(r2) = 'OCCURRED_AT' AND n1.label = 'Location'
           AND n2.label = 'Event' AND n2.kind = 'ambient'))
  AND (
       (n2.visibility = 'LOCATION' AND EXISTS { MATCH (root)-[loc2:LOCATED_IN]->(lnode2:Location) WHERE lnode2.key = n2.location_key AND coalesce(loc2.valid_from_tick, 0) <= $tick AND (loc2.valid_to_tick IS NULL OR loc2.valid_to_tick > $tick) })
       OR (n2.visibility <> 'LOCATION' AND (
            n2.visibility IN $allowed_visibility
            OR (n2.visibility IN ['OWNER', 'PRIVATE'] AND n2.owner_id = $agent_key)
            OR (n2.visibility = 'GROUP' AND n2.owner_id IN $group_keys)
            OR EXISTS { MATCH (root)-[b2:KNOWS_ABOUT|PERCEIVED]->(n2) WHERE b2.learned_tick <= $tick }
       ))
  )
  AND (NOT n2:Fact OR (n2.status = 'active' AND n2.observed_tick <= $tick
       AND (n2.valid_to_tick IS NULL OR n2.valid_to_tick > $tick)
       AND (n2.visibility IN ['PUBLIC', 'LOCATION'] OR n2.owner_id = $agent_key
            OR EXISTS { MATCH (root)-[b2_2:KNOWS_ABOUT|PERCEIVED]->(n2) WHERE b2_2.learned_tick <= $tick })))
  AND (NOT n2:Event OR (n2.tick <= $tick
       AND (EXISTS { MATCH (root)-[:PARTICIPATED_IN|PERCEIVED]->(n2) }
            OR (n2.kind = 'ambient'
                AND EXISTS { MATCH (root)-[eloc2:LOCATED_IN]->(elocnode2:Location)<-[:OCCURRED_AT]-(n2)
                             WHERE coalesce(eloc2.valid_from_tick, 0) <= $tick
                               AND (eloc2.valid_to_tick IS NULL OR eloc2.valid_to_tick > $tick) }))))
OPTIONAL MATCH (n2)-[r3]-(n3:Entity)
WHERE n2.label IN $expandable
  AND type(r3) IN $hop3_types[n2.label]
  AND coalesce(r3.valid_from_tick, 0) <= $tick
  AND (r3.valid_to_tick IS NULL OR r3.valid_to_tick > $tick)
  AND (NOT type(r3) IN $directional OR startNode(r3) = n2
       OR (type(r3) = 'OCCURRED_AT' AND n2.label = 'Location'
           AND n3.label = 'Event' AND n3.kind = 'ambient'))
  AND (
       (n3.visibility = 'LOCATION' AND EXISTS { MATCH (root)-[loc3:LOCATED_IN]->(lnode3:Location) WHERE lnode3.key = n3.location_key AND coalesce(loc3.valid_from_tick, 0) <= $tick AND (loc3.valid_to_tick IS NULL OR loc3.valid_to_tick > $tick) })
       OR (n3.visibility <> 'LOCATION' AND (
            n3.visibility IN $allowed_visibility
            OR (n3.visibility IN ['OWNER', 'PRIVATE'] AND n3.owner_id = $agent_key)
            OR (n3.visibility = 'GROUP' AND n3.owner_id IN $group_keys)
            OR EXISTS { MATCH (root)-[b3:KNOWS_ABOUT|PERCEIVED]->(n3) WHERE b3.learned_tick <= $tick }
       ))
  )
  AND (NOT n3:Fact OR (n3.status = 'active' AND n3.observed_tick <= $tick
       AND (n3.valid_to_tick IS NULL OR n3.valid_to_tick > $tick)
       AND (n3.visibility IN ['PUBLIC', 'LOCATION'] OR n3.owner_id = $agent_key
            OR EXISTS { MATCH (root)-[b2_3:KNOWS_ABOUT|PERCEIVED]->(n3) WHERE b2_3.learned_tick <= $tick })))
  AND (NOT n3:Event OR (n3.tick <= $tick
       AND (EXISTS { MATCH (root)-[:PARTICIPATED_IN|PERCEIVED]->(n3) }
            OR (n3.kind = 'ambient'
                AND EXISTS { MATCH (root)-[eloc3:LOCATED_IN]->(elocnode3:Location)<-[:OCCURRED_AT]-(n3)
                             WHERE coalesce(eloc3.valid_from_tick, 0) <= $tick
                               AND (eloc3.valid_to_tick IS NULL OR eloc3.valid_to_tick > $tick) }))))
RETURN root, r1, n1, r2, n2, r3, n3 LIMIT $raw_limit;
