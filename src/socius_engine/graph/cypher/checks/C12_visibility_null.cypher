// C12 — no node lacks visibility, and OWNER/GROUP/PRIVATE nodes always carry owner_id (INV-13).
MATCH (n:Entity)
WHERE n.visibility IS NULL
RETURN n.key, 'null_visibility' AS problem LIMIT 50
UNION
MATCH (n:Entity)
WHERE n.visibility IN ['OWNER', 'GROUP', 'PRIVATE'] AND n.owner_id IS NULL
RETURN n.key, 'missing_owner_id' AS problem LIMIT 50;
