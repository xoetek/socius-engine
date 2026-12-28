// T26 speak_target_present — D93-D3/D94-D3 commit-time guard: the actor Agent and the named
// target must share one open LOCATED_IN stay whose validity covers the event tick in the
// committed graph. An Agent target uses its own stay; a Player has no LOCATED_IN, so the open
// stay of its bound Agent (t.bound_agent_key, set by T23) must cover the tick at the actor's
// location. Returns a row only when the target is still present with the actor; no row means
// E_TARGET_LEFT.
MATCH (a:Entity:Agent {key: $agent_key})-[al:LOCATED_IN]->(loc:Location)
WHERE coalesce(al.valid_from_tick, 0) <= $tick
  AND (al.valid_to_tick IS NULL OR al.valid_to_tick > $tick)
MATCH (t:Entity {key: $target_key})
WHERE t:Agent OR t:Player
OPTIONAL MATCH (t)-[tl:LOCATED_IN]->(loc)
WHERE t:Agent
  AND coalesce(tl.valid_from_tick, 0) <= $tick
  AND (tl.valid_to_tick IS NULL OR tl.valid_to_tick > $tick)
OPTIONAL MATCH (b:Entity:Agent {key: t.bound_agent_key})-[bl:LOCATED_IN]->(loc)
WHERE t:Player
  AND coalesce(bl.valid_from_tick, 0) <= $tick
  AND (bl.valid_to_tick IS NULL OR bl.valid_to_tick > $tick)
WITH a, loc, t, tl, bl
WHERE (t:Agent AND tl IS NOT NULL) OR (t:Player AND bl IS NOT NULL)
RETURN t.key AS target_key LIMIT 1;
