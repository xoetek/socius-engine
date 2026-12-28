// T27 player_introduce — D94-D2 per-observer name claims for a human Player speaker, written
// when the player speaks with introduces_as. The speech Event is $evidence_event_id; observers
// are the Event's PARTICIPATED_IN listener + witness Agents (D35/D59 witness scope: PRIVATE
// speech has only the listener edge). Each observer gets (observer)-[:CALLS]->(player); a
// re-introduction supersedes the claim in place (bump version, stamp learned_tick/source/
// evidence). Mirrors T25_introduce, with the Player node as the claim target.
MATCH (e:Entity:Event {key: $evidence_event_id})<-[p:PARTICIPATED_IN]-(o:Entity:Agent)
WHERE p.role IN ['listener', 'witness']
MATCH (pl:Entity:Player {key: $player_key})
MERGE (o)-[r:CALLS]->(pl)
ON CREATE SET r.name = $introduces_as, r.learned_tick = $tick, r.source_key = $player_key,
  r.evidence_event_id = $evidence_event_id, r.valid_from_tick = $tick, r.version = 1
ON MATCH SET r.name = $introduces_as, r.learned_tick = $tick, r.source_key = $player_key,
  r.evidence_event_id = $evidence_event_id, r.version = coalesce(r.version, 0) + 1
RETURN count(r) AS claims;
