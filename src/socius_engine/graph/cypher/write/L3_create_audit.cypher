// L3 — append-only turn audit (idempotency ledger; unique turn_key is the replay backstop).
CREATE (t:_TurnAudit {turn_key: $turn_key})
SET t.id = $audit_id, t.session_id = $session_id, t.tick = $tick, t.agent_key = $agent_key,
    t.decision_id = $decision_id, t.created_at = $created_at
RETURN t.id AS audit_id;
