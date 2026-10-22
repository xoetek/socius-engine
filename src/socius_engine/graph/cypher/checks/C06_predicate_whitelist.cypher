// C6 — whitelisted predicates only (INV-06).
MATCH (f:Fact)
WHERE NOT f.predicate IN $whitelist
RETURN f.key, f.predicate LIMIT 50;
