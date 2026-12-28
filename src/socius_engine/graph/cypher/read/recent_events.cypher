// Q-D — recent events the agent participated in (A §1.5(d)); D93-D2 carries the named
// listener/target(s) and visibility so the S1 prompt path renders addressees and D74 PYTANIA
// works from graph rows. One source of truth (the harness reader reuses this query).
MATCH (a:Entity:Agent {key: $agent_key})-[:PARTICIPATED_IN]->(e:Event)
WHERE e.tick <= $tick AND e.tick > $tick - $window
WITH DISTINCT e
OPTIONAL MATCH (t:Entity:Agent)-[p:PARTICIPATED_IN]->(e)
WHERE p.role IN ['listener', 'target']
WITH e, collect(DISTINCT t.key) AS targets
ORDER BY e.tick DESC, e.key DESC LIMIT $limit
RETURN e{.key, .kind, .tick, .summary, .actor_key, .location_key, .visibility, .owner_id} AS event,
       targets;
