// G2 — read the global commit marker for replay outcomes.
MATCH (w:_WorldState {key: 'world'})
RETURN w.graph_version AS gv;
