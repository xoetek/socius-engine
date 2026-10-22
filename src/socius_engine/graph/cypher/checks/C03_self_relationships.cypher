// C3 — no self-relationships (INV-03).
MATCH (x:Entity)-[r]->(x)
RETURN x.key, type(r) LIMIT 50;
