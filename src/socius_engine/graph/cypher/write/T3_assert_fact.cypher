// T3 assert_fact — append-only claim Fact + belief edge + supersession (A §1.6).
MATCH (s:Entity {key: $subject_key})
OPTIONAL MATCH (prev:Fact {subject_key: $subject_key, predicate: $predicate, status: 'active'})
WHERE $functional OR coalesce(prev.object_key, prev.object_literal) = coalesce($object_key, $object_literal)
SET prev.status = 'superseded', prev.valid_to_tick = $tick, prev.updated_tick = $tick, prev.version = prev.version + 1
MERGE (f:Entity:Fact {key: $fact_key})
ON CREATE SET f.id = $fact_id, f.label = 'Fact', f.subject_key = $subject_key,
  f.predicate = $predicate, f.object_key = $object_key, f.object_literal = $object_literal,
  f.statement = $statement, f.confidence = $confidence, f.source = $source, f.observed_tick = $tick,
  f.valid_from_tick = $tick, f.status = 'active', f.turn_id = $turn_id,
  f.evidence_event_key = $evidence_event_key, f.created_tick = $tick, f.updated_tick = $tick,
  f.version = 1, f.truth = 'claim', f.visibility = $visibility, f.owner_id = $owner_id,
  f.discovered_tick = $tick, f.origin = 'llm_claim'
FOREACH (p IN CASE WHEN prev IS NULL THEN [] ELSE [prev] END | MERGE (f)-[:SUPERSEDES]->(p))
WITH f
MATCH (actor:Entity:Agent {key: $actor_key})
MERGE (actor)-[ak:KNOWS_ABOUT]->(f)
  ON CREATE SET ak.learned_tick = $tick, ak.weight = 1.0, ak.source = $source,
    ak.confidence = $confidence, ak.valid_from_tick = $tick
MERGE (e:Entity:Event {key: $evidence_event_key})
ON CREATE SET e.id = $event_id, e.label = 'Event', e.kind = 'observation', e.tick = $tick,
  e.summary = $statement, e.actor_key = $subject_key, e.source = $source,
  e.dispatch_state = 'pending', e.version = 1
MERGE (e)-[:PRODUCED]->(f)
RETURN f.key AS key;
