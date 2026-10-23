# Thesis revision & expansion plan (5-chapter structure)

Companion to [`../engineering/ARCHITECTURE.md`](../engineering/ARCHITECTURE.md). Status: chapters 2.7–2.9 and 3–5 have been drafted into `praca inzynierska Marcin Nisio.docx` (sources in `docs/thesis/`); the remaining work is content review, figures 2.2/3.1–3.4/4.1 and filling the measurement tables in 4.7. Target: finish ch. 2, write ch. 3 (Projekt), ch. 4 (Implementacja + weryfikacja), ch. 5 (Podsumowanie i wnioski), without letting the text drift from what the code will actually do.

**Governing rule:** ch. 2 defines *what must hold* (requirements + measurable constraints), ch. 3 defines *how it is built* (design decisions + diagrams), ch. 4 shows *that it was built and what it does* (code + measurements), ch. 5 answers *whether the thesis claim holds*. Every design element traces left to a requirement and right to a test/figure. If something has no requirement and no test, it does not belong in the thesis.

---

## 1. Target structure and page budget

| Ch. | Title | Pages | Status | Can be written |
|---|---|---|---|---|
| 1 | Wprowadzenie teoretyczne | 12–14 | exists, needs cuts + 2 additions | now |
| 2 | Analiza systemu i określenie wymagań | 12–14 | ~70 %, needs renumbering + 2 new subsections | now |
| 3 | Projekt systemu | 14–16 | not written | now (design is decided in the plan) |
| 4 | Implementacja i weryfikacja | 18–22 | not written | skeleton now, fill per milestone |
| 5 | Podsumowanie i wnioski | 3–4 | not written | last 1–2 weeks |

Front/back matter: streszczenie PL + abstract EN, słowa kluczowe, spis rysunków/tabel, wykaz skrótów, bibliografia (30–40 poz.), załączniki (DDL, schema JSON, CLI, przykładowy trace, CSV z benchmarku), oświadczenie.

**Results placement.** With a 5-chapter structure, put empirical verification in **4.7–4.8** (`Weryfikacja i wyniki badań`, `Dyskusja wyników`) and keep ch. 5 synthetic. Do **not** create a 6th chapter unless the supervisor requires it; if they do, split ch. 4 into `4 Implementacja` and `5 Badania`, shifting conclusions to 6 — decide this *before* writing ch. 4, because it changes all figure numbering.

---

## 2. Chapter 1 — revision (not expansion)

Keep the theory, change its centre of gravity (the plan's D1–D11).

| Action | Where | Detail |
|---|---|---|
| **Cut** | 1.4.2–1.4.3 | LoRA/PEFT formulas and QLoRA hyperparameters shrink to ~1 page: "optymalizacja kosztem dostrajania — poza zakresem implementacji". Keep the citation, drop the derivation. |
| **Rewrite the claim** | 1.4.3 last paragraph | It currently promises consumer-GPU SFT. Replace with: this work uses a pretrained 4-bit instruct model + constrained decoding; fine-tuning is future work. |
| **Expand** | 1.3.3 | Add 6–10 sentences on *visibility* ("prawo wiedzy"): why topological scoping beats top-k similarity, and that the agent sees only what it could know. This is the theoretical hook for WF_08. |
| **Add** | new 1.3.4 or 1.5.x | Two paragraphs on agent-state consistency in multi-agent systems (desynchronisation, lost update, poisoning) — motivation for ch. 2.7 and ch. 3.5. |
| **Fix** | 1.3 opening | It says "ograniczeń okna kontekstowego (opisanego w sekcji 1.1)" — should be 1.2.2. |
| **Fix** | 1.5 / Table 1 | Extend the conclusions paragraph with the visibility model and the "no single global truth" finding; keep the table as is. |
| **Fix** | typos | "entrompii" → "entropii"; "rząd wymiarowości" → "rząd macierzy"; the sentence ending "…niski wewnętrzny rząd wymiarowości" needs a period before "Zamiast aktualizować…". |

Do **not** add new theory for things the implementation no longer does (no adapter training, no distributed systems theory).

---

## 3. Chapter 2 — completion

### 3.1 Renumbering (mandatory)

The draft has **two sections numbered 2.2** and a shifted chain. Target:

| Draft | Target |
|---|---|
| 2.1 Przedmiot badań, cel, ramy | 2.1 (unchanged, add the refined goal sentence) |
| 2.2 Identyfikacja interesariuszy i aktorów | 2.2 |
| 2.2 Analiza wymagań funkcjonalnych | **2.3** |
| 2.3 Analiza wymagań niefunkcjonalnych | **2.4** |
| 2.4 Architektura przepływu danych | **2.5** |
| 2.5 Modelowanie systemu (UML) | **2.6** |
| 2.5.1 / 2.5.2 | **2.6.1 / 2.6.2** |
| — | **2.7 Współbieżność i spójność jako wymaganie** |
| — | **2.8 Skala symulacji i budżet obliczeniowy** |
| — | **2.9 Podsumowanie rozdziału** |

### 3.2 Content changes

- **2.1** — replace the scope bullet "Implementacja wizualnego środowiska testowego" with "referencyjny adapter środowiska + przeglądarka śladów (trace viewer)"; add one sentence that the core is headless and the environment/UI are adapters. Add the refined goal sentence.
- **2.2** — add the **Narrator (System 2)** actor; state that the orchestrator is deterministic code, not a model (one sentence now, justified in 2.7).
- **2.3 (WF table)** — rebuild the table with explicit MoSCoW and 5 columns (ID, moduł, wymaganie, priorytet, kryterium weryfikacji). Recommended additions:
  - **WF_08** (Must) — widoczność wiedzy: kontekst agenta zawiera wyłącznie fakty, do których ma on prawo w danym ticku (graf + ACL).
  - **WF_09** (Should) — cykl życia zadań: wybór, statusy, przypisanie, brak „wymyślania” zadań przez model.
  - **WF_10** (Could) — asynchroniczna refleksja Systemu 2 (refleksja, zdarzenia globalne, generowanie zadań).
  - Mark **WF_07** (LoRA) as *poza zakresem implementacji / praca przyszła*.
- **2.4 (WN table)** — keep WN_01–WN_05, reword WN_05 to deployment flexibility (offline mode required, API allowed), add:
  - **WN_06** (Should) — skalowalność: symulacja ~1000 agentów, 100 przebiegów w zadanym czasie na jednym hoście (aktywacja + batching).
  - **WN_07** (Must) — powtarzalność i audytowalność: deterministyczne ziarna, ślad decyzji, replay.
  - Clarify WN_01 as an SLO (p95, batch size, hardware) and note that the local profile is the measured one.
- **2.5** — keep the five-stage flow, but correct stage 3: it says the model uses "wytrenowane wagi LoRA"; change to "model 4-bit z dekodowaniem ograniczonym gramatyką". Add a sixth line for the asynchronous System 2 branch.
- **2.6 (UML)** — redraw rather than describe: one use-case diagram (existing, needs caption Rys. 2.1), one activity diagram with swimlanes (existing, caption Rys. 2.2), and **one sequence diagram for the two-agent conflict** (new; this is your 2.7 visual). Add a class/component diagram only if ch. 3 does not already carry one — avoid duplication.
- **2.7 (new, 1.5–2 pp)** — *analysis*, not design: the concurrency scenarios (two agents mutate one edge; same task claimed twice; duplicate event; crash between commit and dispatch), why they threaten SSoT, and quality attributes required (atomicity, isolation, determinism). Present a **conflict-scenario table** (scenario → risk → required guarantee). Mechanisms belong to ch. 3.5/4.4.
- **2.8 (new, 1–1.5 pp)** — the scale envelope: the 83-hour naive calculation, why per-turn LLM calls cannot scale linearly, and the derived requirement (selective activation, batching, bounded budgets). This is a *requirement derivation*, not an algorithm description; the algorithm is 3.4/4.6.
- **2.9** — 8–10 sentence summary, each paragraph forwarding to ch. 3 ("wymagania X przekładają się na decyzję projektową Y").

### 3.3 Tables to fix in ch. 2

- The WF table in the draft has jumbled priority column and 1–7 IDs; restate it fully (do not patch cells).
- Add a **traceability table** at the end of 2.4 or 2.9: requirement → design section (ch. 3) → verification (ch. 4). This single table is what makes the thesis read as engineering rather than a report; it also protects you at the defence.
- Captions: "Tabela 2.1." and "Tabela 2.2." consistently; every table referenced in text.

---

## 4. Chapter 3 — Projekt (outline)

Write it as decisions with alternatives, not as a manual. Each subsection ends with one sentence: "Wybór X realizuje wymaganie Y i jest weryfikowany w Z."

| § | Title | Pages | Content | Figures/tables |
|---|---|---|---|---|
| 3.1 | Architektura systemu i zasady projektowe | 2 | 4 layers, headless core + adapter, single writer, bounded resources, determinism; component map | Rys. 3.1 warstwy; Tab. 3.1 komponenty→odpowiedzialność→WF |
| 3.2 | Stos technologiczny i uzasadnienie wyboru | 2–2.5 | Python/FastAPI/Pydantic; Neo4j 5 vs Memgraph vs RDBMS; llama.cpp vs vLLM; GBNF; Docker. Include **rejected alternatives** with one-line reasons. Provider abstraction (local/remote). | Tab. 3.2 porównanie baz; Tab. 3.3 silniki inferencji |
| 3.3 | Model danych: ontologia LPG | 3 | labels, properties, edges, constraints/indexes; **truth vs belief vs claim**; visibility ACL; task lifecycle; provenance; append-only facts | Rys. 3.2 diagram ontologii; Tab. 3.4 słownik własności; Tab. 3.5 ograniczenia |
| 3.4 | Deterministyczny orkiestrator | 2.5 | tick state machine (incl. ACTIVATE/BATCH), event queue, activation policy, batching, budgets, degradation ladder | Rys. 3.3 FSM; Tab. 3.6 budżety |
| 3.5 | Współbieżność, izolacja i rozwiązywanie konfliktów | 2.5–3 | tick barrier, per-agent queue, leases, optimistic versioning, lock order, outbox, conflict-policy table, retry/recovery | Rys. 3.4 sekwencja wyścigu dwóch agentów; Tab. 3.7 polityki konfliktów |
| 3.6 | Kontrakty danych i potok walidacji | 2.5 | JSON Schema, action union, semantic validation, repair loop, truth gate (BELIEF vs TRUTH_FACT) | Tab. 3.8 kody błędów; listing schematu |
| 3.7 | Warstwa wnioskowania i GraphRAG | 2.5 | S1/S2 split, context builder with TRUTH/BELIEF sections and truncation priority, grammar decoding, provider profiles, batch/cache | Rys. 3.5 potok kontekstu; Tab. 3.9 budżety tokenów |
| 3.8 | Wdrożenie lokalne i profile uruchomieniowe | 1.5 | compose services, VRAM/CPU envelopes, `thesis-local` vs `integrator-*`, offline guarantees | Rys. 3.6 wdrożenie; Tab. 3.10 profile |
| 3.9 | Podsumowanie decyzji projektowych | 1 | ADR-style table: decision → alternative → reason → requirement | Tab. 3.11 decyzje |

Rules:

- Do not repeat ch. 1 theory; cite it.
- Do not paste code in ch. 3 (only contracts/schema excerpts ≤ 10 lines).
- Every figure gets a sentence in the text that says what the reader should notice, not just "przedstawiono na rysunku".
- The provider question is a *deployment variant* subsection, not a new architecture.

---

## 5. Chapter 4 — Implementacja i weryfikacja (outline)

The chapter has two halves: **4.1–4.6 implementation**, **4.7–4.8 verification/results**. Target the verification half at ~40 % of the chapter; it is what earns the grade.

| § | Title | Pages | Content |
|---|---|---|---|
| 4.1 | Środowisko, struktura repozytorium, konwencje | 1.5 | Python/uv, package layout, CLI, CI, config profiles; one tree listing |
| 4.2 | Warstwa trwałości i GraphRAG | 2.5 | migrations, repository (no generic execute), query library, budget/truncation, serializer, visibility filter; excerpt of the ego query |
| 4.3 | Rdzeń orkiestracji | 3 | tick loop, activation, batching, validators, repair loop; short pseudocode + real excerpt of the gatekeeper transaction |
| 4.4 | Współbieżność i spójność w kodzie | 2.5 | lease + version guard, outbox, conflict handling, recovery; show the race test and its assertion |
| 4.5 | Integracja wnioskowania | 2 | client/provider abstraction, GBNF generation/validation, batch mapping, warm-up; prompt assets and versioning |
| 4.6 | Adapter środowiska, świat demo i CLI | 2 | `BaseEnvironmentAdapter`, scripted/procedural world, `socius run/replay/conflict-test`; screenshot of CLI/trace, not a GUI |
| 4.7 | Metodyka weryfikacji i wyniki | 5–6 | RQ/hypotheses, hardware, configs, seeds, metrics definitions, then results: TTFT CDF, context tokens, scale curve, baseline comparison (GraphRAG vs vector vs full), consistency/concurrency results, provider variant (optional) |
| 4.8 | Dyskusja wyników i ograniczenia | 1.5–2 | what the numbers do and do not prove; threats (hardware, model drift, scenario size, LLM-judge bias) |

Verification content requirements:

- State the **research questions** explicitly (4 RQs from the plan: retrieval precision, corruption containment, scale feasibility, latency SLO) and answer each with one figure/table.
- Report **p50/p95/p99**, not means; n, seeds, hardware, batch size, model hash.
- Negative results are results: if 1 000 agents miss the 30-minute target, plot throughput vs activation and report the achieved envelope. Do not silently drop the claim.
- Separate **local** measurements from remote-provider runs; label exploratory runs.
- Include one **injected-corruption experiment** (model emits a false fact / invalid id / Cypher-like string → system rejects, graph unchanged). This is the most persuasive evidence for WF_01 and it is cheap to run.
- Include the concurrency suite result (6 scenarios × 20 repeats, 0 anomalies) with the exact command.

---

## 6. Chapter 5 — Podsumowanie i wnioski (outline)

| § | Content |
|---|---|
| 5.1 | What was built, in 6–8 sentences; scope actually delivered vs planned (headless core, graph SSoT, GraphRAG, S1/S2, activation, no fine-tuning) |
| 5.2 | Answers to the research questions (one short paragraph each, referencing 4.7 tables/figures) |
| 5.3 | Contributions: (a) gatekeeper + truth/belief separation as a corruption-containment mechanism, (b) visibility-scoped GraphRAG, (c) concurrency model for multi-agent graph state, (d) activation/batching envelope for 1 000 agents |
| 5.4 | Limitations: 4-bit model quality, single-host, synthetic world, no human evaluation, LoRA not trained, latency only on reference GPU |
| 5.5 | Future work: LoRA/PEFT, distributed ticks, richer environments, learned activation, human-in-the-loop UI, larger ontologies |
| 5.6 | Closing paragraph tying back to the goal sentence from 2.1 |

Do not introduce new results or new citations in ch. 5.

---

## 7. Evidence map (what must exist before each section can be written)

| Thesis location | Evidence | Plan milestone |
|---|---|---|
| 2.3/2.4 tables | frozen requirement list | now |
| 2.7 conflict table | scenarios derived from the design | now |
| 2.8 scale envelope | arithmetic only | now |
| 3.3 ontology figure | `V001`+`V002` DDL, seed world | M1 |
| 3.4 FSM figure | tick state machine implementation | M2 |
| 3.5 race sequence | `tests/concurrency/` green | M3 |
| 3.6 schema table | `AgentDecision` JSON Schema + GBNF hash | M3–M4 |
| 3.7 context pipeline | budget/truncation tests | M1, M5 |
| 3.10 profiles table | compose + measured VRAM | M4 |
| 4.2–4.6 code excerpts | implementation of M1–M7 | M1–M7 |
| 4.7.1 TTFT | `bench/ttft.py`, n=200, p50/p95/p99 | M4 |
| 4.7.2 context | tokens/turn ≤ budget | M5 |
| 4.7.3 scale | `scale` × 100 passes, agents/s | M6 |
| 4.7.4 baselines | 30-run matrix (graphrag/vector/full) | M8 |
| 4.7.5 consistency/concurrency | 6 race scenarios + checker report | M3, M8 |
| 4.7.6 corruption injection | adversarial suite | M8 |
| 5.2 | all of the above | M9 |

---

## 8. Writing sequence (10 weeks, parallel to the implementation plan)

| Week | Write | Notes |
|---|---|---|
| 1 | ch. 2 renumbering; 2.3/2.4 tables; 2.7 (concurrency analysis); 2.8 (scale) | requirements freeze at end of week 1 |
| 2 | ch. 2.1/2.2/2.5/2.6 edits + 2.9 summary; **ch. 1 cuts** | ch. 2 done and frozen |
| 2–3 | ch. 3.1–3.3 (architecture, stack, ontology) | can be written before code exists, because the design is decided |
| 4 | ch. 3.4–3.6 (orchestrator, concurrency, contracts) | align with M3 |
| 5 | ch. 3.7–3.9 (inference, deployment, ADR summary) | ch. 3 done by end of week 5 |
| 5–7 | ch. 4.1–4.4 as the modules land | write the section the same week the module is finished; screenshots/excerpts at that moment |
| 7–8 | ch. 4.5–4.6; 4.7 methods subsection | methods written before results exist (prevents post-hoc storytelling) |
| 8–9 | ch. 4.7 results, 4.8 discussion | generate figures from CSV, never hand-draw |
| 10 | ch. 5; abstract; front/back matter; numbering; proofread | abstract last |

Practical habit: keep a `thesis/results/` folder with one CSV + one figure per experiment and a `claims.md` mapping each sentence-level claim to a file. It removes the end-of-thesis panic and makes the defence trivial.

---

## 9. Editorial checklist

1. Requirements: one table, explicit MoSCoW, no unreadable cells; WF_07 future; WN_01 as an SLO.
2. Every figure/table: numbered, captioned, referenced in text, source given ("Źródło: opracowanie własne").
3. Remove the "Dziedzina" placeholder heading.
4. Fix `Rysunek 2.X` and add the missing activity-diagram caption.
5. Unify "Tabela 1." / "Tabela 2.1." style and "Rysunek"/"Rys." usage.
6. Citations: numeric IEEE-style, every borrowed claim cited; LoRA/QLoRA/GraphRAG/Lost-in-the-Middle/Generative Agents/Neo4j/llama.cpp must have sources.
7. Terminology: "halucynacja" vs "konfabulacja", "SSoT", "LPG", "GraphRAG", "System 1/2" — define once in a skróty table and be consistent.
8. Do not write "zapobiega halucynacjom" — write "ogranicza przenoszenie błędnych treści do pamięci" (the mechanism contains, it does not eliminate).
9. Do not write "1000 agentów w czasie rzeczywistym" — the claim is a scaling study with measured wall clock and explicit non-goals.
10. Do not promise LoRA training anywhere in ch. 2–5; only future work.

---

## 10. If measurements disappoint

| Situation | Response in the thesis |
|---|---|
| TTFT p95 > 1 500 ms | report the achieved distribution and the bounding factors (context size, batch, hardware); restate WN_01 as a target with a measured gap |
| Scale target missed | publish the throughput-vs-activation curve and the achieved agent count; argue the architecture, not the number |
| Baseline not dramatically better | report per-metric differences honestly (context tokens, false matches, latency) and treat the result as "comparable precision at lower cost" |
| Semantic validity < 100 % | show grammar guarantees syntax, repair loop recovers semantics; report the residual rate and its causes |
| Too few runs | 5 seeds minimum; state n and CI; never report a single run as a result |

---

## 11. What to do this week

1. Freeze requirements: update 2.3/2.4 tables (incl. WF_08–WF_10, WN_06–WN_07) and add the traceability table.
2. Renumber ch. 2 and drop the duplicate 2.2.
3. Write 2.7 and 2.8 (2–3 pages total) — they are pure analysis and unblock ch. 3.
4. Cut ch. 1 §1.4.2–1.4.3 to one page and fix the "trained LoRA" claim in 2.5.
5. Draft the ch. 3 table of contents from §4 above and start 3.1–3.3.
