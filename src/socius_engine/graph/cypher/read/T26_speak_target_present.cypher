// T26 speak_target_present — D93-D3 commit-time guard: the actor and named target must share one
// LOCATED_IN stay whose validity covers the event tick in the committed graph. Returns a row only
// when the target is still present with the actor; no row means E_TARGET_LEFT.
MATCH (a:Entity:Agent {key: $agent_key})-[al:LOCATED_IN]->(loc:Location)
MATCH (t:Entity:Agent {key: $target_key})-[tl:LOCATED_IN]->(loc)
WHERE coalesce(al.valid_from_tick, 0) <= $tick
  AND (al.valid_to_tick IS NULL OR al.valid_to_tick > $tick)
  AND coalesce(tl.valid_from_tick, 0) <= $tick
  AND (tl.valid_to_tick IS NULL OR tl.valid_to_tick > $tick)
RETURN t.key AS target_key
LIMIT 1;
