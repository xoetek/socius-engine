# Thesis

Everything needed to read, edit or rebuild the master thesis lives here.

| File | Description |
|---|---|
| [`praca inzynierska Marcin Nisio.docx`](praca%20inzynierska%20Marcin%20Nisio.docx) | **Master deliverable** (tracked DOCX) |
| [`praca inzynierska Marcin Nisio.pages`](praca%20inzynierska%20Marcin%20Nisio.pages) | Archival Apple Pages source (local, gitignored) |
| [`ch2-additions.md`](ch2-additions.md) | Chapter 2 additions |
| [`ch3.md`](ch3.md) | Chapter 3 — design |
| [`ch4.md`](ch4.md) | Chapter 4 — implementation and verification |
| [`ch5.md`](ch5.md) | Chapter 5 — conclusions |
| [`SUBMISSION.md`](SUBMISSION.md) | Hardware, provider, reproduction commands, repository map |
| [`REVISION_PLAN.md`](REVISION_PLAN.md) | Chapter structure, content decisions, work remaining |
| [`DOCX_NOTES.md`](DOCX_NOTES.md) | Conversion behaviour, figures/tables, known content issues |
| [`Architektura agentów oparta na bazie grafowej - Google Gemini.pdf`](Architektura%20agent%C3%B3w%20oparta%20na%20bazie%20grafowej%20-%20Google%20Gemini.pdf) | Archival supervision session (local, gitignored) |

## Rebuild the DOCX

```bash
python3 tools/pages_to_docx.py \
  "docs/thesis/praca inzynierska Marcin Nisio.pages" \
  "docs/thesis/praca inzynierska Marcin Nisio.docx"
```

The `.pages` bundle is needed only for the initial import and archival figures. After that, the DOCX
is the master deliverable; chapter 3–5 sources are also kept as Markdown for review.
