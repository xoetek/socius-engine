// Q-B/d — visibility-filtered ego subgraph, depth 1 (A §1.2.9(d), §1.5(b)).
// The orchestrator chooses $allowed_visibility; this text is static and bound, never widened by
// input. Facts require root knowledge (KNOWS_ABOUT/PERCEIVED) unless PUBLIC; Events gate
// only on tick and root participation/perception (never on visibility); every non-PUBLIC
// node must carry a root belief/perception edge.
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
RETURN root, r1, n1 LIMIT $raw_limit;
