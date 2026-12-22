// Harness-only read query (D71): recent events for an agent WITH the named listener target.
// Do NOT use on the S1 prompt path; recent_events.cypher is the prompt-path query and stays untouched.
MATCH (a:Entity:Agent {key: $agent_key})-[:PARTICIPATED_IN]->(e:Event)
WHERE e.tick <= $tick AND e.tick > $tick - $window
WITH DISTINCT e
OPTIONAL MATCH (t:Entity:Agent)-[l:PARTICIPATED_IN {role: 'listener'}]->(e)
WITH e, collect(DISTINCT t.key) AS targets
ORDER BY e.tick DESC, e.key DESC LIMIT $limit
RETURN e{.key, .kind, .tick, .summary, .actor_key, .location_key} AS event, targets;
