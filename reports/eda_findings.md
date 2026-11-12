# Exploratory Data Analysis (EDA) Findings
## Financial Research & Risk Intelligence Platform

### 1. Dataset Overview

The primary dataset used for this analysis is SEC SaaS Company Financials.

- Selected companies: 26
- Total observations: 893
- Data frequency: Quarterly
- Fiscal-year coverage: 2018–2027
- Currency: USD
- Data source: SEC EDGAR filings, as documented by the dataset creator.

The companies were selected based on historical data availability and coverage of core financial metrics.

### Key EDA Observations

1. **Dataset coverage:** The selected dataset contains 26 SaaS companies and 893 quarterly observations, providing a foundation for analysing historical operating performance.

2. **Revenue completeness:** Revenue has no missing values in the selected cohort, making it a reliable core metric for the initial analysis.

3. **Operating performance completeness:** Operating income and operating cash flow also have no missing values in the selected cohort.

4. **Capitalized software missingness:** Capitalized software has 62.82% missing values, limiting its usefulness as a primary feature.

5. **RPO availability:** Remaining Performance Obligations (RPO) has 25.42% missing values. Its availability varies across companies and periods.

6. **Gross profit validation:** Reported gross profit generally agrees with revenue minus cost of revenue, although 22 of 2,386 valid observations differ by more than 1%.

7. **Profitability:** The selected cohort has an average gross margin of approximately 71.6%, while average operating margin is approximately -5.1%.

8. **Cash generation:** Average operating cash flow margin is approximately 17.7%, showing that operating cash flow provides a useful complementary measure to accounting profitability.

9. **Expense relationships:** Operating margin has negative correlations with sales and marketing intensity (-0.70), G&A intensity (-0.64), and R&D intensity (-0.61). These are associations, not evidence of causation.

10. **Outliers:** IQR analysis identified outliers across several financial ratios. These were retained because extreme values may represent genuine company-specific financial behaviour.

11. **Company growth patterns:** Revenue growth trends differ across companies. For example, CRWD and ZS experienced high earlier growth followed by slower growth, while DBX showed relatively slow recent growth.

12. **TTM analysis:** Trailing Twelve Month metrics provide a more stable view of financial performance by combining four consecutive quarters. The first three quarters for each company do not have complete TTM values.

### 2. Data Quality Assessment

The following checks were performed:

| Validation | Result |
|---|---|
| Missing revenue values | 0 |
| Missing operating income values | 0 |
| Missing operating cash flow values | 0 |
| Duplicate company-quarter records | 0 |
| Complete duplicate records in original dataset | 0 |
| Missing consecutive quarters in selected companies | 0 |

The selected dataset contains consecutive quarterly observations for all 26 companies within their available histories.

### 3. Missing-Value Analysis

Missing values were examined across individual financial metrics, companies and fiscal years.

Important findings:

| Feature | Missing percentage |
|---|---:|
| Capitalized software | 62.82% |
| RPO | 25.42% |
| Research and development expense | 7.73% |
| General and administrative expense | 6.49% |
| Sales and marketing expense | 5.60% |
| Capex | 1.68% |
| Deferred revenue | 1.34% |

Capitalized software has substantial missingness and should not initially be treated as a core feature.

RPO is also incomplete and may be retained as an optional feature after further investigation.

Core metrics such as revenue, operating income and operating cash flow have complete coverage in the selected dataset.

No missing values have been blindly replaced with zero, and no rows have been removed through blanket missing-value deletion.

### 4. Financial Metric Validation

Gross profit was compared against the calculated value of revenue minus cost of revenue.

The comparison covered 2,386 records in the original dataset:

- Exact matches: 2,355
- Within 0.1% difference: 2,363
- Within 1% difference: 2,364
- Differences above 1%: 22

Some discrepancies were concentrated in particular companies, including DigitalOcean (DH).

Therefore, reported gross profit was retained instead of universally replacing it with a calculated value.

### 5. Financial Ratio Analysis

The following financial ratios were engineered:

- Gross margin
- Operating margin
- Operating cash flow margin
- R&D intensity
- Sales and marketing intensity
- G&A intensity
- Share-based compensation intensity
- Capex intensity

Key observations:

- Average gross margin was approximately 71.6%.
- Average operating margin was approximately -5.1%.
- Average operating cash flow margin was approximately 17.7%.
- Average R&D intensity was approximately 24.0%.

These statistics describe the selected quarterly observations and should not be interpreted as universal SaaS industry benchmarks.

### 6. Correlation Analysis

Two correlation analyses were conducted.

First, raw financial amounts were compared. Many financial metrics showed strong positive correlations, likely influenced by differences in company size.

Second, financial ratios were compared to reduce the direct influence of company size.

Notable relationships included:

- Operating margin and S&M intensity: approximately -0.70.
- Operating margin and G&A intensity: approximately -0.64.
- Operating margin and R&D intensity: approximately -0.61.
- Operating margin and OCF margin: approximately +0.60.

These are statistical associations, not proof of causation. Expense ratios are also mechanically related to operating margin through the accounting structure.

### 7. Outlier Investigation

The Interquartile Range (IQR) method was used to identify statistically unusual ratio observations.

Outliers were investigated for:

- Operating margin
- Operating cash flow margin
- Gross margin
- R&D intensity
- S&M intensity
- G&A intensity
- SBC intensity
- Capex intensity

Some observations showed unusually high expense ratios or negative operating margins.

Examples included high G&A intensity in DOCU and PD, and high capex intensity in CRWD, ZS and NOW.

These observations may reflect genuine company-specific financial behaviour.

No observations were automatically removed or modified solely because they were flagged as outliers.

### 8. Revenue Growth and Financial Trends

Revenue year-over-year growth was calculated by comparing each fiscal quarter with the corresponding quarter in the previous fiscal year.

The analysis showed that:

- ADBE experienced a gradual slowdown in revenue growth.
- CRM showed a longer-term decline in growth compared with its earlier periods.
- CRWD experienced very high initial growth followed by a slowdown.
- ZS showed a decline in growth followed by some recovery.
- DBX showed relatively slower revenue growth in recent periods.

Operating margin and operating cash flow margin trends were also visualised to compare profitability with cash generation.

The trends showed that some companies improved operating profitability while maintaining positive operating cash flow.

### 9. Trailing Twelve-Month (TTM) Analysis

TTM values were calculated by summing the latest four consecutive quarterly observations.

The following features were created:

- TTM revenue
- TTM operating income
- TTM operating cash flow
- TTM operating margin
- TTM operating cash flow margin

Quarter continuity was checked for all selected companies, and no missing-quarter gaps were identified.

The TTM observation counts were consistent with the available quarterly history. The first three quarters for each company do not have a complete four-quarter TTM window.

The source documentation confirms that cumulative year-to-date cash-flow values are converted into standalone quarterly values by subtracting the previous YTD amount.

However, the dataset creator has not independently validated every quarterly cash-flow value against source filings.

### 10. Annual Revenue Reconciliation

The `quarters_sum_matches_annual` field was examined.

| Result | Records |
|---|---:|
| True | 840 |
| False | 8 |
| Missing | 45 |

This flag specifically checks whether quarterly revenue values reconcile with annual revenue.

The eight failed observations are concentrated in BLKB FY2023 and GWRE FY2018.

These records were retained for further investigation rather than automatically removed.

### 11. Dataset Limitations

1. Capitalized software has substantial missingness.
2. RPO coverage is incomplete.
3. The dataset does not contain a complete balance sheet, limiting comprehensive financial-distress analysis.
4. Some revenue observations do not reconcile with annual values.
5. Quarterly cash-flow values have not all been independently validated against original SEC filings.
6. Fiscal years differ from calendar years across companies.
7. Historical filing availability dates must be considered before building time-based predictive models to avoid temporal leakage.

### 12. Overall Conclusion

The selected dataset provides a useful foundation for analysing the operating performance of SaaS companies.

It has complete coverage of core revenue, operating income and operating cash flow metrics, consecutive quarterly histories, and sufficient observations for initial financial trend and feature analysis.

Financial ratios, revenue growth and TTM metrics have been engineered and explored.

The next stage is to consolidate the data preparation process into a reproducible pipeline and define a suitable future financial deterioration target before beginning machine learning modelling.