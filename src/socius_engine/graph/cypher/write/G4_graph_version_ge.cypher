// G4 — monotonic graph_version guard (C4): later turns in a tick share the snapshot.
MATCH (w:_WorldState {key: 'world'})
WHERE w.graph_version >= $gv
RETURN w.graph_version AS gv;
