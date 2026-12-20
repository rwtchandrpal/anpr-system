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
| `08-appendix-a-source-code.md` | Appendix A: three key modules, copied from the repo | |
| `09-appendix-b-hindi-abstract.md` | Appendix B: abstract in Hindi | |
| `10-appendix-c-vitae.md` | Appendix C: one vita per member | |

## Still to do before printing

Search the files for `<`, `[PLACEHOLDER` and `[VERIFY`.

- **Team details**: names, ID numbers, guide name and designation, month and year (cover,
  certificate, acknowledgement, reference 52), and each member's vita and photograph.
- **Results**: Table 9 (accuracy), the related sentences in the abstract, Hindi abstract,
  §5.3 and §6.1, once the locked test set and fine-tuning are done. Do not invent numbers.
- **Screenshots**: Figures 10–15, using the demo data in `docs/demo/` (no real plates).
- **Checks**: current HOD, Dean and faculty names; permission status (§4.1); Gantt bars
  against actual dates; that the GitHub repository is public; reference titles marked
  `[VERIFY]`; installed library versions.
- **Diagrams**: the Mermaid figures render on GitHub and in VS Code. For Word, export each as
  PNG (e.g. `npx @mermaid-js/mermaid-cli -i in.mmd -o out.png`). Redraw Figure 8 as a proper
  UML use case diagram.

## Formatting for the final Word file

Times New Roman 12 pt, 1.5 line spacing, justified body text. No running header. Footer with a
thin top border: `Deptt. of IT, COT, Pantnagar` on the left, page number on the right. Chapter
titles centred in capitals with `Chapter X` right-aligned above a horizontal rule. Figure
captions below figures, table captions above tables. Fill the page numbers in the Table of
Contents and List of Figures after layout.
