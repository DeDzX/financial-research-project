
import pandas as pd


def build_features(df):

    df = df.copy()

    # Sort chronologically
    quarter_map = {
        "Q1": 1,
        "Q2": 2,
        "Q3": 3,
        "Q4": 4
    }

    df["quarter_num"] = df["fiscal_period"].map(quarter_map)

    if df["quarter_num"].isna().any():
        raise ValueError("Unexpected fiscal period found.")

    df["quarter_index"] = (
        df["fiscal_year"] * 4 + df["quarter_num"]
    )

    df = df.sort_values(
        ["ticker", "quarter_index"]
    ).copy()

    # Financial ratios
    df["gross_margin"] = (
        df["gross_profit_usd"] / df["revenue_usd"]
    )

    df["operating_margin"] = (
        df["operating_income_usd"] / df["revenue_usd"]
    )

    df["ocf_margin"] = (
        df["operating_cash_flow_usd"] / df["revenue_usd"]
    )

    df["rd_intensity"] = (
        df["research_and_development_expense_usd"]
        / df["revenue_usd"]
    )

    df["sm_intensity"] = (
        df["sales_and_marketing_expense_usd"]
        / df["revenue_usd"]
    )

    df["ga_intensity"] = (
        df["general_and_administrative_expense_usd"]
        / df["revenue_usd"]
    )

    df["sbc_intensity"] = (
        df["share_based_compensation_usd"]
        / df["revenue_usd"]
    )

    df["capex_intensity"] = (
        df["capex_ppe_usd"] / df["revenue_usd"]
    )

    # Revenue year-over-year growth
    previous_revenue = (
        df.groupby(["ticker", "fiscal_period"])["revenue_usd"]
        .shift(1)
    )

    previous_year = (
        df.groupby(["ticker", "fiscal_period"])["fiscal_year"]
        .shift(1)
    )

    valid_previous_year = (
        df["fiscal_year"] - previous_year == 1
    )

    df["revenue_yoy_growth_pct"] = (
        (df["revenue_usd"] - previous_revenue)
        / previous_revenue
        * 100
    ).where(valid_previous_year)

    # Verify four consecutive quarters
    df["four_consecutive_quarters"] = (
        df.groupby("ticker")["quarter_index"]
        .transform(lambda x: x.diff(3) == 3)
    )

    # TTM calculations
    ttm_columns = [
        "revenue_usd",
        "operating_income_usd",
        "operating_cash_flow_usd"
    ]

    for column in ttm_columns:

        ttm_column = f"{column}_ttm"

        df[ttm_column] = (
            df.groupby("ticker")[column]
            .transform(
                lambda x: x.rolling(
                    4,
                    min_periods=4
                ).sum()
            )
        )

        df.loc[
            ~df["four_consecutive_quarters"],
            ttm_column
        ] = pd.NA

    # TTM ratios
    df["operating_margin_ttm"] = (
        df["operating_income_usd_ttm"]
        / df["revenue_usd_ttm"]
    )

    df["ocf_margin_ttm"] = (
        df["operating_cash_flow_usd_ttm"]
        / df["revenue_usd_ttm"]
    )

    return df
