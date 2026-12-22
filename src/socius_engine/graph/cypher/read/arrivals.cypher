// D49-K4 — agents due to arrive at or before this tick (deterministic arrival pass).
// D73-D2: additive display-name fields for arrival narrative summaries.
MATCH (a:Entity:Agent)
WHERE a.moving_to IS NOT NULL
  AND a.arrival_tick IS NOT NULL
  AND a.arrival_tick <= $tick
OPTIONAL MATCH (dest:Entity:Location)
WHERE dest.key = a.moving_to
OPTIONAL MATCH (origin:Entity:Location)
WHERE origin.key = a.moving_from
WITH a, dest, origin
CALL {
  WITH a
  UNWIND coalesce(a.moving_path, [a.moving_to]) AS path_key
  OPTIONAL MATCH (p:Entity:Location)
  WHERE p.key = path_key
  RETURN collect(coalesce(p.name, path_key)) AS path_names
}
RETURN a.key AS agent,
       a.moving_to AS to_key,
       a.moving_from AS from_key,
       a.arrival_tick AS arrival_tick,
       a.travel_ticks AS travel_ticks,
       a.moving_path AS moving_path,
       coalesce(a.version, 1) AS version,
       coalesce(a.updated_tick, 0) AS updated_tick,
       a.name AS agent_name,
       dest.name AS to_name,
       origin.name AS from_name,
       path_names
ORDER BY a.key;
