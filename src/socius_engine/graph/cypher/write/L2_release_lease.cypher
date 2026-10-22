// L2 — release the lease and record the successful writer (B §4.2).
MATCH (a:Entity:Agent {key: $agent_key})
SET a.lease_owner = NULL, a.writer_turn_id = $turn_id
RETURN a.version AS version;
