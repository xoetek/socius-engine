// Q-E — neighbour-of-neighbour aggregation for System 2 reflection (A §1.5(e)).
MATCH (a:Entity:Agent {key: $agent_key})-[ab:KNOWS]->(b:Agent) WHERE ab.valid_to_tick IS NULL
OPTIONAL MATCH (b)-[bc:KNOWS]->(c:Agent) WHERE bc.valid_to_tick IS NULL AND c <> a
OPTIONAL MATCH (b)-[kb:KNOWS_ABOUT]->(fb:Fact)
WHERE kb.valid_to_tick IS NULL AND fb.status = 'active' AND kb.learned_tick <= $tick
OPTIONAL MATCH (b)-[bt:ASSIGNED_TO]->(tb:Task)
WHERE bt.valid_to_tick IS NULL AND tb.status IN ['open', 'in_progress', 'blocked']
RETURN b.key AS agent, ab.trust AS trust, collect(DISTINCT c.key)[0..$fanout] AS second_degree,
       count(DISTINCT fb) AS known_fact_count, collect(DISTINCT tb.title)[0..$sample] AS open_tasks
ORDER BY trust ASC, agent;
