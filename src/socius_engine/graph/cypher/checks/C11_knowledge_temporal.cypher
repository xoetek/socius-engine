// C11 — knowledge temporally sound: learned_tick <= world tick and >= observation tick (INV-09).
MATCH (w:_WorldState {key: 'world'})
MATCH ()-[r:KNOWS_ABOUT|PERCEIVED]->(x)
WHERE r.learned_tick > w.tick OR r.learned_tick < coalesce(x.observed_tick, x.created_tick, 0)
RETURN type(r), r.learned_tick, x.key LIMIT 50;
