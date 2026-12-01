
from pathlib import Path

import pandas as pd
from fastapi import APIRouter, HTTPException


router = APIRouter(
    prefix="/quant",
    tags=["Quantitative Analysis"],
)


# --------------------------------------------------
# DATA FILE PATHS
# --------------------------------------------------

DATA_DIR = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "processed"
    / "quantitative_analysis"
)

TRENDS_FILE = DATA_DIR / "trends.csv"
ANOMALIES_FILE = DATA_DIR / "anomalies.csv"
FORECAST_FILE = DATA_DIR / "forecast_predictions.csv"
EVALUATION_FILE = DATA_DIR / "forecast_evaluation.csv"


# --------------------------------------------------
# HELPER FUNCTION
# --------------------------------------------------

def load_csv(file_path: Path) -> pd.DataFrame:
    """Load a CSV file and handle missing files."""

    if not file_path.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Data file not found: {file_path.name}",
        )

    try:
        return pd.read_csv(file_path)

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error reading {file_path.name}: {str(e)}",
        )


def clean_records(df: pd.DataFrame) -> list:
    """Convert DataFrame records into JSON-compatible dictionaries."""

    return (
        df.replace([float("inf"), float("-inf")], None)
        .where(pd.notna(df), None)
        .to_dict(orient="records")
    )


# --------------------------------------------------
# 1. FINANCIAL TRENDS
# --------------------------------------------------

@router.get("/trends/{ticker}")
def get_trends(ticker: str):

    df = load_csv(TRENDS_FILE)

    ticker = ticker.upper()

    if "ticker" not in df.columns:
        raise HTTPException(
            status_code=500,
            detail="Ticker column missing from trends data.",
        )

    result = df[df["ticker"].astype(str).str.upper() == ticker]

    if result.empty:
        raise HTTPException(
            status_code=404,
            detail=f"No trend data found for ticker {ticker}.",
        )

    return clean_records(result)[0]


# --------------------------------------------------
# 2. FINANCIAL ANOMALIES
# --------------------------------------------------

@router.get("/anomalies/{ticker}")
def get_anomalies(ticker: str):

    df = load_csv(ANOMALIES_FILE)

    ticker = ticker.upper()

    if "ticker" not in df.columns:
        raise HTTPException(
            status_code=500,
            detail="Ticker column missing from anomaly data.",
        )

    result = df[df["ticker"].astype(str).str.upper() == ticker]

    if result.empty:
        return {
            "ticker": ticker,
            "anomaly_count": 0,
            "anomalies": [],
        }

    anomalies = clean_records(result)

    return {
        "ticker": ticker,
        "anomaly_count": len(anomalies),
        "anomalies": anomalies,
    }


# --------------------------------------------------
# 3. FORECAST MODEL EVALUATION
# IMPORTANT: This route MUST be before /forecast/{ticker}
# --------------------------------------------------

@router.get("/forecast/evaluation")
def get_forecast_evaluation():

    df = load_csv(EVALUATION_FILE)

    if df.empty:
        raise HTTPException(
            status_code=404,
            detail="No forecast evaluation data found.",
        )

    results = clean_records(df)

    return {
        "models_evaluated": len(results),
        "results": results,
    }


# --------------------------------------------------
# 4. COMPANY REVENUE FORECAST
# --------------------------------------------------

@router.get("/forecast/{ticker}")
def get_forecast(ticker: str):

    df = load_csv(FORECAST_FILE)

    ticker = ticker.upper()

    if "ticker" not in df.columns:
        raise HTTPException(
            status_code=500,
            detail="Ticker column missing from forecast data.",
        )

    result = df[df["ticker"].astype(str).str.upper() == ticker]

    if result.empty:
        raise HTTPException(
            status_code=404,
            detail=f"No forecast data found for ticker {ticker}.",
        )

    forecasts = clean_records(result)

    return {
        "ticker": ticker,
        "forecast_records": len(forecasts),
        "forecasts": forecasts,
    }
