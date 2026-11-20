
from pathlib import Path
import json


PROJECT_ROOT = Path(__file__).resolve().parents[2]

CHUNKS_PATH = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "document_corpus"
    / "chunks.jsonl"
)

with open(CHUNKS_PATH, "r", encoding="utf-8") as file:
    chunks = [json.loads(line) for line in file]

print("Total chunks:", len(chunks))

# 1. Check required fields
required_fields = [
    "chunk_id",
    "document_id",
    "document_name",
    "company",
    "report_year",
    "document_type",
    "pdf_page_number",
    "chunk_index",
    "chunk_text",
    "character_count"
]

missing_fields = [
    chunk["chunk_id"]
    for chunk in chunks
    if any(field not in chunk for field in required_fields)
]

print("Chunks missing required fields:", len(missing_fields))

# 2. Check chunk sizes
sizes = [chunk["character_count"] for chunk in chunks]

print("Minimum chunk size:", min(sizes))
print("Maximum chunk size:", max(sizes))
print("Average chunk size:", round(sum(sizes) / len(sizes), 2))

oversized_chunks = [
    chunk for chunk in chunks
    if chunk["character_count"] > 1200
]

print("Chunks exceeding 1200 characters:", len(oversized_chunks))

# 3. Check empty chunks
empty_chunks = [
    chunk for chunk in chunks
    if not chunk["chunk_text"].strip()
]

print("Empty chunks:", len(empty_chunks))

# 4. Check duplicate chunk IDs
chunk_ids = [chunk["chunk_id"] for chunk in chunks]

duplicate_ids = len(chunk_ids) - len(set(chunk_ids))

print("Duplicate chunk IDs:", duplicate_ids)

# 5. Check metadata
invalid_metadata = [
    chunk for chunk in chunks
    if (
        not chunk["document_name"]
        or not chunk["document_id"]
        or chunk["pdf_page_number"] < 1
        or not chunk["company"]
    )
]

print("Chunks with invalid metadata:", len(invalid_metadata))

# 6. Inspect sample chunks
print("\n" + "=" * 80)
print("SAMPLE CHUNKS")
print("=" * 80)

for chunk in chunks[:3]:
    print("\nChunk ID:", chunk["chunk_id"])
    print("Company:", chunk["company"])
    print("Document:", chunk["document_name"])
    print("Page:", chunk["pdf_page_number"])
    print("Characters:", chunk["character_count"])
    print("-" * 80)
    print(chunk["chunk_text"][:800])

# 7. Inspect one document's chunk distribution
print("\n" + "=" * 80)
print("CHUNK DISTRIBUTION BY DOCUMENT")
print("=" * 80)

distribution = {}

for chunk in chunks:
    name = chunk["document_name"]
    distribution[name] = distribution.get(name, 0) + 1

for name, count in distribution.items():
    print(f"{name}: {count} chunks")
