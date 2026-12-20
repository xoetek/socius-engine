// G1 — replay check: a committed turn_key is an idempotent no-op.
MATCH (t:_TurnAudit {turn_key: $k})
RETURN t.id;
