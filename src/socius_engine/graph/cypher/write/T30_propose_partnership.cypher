// T30 propose partnership — D99-D3: propose courtship to a co-located living adult. Only the
// actor version is bumped and guarded (the target is not mutated). A failed precondition after a
// current version returns a typed status row; only status='OK' writes the PUBLIC courtship Event
// (no PARTNER edge).
MATCH (a:Entity:Agent {key: $agent_key})
MATCH (b:Entity:Agent {key: $target_key})
WHERE b.key <> a.key
SET a.version = a.version + 1
WITH a, b
WHERE a.version = $expected_version + 1

OPTIONAL MATCH (a)-[al:LOCATED_IN]->(loc:Location)<-[bl:LOCATED_IN]-(b)
WHERE coalesce(al.valid_from_tick, 0) <= $tick
  AND (al.valid_to_tick IS NULL OR al.valid_to_tick > $tick)
  AND coalesce(bl.valid_from_tick, 0) <= $tick
  AND (bl.valid_to_tick IS NULL OR bl.valid_to_tick > $tick)
WITH a, b, loc
ORDER BY coalesce(loc.key, '') ASC
LIMIT 1

CALL {
  WITH a
  OPTIONAL MATCH (a)-[:PARTNER]-(p:Entity:Agent)
  WHERE coalesce(p.status, 'alive') = 'alive' AND p.died_tick IS NULL
  RETURN count(p) > 0 AS a_partnered
}
CALL {
  WITH b
  OPTIONAL MATCH (b)-[:PARTNER]-(p:Entity:Agent)
  WHERE coalesce(p.status, 'alive') = 'alive' AND p.died_tick IS NULL
  RETURN count(p) > 0 AS b_partnered
}

OPTIONAL MATCH (a)-[k:KNOWS]->(b)
WHERE coalesce(k.valid_from_tick, 0) <= $tick
  AND (k.valid_to_tick IS NULL OR k.valid_to_tick > $tick)
WITH a, b, loc, a_partnered, b_partnered, head(collect(k)) AS knows_edge

WITH a, b, loc,
     CASE
       WHEN coalesce(a.status, 'alive') <> 'alive' OR a.died_tick IS NOT NULL
         OR coalesce(b.status, 'alive') <> 'alive' OR b.died_tick IS NOT NULL
         THEN 'E_AGENT_DEAD'
       WHEN loc IS NULL THEN 'E_NOT_CO_LOCATED'
       WHEN a.birth_tick IS NULL OR b.birth_tick IS NULL
         OR ($tick - a.birth_tick) < $adult_age_days * $ticks_per_day
         OR ($tick - b.birth_tick) < $adult_age_days * $ticks_per_day
         THEN 'E_COURTSHIP_INELIGIBLE:child'
       WHEN a_partnered OR b_partnered THEN 'E_COURTSHIP_INELIGIBLE:already_partnered'
       WHEN knows_edge IS NULL
         OR coalesce(knows_edge.affinity, 0.5) < $partner_min_affinity
         THEN 'E_COURTSHIP_INELIGIBLE:affinity'
       WHEN knows_edge IS NULL
         OR coalesce(knows_edge.trust, 0.0) < $partner_min_trust
         THEN 'E_COURTSHIP_INELIGIBLE:trust'
       ELSE 'OK'
     END AS status

WITH a, b, loc, status, 'e_' + $turn_id + ':propose' AS event_key
FOREACH (_ IN CASE WHEN status = 'OK' THEN [1] ELSE [] END |
  MERGE (e:Entity:Event {key: event_key})
  ON CREATE SET e.id = $event_id, e.label = 'Event', e.visibility = 'PUBLIC',
    e.kind = 'courtship', e.tick = $tick, e.summary = $summary,
    e.actor_key = $agent_key, e.target_key = $target_key,
    e.location_key = loc.key, e.source = $source, e.dispatch_state = 'pending',
    e.version = 1
  MERGE (a)-[:PARTICIPATED_IN {role: 'actor'}]->(e)
  MERGE (b)-[:PARTICIPATED_IN {role: 'target'}]->(e)
  MERGE (e)-[:OCCURRED_AT]->(loc)
  SET a.updated_tick = $tick
)

WITH a, b, loc, status, event_key
OPTIONAL MATCH (e:Entity:Event {key: event_key})
WITH a, b, loc, status, e
OPTIONAL MATCH (w:Entity:Agent)-[wloc:LOCATED_IN]->(loc)
WHERE status = 'OK' AND e IS NOT NULL
  AND w.key <> $agent_key AND w.key <> $target_key
  AND coalesce(w.status, 'alive') = 'alive' AND w.died_tick IS NULL
  AND coalesce(wloc.valid_from_tick, 0) <= $tick
  AND (wloc.valid_to_tick IS NULL OR wloc.valid_to_tick > $tick)
WITH a, status, e, collect(DISTINCT w) AS ws
FOREACH (w IN [x IN ws WHERE x IS NOT NULL] |
  MERGE (w)-[:PARTICIPATED_IN {role: 'witness'}]->(e)
)
RETURN a.version AS version, status AS status;
