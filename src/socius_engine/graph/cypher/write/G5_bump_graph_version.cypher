// G5 — commit marker last: bump the global graph_version and return the new value.
MATCH (w:_WorldState {key: 'world'})
SET w.graph_version = w.graph_version + 1
RETURN w.graph_version AS gv;
