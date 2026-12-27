# Thesis DOCX — master document notes

Sources
- `praca inzynierska Marcin Nisio.pages` — archival Apple Pages bundle (source of the 5 embedded PNG figures 1.1–1.4 and 2.1; text fallback only if `ch1.md`/`ch2.md` are absent).
- `ch1.md`, `ch2.md` — rewritten Markdown sources for chapters 1 and 2 (2.1–2.6).
- `ch2-additions.md` — sections 2.7–2.9 (concurrency, scale, chapter summary).
- `ch3.md`, `ch4.md`, `ch5.md` — updated and copy-edited chapters aligned with `main` (through D86-b).
- `REVISION_PLAN.md`, `../engineering/ARCHITECTURE.md` — content decisions the draft follows.

Deliverable: `praca inzynierska Marcin Nisio.docx` (5 chapters, 25 tables, 5 embedded figures, zero placeholders).

**The DOCX is the master document.** It is a self-contained OOXML package (styles, numbering, footer fields, TOC fields, embedded images — zero external relationships), intended to be edited and submitted as a DOCX. No conversion to Apple Pages is needed or assumed anywhere in the pipeline.

```
python3 tools/pages_to_docx.py "docs/thesis/praca inzynierska Marcin Nisio.pages" "docs/thesis/praca inzynierska Marcin Nisio.docx"
```

The `.pages` bundle is archival and intentionally **not committed** (see `.gitignore`): it is read once to import chapters 1–2 and the original figures. The generated DOCX **is** committed, so the deliverable and the markdown sources live in git while the 4 MB binary input stays local. From then on, content lives in the DOCX (or in `docs/thesis/*.md` for chapters 3–5 and sections 2.7–2.9, if you prefer regenerating over editing the DOCX directly).

## Structure of the produced document

1. Title page, table of contents (field-based page references), chapters 1–5.
2. Chapter 1–2 text comes from the `.pages` bundle, verbatim except for the intentional edits listed below.
3. Chapter 2 additions come from `ch2-additions.md`; chapters 3–5 from the three markdown files.
4. Figures 1.1–1.4 and 2.1 are the original images, embedded with captions and sources.
5. Figure placeholders (dashed boxes) mark diagrams that still have to be drawn: 2.2, 3.1–3.4, 4.1.
6. Tables 2.1–2.4, 3.1–3.11 and 4.1–4.6 are rebuilt/added; tables 4.3–4.6 are measurement templates with `—` cells.

## Edits applied to the original text

1. Renumbered chapter 2: 2.3 WF, 2.4 WN, 2.5 data flow, 2.6 UML, 2.6.1/2.6.2 (removed the duplicate 2.2).
2. Added the goal sentence ("Celem pracy jest zaprojektowanie i implementacja…") to 2.1.
3. Replaced the "wizualne środowisko testowe" scope bullet with the reference adapter + trace viewer.
4. Replaced "dostrajanie (Fine-Tuning)" in the scope bullet with 4-bit + grammar-constrained decoding.
5. Replaced "wytrenowane wagi LoRA" with "model 4-bit z dekodowaniem ograniczonym gramatyką" (2.5 stage 3).
6. Replaced "wagi adaptacyjne (LoRA)" in the activity description and the administrator's "dostrajanie" duty.
7. Fixed `Rysunek 2.X` → `2.1`; restored the missing chapter 1 and 1.1 headings; removed `Dziedzina` and the TOC field cache.
8. Added WF_08–WF_10 and WN_06–WN_07 to tables 2.1/2.2, with the traceability table 2.4.

## What is drafted vs what still requires work

- Chapters 3–5 are complete drafts in academic Polish, aligned with the implementation plan (LPG ontology, truth/belief/visibility, tick engine, concurrency, GraphRAG, System 1/2, deployment, implementation, verification methodology).
- Chapter 4.7 defines the research questions, experiment matrix, metrics and threats, but the result tables (4.3–4.6) are intentionally empty: filling them requires running the benchmark suite. Chapter 5 marks the corresponding verdicts as `[Do uzupełnienia: …]`. These are the only unfinished content items besides the diagrams.
- Five diagrams are placeholders; the originals do not exist in the bundle.
- TOC page numbers are `PAGEREF` fields with `updateFields` enabled: Word refreshes them on open, or after `Ctrl+A`, `F9` (Odwołania → Aktualizuj spis treści). LibreOffice: Narzędzia → Aktualizuj → Wszystko.
- The footer shows `Strona X z Y` using `PAGE` and `NUMPAGES` fields.

## Known content issues still to decide

- §1.4.2–1.4.3 still contain the full SFT/LoRA derivation and the consumer-GPU claim; the draft keeps them as theory, but they contradict the "no training" scope unless rewritten (see `REVISION_PLAN.md` §9.3).
- Tabela 2.1 priorities are reconstructed (WF_06 Must, WF_07 Should); verify against the original sheet.
- Typos in the original: "entrompii", "rząd wymiarowości" without a closing period, quoted "Tabela 1" vs "Tabeli 1".
- `Rys. 1.3` anchor in the source was a stray inline object; the figure is now placed after the paragraph that references it.

## Verification performed

- ZIP integrity and well-formed XML for all parts; `textutil` parses the document.
- 28 tables with consistent column counts (no ragged rows), 62 heading bookmarks with matching TOC references.
- 5 embedded images with MD5-identical bytes to the originals; drawing extents fit the 15.2 × 19.5 cm text area.
- Word count: ≈12 400 (body + tables + TOC); original chapters 1–2 preserved (≈4 150 words before additions).

## Source digest (D61-T3)

DOCX_SOURCE_SHA256: 980d4875cd29893c0ce05c2f257e086e4267d29c1bbafb321084a11404fb1416

The audit freshness check hashes the existing `tools/pages_to_docx.py` plus every
`docs/thesis/ch*.md` in sorted repo-relative POSIX path order (`relpath + NUL + bytes + NUL`, SHA-256)
and compares that digest with the recorded value above. A missing or stale digest is a WARN (never a
FAIL); file mtimes are ignored so checkout timestamp order cannot produce a false warning. Rebuild
the DOCX and update this digest together whenever the sources or conversion script change.
