// T16 ambient_beat — deterministic world beat Event (D46-T2, S2).
// MERGE-create by ambient:<tick>; OCCURRED_AT the beat's location; no PARTICIPATED_IN and no
// agent actor (the world is not an agent). Re-running the same tick is idempotent by key.
MATCH (l:Entity:Location {key: $location_key})
MERGE (e:Entity:Event {key: $ambient_key})
ON CREATE SET e.id = 'event_' + $ambient_key, e.label = 'Event', e.kind = 'ambient',
  e.tick = $tick, e.summary = $summary, e.location_key = $location_key, e.source = 'world',
  e.dispatch_state = 'pending', e.visibility = 'PUBLIC', e.version = 1,
  e.created_tick = $tick, e.updated_tick = $tick
MERGE (e)-[:OCCURRED_AT]->(l)
RETURN e.key AS key, e.version AS version;
