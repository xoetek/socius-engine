// V002 — range / composite / text lookup indexes for the hot paths (A §1.3).

CREATE INDEX agent_status          IF NOT EXISTS FOR (a:Agent)    ON (a.status);
CREATE INDEX location_kind         IF NOT EXISTS FOR (l:Location) ON (l.kind, l.discovered);
CREATE INDEX fact_active_lookup    IF NOT EXISTS FOR (f:Fact)     ON (f.subject_key, f.predicate, f.status);
CREATE INDEX fact_temporal         IF NOT EXISTS FOR (f:Fact)     ON (f.valid_from_tick, f.valid_to_tick);
CREATE INDEX task_queue            IF NOT EXISTS FOR (t:Task)     ON (t.status, t.priority, t.due_tick);
CREATE INDEX task_assignee         IF NOT EXISTS FOR (t:Task)     ON (t.assignee_key, t.status);
CREATE INDEX event_tick_kind       IF NOT EXISTS FOR (e:Event)    ON (e.tick, e.kind);
CREATE INDEX event_dispatch        IF NOT EXISTS FOR (e:Event)    ON (e.dispatch_state);
CREATE TEXT INDEX agent_name_text  IF NOT EXISTS FOR (a:Agent)    ON (a.name);
