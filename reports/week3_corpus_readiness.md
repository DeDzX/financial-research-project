# Week 3 — Financial Document Intelligence
## Corpus Readiness Report

### 1. Objective
Prepare a document corpus for financial research intelligence by ingesting PDFs, extracting text, preserving document provenance, validating extraction quality, generating chunks and preparing evidence for downstream retrieval.

### 2. Corpus Overview

| Metric | Result |
|---|---:|
| Documents | 7 |
| Total PDF pages | 346 |
| Extracted characters | 1,268,018 |
| Generated chunks | 1,387 |
| Average chunk size | 1,047.25 characters |
| Maximum chunk size | 1,200 characters |

### 3. Document Processing
- PDF ingestion implemented using pypdf.
- Page-level text extraction implemented.
- Document-level metadata assigned and corrected.
- Page-level extraction quality report generated.
- JSONL-based page corpus generated.

### 4. Extraction Quality
- 331 pages classified as text-extracted.
- 15 pages flagged for low-text/image review.
- Flagged pages manually inspected.
- Low-text pages were primarily covers, section dividers or visually oriented pages.

### 5. Chunking
- Page-aware chunking implemented.
- Target chunk size: 1,200 characters.
- Overlap configured at approximately 200 characters.
- 1,387 chunks generated.
- Maximum chunk size: 1,200 characters.
- No empty chunks detected.
- No duplicate chunk IDs detected.

### 6. Metadata and Traceability
Required metadata includes:
- Chunk ID
- Document ID
- Document name
- Company
- Report year
- Document type
- PDF page number
- Chunk index

Traceability validation results:
- Required fields present: PASS
- Missing required metadata: 0
- Empty chunks: 0
- Duplicate chunk IDs: 0
- Invalid page numbers: 0
- Chunks without matching source pages: 0

### 7. Heading Detection
- Implemented a rule-based heading candidate detector.
- Generated heading candidates across the corpus.
- Filtered candidates using basic text-length and formatting heuristics.
- Reviewed candidate headings across multiple documents.

Limitations:
- Uppercase-based rules miss mixed-case headings.
- Contents pages and table labels can generate false positives.
- Multi-line headings may be fragmented.
- Candidate identification is not equivalent to verified section segmentation.

### 8. Table Extraction Assessment
Tools evaluated:
- pypdf
- pdfplumber default table extraction
- pdfplumber text-based table extraction strategy

Absa ESG data sheet:
- Text-based extraction improved table detection but fragmented labels, values and headers.
- Reconstruction was not sufficiently reliable for direct structured analysis.

Tongaat Hulett ESG report:
- Text-based extraction preserved rows, labels, units and year-wise values more effectively.
- Some empty columns and header fragmentation remained.

Decision:
Retain pypdf as the baseline ingestion tool.
Use pdfplumber selectively for table extraction experiments.
Extracted tables require validation before quantitative use.

### 9. Retrieval Benchmark Preparation
- Created an initial 8-question retrieval test dataset.
- Included expected document IDs, page references and evidence descriptions.
- Questions cover governance, carbon emissions, reporting scope, business model, sustainability and energy indicators.

The benchmark requires manual evidence verification before being used as a definitive retrieval evaluation set.

### 10. Limitations
- Corpus currently contains 7 ESG/sustainability documents.
- Corpus is not yet representative of the 26-company financial modelling dataset.
- Extraction quality is not guaranteed across every page.
- Complex table reconstruction remains unreliable.
- OCR has not been implemented.
- Heading detection is rule-based and exploratory.
- Semantic retrieval and RAG have not yet been implemented.
- Retrieval benchmark references require further manual verification.

### 11. Conclusion
The baseline financial document intelligence ingestion pipeline is implemented and structurally validated. PDF text extraction, page-level provenance, chunk generation, metadata validation, corpus assessment and exploratory heading and table analysis have been completed.

The prepared corpus is ready to serve as the foundation for the next phase: retrieval implementation and evaluation.

### 12. Next Phase
Week 4 — Retrieval-Augmented Generation (RAG):
- Embedding generation
- Vector database/index
- Semantic retrieval
- Retrieval evaluation
- Evidence-grounded answering
- Source citations
- Hallucination controls
