// G7 — read the agent's committed lease owner/expiry for lease-guard diagnostics (D62-D2).
MATCH (a:Entity:Agent {key: $agent_key})
RETURN coalesce(a.lease_owner, '') AS lease_owner, coalesce(a.lease_expires_tick, -1) AS lease_expires_tick;
