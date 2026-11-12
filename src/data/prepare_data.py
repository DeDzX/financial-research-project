
import pandas as pd
from pathlib import Path


# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[2]

RAW_FILE = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "Saas_sec"
    / "fundamentals_quarterly.csv"
)


def load_data():
    """Load the original quarterly financial dataset."""

    df = pd.read_csv(RAW_FILE)

    # Convert date columns
    date_columns = [
        "period_start",
        "period_end",
        "calendar_quarter_end"
    ]

    for column in date_columns:
        df[column] = pd.to_datetime(df[column])

    return df


def validate_data(df):
    """Perform basic data-quality checks."""

    required_columns = [
        "ticker",
        "fiscal_year",
        "fiscal_period",
        "revenue_usd",
        "operating_income_usd",
        "operating_cash_flow_usd"
    ]

    missing_columns = [
        column for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    if df.duplicated(
        subset=["ticker", "fiscal_year", "fiscal_period"]
    ).any():
        raise ValueError("Duplicate company-quarter records found.")

    if df["revenue_usd"].isna().any():
        raise ValueError("Revenue contains missing values.")

    return df


if __name__ == "__main__":
    df = load_data()
    df = validate_data(df)

    print("Dataset loaded successfully.")
    print("Shape:", df.shape)
    print("Companies:", df["ticker"].nunique())
