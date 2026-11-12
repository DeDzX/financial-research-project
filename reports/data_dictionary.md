# Data Dictionary — Financial Research Project

## 1. Dataset Overview

- Dataset: SEC SaaS Company Financials
- Selected companies: 26
- Total observations: 893
- Frequency: Quarterly
- Currency: USD
- Source: SEC EDGAR filings (as documented by the dataset creator)
- Selected period: 2018–2027 fiscal years

## 2. Identifiers and Company Information

| Column | Description | Type |
|---|---|---|
| cik | SEC Central Index Key identifying a company | Identifier |
| ticker | Company's stock ticker | Identifier |
| company_name | Registered/company name | Text |

## 3. Time and Reporting Information

| Column | Description | Type |
|---|---|---|
| fiscal_year | Company's fiscal year | Integer |
| fiscal_period | Fiscal quarter (Q1–Q4) | Category |
| period_start | Beginning of the financial reporting period | Date |
| period_end | End of the financial reporting period | Date |
| calendar_quarter_end | Corresponding calendar-quarter end | Date |
| days_from_calendar_quarter_end | Difference between reporting-period end and calendar-quarter end | Integer |

## 4. Original Financial Metrics

All monetary values below are in USD.

| Column | Description |
|---|---|
| revenue_usd | Revenue generated during the reporting quarter |
| gross_profit_usd | Reported gross profit |
| cost_of_revenue_usd | Costs directly associated with providing products or services |
| sales_and_marketing_expense_usd | Sales and marketing expenses |
| research_and_development_expense_usd | Research and development expenses |
| general_and_administrative_expense_usd | General and administrative expenses |
| operating_income_usd | Income or loss from operating activities |
| operating_cash_flow_usd | Cash generated or used by operating activities |
| capex_ppe_usd | Capital expenditure on property, plant and equipment |
| capitalized_software_usd | Software development costs capitalized as an asset |
| share_based_compensation_usd | Employee compensation paid through stock-based awards |
| rpo_usd | Remaining Performance Obligations |
| deferred_revenue_current_usd | Current deferred revenue |
| revenue_xbrl_tag | SEC XBRL tag used to identify the revenue value |

## 5. Engineered Financial Ratios

Financial ratios are stored in decimal form (e.g., 0.25 represents 25%). Revenue year-over-year growth is stored as a percentage (e.g., 25 represents 25%).

| Column | Calculation |
|---|---|
| gross_margin | Gross profit / Revenue |
| operating_margin | Operating income / Revenue |
| ocf_margin | Operating cash flow / Revenue |
| rd_intensity | R&D expense / Revenue |
| sm_intensity | Sales and marketing expense / Revenue |
| ga_intensity | General and administrative expense / Revenue |
| sbc_intensity | Share-based compensation / Revenue |
| capex_intensity | Capex / Revenue |
| revenue_yoy_growth_pct | ((Current quarter revenue - Same quarter previous year revenue) / Same quarter previous year revenue) * 100 |

## 6. Trailing Twelve-Month Features

| Column | Description |
|---|---|
| revenue_usd_ttm | Sum of the latest four consecutive quarterly revenue values |
| operating_income_usd_ttm | Sum of the latest four consecutive quarterly operating income values |
| operating_cash_flow_usd_ttm | Sum of the latest four consecutive quarterly operating cash flow values |
| operating_margin_ttm | TTM operating income / TTM revenue |
| ocf_margin_ttm | TTM operating cash flow / TTM revenue |

## 7. Validation and Helper Columns

| Column | Description |
|---|---|
| quarters_sum_matches_annual | Indicates whether quarterly revenue reconciles with annual revenue |
| quarter_num | Numeric representation of fiscal quarter |
| quarter_index | Sequential fiscal-quarter index |
| four_consecutive_quarters | Indicates whether the latest four records represent consecutive quarters |

## 8. Data Quality Observations and Limitations
Missingness percentages reported in this section are calculated on the selected dataset (26 companies, 893 quarterly observations), unless otherwise specified.

- Capitalized software has substantial missingness (62.82%).
- RPO has approximately 25.42% missing values.
- R&D, sales and marketing, and G&A expenses have some missing observations.
- Missing values have not been blindly replaced with zero.
- The annual reconciliation flag validates revenue reconciliation, not all financial metrics.
- BLKB FY2023 and GWRE FY2018 have failed revenue reconciliation checks.
- Quarterly cash-flow values are derived from cumulative YTD values according to the source documentation.
- Quarterly cash-flow values have not all been independently validated against source filings.
- Fiscal years do not necessarily correspond to calendar years.
- The dataset does not provide a complete balance sheet, limiting comprehensive financial-distress analysis.

## 9. Data Preparation Notes

- Selected 26 companies based on historical coverage and availability of core financial metrics.
- Duplicate company-quarter records were checked.
- Consecutive quarterly records were verified.
- Financial ratios and TTM features were engineered.
- No observations have been removed or modified solely because they were statistically flagged as outliers.