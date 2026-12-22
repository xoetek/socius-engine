// G6 — read one node's current optimistic version for R-b rejection diagnostics (D70).
MATCH (n)
WHERE n.key = $node_key AND $node_label IN labels(n)
RETURN n.version AS version
LIMIT 1;
