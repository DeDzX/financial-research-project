
from pathlib import Path

from src.data.prepare_data import load_data, validate_data
from src.features.build_features import build_features


PROJECT_ROOT = Path(__file__).resolve().parent
OUTPUT_DIR = PROJECT_ROOT / "data" / "processed"

SELECTED_COMPANIES = [
    "ZS", "NTNX", "GWRE", "OTEX", "ADBE",
    "BOX", "DBX", "BL", "APPN", "ADSK",
    "HUBS", "HUCK", "PD", "QTWO", "OKTA",
    "NOW", "OOMA", "DOCU", "MDB", "CRM",
    "CRWD", "BLKB", "YEXT", "PEGA", "TDC", "TYL"
]


def main():
    # 1. Load original dataset
    df = load_data()

    # 2. Validate original data
    df = validate_data(df)

    # 3. Select the 26 companies
    df = df[df["ticker"].isin(SELECTED_COMPANIES)].copy()

    # 4. Engineer financial features
    df = build_features(df)

    # 5. Create output directory
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # 6. Save processed dataset
    output_file = OUTPUT_DIR / "saas_financial_features.csv"
    df.to_csv(output_file, index=False)

    print("Pipeline completed successfully.")
    print("Final shape:", df.shape)
    print("Companies:", df["ticker"].nunique())
    print("Saved to:", output_file)


if __name__ == "__main__":
    main()
