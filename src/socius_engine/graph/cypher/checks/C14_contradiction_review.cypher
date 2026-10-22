// C14 — an active claim contradicting an active objective fact on a functional predicate
// must have an open Contradiction linked (INV-15).
MATCH (f1:Fact)
WHERE f1.status = 'active' AND f1.truth = 'claim' AND f1.predicate IN ['MA_DŁUG', 'PRACUJE_W']
MATCH (f2:Fact)
WHERE f2.status = 'active' AND f2.truth = 'objective'
  AND f2.predicate = f1.predicate AND f2.subject_key = f1.subject_key AND f2 <> f1
  AND coalesce(f2.object_key, f2.object_literal) <> coalesce(f1.object_key, f1.object_literal)
WHERE NOT EXISTS { MATCH (c:Contradiction {status: 'open'})-[:CONFLICTS_WITH|DOUBTS]->(f1) }
RETURN f1.key, f2.key, f1.predicate LIMIT 50;
