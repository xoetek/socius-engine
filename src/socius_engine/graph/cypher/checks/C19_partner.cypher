// C19 — D99 partnership relation (INV-20): every PARTNER edge is symmetric with matching
// since_tick <= world tick, endpoints are Entity:Agent, and each living Agent has at most one
// PARTNER edge to another living Agent (edges to dead partners persist as memory and do not
// count).
MATCH (w:_WorldState {key: 'world'})
MATCH (a:Entity)-[r:PARTNER]->(b:Entity)
WITH w, a, r, b,
     CASE
       WHEN NOT (a:Agent AND b:Agent) THEN 'endpoint_not_agent'
       WHEN r.since_tick IS NULL OR NOT EXISTS {
         MATCH (b)-[rev:PARTNER]->(a)
         WHERE rev.since_tick = r.since_tick
       } THEN 'asymmetric'
       WHEN r.since_tick > w.tick THEN 'since_in_future'
       WHEN coalesce(a.status, 'alive') = 'alive' AND a.died_tick IS NULL
         AND coalesce(b.status, 'alive') = 'alive' AND b.died_tick IS NULL
         AND EXISTS {
           MATCH (a)-[:PARTNER]-(c:Entity)
           WHERE c.key <> a.key AND c.key <> b.key
             AND coalesce(c.status, 'alive') = 'alive' AND c.died_tick IS NULL
         } THEN 'two_living_partners'
       ELSE null
     END AS violation
WHERE violation IS NOT NULL
RETURN a.key AS source, b.key AS target, r.since_tick AS since_tick, w.tick AS tick,
       violation AS violation LIMIT 50;
