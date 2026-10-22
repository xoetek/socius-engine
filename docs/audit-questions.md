# Audit questions for the implementation agent

Answer format for every question: **claim + `file:line` + the command you ran and its output**. "It is planned / it is in the design" is not an answer; say "not implemented" and name the milestone. Reject yourself if the evidence is a docstring instead of code.

---

## P0 — answer before claiming the next milestone

**Q1. Toolchain and lockfile.**
What `uv` and Python version do you build with? Paste `uv --version`, `python -V`, and the tail of a clean `uv sync --frozen && uv run pytest -q`.
Why does CI run `--frozen` when `uv.lock` is not committed? When will it be?

**Q2. Green build on a clean clone.**
Which CI jobs run today, which are commented out, and what is the exact command that proves lint + typecheck + unit pass locally? Paste the output.

**Q3. Baseline.**
What commit is the M2 baseline? Why is the tree still uncommitted, and what is your rule for committing from now on (one per milestone, per PR, something else)?

**Q4. Single write path, literally.**
List every `session.run` / `execute_*` call in `src/` and classify it: runtime write, read, or maintenance. `GraphRepository.session()` and `Writer.session()` are public — what exactly prevents a caller from passing arbitrary Cypher, and where is that enforced or tested?

**Q5. Write-path completeness.**
Which write templates exist (`T1`, `T2`, `T5`, `T9`, …), which action kinds have **no** template, and what happens at runtime for an unmapped action? Show the dispatch table and the error path.

**Q6. Idempotency.**
How is a repeated turn/event prevented from committing twice? Show the key, the constraint, and a test that exercises a duplicate.

**Q7. One tick, end to end.**
Walk `socius run --ticks 1` stage by stage. For each stage say: implemented, stub, or absent, and name the file. What is actually written to Neo4j today?

**Q8. Per-turn atomicity.**
Where does a turn's transaction begin and end? What is committed when validation fails after a partial write (or prove that cannot happen)?

**Q9. Concurrency guarantees.**
Show leases (acquire/release/expiry), the optimistic version check, the retry/backoff, and the conflict exception. Which of the six scenarios in `docs/implementation-audit.md` §5 have a test today?

**Q10. Budget source of truth.**
The thesis says 1 200 context tokens and 160 calls/tick; `settings.py` says 1 800 and `cognitive_budget=64`; `Budget.max_tokens=1200`. Which is authoritative, where is it enforced, and which documents will you correct?

---

## P1 — before the implementation chapter can be claimed as accurate

**Q11. Inference is a client, not an engine.**
Prove it: paste the dependency list and the `inference/` public surface. Confirm there is no `torch`, `transformers`, `llama_cpp`, GGUF parsing, or GPU management in the package.

**Q12. Provider capabilities.**
Which providers can be selected per role today? Show the capability probe. What happens when a provider does not support `json_schema` or GBNF — is it a hard failure, or a documented fallback to validator + repair?

**Q13. Grammar fallback.**
Is `grammar: none` permitted? If yes, where is constrained-validity measured per provider, and what does the thesis table report when the provider lacks structured output?

**Q14. Batch mapping.**
How are results mapped back to agents (request id vs index)? What happens on partial failure, duplicate ids, out-of-order completion, and timeout? Show the test.

**Q15. Latency semantics.**
What is the difference between `ttft_deadline_ms` and the WN_01 SLO? What does the client do at 1 500 ms, and is the SLO measured at batch 1, 8 or 16?

**Q16. Remote-provider guard.**
Can a role be pointed at a remote provider? Show the config and the `allow_remote` enforcement. Is there a test that `thesis-local` refuses remote?

**Q17. Determinism and replay.**
Show the seed derivation, ordering rule, and a replay command. Does replay verify checksums or merely re-run? Which fields are excluded from the comparison, and why?

**Q18. Batch composition and determinism.**
Do two batch compositions produce identical per-item output? If not, what exactly does the thesis claim ("byte-identical replay" vs "semantically stable")?

**Q19. Activation.**
What are the activation inputs today, and which of the thesis' inputs (event, task due, mood/relationship delta, proximity, recency) are missing? Where is `next_think_tick` and anti-starvation?

**Q20. Scale.**
What is `calls/tick` capped at for the `scale` profile, and what is the measured (not estimated) wall clock for 100 passes at 50/200/1000 agents? If not measured, say so and give the date/command you will run.

**Q21. Adapter conformance.**
Which `BaseEnvironmentAdapter` methods does the test suite exercise? Paste the conformance test name and the adapter it runs against. Is a `ScriptedAdapter` implemented, or only `NullAdapter`?

**Q22. CLI truth.**
Which commands work end-to-end today? Paste a transcript for each. For the others, list the Milestone and remove/guard the Makefile target so it cannot be mistaken for working.

---

## P2 — consistency, safety, thesis hygiene

**Q23. DB roles.**
Are `socius_ro` / `socius_rw` created and used? If not, is the deviation from plan A §1.1 documented, or will it be implemented?

**Q24. Logging and privacy.**
Are prompts (which contain world state) logged? Show the redaction or state explicitly that they are not logged. Are secrets only read from env?

**Q25. Malformed model output.**
Show the path for oversized JSON, invalid id, unknown action, and a Cypher-like string in a text field. What is written to the audit trail in each case?

**Q26. Thesis claim status.**
For each subsection of ch. 4 (4.1–4.7), give one of: **true today**, **partially true** (what is missing), **not yet**. Do not mark a section true because the class exists.

**Q27. Thesis numbering and tables.**
Does `make audit` pass (link/numbering/DOCX freshness)? Were `Tabela 4.3–4.6` and the ch. 5 `[Do uzupełnienia]` brackets left untouched (i.e. no invented numbers)?

**Q28. DOCX.**
After any thesis text change: did you rebuild the DOCX, and did the TOC page fields survive (`PAGEREF` count unchanged)? Paste the `make audit` line for thesis freshness.

**Q29. Milestone discipline.**
Which `NotImplementedError` markers remain, and which milestone removes each? Update the README status table in the same commit.

**Q30. Definition of done.**
State the acceptance test for the milestone you are finishing, in one line, and show it passing. If it is not passing, what is the blocker?

---

## Red flags in an answer

- "It's implemented" without a file/test/command.
- A test that asserts a mock was called, with no assertion on graph state.
- "The thesis says it, so it must be true" (the thesis is the target, not the source).
- Concurrency claimed from a single-threaded test.
- Latency claimed from a warm in-process mock instead of the provider.
- Budget/limit answered with a different number in every document.
- A milestone marked done while `make audit` reports "looks complete" but the README says partial (or vice versa).
