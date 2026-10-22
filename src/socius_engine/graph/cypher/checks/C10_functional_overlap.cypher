// C10 — no overlapping active facts for functional predicates (INV-12).
MATCH (f1:Fact)
WHERE f1.status = 'active' AND f1.predicate IN ['MA_DŁUG', 'PRACUJE_W']
MATCH (f2:Fact)
WHERE f2.status = 'active' AND f2.predicate = f1.predicate
  AND f2.subject_key = f1.subject_key AND f2 <> f1
RETURN f1.key, f2.key, f1.predicate LIMIT 50;
