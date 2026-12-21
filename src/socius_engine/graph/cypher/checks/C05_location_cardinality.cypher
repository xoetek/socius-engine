// C5 — an alive agent has exactly one open LOCATED_IN, or is in transit (D49-K5:
// moving_to and arrival_tick both set) and has none; a non-alive agent has none (INV-05).
MATCH (a:Agent) OPTIONAL MATCH (a)-[r:LOCATED_IN]->(:Location) WHERE r.valid_to_tick IS NULL
WITH a, count(r) AS n,
     (a.moving_to IS NOT NULL AND a.arrival_tick IS NOT NULL) AS transit
WHERE (a.status = 'alive' AND NOT ((n = 1 AND NOT transit) OR (n = 0 AND transit)))
   OR (a.status <> 'alive' AND (n > 0 OR transit))
RETURN a.key, a.status, n LIMIT 50;
