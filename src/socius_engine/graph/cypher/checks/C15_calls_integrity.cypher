// C15 — D93-D4.6/D94-D2 CALLS name-claim integrity (INV-16): the observer is an Agent and the
// target is an Agent or a Player, learned_tick is not ahead of the world tick, evidence_event_id
// resolves to an Event, and there is at most one active CALLS edge per (observer,target).
MATCH (w:_WorldState {key: 'world'})
MATCH (o)-[r:CALLS]->(t)
WHERE NOT o:Agent
   OR NOT (t:Agent OR t:Player)
   OR r.learned_tick IS NULL
   OR r.learned_tick > w.tick
   OR r.evidence_event_id IS NULL
   OR NOT EXISTS { MATCH (e:Entity:Event {key: r.evidence_event_id}) }
RETURN o.key AS observer, t.key AS target, 'invalid_claim' AS problem LIMIT 50
UNION
MATCH (o)-[r:CALLS]->(t)
WITH o, t, count(r) AS claims
WHERE claims > 1
RETURN o.key AS observer, t.key AS target, 'duplicate_claim' AS problem LIMIT 50;
