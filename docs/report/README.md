# Project report (draft)

Draft of the B.Tech (IT) project report (TIT-495 A, GBPUAT Pantnagar), written to the
department's report standard. One Markdown file per part, in print order:

| File | Contents | Page numbers |
|---|---|---|
| `00-front-matter.md` | Cover, Certificate, Table of Contents, Acknowledgement, Abstract, List of Figures, Abbreviations | None for the first three, then i–iv |
| `01-introduction.md` | Chapter 1 | Arabic numbers from 1 |
| `02-review-of-literature.md` | Chapter 2 (Table 1, feasibility study) | |
| `03-problem-specification.md` | Chapter 3 (Table 2) | |
| `04-implementation.md` | Chapter 4 (Figures 2–9, Tables 3–6) | |
| `05-result-and-discussion.md` | Chapter 5 (Tables 7–9, Figures 10–15) | |
| `06-conclusion.md` | Chapter 6 | |
| `07-references.md` | References | |
| `08-appendix-a-source-code.md` | Appendix A: excerpt of the Allow/Check decision service | |
| `09-appendix-b-hindi-abstract.md` | Appendix B: abstract in Hindi | |
| `10-appendix-c-vitae.md` | Appendix C: one vita per member | |

## Status

The report is complete. Table 9 and the related sentences (abstract, Hindi abstract, §5.3, §6.1)
give the pretrained baseline on public data; update them if fine-tuned results are added later.

## Building the Word and PDF files

Run from `build/` (needs Node, Python and Microsoft Word on Windows):

1. `python draw_figures.py` draws Figures 1, 3, 4 and 9 as SVG in `figures/src/`.
2. `node render_figures.js` renders all figures to PNG (Figure 5 from Mermaid, the rest from SVG).
3. `node build_docx.js` writes `Project_Report.docx`.
4. `powershell -NoProfile -ExecutionPolicy Bypass -File update_fields.ps1` fills the contents
   and figure page numbers and exports `Project_Report.pdf`.

The report must stay under 50 pages; cut words rather than change the font or spacing.

## Formatting for the final Word file

Times New Roman 12 pt, 1.5 line spacing, justified body text, A4. Running header at top right
(`Chapter 1`, `References`, `Appendix A`, ...). Footer with a thin top border:
`DEPARTMENT OF INFORMATION TECHNOLOGY, COLLEGE OF TECHNOLOGY, PANTNAGAR` on the left, page number on the right.
Each chapter opens with its title alone, centred in capitals, with a double line under it.
Cover names in capitals; certificate members as a borderless list. The List of Figures shows all
figures first, then all tables, with bold labels. Figure captions below figures, table captions
above tables. Page numbers in the contents and List of Figures are Word fields, filled by
`update_fields.ps1`.
