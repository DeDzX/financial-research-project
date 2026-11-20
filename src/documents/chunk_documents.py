
from pathlib import Path
import json


PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_PATH = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "document_corpus"
    / "pages.jsonl"
)

OUTPUT_PATH = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "document_corpus"
    / "chunks.jsonl"
)

TARGET_CHUNK_SIZE = 1200
OVERLAP_SIZE = 200


def split_long_line(line, max_size):
    """Split a long line at word boundaries."""

    words = line.split()
    pieces = []
    current = ""

    for word in words:

        # Handle an unusually long individual word
        if len(word) > max_size:
            if current:
                pieces.append(current)
                current = ""

            for i in range(0, len(word), max_size):
                pieces.append(word[i:i + max_size])

            continue

        candidate = current + " " + word if current else word

        if len(candidate) <= max_size:
            current = candidate

        else:
            if current:
                pieces.append(current)

            current = word

    if current:
        pieces.append(current)

    return pieces


def get_overlap(text, overlap_size):
    """Get a word-boundary-safe overlap from previous text."""

    if not text:
        return ""

    overlap = text[-overlap_size:]

    # Avoid beginning in the middle of a word
    first_space = overlap.find(" ")

    if first_space != -1:
        overlap = overlap[first_space + 1:]

    return overlap.strip()


def create_chunks(page):
    """Create page-aware chunks while retaining source metadata."""

    text = page["text"].strip()

    if not text:
        return []

    # Preserve PDF text lines rather than merging everything
    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    # Split unusually long lines
    processed_lines = []

    for line in lines:
        if len(line) > TARGET_CHUNK_SIZE:
            processed_lines.extend(
                split_long_line(line, TARGET_CHUNK_SIZE)
            )
        else:
            processed_lines.append(line)

    chunks = []
    current_text = ""

    for line in processed_lines:

        candidate = (
            current_text + "\n" + line
            if current_text
            else line
        )

        if len(candidate) <= TARGET_CHUNK_SIZE:
            current_text = candidate

        else:
            if current_text:
                chunks.append(current_text)

            overlap = get_overlap(
                current_text,
                OVERLAP_SIZE
            )

            candidate = (
                overlap + "\n" + line
                if overlap
                else line
            )

            # If overlap prevents fitting, discard it
            if len(candidate) > TARGET_CHUNK_SIZE:
                candidate = line

            current_text = candidate

    if current_text:
        chunks.append(current_text)

    records = []

    for chunk_index, chunk_text in enumerate(chunks):

        record = {
            "chunk_id": (
                f"{page['document_id']}"
                f"_page{page['pdf_page_number']}"
                f"_chunk{chunk_index}"
            ),
            "document_id": page["document_id"],
            "document_name": page["document_name"],
            "company": page["company"],
            "report_year": page["report_year"],
            "document_type": page["document_type"],
            "pdf_page_number": page["pdf_page_number"],
            "chunk_index": chunk_index,
            "chunk_text": chunk_text,
            "character_count": len(chunk_text)
        }

        records.append(record)

    return records


def chunk_documents():

    with open(INPUT_PATH, "r", encoding="utf-8") as file:
        pages = [
            json.loads(line)
            for line in file
        ]

    all_chunks = []

    for page in pages:
        all_chunks.extend(create_chunks(page))

    with open(OUTPUT_PATH, "w", encoding="utf-8") as file:
        for record in all_chunks:
            file.write(
                json.dumps(
                    record,
                    ensure_ascii=False
                ) + "\n"
            )

    print("\nChunking completed!")
    print(f"Pages processed: {len(pages)}")
    print(f"Total chunks created: {len(all_chunks)}")

    if all_chunks:
        sizes = [
            chunk["character_count"]
            for chunk in all_chunks
        ]

        print(
            "Average chunk size:",
            round(sum(sizes) / len(sizes), 2)
        )

        print(
            "Maximum chunk size:",
            max(sizes)
        )

    print(f"\nChunks saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    chunk_documents()
