// R — commit marker read (used inside ego_subgraph).
MATCH (w:_WorldState {key: 'world'})
RETURN coalesce(w.graph_version, 0) AS gv;
