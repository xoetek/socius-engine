// D46-T1 — participants of a committed Event (listeners + witnesses), excluding the speaker.
MATCH (e:Entity:Event {key: $event_key})<-[r:PARTICIPATED_IN]-(a:Entity:Agent)
WHERE a.key <> $speaker_key
  AND coalesce(r.role, '') IN ['listener', 'witness']
RETURN DISTINCT a.key AS agent
ORDER BY agent;
