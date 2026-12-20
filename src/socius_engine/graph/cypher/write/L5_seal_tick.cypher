// L5 — tick barrier cursor advance; clears the active-tick marker.
MATCH (w:_WorldState {key: 'world'})
SET w.tick = $tick, w.active_tick = NULL;
