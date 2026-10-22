// V006 — scale / concurrency access paths (A §1.3.1).

CREATE INDEX agent_activation    IF NOT EXISTS FOR (a:Agent) ON (a.cognitive_state, a.next_think_tick);
CREATE INDEX fact_visibility     IF NOT EXISTS FOR (f:Fact)  ON (f.visibility, f.status, f.subject_key);
CREATE INDEX contradiction_open  IF NOT EXISTS FOR (c:Contradiction) ON (c.status, c.detected_tick);
CREATE INDEX rel_belief_learned  IF NOT EXISTS FOR ()-[r:KNOWS_ABOUT]-() ON (r.learned_tick);
