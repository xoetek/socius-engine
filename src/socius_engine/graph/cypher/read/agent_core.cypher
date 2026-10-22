// Q-A — agent core: two index seeks, no traversal explosion (A §1.5(a)).
MATCH (a:Entity:Agent {key: $agent_key})
OPTIONAL MATCH (a)-[loc:LOCATED_IN]->(l:Location) WHERE loc.valid_to_tick IS NULL
WITH a, l
CALL {
  WITH a
  MATCH (a)-[k:KNOWS]->(o:Agent) WHERE k.valid_to_tick IS NULL
  WITH o, k ORDER BY k.trust DESC, o.key LIMIT $neighbour_cap
  RETURN collect({node: o{.key, .name, .status, .role}, rel: k{.trust, .affinity, .version}}) AS neighbours
}
RETURN a AS agent, l AS location, neighbours;
