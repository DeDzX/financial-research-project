
from pathlib import Path
from pypdf import PdfReader
import json
import csv


DOCUMENT_METADATA = {
    "2021ESG.pdf": {
        "company": "Tongaat Hulett",
        "report_year": 2021,
        "document_type": "ESG Report"
    },
    "2022-Absa-Group-limited-Environmental-Social-and-Governance-Data-sheet.pdf": {
        "company": "Absa Group",
        "report_year": 2022,
        "document_type": "ESG Data Sheet"
    },
    "Clicks-Sustainability-Report-2022.pdf": {
        "company": "Clicks Group",
        "report_year": 2022,
        "document_type": "Sustainability Report"
    },
    "DISTELL ESG Appendix 2022.pdf": {
        "company": "Distell",
        "report_year": 2022,
        "document_type": "ESG Appendix"
    },
    "ESG-spreads.pdf": {
        "company": "Impala Platinum Holdings Limited",
        "report_year": 2023,
        "document_type": "ESG Report"
    },
    "picknpay-esg-report-spreads-2023.pdf": {
        "company": "Pick n Pay",
        "report_year": 2023,
        "document_type": "ESG Report"
    },
    "SASOL Sustainability Report 2023 20-09_0.pdf": {
        "company": "Sasol",
        "report_year": 2023,
        "document_type": "Sustainability Report"
    }
}

# Project root directory
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Raw PDF directory
PDF_DIR = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "RAG_QA"
    / "Structured data-20250319T105519Z-001"
    / "Structured data"
)

# Output directory
OUTPUT_DIR = PROJECT_ROOT / "data" / "processed" / "document_corpus"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

JSONL_PATH = OUTPUT_DIR / "pages.jsonl"
REPORT_PATH = OUTPUT_DIR / "page_quality_report.csv"


def classify_page(text, image_count):
    character_count = len(text.strip())

    if character_count >= 100:
        return "text_extracted"

    elif image_count is None or image_count > 0:
        return "low_text_image_review"

    else:
        return "low_text_no_image_review"


def ingest_pdfs():
    pdf_files = sorted(PDF_DIR.glob("*.pdf"))

    if not pdf_files:
        raise FileNotFoundError(f"No PDFs found in {PDF_DIR}")

    page_records = []
    quality_records = []

    for pdf_path in pdf_files:
        print(f"Processing: {pdf_path.name}")

        metadata = DOCUMENT_METADATA.get(
            pdf_path.name,
            {
                "company": "Unknown",
                "report_year": None,
                "document_type": "Unknown"
            }
        )

        reader = PdfReader(pdf_path)

        for page_index, page in enumerate(reader.pages):
            text = page.extract_text() or ""

            # pypdf image count is not currently implemented
            image_count = None

            status = classify_page(text, image_count)

            record = {
                "document_id": pdf_path.stem,
                "document_name": pdf_path.name,
                "company": metadata["company"],
                "report_year": metadata["report_year"],
                "document_type": metadata["document_type"],
                "pdf_page_number": page_index + 1,
                "text": text,
                "character_count": len(text.strip()),
                "image_count": image_count,
                "extraction_status": status
            }

            page_records.append(record)

            quality_records.append({
                "document_name": pdf_path.name,
                "pdf_page_number": page_index + 1,
                "character_count": len(text.strip()),
                "image_count": image_count,
                "extraction_status": status
            })

    # Save page-level text as JSONL
    with open(JSONL_PATH, "w", encoding="utf-8") as file:
        for record in page_records:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")

    # Save extraction quality report as CSV
    with open(REPORT_PATH, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=quality_records[0].keys()
        )
        writer.writeheader()
        writer.writerows(quality_records)

    # Summary
    print("\nIngestion completed!")
    print(f"PDFs processed: {len(pdf_files)}")
    print(f"Total pages: {len(page_records)}")

    print(
        "Pages with extracted text:",
        sum(r["extraction_status"] == "text_extracted"
            for r in page_records)
    )

    print(
        "Pages needing image review:",
        sum(r["extraction_status"] == "low_text_image_review"
            for r in page_records)
    )

    print(
        "Pages with little text and no images:",
        sum(r["extraction_status"] == "low_text_no_image_review"
            for r in page_records)
    )

    print(f"\nCorpus saved to: {JSONL_PATH}")
    print(f"Quality report saved to: {REPORT_PATH}")


if __name__ == "__main__":
    ingest_pdfs()
