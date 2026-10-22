// L1 — verify the per-agent lease (B §4.2). No version check here: the optimistic CAS lives in
// the action templates; the lease only guards cross-worker re-entrancy.
MATCH (a:Entity:Agent {key: $agent_key})
WHERE (a.lease_owner IS NULL OR a.lease_owner = $lease_owner OR a.lease_expires_tick < $tick)
SET a.lease_owner = $lease_owner, a.lease_expires_tick = $tick + $lease_ttl_ticks
RETURN a.lease_owner AS lease_owner;
