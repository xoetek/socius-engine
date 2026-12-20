// R — world state snapshot: tick, commit marker graph_version, RNG seed.
MATCH (w:_WorldState {key: 'world'})
RETURN w.tick AS tick, coalesce(w.graph_version, 0) AS graph_version, w.seed AS seed;
