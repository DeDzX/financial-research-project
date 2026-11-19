from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]

REPORT_PATH = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "document_corpus"
    / "page_quality_report.csv"
)

df = pd.read_csv(REPORT_PATH)

print("\nOverall extraction status:")
print(df["extraction_status"].value_counts())

print("\nDocument-level quality summary:")

summary = df.groupby("document_name").agg(
    total_pages=("pdf_page_number", "count"),
    text_pages=("extraction_status", 
                lambda x: (x == "text_extracted").sum()),
    image_review=("extraction_status", 
                  lambda x: (x == "low_text_image_review").sum()),
    low_text_no_image=("extraction_status", 
                       lambda x: (x == "low_text_no_image_review").sum()),
    avg_characters=("character_count", "mean")
)

print(summary.round(2).to_string())

print("\nPages requiring review:")
review_pages = df[df["extraction_status"] != "text_extracted"]

print(
    review_pages[
        ["document_name", "pdf_page_number",
         "character_count", "image_count", "extraction_status"]
    ].to_string(index=False)
)