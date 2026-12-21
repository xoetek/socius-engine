// D49-K4 — agents due to arrive at or before this tick (deterministic arrival pass).
MATCH (a:Entity:Agent)
WHERE a.moving_to IS NOT NULL
  AND a.arrival_tick IS NOT NULL
  AND a.arrival_tick <= $tick
RETURN a.key AS agent,
       a.moving_to AS to_key,
       a.moving_from AS from_key,
       a.arrival_tick AS arrival_tick,
       a.travel_ticks AS travel_ticks,
       a.moving_path AS moving_path,
       coalesce(a.version, 1) AS version,
       coalesce(a.updated_tick, 0) AS updated_tick
ORDER BY a.key;
