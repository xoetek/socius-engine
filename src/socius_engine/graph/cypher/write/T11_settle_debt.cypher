// T11 settle_debt — the deterministic settlement predicate (D23-T2).
// Runs in the same transaction as the transfer and reads only the committed graph: the item's
// value/kind, the active debt fact, its amount, and the task that DEPENDS_ON it. A model claim is
// never an input. The fact amount, the money item's own value and the materialized MA_DŁUG edge
// move together; consuming the item's value is what stops a returned coin from paying twice.
// A non-terminal debt task is closed in the same transaction when the amount reaches zero. The
// contract allows one debt and one task link, so the task is chosen deterministically by key.
MATCH (to:Entity:Agent {key: $to_key})-[:OWNS]->(i:Entity:Item {key: $item_key})
WHERE i.kind = 'treasure'
MATCH (from:Entity:Agent {key: $agent_key})
MATCH (f:Entity:Fact {predicate: 'MA_DŁUG', status: 'active'})
WHERE f.subject_key = $agent_key AND f.object_key = $to_key AND coalesce(f.amount, 0) > 0
WITH f, to, i, from,
     CASE WHEN coalesce(i.value, 0) > f.amount THEN f.amount ELSE coalesce(i.value, 0) END AS paid
WHERE paid > 0
OPTIONAL MATCH (t:Entity:Task)-[:DEPENDS_ON]->(f)
WITH f, to, i, from, paid, f.amount - paid AS remaining,
     t, coalesce(t.status, '') AS previous_status
ORDER BY t.key LIMIT 1
OPTIONAL MATCH (from)-[r:`MA_DŁUG` {fact_key: f.key}]->(to)
SET f.amount = remaining, f.updated_tick = $tick, f.version = coalesce(f.version, 1) + 1
SET i.value = coalesce(i.value, 0) - paid, i.updated_tick = $tick
FOREACH (_ IN CASE WHEN r IS NULL THEN [] ELSE [1] END |
  SET r.amount = remaining, r.updated_tick = $tick, r.version = coalesce(r.version, 1) + 1
)
MERGE (e:Entity:Event {key: 'e_' + $turn_id + ':settle:' + f.key})
ON CREATE SET e.id = $event_id, e.label = 'Event', e.visibility = 'PUBLIC',
  e.kind = CASE WHEN remaining = 0 AND previous_status IN ['open', 'in_progress', 'blocked']
                THEN 'task_update' ELSE 'trade' END,
  e.tick = $tick, e.summary = $summary, e.actor_key = $agent_key, e.source = 'system',
  e.dispatch_state = 'pending', e.version = 1
MERGE (e)-[:PRODUCED]->(f)
MERGE (from)-[:PARTICIPATED_IN {role: 'actor'}]->(e)
FOREACH (_ IN CASE WHEN remaining = 0 AND previous_status IN ['open', 'in_progress', 'blocked']
                   THEN [1] ELSE [] END |
  SET t.status = 'done', t.progress = 1.0, t.updated_tick = $tick,
      t.version = coalesce(t.version, 1) + 1
  MERGE (e)-[u:UPDATES]->(t)
  ON CREATE SET u.from_status = previous_status, u.to_status = 'done'
)
RETURN f.key AS fact_key, t.key AS task_key, paid AS paid, remaining AS amount_after;
