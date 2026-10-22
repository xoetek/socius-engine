// V001 — global key / uniqueness constraints (Neo4j 5 Community).
// :Entity exists as the supertype so every *_key reference resolves in one index seek.

CREATE CONSTRAINT entity_id_unique  IF NOT EXISTS FOR (n:Entity) REQUIRE n.id  IS UNIQUE;
CREATE CONSTRAINT entity_key_unique IF NOT EXISTS FOR (n:Entity) REQUIRE n.key IS UNIQUE;
CREATE CONSTRAINT world_key_unique  IF NOT EXISTS FOR (w:_WorldState) REQUIRE w.key IS UNIQUE;
CREATE CONSTRAINT migration_id_unique IF NOT EXISTS FOR (m:_Migration) REQUIRE m.id IS UNIQUE;
CREATE CONSTRAINT run_id_unique     IF NOT EXISTS FOR (r:_Run) REQUIRE r.id IS UNIQUE;
