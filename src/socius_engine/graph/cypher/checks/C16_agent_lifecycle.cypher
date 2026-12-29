// C16 — D97 agent lifecycle props (INV-17): every Agent carries a birth_tick not ahead of the
// world tick and a gender in the closed female/male set.
MATCH (w:_WorldState {key: 'world'})
MATCH (a:Entity:Agent)
WHERE a.birth_tick IS NULL
   OR a.birth_tick > w.tick
   OR a.gender IS NULL
   OR NOT a.gender IN ['female', 'male']
RETURN a.key AS agent, a.birth_tick AS birth_tick, a.gender AS gender, w.tick AS tick LIMIT 50;
