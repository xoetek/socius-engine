// L1 — acquire/verify the per-agent lease (optimistic + cross-process guard, B §4.2).
MATCH (a:Entity:Agent {key: $agent_key})
WHERE a.version = $expected_version
  AND (a.lease_owner IS NULL OR a.lease_owner = $lease_owner OR a.lease_expires_tick < $tick)
SET a.lease_owner = $lease_owner, a.lease_expires_tick = $tick + $lease_ttl_ticks
RETURN a.version AS version;
