// D56 — KNOWN relationship graph shape for society metrics (one row, pure read).
// Counts Entity:Agent nodes and currently active agent-to-agent KNOWS edges. The OPTIONAL MATCH
// keeps a single row even when the graph has zero active KNOWS edges (count(r) = 0).
MATCH (a:Entity:Agent)
WITH count(a) AS nodes
OPTIONAL MATCH (:Entity:Agent)-[r:KNOWS]->(:Entity:Agent)
WHERE r.valid_to_tick IS NULL
RETURN nodes, count(r) AS edges;
