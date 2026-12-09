
from pathlib import Path
import re

import pandas as pd
from fastapi import APIRouter, HTTPException


router = APIRouter(
    prefix="/quant",
    tags=["Quantitative Analysis"],
)


# ==================================================
# DATA FILE PATHS
# ==================================================

DATA_DIR = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "processed"
    / "quantitative_analysis"
)

TRENDS_FILE = DATA_DIR / "trends.csv"
ANOMALIES_FILE = DATA_DIR / "anomalies.csv"
DETECTED_ANOMALIES_FILE = DATA_DIR / "detected_anomalies.csv"
FORECAST_FILE = DATA_DIR / "forecast_predictions.csv"
EVALUATION_FILE = DATA_DIR / "forecast_evaluation.csv"


# ==================================================
# CSV LOADING AND CLEANING
# ==================================================

def load_csv(file_path: Path) -> pd.DataFrame:
    """Load a CSV file with API-friendly error handling."""

    if not file_path.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Data file not found: {file_path.name}",
        )

    try:
        return pd.read_csv(file_path)

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Error reading {file_path.name}: {str(exc)}",
        )


def clean_records(df: pd.DataFrame) -> list:
    """Convert a DataFrame into JSON-safe records."""

    cleaned = df.copy()

    cleaned = cleaned.replace(
        [float("inf"), float("-inf")],
        None,
    )

    cleaned = cleaned.astype(object).where(
        pd.notna(cleaned),
        None,
    )

    return cleaned.to_dict(orient="records")


def get_anomaly_mask(df: pd.DataFrame) -> pd.Series:
    """
    Identify flagged anomalies.

    Supports:
    - Boolean values
    - Numeric values
    - String values such as Anomaly, True, and 1
    """

    if "anomaly_flag" not in df.columns:
        return pd.Series(
            False,
            index=df.index,
            dtype=bool,
        )

    values = (
        df["anomaly_flag"]
        .astype(str)
        .str.lower()
        .str.strip()
    )

    return values.isin([
        "anomaly",
        "true",
        "1",
        "1.0",
    ])


# ==================================================
# LOAD ALL QUANTITATIVE DATA
# ==================================================

def load_quantitative_data() -> dict:
    """
    Load all five quantitative datasets.

    anomalies:
        Complete dataset containing normal and anomalous
        observations.

    detected_anomalies:
        Only observations flagged as anomalies.
    """

    return {
        "trends": load_csv(TRENDS_FILE),
        "anomalies": load_csv(ANOMALIES_FILE),
        "detected_anomalies": load_csv(
            DETECTED_ANOMALIES_FILE
        ),
        "forecasts": load_csv(FORECAST_FILE),
        "evaluation": load_csv(EVALUATION_FILE),
    }


# ==================================================
# COMPANY NAME NORMALIZATION
# ==================================================

def normalize_company_name(name: str) -> str:
    """Normalize company names for matching."""

    if not name:
        return ""

    name = str(name).lower().strip()

    name = re.sub(
        r"[^a-z0-9\s]",
        "",
        name,
    )

    return " ".join(name.split())


# ==================================================
# COMPANY / TICKER RESOLUTION
# ==================================================

def resolve_ticker(query: str, data=None):
    """Identify a company ticker from a user's question."""

    if data is None:
        data = load_quantitative_data()

    normalized_query = normalize_company_name(query)

    company_aliases = {
        "adobe": "ADBE",
        "adobe inc": "ADBE",
        "microsoft": "MSFT",
        "apple": "AAPL",
        "salesforce": "CRM",
        "oracle": "ORCL",
        "servicenow": "NOW",
        "intuit": "INTU",
    }

    for company, ticker in company_aliases.items():

        normalized_company = normalize_company_name(
            company
        )

        if normalized_company in normalized_query:
            return ticker

    # Match company names from anomaly data.

    anomalies = data.get("anomalies")

    if (
        anomalies is not None
        and not anomalies.empty
        and "company_name" in anomalies.columns
        and "ticker" in anomalies.columns
    ):

        company_records = (
            anomalies[["company_name", "ticker"]]
            .dropna()
            .drop_duplicates()
        )

        for _, row in company_records.iterrows():

            company_name = normalize_company_name(
                row["company_name"]
            )

            if (
                company_name
                and company_name in normalized_query
            ):
                return str(
                    row["ticker"]
                ).strip().upper()

    # Match ticker symbols across all datasets.

    for dataset in data.values():

        if dataset is None or dataset.empty:
            continue

        if "ticker" not in dataset.columns:
            continue

        tickers = (
            dataset["ticker"]
            .dropna()
            .astype(str)
            .str.strip()
            .str.upper()
            .unique()
        )

        for ticker in tickers:

            pattern = (
                rf"(?<![A-Z0-9])"
                rf"{re.escape(ticker)}"
                rf"(?![A-Z0-9])"
            )

            if re.search(
                pattern,
                query,
                flags=re.IGNORECASE,
            ):
                return ticker

    return None


# ==================================================
# QUANTITATIVE QUESTION DETECTION
# ==================================================

def is_quantitative_question(query: str) -> bool:
    """Identify questions involving quantitative analysis."""

    keywords = [
        "revenue",
        "revenue growth",
        "growth rate",
        "growth trend",
        "operating margin",
        "gross margin",
        "cash flow",
        "operating cash flow",
        "financial trend",
        "financial performance",
        "trend",
        "trends",
        "forecast",
        "forecasting",
        "prediction",
        "predictions",
        "predict",
        "anomaly",
        "anomalies",
        "financial risk",
        "risk analysis",
        "volatility",
        "quarterly performance",
        "financial analysis",
        "historical performance",
        "forecast model",
        "forecasting model",
        "model comparison",
        "model performance",
        "mae",
        "rmse",
    ]

    query_lower = query.lower()

    return any(
        keyword in query_lower
        for keyword in keywords
    )


# ==================================================
# GENERAL ANOMALY QUESTION DETECTION
# ==================================================

def is_general_anomaly_question(query: str) -> bool:
    """Identify requests for dataset-wide anomaly results."""

    q = query.lower().strip()

    if "anomal" not in q:
        return False

    result_intent_phrases = [
        "tell me about",
        "show me",
        "list",
        "which companies",
        "companies with",
        "how many",
        "total",
        "overall",
        "overview",
        "detected",
        "results",
        "result",
        "dataset",
        "records",
        "observations",
        "explain the anomalies",
        "general anomalies",
        "all anomalies",
    ]

    return any(
        phrase in q
        for phrase in result_intent_phrases
    )


# ==================================================
# FORECAST MODEL COMPARISON DETECTION
# ==================================================

def is_forecast_comparison_question(query: str) -> bool:
    """Detect general forecasting model comparison questions."""

    keywords = [
        "compare the revenue forecasting models",
        "compare revenue forecasting models",
        "compare forecasting models",
        "compare forecast models",
        "compare the models",
        "which model performed best",
        "which forecasting model performed best",
        "which model is best",
        "best forecasting model",
        "best forecast model",
        "forecast model comparison",
        "forecasting model comparison",
        "forecasting model performance",
        "compare model performance",
        "forecast evaluation",
        "forecast accuracy",
        "model accuracy",
        "mae",
        "rmse",
    ]

    query_lower = query.lower()

    return any(
        keyword in query_lower
        for keyword in keywords
    )


# ==================================================
# GENERAL ANOMALY DATASET ANALYSIS
# ==================================================

def get_general_anomaly_context(data: dict) -> dict:
    """
    Summarize anomaly results across the complete dataset.

    Uses all observations from anomalies.csv.
    """

    anomalies_df = data["anomalies"].copy()

    if anomalies_df.empty:
        return {
            "ticker": None,
            "analysis_type": "general_anomaly_analysis",
            "description": "The anomaly dataset is currently empty.",
            "total_observations": 0,
            "anomaly_count": 0,
            "normal_observation_count": 0,
            "anomaly_percentage": 0.0,
            "companies_with_anomalies": [],
            "detected_anomalies": [],
        }

    if "anomaly_flag" not in anomalies_df.columns:
        return {
            "ticker": None,
            "analysis_type": "general_anomaly_analysis",
            "error": (
                "The anomaly dataset does not contain "
                "the required anomaly_flag column."
            ),
        }

    total_observations = len(anomalies_df)

    anomaly_mask = get_anomaly_mask(anomalies_df)

    flagged_anomalies = anomalies_df.loc[
        anomaly_mask
    ].copy()

    anomaly_count = len(flagged_anomalies)

    normal_observation_count = (
        total_observations - anomaly_count
    )

    anomaly_percentage = (
        (anomaly_count / total_observations) * 100
        if total_observations > 0
        else 0.0
    )

    # Company-wise anomaly counts.

    companies_with_anomalies = []

    grouping_columns = []

    if "ticker" in flagged_anomalies.columns:
        grouping_columns.append("ticker")

    if "company_name" in flagged_anomalies.columns:
        grouping_columns.append("company_name")

    if not flagged_anomalies.empty and grouping_columns:

        company_counts = (
            flagged_anomalies
            .groupby(
                grouping_columns,
                dropna=False,
            )
            .size()
            .reset_index(name="anomaly_count")
            .sort_values(
                "anomaly_count",
                ascending=False,
            )
        )

        companies_with_anomalies = clean_records(
            company_counts
        )

    detected_anomalies = clean_records(
        flagged_anomalies
    )

    return {
        "ticker": None,
        "analysis_type": "general_anomaly_analysis",
        "description": (
            "Dataset-wide anomaly detection results. "
            "Anomalies are unusual historical observations "
            "flagged by the implemented detection system."
        ),
        "total_observations": total_observations,
        "anomaly_count": anomaly_count,
        "normal_observation_count": normal_observation_count,
        "anomaly_percentage": round(
            anomaly_percentage,
            2,
        ),
        "companies_with_anomalies": companies_with_anomalies,
        "detected_anomalies": detected_anomalies,
    }


# ==================================================
# QUANTITATIVE CONTEXT FOR AI ASSISTANT
# ==================================================

def get_quantitative_context(query: str):
    """Retrieve relevant quantitative information."""

    data = load_quantitative_data()

    # 1. General forecast model comparison.

    if is_forecast_comparison_question(query):

        evaluation_df = data["evaluation"]

        if evaluation_df.empty:
            return {
                "ticker": None,
                "analysis_type": "forecast_model_comparison",
                "error": "No forecast evaluation data is available.",
            }

        return {
            "ticker": None,
            "analysis_type": "forecast_model_comparison",
            "description": (
                "Overall forecasting model evaluation results. "
                "These metrics represent the supplied evaluation "
                "dataset and should not be described as "
                "company-specific unless separately evaluated."
            ),
            "forecast_evaluation": clean_records(
                evaluation_df
            ),
        }

    # 2. Resolve company ticker.

    ticker = resolve_ticker(query, data)

    # 3. General anomaly analysis.

    if (
        ticker is None
        and is_general_anomaly_question(query)
    ):
        return get_general_anomaly_context(data)

    # 4. Company identification.

    if ticker is None:
        return {
            "ticker": None,
            "error": (
                "Could not identify a supported company "
                "or ticker in the question."
            ),
        }

    trends_df = data["trends"]
    detected_df = data["detected_anomalies"]
    forecasts_df = data["forecasts"]
    evaluation_df = data["evaluation"]

    # 5. Financial trends.

    if "ticker" in trends_df.columns:

        trends = trends_df[
            trends_df["ticker"]
            .astype(str)
            .str.upper()
            .str.strip()
            == ticker
        ]

    else:
        trends = pd.DataFrame()

    trend_records = clean_records(trends)

    # 6. Company-specific detected anomalies.

    if "ticker" in detected_df.columns:

        company_anomalies = detected_df[
            detected_df["ticker"]
            .astype(str)
            .str.upper()
            .str.strip()
            == ticker
        ].copy()

    else:
        company_anomalies = pd.DataFrame()

    if not company_anomalies.empty:

        company_anomalies = company_anomalies.loc[
            get_anomaly_mask(company_anomalies)
        ]

    anomaly_records = clean_records(
        company_anomalies
    )

    # 7. Revenue forecasts.

    if "ticker" in forecasts_df.columns:

        forecasts = forecasts_df[
            forecasts_df["ticker"]
            .astype(str)
            .str.upper()
            .str.strip()
            == ticker
        ].copy()

    else:
        forecasts = pd.DataFrame()

    if "target_period_end" in forecasts.columns:

        forecasts = forecasts.sort_values(
            "target_period_end",
            ascending=False,
        )

    forecast_records = clean_records(
        forecasts.head(4)
    )

    # 8. Forecast model evaluation.

    evaluation_records = clean_records(
        evaluation_df
    )

    # 9. Final company-specific context.

    return {
        "ticker": ticker,
        "analysis_type": "company_quantitative_analysis",
        "trends": (
            trend_records[0]
            if trend_records
            else None
        ),
        "anomaly_count": len(anomaly_records),
        "anomalies": anomaly_records,
        "forecast_records": forecast_records,
        "forecast_evaluation": evaluation_records,
    }


# ==================================================
# EXISTING QUANTITATIVE API ENDPOINTS
# ==================================================


# --------------------------------------------------
# 1. FINANCIAL TRENDS
# --------------------------------------------------

@router.get("/trends/{ticker}")
def get_financial_trends(ticker: str):

    df = load_csv(TRENDS_FILE)

    ticker = ticker.upper().strip()

    if "ticker" not in df.columns:
        raise HTTPException(
            status_code=500,
            detail="The trends dataset has no ticker column.",
        )

    result = df[
        df["ticker"]
        .astype(str)
        .str.upper()
        .str.strip()
        == ticker
    ]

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
def get_financial_anomalies(ticker: str):
    """
    Return flagged anomalies for a specific company.

    Uses detected_anomalies.csv, which contains only
    flagged anomaly records.
    """

    df = load_csv(DETECTED_ANOMALIES_FILE)

    ticker = ticker.upper().strip()

    if "ticker" not in df.columns:
        raise HTTPException(
            status_code=500,
            detail="The detected anomalies dataset has no ticker column.",
        )

    result = df[
        df["ticker"]
        .astype(str)
        .str.upper()
        .str.strip()
        == ticker
    ].copy()

    if not result.empty:
        result = result.loc[
            get_anomaly_mask(result)
        ]

    records = clean_records(result)

    return {
        "ticker": ticker,
        "anomaly_count": len(records),
        "anomalies": records,
    }


# --------------------------------------------------
# 3. FORECAST MODEL EVALUATION
# --------------------------------------------------

# IMPORTANT:
# Keep this route before /forecast/{ticker}
# so "evaluation" is not treated as a ticker.

@router.get("/forecast/evaluation")
def get_forecast_evaluation():

    df = load_csv(EVALUATION_FILE)

    records = clean_records(df)

    return {
        "models_evaluated": len(records),
        "results": records,
    }


# --------------------------------------------------
# 4. COMPANY REVENUE FORECASTS
# --------------------------------------------------

@router.get("/forecast/{ticker}")
def get_revenue_forecast(ticker: str):

    df = load_csv(FORECAST_FILE)

    ticker = ticker.upper().strip()

    if "ticker" not in df.columns:
        raise HTTPException(
            status_code=500,
            detail="The forecast dataset has no ticker column.",
        )

    result = df[
        df["ticker"]
        .astype(str)
        .str.upper()
        .str.strip()
        == ticker
    ].copy()

    if result.empty:
        raise HTTPException(
            status_code=404,
            detail=f"No forecast data found for ticker {ticker}.",
        )

    if "target_period_end" in result.columns:

        result = result.sort_values(
            "target_period_end",
            ascending=True,
        )

    records = clean_records(result)

    return {
        "ticker": ticker,
        "forecast_records": len(records),
        "forecasts": records,
    }
