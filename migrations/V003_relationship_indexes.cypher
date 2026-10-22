// V003 — relationship-property indexes for open-edge lookups (A §1.3).

CREATE INDEX rel_located_open   IF NOT EXISTS FOR ()-[r:LOCATED_IN]-()   ON (r.valid_to_tick);
CREATE INDEX rel_knows_open     IF NOT EXISTS FOR ()-[r:KNOWS]-()        ON (r.valid_to_tick);
CREATE INDEX rel_assigned_open  IF NOT EXISTS FOR ()-[r:ASSIGNED_TO]-()  ON (r.valid_to_tick);
CREATE INDEX rel_debt_open      IF NOT EXISTS FOR ()-[r:`MA_DŁUG`]-()    ON (r.valid_to_tick);
