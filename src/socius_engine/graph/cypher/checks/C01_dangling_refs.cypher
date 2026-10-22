// C1 — dangling *_key references (INV-01).
MATCH (f:Fact)
WHERE NOT EXISTS { MATCH (:Entity {key: f.subject_key}) }
   OR (f.object_key IS NOT NULL AND NOT EXISTS { MATCH (:Entity {key: f.object_key}) })
RETURN f.key LIMIT 50;
