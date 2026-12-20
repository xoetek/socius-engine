// G3 — strict graph_version guard (C4): first turn in a tick must match the snapshot.
MATCH (w:_WorldState {key: 'world'})
WHERE w.graph_version = $gv
RETURN w.graph_version AS gv;
