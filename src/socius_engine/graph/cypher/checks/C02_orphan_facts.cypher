// C2 — orphan facts (INV-02): every Fact is produced by an Event or is world_init.
MATCH (f:Fact)
WHERE f.source <> 'world_init'
  AND NOT EXISTS { MATCH (:Event)-[:PRODUCED]->(f) }
RETURN f.key LIMIT 50;
