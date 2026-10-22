// C13 — belief edges never precede their target's observation/creation (INV-14).
MATCH ()-[r:KNOWS_ABOUT|PERCEIVED]->(x)
WHERE r.learned_tick < coalesce(x.observed_tick, x.created_tick, 0)
RETURN type(r), r.learned_tick, x.key LIMIT 50;
