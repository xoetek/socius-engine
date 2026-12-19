// T12 task settled guard — the settlement predicate for a model's SUCCESS closure (D23-T2).
// Read-only inside the turn's transaction: a task that DEPENDS_ON a debt fact with a positive
// amount cannot be closed by COMPLETE_TASK, whatever the model claims. The writer maps a row to
// E_TASK_ILLEGAL_TRANSITION; an empty result lets the normal versioned T5 update run, so a stale
// task version still surfaces as E_STALE_SNAPSHOT rather than being misclassified.
MATCH (t:Entity:Task {key: $task_key})-[:DEPENDS_ON]->(f:Entity:Fact {predicate: 'MA_DŁUG'})
WHERE coalesce(f.amount, 0) > 0
RETURN t.key AS key LIMIT 1;
