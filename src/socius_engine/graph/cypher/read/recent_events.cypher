// Q-D — recent events the agent participated in (A §1.5(d)).
MATCH (a:Entity:Agent {key: $agent_key})-[:PARTICIPATED_IN]->(e:Event)
WHERE e.tick <= $tick AND e.tick > $tick - $window
WITH DISTINCT e
RETURN e{.key, .kind, .tick, .summary, .actor_key, .location_key} AS event
ORDER BY e.tick DESC, e.key DESC LIMIT $limit;
