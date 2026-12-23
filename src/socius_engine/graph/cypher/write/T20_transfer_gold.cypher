// T20 transfer_gold — D4 slice (D48-T2/E6): validated gold transfer, never touches debt facts.
// Re-checks co-location and the payer balance in the committed graph; version guards on both
// agents. A failed precondition after a current version returns a typed status row, while a
// stale version returns no row (writer maps it to E_STALE_SNAPSHOT).
MATCH (from:Entity:Agent {key: $agent_key})
MATCH (to:Entity:Agent {key: $to_key})
WHERE to.key <> from.key
SET from.version = from.version + 1, to.version = to.version + 1
WITH from, to
WHERE from.version = $expected_version + 1 AND to.version = $to_expected_version + 1
OPTIONAL MATCH (from)-[fl:LOCATED_IN]->(loc:Location)<-[tl:LOCATED_IN]-(to)
  WHERE fl.valid_to_tick IS NULL AND tl.valid_to_tick IS NULL
WITH from, to, loc,
     CASE WHEN loc IS NULL THEN 'E_NOT_CO_LOCATED'
          WHEN coalesce(from.gold, 0) < $amount THEN 'E_GOLD_INSUFFICIENT'
          ELSE 'OK' END AS status
FOREACH (_ IN CASE WHEN status = 'OK' THEN [1] ELSE [] END |
  SET from.gold = coalesce(from.gold, 0) - $amount, from.updated_tick = $tick,
      to.gold = coalesce(to.gold, 0) + $amount, to.updated_tick = $tick
  MERGE (e:Entity:Event {key: 'e_' + $turn_id + ':pay:' + $to_key + ':' + toString($amount)})
  ON CREATE SET e.id = $event_id, e.label = 'Event', e.visibility = 'PUBLIC', e.kind = 'trade',
    e.tick = $tick, e.summary = $summary, e.actor_key = $agent_key, e.source = $source,
    e.dispatch_state = 'pending', e.version = 1
  MERGE (from)-[:PARTICIPATED_IN {role: 'actor'}]->(e)
  MERGE (to)-[:PARTICIPATED_IN {role: 'target'}]->(e)
  MERGE (e)-[:OCCURRED_AT]->(loc)
)
WITH from, to, loc, status,
     'e_' + $turn_id + ':pay:' + $to_key + ':' + toString($amount) AS event_key
OPTIONAL MATCH (e:Entity:Event {key: event_key})
WITH from, to, loc, status, e
OPTIONAL MATCH (w:Entity:Agent)-[wloc:LOCATED_IN]->(loc)
WHERE status = 'OK' AND e IS NOT NULL
  AND w.key <> $agent_key AND w.key <> $to_key
  AND wloc.valid_to_tick IS NULL
WITH from, to, status, e, collect(DISTINCT w) AS ws
FOREACH (w IN [x IN ws WHERE x IS NOT NULL] |
  MERGE (w)-[:PARTICIPATED_IN {role: 'witness'}]->(e))
RETURN from.version AS version, to.version AS to_version, status AS status, from.gold AS gold;
