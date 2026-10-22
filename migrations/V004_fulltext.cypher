// V004 — full-text index (explicit free-text queries only; GraphRAG paths are deterministic).

CREATE FULLTEXT INDEX fact_text_ft IF NOT EXISTS
FOR (f:Fact) ON EACH [f.statement, f.object_literal]
OPTIONS { indexConfig: { `fulltext.analyzer`: 'standard' } };
