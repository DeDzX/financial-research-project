
from pathlib import Path
import joblib
import pandas as pd

# Project root directory
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Model and dataset directories
MODEL_DIR = PROJECT_ROOT / "models"
DATA_PATH = PROJECT_ROOT / "data" / "processed" / "saas_financial_features.csv"

# Features must match the Week 2 training order
FEATURES = [
    "gross_margin",
    "operating_margin_ttm",
    "ocf_margin_ttm",
    "rd_intensity",
    "sm_intensity",
    "ga_intensity",
    "sbc_intensity",
    "capex_intensity",
    "revenue_yoy_growth_pct"
]

MODEL_FILES = {
    "Logistic Regression": "logistic_regression.pkl",
    "Random Forest": "random_forest.pkl",
    "XGBoost": "xgboost.pkl",
    "LightGBM": "lightgbm.pkl"
}


def load_models():
    """Load all saved machine learning pipelines."""
    loaded = {}

    for name, filename in MODEL_FILES.items():
        loaded[name] = joblib.load(MODEL_DIR / filename)

    return loaded


def load_dataset():
    """Load processed financial data."""
    df = pd.read_csv(DATA_PATH)
    df["period_end"] = pd.to_datetime(df["period_end"])
    return df


def get_companies(df):
    """Return available company tickers."""
    return sorted(df["ticker"].dropna().unique().tolist())


def get_latest_company_data(df, ticker):
    """Return the latest available record for a company."""
    company_data = df[df["ticker"] == ticker].copy()

    if company_data.empty:
        raise ValueError(f"No financial data found for {ticker}")

    latest = company_data.sort_values("period_end").iloc[-1]

    return latest[FEATURES].to_dict(), latest["period_end"]


def predict_risk(model, financial_inputs, threshold=0.5):
    """Generate a binary deterioration prediction."""

    input_df = pd.DataFrame(
        [financial_inputs],
        columns=FEATURES
    )

    probability = model.predict_proba(input_df)[0][1]

    prediction = int(probability >= threshold)

    return {
        "prediction": prediction,
        "probability": float(probability),
        "threshold": threshold,
        "label": (
            "Deterioration"
            if prediction == 1
            else "No Deterioration"
        )
    }
