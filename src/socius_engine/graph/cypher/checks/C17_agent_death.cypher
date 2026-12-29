// C17 — D98 agent death state (INV-18): every dead Agent carries a died_tick within
// [birth_tick, world tick] and has no open LOCATED_IN or journey props; every alive Agent has
// died_tick NULL. A dead Agent's death location must not remain open (T28_death closes it).
MATCH (w:_WorldState {key: 'world'})
MATCH (a:Entity:Agent)
WITH a, w, [(a)-[r:LOCATED_IN]->(l:Location) WHERE r.valid_to_tick IS NULL | l.key] AS open_locs
WHERE (a.status = 'dead' AND (
         a.died_tick IS NULL
      OR a.died_tick > w.tick
      OR (a.birth_tick IS NOT NULL AND a.died_tick < a.birth_tick)
      OR size(open_locs) > 0
      OR a.moving_to IS NOT NULL
      OR a.arrival_tick IS NOT NULL
      OR a.moving_from IS NOT NULL
      OR a.travel_ticks IS NOT NULL
      OR a.moving_path IS NOT NULL
   ))
   OR (a.status = 'alive' AND a.died_tick IS NOT NULL)
RETURN a.key AS agent, a.status AS status, a.died_tick AS died_tick,
       head(open_locs) AS open_location, w.tick AS tick LIMIT 50;
