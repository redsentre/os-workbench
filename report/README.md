# Report sources

This folder builds the mini-project report for **OS Workbench: An Interactive C and Browser-Based Simulator for the Producer–Consumer Problem Using Semaphores** in two formats from one set of content blocks. The report is structured around the main producer–consumer experiment; the other nine experiments are summarised as optional extensions.

- `OS_Workbench_Project_Report.pdf` — primary deliverable. A4, 38 pages: front matter i–vi (cover, certificate, declaration, acknowledgement, abstract, one-page table of contents on vi) and main matter Page 1–32 (Chapters 1–7, References, Appendix A, Appendix B with the source of `p3_producer_consumer.c` only). The table of contents is static and was checked against the rendered PDF; chapter and section bookmarks are embedded.
- `OS_Workbench_Project_Report.docx` — editable Word version with the same text, tables, figures, code and headings (Heading 1 / Heading 2 styles, two sections with Roman front-matter and Arabic main-matter numbering, running header on main pages). The table of contents is a Word `TOC` field. Open it in Microsoft Word, right-click the table of contents and choose **Update Field** to populate page numbers. The DOCX was validated by reopening it with python-docx and checking its structure; it was not rendered in Word or LibreOffice during preparation.

## Rebuilding

From this directory (`os-workbench/report`):

```bash
pip install reportlab python-docx pillow
python3 make_diagrams.py        # optional: regenerate assets/fig-architecture.png and fig-lifecycle.png
python3 build_report_pdf.py     # two-pass PDF build with TOC page numbers
python3 build_docx.py           # DOCX build
```

`pymupdf` is optional and was used only for checking the PDF output.

## Source files

| File | Contents |
|---|---|
| `meta.py` | Title, team, college, guide, HOD, principal, abstract, declaration, acknowledgement |
| `report_blocks.py` | Small block model (`h1`, `h2`, `p`, `bullets`, `numbered`, `table`, `figure`, `code`, `callout`, `pagebreak`) |
| `content_ch12.py` | Chapter 1 (Introduction) and Chapter 2 (Background: Producer–Consumer, Semaphores and the Course Notes) |
| `content_ch34.py` | Chapter 3 (System Design and Architecture) and Chapter 4 (Implementation) |
| `content_ch5.py` | Chapter 5 (Results and Discussion) with Figures 5.1–5.2 and the optional-module summary |
| `content_ch67.py` | Chapter 6 (Testing), Chapter 7 (Conclusion and Future Work), References, Appendix A, Appendix B introduction |
| `report_content.py` | Assembles all chapters in order and appends the Appendix B listing directly from `../c/p3_producer_consumer.c`; wraps long code lines for the page width |
| `build_report_pdf.py` | ReportLab builder: fonts, page templates, two-pass TOC, tables, figures, code boxes |
| `build_docx.py` | python-docx builder with OOXML child-order normalisation |
| `make_diagrams.py` | Pillow generator for the two vector-style diagrams in `assets/` |

Screenshots are read from `../screenshots/`: the main experiment uses `03-producer-consumer.png` and `03b-producer-wait.png`; the optional captures `01`, `02` and `04`–`10` remain in the folder.

## PDF build notes

- Fonts are taken from `../public/fonts/` (IBM Plex Sans, IBM Plex Mono, Newsreader), the same family used by the web interface.
- A4 with 66 pt left / 64 pt right margins and a 465 pt text column. Code lines are wrapped at 96 characters to fit at 7.5 pt IBM Plex Mono.
- Pass 1 records the physical page of every heading; pass 2 rebuilds the contents rows with printed page numbers (physical page minus the six front-matter pages). The build prints the first main page and the last main page as a sanity check. All 45 contents rows fit on one page.
- Figures and tables are kept with their captions. Short code blocks (up to 24 lines) stay whole; longer listings split across pages inside the shaded code box.
- Front-matter pages use lower-case Roman numerals in the footer and have no header; main pages carry the running title, department/academic-year line and `Page N`.

## DOCX build notes

- Body text is Calibri 10.5 pt, chapter titles Georgia 22 pt, tables and captions Calibri 8–8.7 pt, code Consolas 7.5 pt with a shaded/bordered paragraph.
- Section 1 holds the cover, certificate, declaration, acknowledgement, abstract and table of contents with `lowerRoman` page numbering and a different (empty) first-page footer. Section 2 holds the main matter with `decimal` numbering restarting at 1, an unlinked header and a centred `Page N` footer.
- After all content is assembled, child elements of `pPr`, `rPr`, `tblPr`, `tcPr` and `trPr` are sorted into schema order so that Word opens the file without repair prompts. The file was reopened with python-docx after generation to confirm 306 paragraphs, 22 tables, 4 images and 2 sections.

## Checking checklist

The final PDF was checked by rendering every page to images and reviewing the page sheets, and programmatically by comparing all 41 chapter/section bookmark pages with the printed table-of-contents numbers (all matched), checking page footers, code-line widths and table-header wrapping.
