// L5 — tick barrier cursor advance (INV-04): a lagging seal is a no-op (never moves the world
// tick backwards); clears the active-tick marker.
MATCH (w:_WorldState {key: 'world'})
WHERE w.tick <= $tick
SET w.tick = $tick, w.active_tick = NULL
RETURN count(w) AS sealed;
