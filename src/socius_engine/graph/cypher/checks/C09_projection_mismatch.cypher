// C9 — MA_DŁUG projection bijection, both directions (INV-11).
MATCH (a:Agent)-[r:`MA_DŁUG`]->(b:Agent)
WHERE r.valid_to_tick IS NULL
  AND NOT EXISTS { MATCH (f:Fact {key: r.fact_key}) WHERE f.status = 'active' }
RETURN r.fact_key AS key, 'edge_without_fact' AS kind LIMIT 50
UNION
MATCH (f:Fact)
WHERE f.predicate = 'MA_DŁUG' AND f.status = 'active'
  AND NOT EXISTS { MATCH (:Agent)-[r:`MA_DŁUG` {fact_key: f.key}]->(:Agent) WHERE r.valid_to_tick IS NULL }
RETURN f.key AS key, 'fact_without_edge' AS kind LIMIT 50;
