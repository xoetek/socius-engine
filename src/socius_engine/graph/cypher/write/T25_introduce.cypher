// T25 introduce — D93-D4.2 per-observer name claims from a committed SPEAK_TO carrying
// introduces_as. The speaker (actor) states the name they go by; observers are the speech Event's
// listener + witness participants (D35/D59 witness scope: PRIVATE speech has only the listener
// edge). Each observer gets (observer)-[:CALLS]->(speaker); re-introduction supersedes the claim
// in place (bump version, stamp learned_tick/source/evidence).
MATCH (e:Entity:Event {key: $evidence_event_id})<-[p:PARTICIPATED_IN]-(o:Entity:Agent)
WHERE p.role IN ['listener', 'witness'] AND o.key <> $agent_key
MATCH (a:Entity:Agent {key: $agent_key})
MERGE (o)-[r:CALLS]->(a)
ON CREATE SET r.name = $introduces_as, r.learned_tick = $tick, r.source_key = $agent_key,
  r.evidence_event_id = $evidence_event_id, r.valid_from_tick = $tick, r.version = 1
ON MATCH SET r.name = $introduces_as, r.learned_tick = $tick, r.source_key = $agent_key,
  r.evidence_event_id = $evidence_event_id, r.version = coalesce(r.version, 0) + 1
RETURN count(r) AS claims;
