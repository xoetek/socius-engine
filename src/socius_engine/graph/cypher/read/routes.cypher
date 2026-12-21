// D49-K2 — undirected CONNECTS route adjacency between fixture Locations.
// One stored CONNECTS edge serves both directions; ticks are validated fixture data.
MATCH (a:Entity:Location)-[r:CONNECTS]-(b:Entity:Location)
RETURN a.key AS from_key, b.key AS to_key, r.travel_ticks AS travel_ticks
ORDER BY from_key, to_key;
