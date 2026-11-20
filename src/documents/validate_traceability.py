import json
from pathlib import Path
import pandas as pd

pages_path = Path("data/processed/document_corpus/pages.jsonl")
chunks_path = Path("data/processed/document_corpus/chunks.jsonl")

def read_jsonl(path):
    with path.open("r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]

pages = read_jsonl(pages_path)
chunks = read_jsonl(chunks_path)

pages_df = pd.DataFrame(pages)
chunks_df = pd.DataFrame(chunks)

print("=" * 60)
print("EVIDENCE TRACEABILITY VALIDATION")
print("=" * 60)

required_fields = [
    "chunk_id",
    "document_id",
    "document_name",
    "company",
    "report_year",
    "pdf_page_number",
    "chunk_text"
]

missing_fields = [
    field for field in required_fields
    if field not in chunks_df.columns
]

print("\nMissing chunk columns:", missing_fields)

if missing_fields:
    print("\nCannot proceed: required columns are missing.")
    print("Available columns:", list(chunks_df.columns))
    raise SystemExit(1)

missing_metadata = chunks_df[required_fields].isnull().sum()

print("\nMissing values in required fields:")
print(missing_metadata)

empty_text = chunks_df["chunk_text"].astype(str).str.strip().eq("")
print("\nEmpty chunks:", empty_text.sum())

duplicate_ids = chunks_df["chunk_id"].duplicated().sum()
print("Duplicate chunk IDs:", duplicate_ids)

invalid_pages = (
    pd.to_numeric(chunks_df["pdf_page_number"], errors="coerce").isnull()
    | (pd.to_numeric(chunks_df["pdf_page_number"], errors="coerce") < 1)
)
print("Invalid page numbers:", invalid_pages.sum())

page_keys = set(
    zip(pages_df["document_id"], pages_df["pdf_page_number"])
)

chunk_keys = list(
    zip(chunks_df["document_id"], chunks_df["pdf_page_number"])
)

unmatched = [key for key in chunk_keys if key not in page_keys]

print("Chunks without matching source pages:", len(unmatched))

if unmatched:
    print("\nSample unmatched references:")
    print(unmatched[:10])

print("\n" + "=" * 60)
print("VALIDATION SUMMARY")
print("=" * 60)

checks = {
    "Required fields present": len(missing_fields) == 0,
    "No missing required metadata": missing_metadata.sum() == 0,
    "No empty chunks": empty_text.sum() == 0,
    "No duplicate chunk IDs": duplicate_ids == 0,
    "Valid page numbers": invalid_pages.sum() == 0,
    "Source pages matched": len(unmatched) == 0,
}

for name, result in checks.items():
    print(f"{name}: {'PASS' if result else 'FAIL'}")

print("\nOverall:", "PASS" if all(checks.values()) else "FAIL")
