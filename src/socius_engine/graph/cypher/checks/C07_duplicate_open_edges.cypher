// C7 — no duplicate open edges of the same type between the same pair (INV-03).
MATCH (a:Entity)-[r]->(b:Entity) WHERE r.valid_to_tick IS NULL
WITH a, b, type(r) AS t, collect(r) AS rs
WHERE size(rs) > 1
RETURN a.key, b.key, t, size(rs) LIMIT 50;
