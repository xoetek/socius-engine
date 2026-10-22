// C5 — one open LOCATED_IN per alive agent, none otherwise (INV-05).
MATCH (a:Agent) OPTIONAL MATCH (a)-[r:LOCATED_IN]->(:Location) WHERE r.valid_to_tick IS NULL
WITH a, count(r) AS n
WHERE (a.status = 'alive' AND n <> 1) OR (a.status <> 'alive' AND n > 0)
RETURN a.key, a.status, n LIMIT 50;
