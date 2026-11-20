from pathlib import Path
import json
import re
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]

CORPUS_DIR = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "document_corpus"
)

INPUT_PATH = CORPUS_DIR / "pages.jsonl"
OUTPUT_PATH = CORPUS_DIR / "heading_candidates.csv"


# Lines we don't want to treat as headings
EXCLUDED_LINES = {
    "CONTENTS",
    "UNIT OF MEASURE",
    "TONGAAT HULETT 2021 ESG REPORT",
}


def looks_like_heading(line):

    line = line.strip()

    if not line:
        return False

    # Reject very short or very long lines
    if len(line) < 4 or len(line) > 100:
        return False

    # Reject lines that are only numbers or punctuation
    if not re.search(r"[A-Za-z]", line):
        return False

    # Reject known repeated headers
    if line.upper() in EXCLUDED_LINES:
        return False

    # Require uppercase alphabetic characters
    letters = [char for char in line if char.isalpha()]

    if not letters:
        return False

    uppercase_ratio = sum(
        char.isupper() for char in letters
    ) / len(letters)

    # Conservative uppercase threshold
    if uppercase_ratio < 0.85:
        return False

    return True


def detect_headings():

    with open(INPUT_PATH, "r", encoding="utf-8") as file:
        pages = [
            json.loads(line)
            for line in file
            if line.strip()
        ]

    candidates = []

    for page in pages:

        lines = page["text"].splitlines()

        for line_index, line in enumerate(lines):

            line = line.strip()

            if looks_like_heading(line):

                candidates.append({
                    "document_id": page["document_id"],
                    "document_name": page["document_name"],
                    "company": page["company"],
                    "report_year": page["report_year"],
                    "pdf_page_number": page["pdf_page_number"],
                    "line_index": line_index,
                    "heading_candidate": line,
                })

    df = pd.DataFrame(candidates)

    df.to_csv(
        OUTPUT_PATH,
        index=False,
        encoding="utf-8"
    )

    print("\nHeading detection completed!")
    print("Total pages processed:", len(pages))
    print("Candidate headings:", len(df))

    print("\nCandidates by document:")

    if not df.empty:

        print(
            df.groupby("document_name")
            .size()
            .to_string()
        )

        print("\nSample candidates:")

        print(
            df[[
                "document_name",
                "pdf_page_number",
                "heading_candidate"
            ]]
            .head(40)
            .to_string(index=False)
        )

    print("\nSaved to:", OUTPUT_PATH)


if __name__ == "__main__":
    detect_headings()