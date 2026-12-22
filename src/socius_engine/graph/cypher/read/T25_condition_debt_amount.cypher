// T25 condition_debt_amount guard — read-only predicate for COMPLETE_TASK SUCCESS (D51 I5).
// Returns a row when a debt_amount(fact, amount) condition is unmet at $tick; an empty result
// lets the normal versioned T5 update run.
MATCH (t:Entity:Task {key: $task_key})
WHERE t.condition_kind = 'debt_amount'
OPTIONAL MATCH (f:Entity:Fact {key: t.condition_fact})
WITH t, f
WHERE f IS NULL OR coalesce(f.amount, 0) <> t.condition_amount
RETURN t.key AS key LIMIT 1;
