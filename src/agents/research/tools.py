
from pathlib import Path
import re

import pandas as pd

from src.agents.research.schemas import ToolResult


# ============================================================
# PROJECT PATHS
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[3]

DATA_DIR = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "quantitative_analysis"
)

TRENDS_FILE = DATA_DIR / "trends.csv"
ANOMALIES_FILE = DATA_DIR / "anomalies.csv"
DETECTED_ANOMALIES_FILE = DATA_DIR / "detected_anomalies.csv"
FORECASTS_FILE = DATA_DIR / "forecast_predictions.csv"
EVALUATION_FILE = DATA_DIR / "forecast_evaluation.csv"
FINANCIAL_DATA_FILE = DATA_DIR.parent / "saas_financial_features.csv"


# ============================================================
# COMPANY ALIASES
# ============================================================

COMPANY_ALIASES = {
    "adobe": "ADBE",
    "adobe inc": "ADBE",
    "salesforce": "CRM",
    "salesforce inc": "CRM",
    "crowdstrike": "CRWD",
    "autodesk": "ADSK",
    "mongodb": "MDB",
    "okta": "OKTA",
    "docusign": "DOCU",
    "dropbox": "DBX",
    "hubspot": "HUBS",
    "servicenow": "NOW",
    "box": "BOX",
    "blackline": "BL",
    "blackbaud": "BLKB",
}


# ============================================================
# GENERAL HELPER FUNCTIONS
# ============================================================

def normalize_text(value):
    """Normalize company names and text for matching."""

    if value is None:
        return ""

    value = str(value).lower().strip()
    value = re.sub(r"[^a-z0-9]+", " ", value)

    return " ".join(value.split())


def safe_value(value):
    """Convert pandas and NumPy values into JSON-friendly values."""

    if value is None:
        return None

    if hasattr(value, "item"):
        value = value.item()

    if pd.isna(value):
        return None

    if hasattr(value, "isoformat"):
        return value.isoformat()

    return value


def dataframe_records(dataframe, limit=None):
    """Convert a DataFrame into JSON-friendly dictionaries."""

    if dataframe is None or dataframe.empty:
        return []

    if limit is not None:
        dataframe = dataframe.head(limit)

    records = dataframe.to_dict(orient="records")

    return [
        {
            str(key): safe_value(value)
            for key, value in record.items()
        }
        for record in records
    ]


def load_csv(path):
    """Load a CSV file if it exists."""

    if not path.exists():
        return pd.DataFrame()

    return pd.read_csv(path)


def get_first_value(data, possible_keys):
    """Return the first available non-empty value."""

    for key in possible_keys:

        value = data.get(key)

        if value is not None and str(value).strip():
            return value

    return None


def get_ticker(parameters):
    return get_first_value(
        parameters,
        ["ticker", "company_ticker", "symbol"],
    )


def get_company_name(parameters):
    return get_first_value(
        parameters,
        ["company_name", "company", "name"],
    )


# ============================================================
# RESEARCH TOOLS CLASS
# ============================================================

class ResearchTools:

    def __init__(self, document_retriever=None):

        # Load the original quarterly financial dataset.
        # This is the source for financial observations and ratio calculations.
        self.financial_data = load_csv(FINANCIAL_DATA_FILE)

        # Load structured analytical datasets.
        self.trends = load_csv(TRENDS_FILE)
        self.anomalies = load_csv(ANOMALIES_FILE)

        self.detected_anomalies = load_csv(
            DETECTED_ANOMALIES_FILE
        )

        self.forecasts = load_csv(FORECASTS_FILE)
        self.evaluation = load_csv(EVALUATION_FILE)

        # Document retriever is initialized lazily.
        self._document_retriever = document_retriever

        # Register all available tools.
        self.tool_map = {
            "company_lookup": self.company_lookup,
            "financial_data_tool": self.financial_data_tool,
            "ratio_calculator": self.ratio_calculator,
            "risk_analysis_tool": self.risk_analysis_tool,
            "forecasting_tool": self.forecasting_tool,
            "document_retrieval_tool": self.document_retrieval_tool,
            "comparison_tool": self.comparison_tool,
            "chart_generator": self.chart_generator,
        }

    # ========================================================
    # COMMON DATA HELPERS
    # ========================================================

    def get_document_retriever(self):

        if self._document_retriever is None:

            from src.retrieval.reranked_hybrid import (
                RerankedHybridRetriever,
            )

            self._document_retriever = RerankedHybridRetriever(
                candidate_k=20
            )

        return self._document_retriever

    def resolve_company(self, ticker=None, company_name=None):
        """
        Resolve a company using:
        1. Direct ticker match.
        2. Known company aliases.
        3. Company names in available datasets.
        """

        requested_ticker = (
            str(ticker).strip().upper()
            if ticker is not None
            else None
        )

        requested_name = normalize_text(company_name)

        # Resolve known company aliases.
        if not requested_ticker and requested_name:
            requested_ticker = COMPANY_ALIASES.get(
                requested_name
            )

        # Collect available tickers.
        available_tickers = set()

        for dataframe in [
            self.financial_data,
            self.trends,
            self.anomalies,
            self.forecasts,
        ]:

            if (
                not dataframe.empty
                and "ticker" in dataframe.columns
            ):

                available_tickers.update(
                    dataframe["ticker"]
                    .dropna()
                    .astype(str)
                    .str.upper()
                    .tolist()
                )

        # Direct ticker match.
        if requested_ticker in available_tickers:

            company_name_value = None

            if (
                not self.anomalies.empty
                and "company_name" in self.anomalies.columns
            ):

                matching = self.anomalies[
                    self.anomalies["ticker"]
                    .astype(str)
                    .str.upper()
                    == requested_ticker
                ]

                if not matching.empty:
                    company_name_value = (
                        matching.iloc[0]["company_name"]
                    )

            # Try finding a company name in the other datasets.
            if not company_name_value:

                for dataframe in [
                    self.trends,
                    self.forecasts,
                ]:

                    if (
                        not dataframe.empty
                        and "company_name" in dataframe.columns
                    ):

                        matching = dataframe[
                            dataframe["ticker"]
                            .astype(str)
                            .str.upper()
                            == requested_ticker
                        ]

                        if not matching.empty:
                            company_name_value = (
                                matching.iloc[0]["company_name"]
                            )
                            break

            if not company_name_value:
                company_name_value = requested_ticker

            return {
                "ticker": requested_ticker,
                "company_name": company_name_value,
            }

        # Search actual company names in anomaly data.
        if requested_name:

            for dataframe in [
                self.financial_data,
                self.anomalies,
            ]:

                if (
                    dataframe.empty
                    or "company_name" not in dataframe.columns
                    or "ticker" not in dataframe.columns
                ):
                    continue

                for _, row in dataframe.iterrows():

                    stored_name = normalize_text(
                        row["company_name"]
                    )

                    if (
                        requested_name == stored_name
                        or requested_name in stored_name
                        or stored_name in requested_name
                    ):

                        return {
                            "ticker": str(
                                row["ticker"]
                            ).upper(),
                            "company_name": row["company_name"],
                        }

        return None

    @staticmethod
    def filter_ticker(dataframe, ticker):

        if (
            dataframe.empty
            or "ticker" not in dataframe.columns
        ):
            return pd.DataFrame()

        return dataframe[
            dataframe["ticker"]
            .astype(str)
            .str.upper()
            == str(ticker).upper()
        ].copy()

    @staticmethod
    def get_anomaly_mask(dataframe):

        if dataframe.empty:
            return pd.Series(dtype=bool)

        if "anomaly_flag" not in dataframe.columns:

            return pd.Series(
                False,
                index=dataframe.index,
            )

        values = (
            dataframe["anomaly_flag"]
            .astype(str)
            .str.lower()
            .str.strip()
        )

        return values.isin(
            ["anomaly", "true", "1", "1.0"]
        )

    @staticmethod
    def sort_by_date(dataframe, possible_columns):

        for column in possible_columns:

            if column in dataframe.columns:

                dataframe[column] = pd.to_datetime(
                    dataframe[column],
                    errors="coerce",
                )

                return dataframe.sort_values(column)

        return dataframe

    def make_result(
        self,
        tool_name,
        data,
        source_references=None,
    ):

        return ToolResult(
            tool_name=tool_name,
            status="success",
            data=data,
            source_references=source_references or [],
        )

    def make_error(self, tool_name, error):

        return ToolResult(
            tool_name=tool_name,
            status="error",
            data={},
            error_message=str(error),
        )

    # ========================================================
    # 1. COMPANY LOOKUP
    # ========================================================

    def company_lookup(self, parameters):

        tool_name = "company_lookup"

        try:

            ticker = get_ticker(parameters)
            company_name = get_company_name(parameters)

            company = self.resolve_company(
                ticker=ticker,
                company_name=company_name,
            )

            if company is None:

                return self.make_error(
                    tool_name,
                    "Company could not be identified from "
                    "the available financial datasets.",
                )

            return self.make_result(
                tool_name,
                {
                    "ticker": company["ticker"],
                    "company_name": safe_value(
                        company["company_name"]
                    ),
                    "identification_source": (
                        "Project financial datasets and "
                        "company aliases"
                    ),
                },
                ["financial datasets"],
            )

        except Exception as error:
            return self.make_error(tool_name, error)

    # ========================================================
    # 2. FINANCIAL DATA TOOL
    # ========================================================

    def financial_data_tool(self, parameters):

        tool_name = "financial_data_tool"

        try:

            ticker = get_ticker(parameters)

            if not ticker:

                company = self.resolve_company(
                    company_name=get_company_name(parameters)
                )

                if company is None:
                    raise ValueError(
                        "A valid company or ticker is required."
                    )

                ticker = company["ticker"]

            ticker = str(ticker).upper()

            # Use the original quarterly dataset for financial observations.
            company_data = self.filter_ticker(
                self.financial_data,
                ticker,
            )

            # Keep the precomputed historical trend metrics as a separate source.
            trend_data = self.filter_ticker(
                self.trends,
                ticker,
            )

            if company_data.empty and trend_data.empty:

                raise ValueError(
                    f"No financial data found for {ticker}."
                )

            company_data = self.sort_by_date(
                company_data,
                [
                    "period_end",
                    "calendar_quarter_end",
                ],
            )

            latest_observation = {}

            if not company_data.empty:

                latest_observation = dataframe_records(
                    company_data.tail(1)
                )[0]

            return self.make_result(
                tool_name,
                {
                    "ticker": ticker,
                    "historical_trends": dataframe_records(
                        trend_data
                    ),
                    "latest_financial_observation": (
                        latest_observation
                    ),
                    "available_observation_count": len(
                        company_data
                    ),
                },
                [
                    "saas_financial_features.csv",
                    "trends.csv",
                ],
            )

        except Exception as error:
            return self.make_error(tool_name, error)

    # ========================================================
    # 3. RATIO CALCULATOR
    # ========================================================

    def ratio_calculator(self, parameters):

        tool_name = "ratio_calculator"

        try:

            ticker = get_ticker(parameters)

            if not ticker:

                company = self.resolve_company(
                    company_name=get_company_name(parameters)
                )

                if company is None:
                    raise ValueError(
                        "A valid company or ticker is required."
                    )

                ticker = company["ticker"]

            ticker = str(ticker).upper()

            # Calculate ratios from the original quarterly financial data.
            company_data = self.filter_ticker(
                self.financial_data,
                ticker,
            )

            if company_data.empty:

                raise ValueError(
                    f"No financial observations found for {ticker}."
                )

            company_data = self.sort_by_date(
                company_data,
                [
                    "period_end",
                    "calendar_quarter_end",
                ],
            )

            latest = company_data.iloc[-1]

            available_ratios = [
                "gross_margin",
                "operating_margin",
                "ocf_margin",
                "rd_intensity",
                "sm_intensity",
                "ga_intensity",
                "sbc_intensity",
                "capex_intensity",
                "operating_margin_ttm",
                "ocf_margin_ttm",
            ]

            ratios = {}

            # Reuse metrics already calculated in the source dataset.
            for column in available_ratios:

                if column in company_data.columns:

                    value = safe_value(latest[column])

                    if value is not None:
                        ratios[column] = value

            # Calculate supported ratios only if the source metric is absent.
            formulas = {
                "gross_margin": (
                    "gross_profit_usd",
                    "revenue_usd",
                ),
                "operating_margin": (
                    "operating_income_usd",
                    "revenue_usd",
                ),
                "ocf_margin": (
                    "operating_cash_flow_usd",
                    "revenue_usd",
                ),
            }

            for ratio_name, (numerator, denominator) in formulas.items():

                if (
                    ratio_name not in ratios
                    and numerator in company_data.columns
                    and denominator in company_data.columns
                ):

                    top = pd.to_numeric(
                        pd.Series([latest[numerator]]),
                        errors="coerce",
                    ).iloc[0]

                    bottom = pd.to_numeric(
                        pd.Series([latest[denominator]]),
                        errors="coerce",
                    ).iloc[0]

                    if (
                        pd.notna(top)
                        and pd.notna(bottom)
                        and bottom != 0
                    ):

                        ratios[ratio_name] = float(top / bottom)

            date_column = next(
                (
                    column
                    for column in [
                        "period_end",
                        "calendar_quarter_end",
                    ]
                    if column in company_data.columns
                ),
                None,
            )

            period = (
                safe_value(latest[date_column])
                if date_column
                else None
            )

            return self.make_result(
                tool_name,
                {
                    "ticker": ticker,
                    "period": period,
                    "ratios": ratios,
                    "observation_count": len(company_data),
                    "interpretation_note": (
                        "Values are taken from the latest available "
                        "quarterly observation. Existing calculated "
                        "ratios are reused. Ratios are not calculated "
                        "when required source values are missing."
                    ),
                },
                ["saas_financial_features.csv"],
            )

        except Exception as error:
            return self.make_error(tool_name, error)

    # ========================================================
    # 4. RISK ANALYSIS TOOL
    # ========================================================

    def risk_analysis_tool(self, parameters):

        tool_name = "risk_analysis_tool"

        try:

            ticker = get_ticker(parameters)

            if not ticker:

                company = self.resolve_company(
                    company_name=get_company_name(parameters)
                )

                if company is None:
                    raise ValueError(
                        "A valid company or ticker is required."
                    )

                ticker = company["ticker"]

            ticker = str(ticker).upper()

            all_company_data = self.filter_ticker(
                self.anomalies,
                ticker,
            )

            # Distinguish missing coverage from zero anomalies.
            if all_company_data.empty:

                return self.make_result(
                    tool_name,
                    {
                        "ticker": ticker,
                        "coverage_available": False,
                        "message": (
                            f"No anomaly observations are available "
                            f"for {ticker} in the current dataset. "
                            "Risk statistics cannot be calculated."
                        ),
                    },
                    ["anomalies.csv"],
                )

            if not self.detected_anomalies.empty:

                flagged = self.filter_ticker(
                    self.detected_anomalies,
                    ticker,
                )

            else:

                mask = self.get_anomaly_mask(
                    all_company_data
                )

                flagged = all_company_data[mask].copy()

            total = len(all_company_data)
            anomaly_count = len(flagged)
            normal_count = total - anomaly_count

            anomaly_percentage = (
                anomaly_count / total * 100
                if total
                else 0
            )

            return self.make_result(
                tool_name,
                {
                    "ticker": ticker,
                    "coverage_available": True,
                    "total_observations": total,
                    "detected_anomalies": anomaly_count,
                    "normal_observations": normal_count,
                    "anomaly_percentage": round(
                        anomaly_percentage,
                        2,
                    ),
                    "anomaly_records": dataframe_records(
                        flagged,
                        limit=20,
                    ),
                },
                [
                    "anomalies.csv",
                    "detected_anomalies.csv",
                ],
            )

        except Exception as error:
            return self.make_error(tool_name, error)

    # ========================================================
    # 5. FORECASTING TOOL
    # ========================================================

    def forecasting_tool(self, parameters):

        tool_name = "forecasting_tool"

        try:

            ticker = get_ticker(parameters)

            if not ticker:

                company = self.resolve_company(
                    company_name=get_company_name(parameters)
                )

                if company is None:
                    raise ValueError(
                        "A valid company or ticker is required."
                    )

                ticker = company["ticker"]

            ticker = str(ticker).upper()

            forecast_data = self.filter_ticker(
                self.forecasts,
                ticker,
            )

            if forecast_data.empty:

                raise ValueError(
                    f"No forecast records found for {ticker}."
                )

            if "target_period_end" in forecast_data.columns:

                forecast_data = forecast_data.sort_values(
                    "target_period_end"
                )

            latest_observation = self.filter_ticker(
                self.financial_data,
                ticker,
            )

            latest_observation_end = None

            if not latest_observation.empty:

                latest_observation = self.sort_by_date(
                    latest_observation,
                    [
                        "period_end",
                        "calendar_quarter_end",
                    ],
                )

                latest_row = latest_observation.iloc[-1]

                latest_observation_end = safe_value(
                    latest_row.get(
                        "period_end",
                        latest_row.get("calendar_quarter_end"),
                    )
                )

            genuine_future_forecasts_available = False

            if (
                latest_observation_end
                and "target_period_end" in forecast_data.columns
            ):
                latest_observation_date = pd.to_datetime(
                    latest_observation_end,
                    errors="coerce",
                )
                target_dates = pd.to_datetime(
                    forecast_data["target_period_end"],
                    errors="coerce",
                )
                genuine_future_forecasts_available = bool(
                    (target_dates > latest_observation_date).any()
                )

            return self.make_result(
                tool_name,
                {
                    "ticker": ticker,
                    "forecast_type": (
                        "historical_test_set_predictions"
                    ),
                    "latest_available_observation_end": (
                        latest_observation_end
                    ),
                    "genuine_future_forecasts_available": (
                        genuine_future_forecasts_available
                    ),
                    "forecasts": dataframe_records(
                        forecast_data
                    ),
                    "model_evaluation": dataframe_records(
                        self.evaluation
                    ),
                    "evaluation_scope": (
                        "Model evaluation results are taken "
                        "from the project-wide evaluation dataset."
                    ),
                },
                [
                    "forecast_predictions.csv",
                    "forecast_evaluation.csv",
                ],
            )

        except Exception as error:
            return self.make_error(tool_name, error)

    # ========================================================
    # 6. DOCUMENT RETRIEVAL TOOL
    # ========================================================

    def document_retrieval_tool(self, parameters):

        tool_name = "document_retrieval_tool"

        try:

            query = get_first_value(
                parameters,
                [
                    "query",
                    "search_query",
                    "research_question",
                ],
            )

            if not query:

                raise ValueError(
                    "A document retrieval query is required."
                )

            top_k = int(parameters.get("top_k", 5))

            if top_k < 1:
                raise ValueError(
                    "top_k must be at least 1."
                )

            filters = parameters.get("filters")

            retriever = self.get_document_retriever()

            results = retriever.search(
                query=str(query),
                top_k=top_k,
                filters=filters,
            )

            documents = []
            source_references = []

            for index, result in enumerate(results, start=1):

                document_name = get_first_value(
                    result,
                    [
                        "document_name",
                        "document",
                        "source_file",
                        "filename",
                        "file_name",
                    ],
                )

                company = get_first_value(
                    result,
                    [
                        "company_name",
                        "company",
                    ],
                )

                # IMPORTANT:
                # The retriever returns the page field as
                # pdf_page_number. Preserve it in the tool result.
                page = get_first_value(
                    result,
                    [
                        "pdf_page_number",
                        "pdf_page",
                        "page_number",
                        "page",
                    ],
                )

                year = get_first_value(
                    result,
                    [
                        "year",
                        "report_year",
                    ],
                )

                chunk_text = result.get(
                    "chunk_text",
                    "",
                )

                reference_parts = []

                if document_name:
                    reference_parts.append(
                        str(document_name)
                    )

                if page is not None:
                    reference_parts.append(
                        f"page {page}"
                    )

                reference = (
                    ", ".join(reference_parts)
                    if reference_parts
                    else f"Retrieved document chunk {index}"
                )

                source_references.append(reference)

                documents.append(
                    {
                        "evidence_id": f"document_{index:03d}",
                        "company_name": safe_value(company),
                        "document_name": safe_value(
                            document_name
                        ),
                        "year": safe_value(year),
                        "page_number": safe_value(page),
                        "chunk_id": safe_value(
                            result.get("chunk_id")
                        ),
                        "chunk_text": chunk_text,
                        "retrieval_score": safe_value(
                            result.get("retrieval_score")
                        ),
                        "rrf_score": safe_value(
                            result.get("rrf_score")
                        ),
                        "reranker_score": safe_value(
                            result.get("reranker_score")
                        ),
                    }
                )

            return self.make_result(
                tool_name,
                {
                    "query": query,
                    "result_count": len(documents),
                    "documents": documents,
                },
                source_references,
            )

        except Exception as error:
            return self.make_error(tool_name, error)

    # ========================================================
    # 7. COMPARISON TOOL
    # ========================================================

    def comparison_tool(self, parameters):

        tool_name = "comparison_tool"

        try:

            requested_tickers = parameters.get(
                "tickers",
                [],
            )

            if isinstance(requested_tickers, str):

                requested_tickers = [
                    item.strip().upper()
                    for item in requested_tickers.split(",")
                    if item.strip()
                ]

            if not requested_tickers:

                ticker = get_ticker(parameters)

                if ticker:
                    requested_tickers = [
                        ticker.upper()
                    ]

            if not requested_tickers:

                raise ValueError(
                    "Provide one or more tickers to compare."
                )

            comparisons = []

            for ticker in requested_tickers:

                ticker = str(ticker).upper()

                trend = self.filter_ticker(
                    self.trends,
                    ticker,
                )

                if trend.empty:

                    comparisons.append(
                        {
                            "ticker": ticker,
                            "status": "no_data",
                        }
                    )

                    continue

                comparisons.append(
                    {
                        "ticker": ticker,
                        "status": "success",
                        "financial_trends": dataframe_records(
                            trend
                        ),
                    }
                )

            return self.make_result(
                tool_name,
                {
                    "companies_compared": len(
                        requested_tickers
                    ),
                    "comparisons": comparisons,
                },
                ["trends.csv"],
            )

        except Exception as error:
            return self.make_error(tool_name, error)

    # ========================================================
    # 8. CHART GENERATOR
    # ========================================================

    def chart_generator(self, parameters):

        tool_name = "chart_generator"

        try:

            ticker = get_ticker(parameters)

            if not ticker:

                company = self.resolve_company(
                    company_name=get_company_name(parameters)
                )

                if company is None:
                    raise ValueError(
                        "A valid company or ticker is required."
                    )

                ticker = company["ticker"]

            ticker = str(ticker).upper()

            forecast_data = self.filter_ticker(
                self.forecasts,
                ticker,
            )

            if forecast_data.empty:

                raise ValueError(
                    f"No forecast data available for {ticker}."
                )

            x_key = "target_period_end"

            if x_key not in forecast_data.columns:

                raise ValueError(
                    "Forecast dataset has no target_period_end column."
                )

            candidate_columns = [
                "actual_revenue",
                "naive_prediction",
                "xgboost_prediction",
                "holt_prediction",
            ]

            available_columns = [
                column
                for column in candidate_columns
                if column in forecast_data.columns
            ]

            if not available_columns:

                raise ValueError(
                    "No supported revenue series were found."
                )

            chart_data = forecast_data[
                [x_key] + available_columns
            ].copy()

            chart_data = chart_data.sort_values(x_key)

            series = [
                {
                    "dataKey": column,
                    "label": column.replace(
                        "_",
                        " ",
                    ).title(),
                }
                for column in available_columns
            ]

            records = dataframe_records(chart_data)

            return self.make_result(
                tool_name,
                {
                    "ticker": ticker,
                    "chart": {
                        "chartType": "line",
                        "title": (
                            f"{ticker} Revenue Forecast Comparison"
                        ),
                        "xKey": x_key,
                        "series": series,
                        "data": records,
                    },
                },
                ["forecast_predictions.csv"],
            )

        except Exception as error:
            return self.make_error(tool_name, error)

    # ========================================================
    # GENERIC TOOL EXECUTION
    # ========================================================

    def execute(self, tool_name, parameters=None):

        parameters = parameters or {}

        tool = self.tool_map.get(tool_name)

        if tool is None:

            return self.make_error(
                tool_name,
                f"Unknown research tool: {tool_name}",
            )

        return tool(parameters)
