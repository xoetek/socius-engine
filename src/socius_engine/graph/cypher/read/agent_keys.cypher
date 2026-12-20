// R — all agent keys in deterministic order (activation signal fan-out).
MATCH (a:Agent)
RETURN a.key AS agent
ORDER BY a.key;
