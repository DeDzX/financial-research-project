# PDF Table Extraction Assessment

## Objective
Evaluate whether tabular financial and ESG data can be reliably extracted from the PDF corpus using text extraction and table extraction techniques.

## Tools Evaluated
- pypdf: PDF text extraction
- pdfplumber: table extraction
- pdfplumber text-based table detection strategy

## Test 1: Absa ESG Data Sheet
- PDF page tested: Page 3
- pypdf: Text was extracted, but table layout was flattened.
- pdfplumber default extraction: Mostly numerical cells were recovered, with many labels missing.
- pdfplumber text-based strategy: Improved table detection, but labels, numerical values, years and notes were fragmented across cells.
- Conclusion: Extraction was insufficient for reliable structured table reconstruction without further processing.

## Test 2: Tongaat Hulett ESG Report
- PDF page tested: Page 4
- pypdf: Text was extracted with readable row labels, units and yearly values.
- pdfplumber default extraction: Poor row and column reconstruction.
- pdfplumber text-based strategy: Better preservation of table rows, labels, units and year-wise values.
- Conclusion: Text-based table extraction performed relatively well on this page, although empty columns and fragmented headers remained.

## Findings
- PDF table extraction quality varies significantly between documents.
- Text extraction alone does not guarantee preservation of row-column relationships.
- pdfplumber text-based strategies can improve reconstruction for certain tables.
- Extracted tables must be validated before being used for quantitative analysis.
- Complex tables may require OCR, custom parsing, layout-aware processing or manual verification.

## Decision
Retain pypdf as the baseline PDF ingestion and text extraction pipeline.
Use pdfplumber as an exploratory table extraction tool where tables are detected.
Do not treat extracted tables as verified structured financial data without validation.

## Limitations
- Only representative pages were tested.
- No comprehensive benchmark of table extraction accuracy was performed.
- OCR was not implemented.
- Machine-readable table extraction has not been established as reliable across the entire corpus.
