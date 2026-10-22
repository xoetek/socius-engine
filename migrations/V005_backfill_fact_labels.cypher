// V005 — data migration: denormalize `label` on any legacy Entity that lacks it.
// No-op on a fresh seed (the loader always sets `label`); idempotent on legacy data.

MATCH (n:Entity) WHERE n.label IS NULL SET n.label = coalesce(head(labels(n)), 'Entity');
