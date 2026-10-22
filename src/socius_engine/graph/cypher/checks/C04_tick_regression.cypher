// C4 — no data written from the future (INV-04): updated_tick/created_tick never ahead of world tick.
MATCH (w:_WorldState {key: 'world'})
MATCH (n:Entity)
WHERE n.updated_tick > w.tick OR n.created_tick > w.tick
RETURN n.key, n.updated_tick, n.created_tick, w.tick LIMIT 50;
