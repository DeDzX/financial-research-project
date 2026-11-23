import json
from pathlib import Path

project_root = Path(__file__).resolve().parents[2]

corpus_path = (
    project_root
    / "data"
    / "processed"
    / "document_corpus"
    / "chunks.jsonl"
)

targets = {
    ("2021ESG", 4),
    ("2021ESG", 8),
    ("2021ESG", 14),
    ("2022-Absa-Group-limited-Environmental-Social-and-Governance-Data-sheet", 3),
    ("2022-Absa-Group-limited-Environmental-Social-and-Governance-Data-sheet", 24),
}

with open(corpus_path, "r", encoding="utf-8") as file:
    chunks = [json.loads(line) for line in file if line.strip()]

for document_id, page in targets:
    print("\n" + "=" * 100)
    print(f"DOCUMENT: {document_id} | PAGE: {page}")
    print("=" * 100)

    matching_chunks = [
        chunk for chunk in chunks
        if chunk["document_id"] == document_id
        and chunk["pdf_page_number"] == page
    ]

    if not matching_chunks:
        print("No matching chunks found.")
        continue

    for chunk in matching_chunks:
        print(f"\nChunk ID: {chunk['chunk_id']}")
        print(chunk["chunk_text"])
        