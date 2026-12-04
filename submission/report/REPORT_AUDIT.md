# Report Audit — Final Team-Roles and Alignment Corrections (v5)

## 1. Scope

This is a **targeted correction** of the existing v4 report, not a rebuild. The source remains based on the original `Full_Stack_dev_template/main.tex`, preserved unchanged as `report/v5/MASTER_TEMPLATE_MAIN.tex`.

Only these areas were changed from v4:

1. Added **Team Members and Responsibilities** as Section 1.5 in Chapter 1.
2. Centred certificate and declaration signature tables properly.
3. Centred all figure and table captions explicitly.
4. Added local `\sloppypar` handling for two paragraphs with long unbreakable identifiers.
5. Added `\emergencystretch` for more even justification.
6. Replaced the final PDF with the corrected 25-page output.

Everything else — Times New Roman, RIT header, subject, subject code, three students, genuine screenshots and technical descriptions — was preserved.

### 1.1 Publication note (4 December 2026)
The public GitHub repository publishes the final 25-page PDF, the v5 LaTeX source/common assets and the active evidence. Older drafts (`v2/`, `v3/`, `v4/`, `final_report_*_backup.pdf`), `submission_backup_before_v*` folders and LaTeX build auxiliaries are retained on the recording machine but excluded from Git by `.gitignore`. This prevents a stale report from being mistaken for the final submission.

### 1.2 Final faculty-name correction
The faculty name on the cover page and certificate was corrected to **Hemavathi**. No personal faculty name appears in the declaration or acknowledgement. The source `report/v5/main.tex` was recompiled twice with XeLaTeX and the final PDF remains 25 pages. The previous PDF was retained as `report/final_report_before_faculty_correction_backup.pdf`, with the versioned copy retained as `report/final_report_v5_before_faculty_correction_backup.pdf` and the pre-edit source as `report/v5/main_before_faculty_correction_backup.tex`.

Preserved before changes:

- `submission_backup_before_v5/`
- `report/final_report_v4_backup.pdf`
- `report/REPORT_AUDIT_v4_backup.md`
- `report/v4/` source and PDF
- all earlier backups and rejected screenshots

## 2. Master Template and Project Metadata

| Field | Value |
| --- | --- |
| Master template | `~/Downloads/Full_Stack_dev_template/main.tex` |
| Template copy | `report/v5/MASTER_TEMPLATE_MAIN.tex` |
| Subject | Machine Learning Laboratory |
| Subject code | 24CIL57 - MACHINE LEARNING LABORATORY |
| Faculty | Hemavathi |
| Student 1 | Sanskar Metri — 1MS24CI106 |
| Student 2 | Vikas — 1MS24CI139 |
| Student 3 | Srikar Vellanki — 1MS24CI127 |

Preserved:

- RIT institutional header on every page.
- A4, top 1.55 in, bottom 1 in, left 1.25 in, right 1 in.
- `headheight=75pt`, `headsep=18pt`.
- 1.5 line spacing, justified body text, 0.5 in paragraph indent, `\parskip=0pt`.
- Original chapter/section structure apart from the newly requested team section.
- Roman front matter and Arabic chapters.
- Actual Times New Roman via `\setmainfont{Times New Roman}`; XeLaTeX log confirms `TimesNewRoman`.

## 3. Team Members and Responsibilities

Added as Section **1.5 Team Members and Responsibilities**, immediately after Project Deliverables and before Scope of the Project. A professional four-column table was added with:

- Student name
- USN
- Assigned role
- Responsibilities

The proposed allocation is explicitly marked **subject to team confirmation**. Responsibilities are limited to actual project areas and avoid claims of individual awards or completed achievements:

| Student | Assigned role |
| --- | --- |
| Sanskar Metri | Team Leader – Backend & System Integration |
| Vikas | Frontend Developer – UI & Dashboard |
| Srikar Vellanki | Automation Developer – n8n Workflows & Testing |

Rendered verification: table caption centred at 0.514 page width; table text spans x = 0.158–0.871, inside the 0.879 right margin. All three names and USNs appear correctly in the table and in the front matter (five OCR occurrences each across the document).

## 4. Alignment and Overflow Corrections

### 4.1 Certificate and declaration

The original signature tables were indented and only partially centred. Fixed by using centred `C` column types and `\noindent`.

PDF text-boundary verification:

- Certificate guide/HoD centres: 0.333 and 0.697, symmetrically placed.
- Declaration three-signature centres: 0.2725, 0.5151 and 0.7577, evenly spaced.
- No table text extends beyond the body margins.

### 4.2 Captions

Added `\captionsetup{justification=centering,singlelinecheck=false}`.

All 11 figure captions and 3 table captions inspected. Caption centres measured between 0.513 and 0.515 page width. No caption is left-shifted or right-shifted.

### 4.3 Headings

Chapter centres measured at 0.515–0.516 page width. Section headings start at x = 0.150, matching the left body margin. Heading alignment follows the original template.

### 4.4 Body, tables and images

- Body lines span approximately x = 0.146–0.883, consistent with justified text inside the template margins.
- OCR geometry found **0 body lines** with x < 0.125 or x > 0.905.
- Team table, software/hardware tables and test-case table remain inside margins.
- Screenshots are centred at 0.88 `\textwidth`; OCR text from images spans approximately x = 0.148–0.883.
- Caption y-positions begin after the screenshot content; no text-over-image overlap was detected.
- No blank or near-empty pages were found.

### 4.5 Paragraph spacing and breaks

`\parskip` remains 0 pt and `\onehalfspacing` remains active. Local `sloppypar` was used only where long identifiers caused measurable overfull lines. Figure placement remains `[H]` as in the existing report; no blank pages resulted.

## 5. Screenshots

All earlier genuine screenshots remain unchanged. No screenshot was removed, replaced or regenerated in v5.

- n8n: 8 screenshots (72.7%)
  - `fresh_01_n8n_overview.png`
  - `fresh_02_n8n_workflow_list.png`
  - `fresh_03_n8n_workflow_editor.png`
  - `fresh_04_n8n_credentials.png`
  - `fresh_05_n8n_variables.png`
  - `fresh_06_n8n_executions.png`
  - `fresh_07_n8n_execution_18.png`
  - `fresh_08_n8n_execution_19.png`
- Frontend/backend: 3 screenshots (27.3%)
  - `fresh_09_frontend_planner.png`
  - `fresh_10_coorg_itinerary.png`
  - `fresh_11_backend_config.png`

The 70–80% n8n / 20–30% frontend-backend balance is preserved.

## 6. Compilation and Page-by-Page Verification

- Compiled with XeLaTeX twice from `report/v5/main.tex`; exit code 0, no LaTeX errors.
- Output copied to:
  - `report/final_report_v5.pdf`
  - `report/final_report.pdf`
- Final page count: **25 pages**.
- All 25 pages rendered to PNG with PDFKit.
- Every rendered page was inspected with OCR text and bounding-box geometry:
  - RIT header found on all pages (26 OCR occurrences including the cover repetition).
  - No ChatGPT/OpenAI text found.
  - No blank pages.
  - Correct subject code, faculty and all three students.
  - Captions and chapter headings centred.
  - No body text outside horizontal margins.
  - Team table fits within margins.
- Minor LaTeX box warnings remain:
  - one 11.77 pt overfull warning associated with the header/footer area;
  - one 1.72 pt overfull warning;
  - several underfull warnings inside the team table.
  Geometry checks found no visible horizontal overflow; these warnings do not correspond to text extending beyond page margins.

## 7. Truthfulness and Excluded Evidence

The report continues to state:

- Gemini has no configured key; `ai_source` is `local_estimate`.
- Google Places is `not_configured`.
- SMTP/email is unconfigured and returns HTTP 503.
- The four ChatGPT screenshots remain excluded in `evidence/screenshots/_rejected/`.
- No credential values appear in submission text or JSON evidence.
- No application code, database, Docker volume or published workflow was modified.

## 8. Final Deliverables

| Item | Location |
| --- | --- |
| Required final PDF | `submission/report/final_report.pdf` |
| Versioned PDF | `submission/report/final_report_v5.pdf` |
| LaTeX source | `submission/report/v5/main.tex` |
| Master template copy | `submission/report/v5/MASTER_TEMPLATE_MAIN.tex` |
| Fresh screenshots | `submission/report/v5/screenshots/` |
| Audit | `submission/report/REPORT_AUDIT.md` |
| Pre-v5 backup | `submission_backup_before_v5/` |
| Previous final PDF | `submission/report/final_report_v4_backup.pdf` |
| Previous audit | `submission/report/REPORT_AUDIT_v4_backup.md` |
| Demo video | `submission/video/AI_Travel_Itinerary_Demo.mp4` |
