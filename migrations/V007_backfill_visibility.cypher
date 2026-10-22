// V007 — data migration: explicit visibility / truth / origin on legacy nodes, so the
// retrieval predicate's no-NULL branch is the only branch that survives (C12).
// No-op on a fresh seed; idempotent.

MATCH (n:Entity) WHERE n.visibility IS NULL SET n.visibility = 'PUBLIC';
MATCH (f:Fact)   WHERE f.truth      IS NULL SET f.truth = 'objective';
MATCH (f:Fact)   WHERE f.origin     IS NULL SET f.origin = 'world_init';
