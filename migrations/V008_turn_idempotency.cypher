// V008 — turn idempotency ledger (exactly-once commit, B §4.6).

CREATE CONSTRAINT turn_key_unique IF NOT EXISTS FOR (t:_TurnAudit) REQUIRE t.turn_key IS UNIQUE;
CREATE INDEX turn_audit_agent IF NOT EXISTS FOR (t:_TurnAudit) ON (t.agent_key, t.tick);
