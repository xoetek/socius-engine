// R — D93: all agent keys with true names for observer-scoped redaction.
MATCH (a:Entity:Agent)
RETURN a.key AS key, a.name AS name
ORDER BY a.key;
