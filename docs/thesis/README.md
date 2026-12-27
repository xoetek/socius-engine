# Thesis

Everything needed to read, edit or rebuild the master thesis lives here.

| File | Description |
|---|---|
| [`praca inzynierska Marcin Nisio.docx`](praca%20inzynierska%20Marcin%20Nisio.docx) | **Master deliverable** (tracked DOCX) |
| `praca inzynierska Marcin Nisio.pages` | Archival Apple Pages source (local, gitignored; **not tracked**, so not a link) |
| [`ch1.md`](ch1.md) | Chapter 1 — theoretical introduction (rewritten in clean Markdown) |
| [`ch2.md`](ch2.md) | Chapter 2 (2.1–2.6) — analysis and requirements (rewritten in clean Markdown) |
| [`ch2-additions.md`](ch2-additions.md) | Chapter 2 additions (2.7–2.9) |
| [`ch3.md`](ch3.md) | Chapter 3 — design |
| [`ch4.md`](ch4.md) | Chapter 4 — implementation and verification |
| [`ch5.md`](ch5.md) | Chapter 5 — conclusions |
| [`SUBMISSION.md`](SUBMISSION.md) | Hardware, provider, reproduction commands, repository map |
| [`REVISION_PLAN.md`](REVISION_PLAN.md) | Chapter structure, content decisions, work remaining |
| [`DOCX_NOTES.md`](DOCX_NOTES.md) | Conversion behaviour, figures/tables, known content issues |
| `Architektura agentów oparta na bazie grafowej - Google Gemini.pdf` | Archival supervision session (local, gitignored; **not tracked**, so not a link) |

## Rebuild the DOCX

```bash
python3 tools/pages_to_docx.py \
  "docs/thesis/praca inzynierska Marcin Nisio.pages" \
  "docs/thesis/praca inzynierska Marcin Nisio.docx"
```

The `.pages` bundle is needed only for the initial import and archival figures. After that, the DOCX
is the master deliverable; chapter 3–5 sources are also kept as Markdown for review.
