from pathlib import Path
import json
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]

CORPUS_DIR = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "document_corpus"
)

PAGES_PATH = CORPUS_DIR / "pages.jsonl"
CHUNKS_PATH = CORPUS_DIR / "chunks.jsonl"
QUALITY_PATH = CORPUS_DIR / "page_quality_report.csv"


def load_jsonl(path):
    with open(path, "r", encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


def assess_corpus():

    pages = load_jsonl(PAGES_PATH)
    chunks = load_jsonl(CHUNKS_PATH)
    quality = pd.read_csv(QUALITY_PATH)

    pages_df = pd.DataFrame(pages)
    chunks_df = pd.DataFrame(chunks)

    print("=" * 70)
    print("CORPUS QUALITY ASSESSMENT")
    print("=" * 70)

    # 1. Overall corpus statistics
    print("\n1. OVERALL CORPUS STATISTICS")
    print("-" * 70)

    print("Total documents:", pages_df["document_id"].nunique())
    print("Total pages:", len(pages_df))
    print("Total chunks:", len(chunks_df))
    print("Total extracted characters:", pages_df["character_count"].sum())

    # 2. Document-level statistics
    print("\n2. DOCUMENT-LEVEL STATISTICS")
    print("-" * 70)

    document_stats = pages_df.groupby(
        "document_name"
    ).agg(
        total_pages=("pdf_page_number", "count"),
        avg_characters=("character_count", "mean"),
        low_text_pages=("extraction_status", lambda x: (x != "text_extracted").sum())
    ).round(2)

    chunk_counts = chunks_df.groupby("document_name").size()

    document_stats["total_chunks"] = chunk_counts

    print(document_stats.to_string())

    # 3. Page extraction quality
    print("\n3. PAGE EXTRACTION QUALITY")
    print("-" * 70)

    print(
        quality["extraction_status"]
        .value_counts()
        .to_string()
    )

    # 4. Chunk size analysis
    print("\n4. CHUNK SIZE ANALYSIS")
    print("-" * 70)

    sizes = chunks_df["character_count"]

    print("Minimum chunk size:", sizes.min())
    print("Maximum chunk size:", sizes.max())
    print("Average chunk size:", round(sizes.mean(), 2))
    print("Chunks below 100 characters:", (sizes < 100).sum())
    print("Chunks above 1200 characters:", (sizes > 1200).sum())

    # 5. Metadata quality
    print("\n5. METADATA QUALITY")
    print("-" * 70)

    metadata_fields = [
        "document_id",
        "document_name",
        "company",
        "report_year",
        "document_type",
        "pdf_page_number",
    ]

    for field in metadata_fields:

        missing = chunks_df[field].isna().sum()

        print(
            f"{field}: "
            f"{missing} missing values"
        )

    # 6. Low-text pages
    print("\n6. LOW-TEXT PAGES")
    print("-" * 70)

    low_text_pages = quality[
        quality["extraction_status"] != "text_extracted"
    ]

    print("Total low-text pages:", len(low_text_pages))

    if not low_text_pages.empty:

        columns = [
            "document_name",
            "pdf_page_number",
            "character_count",
            "extraction_status",
        ]

        print(
            low_text_pages[columns]
            .to_string(index=False)
        )

    # 7. Duplicate chunk text
    print("\n7. DUPLICATE CHUNK TEXT")
    print("-" * 70)

    duplicate_text = chunks_df[
        chunks_df["chunk_text"].duplicated()
    ]

    print("Duplicate chunk texts:", len(duplicate_text))

    # 8. Final summary
    print("\n8. ASSESSMENT SUMMARY")
    print("-" * 70)

    print("Corpus assessment completed.")
    print("This assessment does not guarantee semantic or table accuracy.")


if __name__ == "__main__":
    assess_corpus()