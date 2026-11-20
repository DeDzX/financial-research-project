
from pathlib import Path
import json

PROJECT_ROOT = Path(__file__).resolve().parents[2]

JSONL_PATH = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "document_corpus"
    / "pages.jsonl"
)

with open(JSONL_PATH, "r", encoding="utf-8") as file:
    pages = [json.loads(line) for line in file]

# Select one readable page from each document
selected_pages = []
seen_documents = set()

for page in pages:
    if (
        page["extraction_status"] == "text_extracted"
        and page["document_name"] not in seen_documents
    ):
        selected_pages.append(page)
        seen_documents.add(page["document_name"])

print("=" * 80)
print("ONE SAMPLE PAGE PER DOCUMENT")
print("=" * 80)

for page in selected_pages:
    print(f"\nDocument: {page['document_name']}")
    print(f"Company: {page['company']}")
    print(f"Report year: {page['report_year']}")
    print(f"PDF Page: {page['pdf_page_number']}")
    print("-" * 80)
    print(page["text"][:1500])
