# Source Register

## 1. Dataset Information

| Field | Details |
|---|---|
| Dataset Name | SEC SaaS Company Financials |
| Original Data Source | SEC EDGAR XBRL Company Facts and Financial Statement Data Sets |
| Dataset Creator | kaitoland |
| Dataset URL | https://www.kaggle.com/datasets/kaitoland/saas-company-financials-from-sec-filings/data |
| Creator's Data Retrieval Date | 2026-10-10 |
| Personal Download Date | 2026-11-03 |
| Licence / Usage Terms | Other (as listed on Kaggle) |
| Original File | fundamentals_quarterly.csv |
| Frequency | Quarterly |
| Currency | USD |
| Original Company Coverage | 91 companies |
| Selected Company Coverage | 26 companies |
| Selected Observations | 893 |

## 2. Data Collection and Processing

The dataset contains quarterly financial information extracted from SEC EDGAR filings.

The original dataset was inspected and a subset of 26 SaaS companies was selected based on historical coverage and availability of core financial metrics.

Financial features such as gross margin, operating margin, operating cash flow margin, and expense intensity ratios were calculated during preprocessing.

## 3. Quarterly Data Construction

According to the dataset documentation:

- Cash-flow values reported on a year-to-date basis are converted into standalone quarterly values by subtracting the previous YTD value.
- Q4 values are calculated by subtracting nine-month YTD values from annual Form 10-K values.
- The annual reconciliation flag checks whether quarterly revenue values sum to the reported annual revenue.

## 4. Validation and Limitations

- Annual revenue, operating income, and operating cash flow comparisons are documented as matching the corresponding annual filing values.
- Not all quarterly cash-flow values have been independently validated against original filings.
- Some revenue reconciliation differences exist for BLKB FY2023 and GWRE FY2018, attributed in the dataset documentation to later filing recasts.
- The dataset does not contain a complete balance sheet.
- Some optional financial metrics have substantial missingness.
- Fiscal years may differ from calendar years.

## 5. Point-in-Time Considerations

For future predictive modelling, financial information must only be used after it would have been publicly available.

Filing dates and reporting periods should be preserved to prevent temporal data leakage.

## 6. Additional Notes

The processed dataset is saved as:

`data/processed/saas_financial_features.csv`

The original raw dataset is preserved separately under:

`data/raw/Saas_sec/fundamentals_quarterly.csv`

## SEC Data Attribution and Usage

The dataset is sourced from SEC EDGAR XBRL Company Facts and Financial Statement Data Sets.

According to the SEC, information available on sec.gov is considered public information and may be copied or further distributed without the SEC's permission. The SEC requests appropriate citation when its information is used.

The Kaggle dataset lists its licence as "Other". The SEC does not explicitly designate this information as public domain.

**Disclaimer:** This dataset is not affiliated with, endorsed by, or approved by the U.S. Securities and Exchange Commission (SEC).

**Attribution:** Source: U.S. Securities and Exchange Commission (SEC), EDGAR.