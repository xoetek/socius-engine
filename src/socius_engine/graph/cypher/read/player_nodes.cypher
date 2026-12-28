// R — D94-D2: Player nodes by key for observer-scoped naming on the prompt path.
// Static, parameterized ($player_keys); the caller binds a bounded key list and sorts the rows.
MATCH (p:Entity:Player)
WHERE p.key IN $player_keys
RETURN p;
