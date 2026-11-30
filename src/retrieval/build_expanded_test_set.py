
import pandas as pd
from pathlib import Path

rows = [
    # =========================
    # NUMERICAL (N01-N20)
    # =========================
    ("N01", "How many female Board members did Tongaat Hulett report in 2021?", "2021ESG", 4, "Female Board members count"),
    ("N02", "What was Tongaat Hulett's Scope 1 emissions in 2021?", "2021ESG", 8, "Scope 1 emissions 2021"),
    ("N03", "What was Tongaat Hulett's energy-efficiency investment in 2021?", "2021ESG", 9, "Energy efficiency investment 2021"),
    ("N04", "What was Clicks Group's total water usage in 2022?", "Clicks-Sustainability-Report-2022", 20, "Water usage 2022"),
    ("N05", "How many employees did Clicks Group report in 2022?", "Clicks-Sustainability-Report-2022", 20, "Total employees 2022"),
    ("N06", "How much did Clicks invest in training and skills development in 2022?", "Clicks-Sustainability-Report-2022", 20, "Training investment 2022"),
    ("N07", "What were Distell's total market-based Scope 1 and Scope 2 emissions in 2022?", "DISTELL ESG Appendix 2022", 10, "Market-based Scope 1 and Scope 2 emissions 2022"),
    ("N08", "What percentage of Distell's non-hazardous waste was recycled in 2022?", "DISTELL ESG Appendix 2022", 9, "Non-hazardous waste recycling percentage"),
    ("N09", "How much did Distell invest in energy-efficiency projects in 2022?", "DISTELL ESG Appendix 2022", 9, "Energy efficiency investment 2022"),
    ("N10", "What were Implats' Scope 1 emissions in 2023?", "ESG-spreads", 54, "Scope 1 emissions 2023"),
    ("N11", "What were Implats' Scope 2 emissions in 2023?", "ESG-spreads", 54, "Scope 2 emissions 2023"),
    ("N12", "How many permanent employees did Pick n Pay report in FY23?", "picknpay-esg-report-spreads-2023", 19, "Permanent employees FY23"),
    ("N13", "What were Pick n Pay's Scope 3 emissions in FY23?", "picknpay-esg-report-spreads-2023", 21, "Scope 3 emissions FY23"),
    ("N14", "What was Pick n Pay's water usage in FY23?", "picknpay-esg-report-spreads-2023", 21, "Water usage FY23"),
    ("N15", "What were Sasol's Scope 1 emissions in FY23?", "SASOL Sustainability Report 2023 20-09_0", 41, "Scope 1 emissions FY23"),
    ("N16", "How many employees did Sasol report at Group level in FY23?", "SASOL Sustainability Report 2023 20-09_0", 57, "Group employee count FY23"),
    ("N17", "By how much did Distell's market-based Scope 1 and Scope 2 emissions change between 2021 and 2022?", "DISTELL ESG Appendix 2022", 10, "Market-based Scope 1 and Scope 2 emissions 2021 and 2022"),
    ("N18", "By what percentage did Implats' Scope 1 emissions decrease between 2022 and 2023?", "ESG-spreads", 54, "Scope 1 emissions 2022 and 2023"),
    ("N19", "By how much did Pick n Pay's total Scope 1, Scope 2 and Scope 3 emissions change from FY22 to FY23?", "picknpay-esg-report-spreads-2023", 21, "Total emissions FY22 and FY23"),
    ("N20", "By what percentage did Sasol's greenhouse gas emissions intensity increase between FY22 and FY23?", "SASOL Sustainability Report 2023 20-09_0", 41, "GHG emissions intensity FY22 and FY23"),

    # =========================
    # TEXTUAL (T01-T20)
    # =========================
    ("T01", "Who were the members of Tongaat Hulett's Board in 2021?", "2021ESG", 4, "Board member names"),
    ("T02", "What was Tongaat Hulett's approach to sustainability?", "2021ESG", 20, "Sustainability approach"),
    ("T03", "How was climate governance addressed at Tongaat Hulett?", "2021ESG", 21, "Climate governance"),
    ("T04", "What sustainability objectives did Tongaat Hulett outline?", "2021ESG", 22, "Sustainability objectives"),
    ("T05", "What was Tongaat Hulett's business model and how was capital expenditure discussed?", "2021ESG", 14, "Business model and capital expenditure"),
    ("T06", "What sources contributed to Clicks Group's Scope 1 emissions?", "Clicks-Sustainability-Report-2022", 20, "Scope 1 emission sources"),
    ("T07", "What waste-management indicators did Clicks Group disclose?", "Clicks-Sustainability-Report-2022", 20, "General waste, recycled waste and medical waste"),
    ("T08", "What energy sources contributed to Distell's self-generated electricity?", "DISTELL ESG Appendix 2022", 8, "Biogas, methane and solar PV electricity"),
    ("T09", "How did Distell report Scope 2 emissions using different accounting approaches?", "DISTELL ESG Appendix 2022", 10, "Market-based and location-based Scope 2 emissions"),
    ("T10", "What environmental efficiency investments did Distell disclose?", "DISTELL ESG Appendix 2022", 9, "Energy, water and waste efficiency investments"),
    ("T11", "What carbon-reduction target did Implats set for 2030?", "ESG-spreads", 54, "2030 carbon reduction target"),
    ("T12", "What renewable-energy initiatives did Implats report?", "ESG-spreads", 54, "Renewable energy initiatives"),
    ("T13", "Why did Pick n Pay's Scope 1 emissions increase in FY23?", "picknpay-esg-report-spreads-2023", 21, "Generator usage and load shedding explanation"),
    ("T14", "What did Pick n Pay disclose about its emissions baseline and offsets?", "picknpay-esg-report-spreads-2023", 21, "Emissions baseline and offsets"),
    ("T15", "What biodiversity-related commitment did Pick n Pay disclose?", "picknpay-esg-report-spreads-2023", 22, "Biodiversity plan and WWF-SA"),
    ("T16", "What factors contributed to Sasol's increase in Scope 1 emissions in FY23?", "SASOL Sustainability Report 2023 20-09_0", 41, "Scope 1 emissions increase explanation"),
    ("T17", "What were Sasol's 2030 emissions-reduction commitments?", "SASOL Sustainability Report 2023 20-09_0", 41, "2030 Scope 1, Scope 2 and Scope 3 commitments"),
    ("T18", "What was Sasol's long-term climate ambition?", "SASOL Sustainability Report 2023 20-09_0", 41, "Net zero ambition"),
    ("T19", "What water-efficiency measures and targets did Sasol report for Sasolburg?", "SASOL Sustainability Report 2023 20-09_0", 48, "Sasolburg freshwater and potable water targets"),
    ("T20", "What workforce skills-development programmes and investments did Sasol disclose?", "SASOL Sustainability Report 2023 20-09_0", 57, "Skills development, learning, bursaries and leadership training"),

    # =========================
    # COMPARATIVE (C01-C20)
    # =========================
    ("C01", "How did Tongaat Hulett's Scope 1 emissions change between 2020 and 2021?", "2021ESG", 8, "Scope 1 emissions 2020 and 2021"),
    ("C02", "How did Tongaat Hulett's Scope 2 emissions change between 2020 and 2021?", "2021ESG", 8, "Scope 2 emissions 2020 and 2021"),
    ("C03", "How did Clicks Group's water usage change from 2021 to 2022?", "Clicks-Sustainability-Report-2022", 20, "Water usage 2021 and 2022"),
    ("C04", "How did Clicks Group's female workforce representation change from 2021 to 2022?", "Clicks-Sustainability-Report-2022", 20, "Female workforce percentages 2021 and 2022"),
    ("C05", "How did Distell's market-based Scope 1 and Scope 2 emissions change between 2021 and 2022?", "DISTELL ESG Appendix 2022", 10, "Market-based Scope 1 and Scope 2 emissions 2021 and 2022"),
    ("C06", "How did Implats' Scope 1 emissions change from 2019 to 2023?", "ESG-spreads", 54, "Scope 1 emissions 2019 and 2023"),
    ("C07", "How did Implats' Scope 2 emissions change between 2022 and 2023?", "ESG-spreads", 54, "Scope 2 emissions 2022 and 2023"),
    ("C08", "How did Pick n Pay's total Scope 1, Scope 2 and Scope 3 emissions change from FY22 to FY23?", "picknpay-esg-report-spreads-2023", 21, "Total emissions FY22 and FY23"),
    ("C09", "How did Pick n Pay's water usage change from FY22 to FY23?", "picknpay-esg-report-spreads-2023", 21, "Water usage FY22 and FY23"),
    ("C10", "How did Sasol's Scope 2 emissions change from FY22 to FY23?", "SASOL Sustainability Report 2023 20-09_0", 41, "Scope 2 emissions FY22 and FY23"),
    ("C11", "How did Implats' combined Scope 1 and Scope 2 emissions change between 2022 and 2023?", "ESG-spreads", 54, "Combined Scope 1 and Scope 2 emissions 2022 and 2023"),
    ("C12", "How did Clicks Group's female Board representation change from 2020 to 2022?", "Clicks-Sustainability-Report-2022", 20, "Female Board representation 2020 to 2022"),
    ("C13", "How did Clicks Group's employee turnover change between 2020 and 2022?", "Clicks-Sustainability-Report-2022", 20, "Employee turnover 2020 to 2022"),
    ("C14", "How did Distell's total energy consumption change from 2020 to 2022?", "DISTELL ESG Appendix 2022", 8, "Total energy consumption 2020 and 2022"),
    ("C15", "How did Distell's water consumption change from 2020 to 2022?", "DISTELL ESG Appendix 2022", 8, "Water consumption 2020 and 2022"),
    ("C16", "How did Implats' 6E refined production change between 2022 and 2023?", "ESG-spreads", 54, "6E refined production 2022 and 2023"),
    ("C17", "How did Pick n Pay's purchased electricity consumption change from FY22 to FY23?", "picknpay-esg-report-spreads-2023", 21, "Purchased electricity FY22 and FY23"),
    ("C18", "How did Pick n Pay's recycling compare with its total waste generation in FY23?", "picknpay-esg-report-spreads-2023", 22, "Recycled waste, total waste and recycling rate FY23"),
    ("C19", "How did Sasol's combined Scope 1 and Scope 2 emissions change between FY22 and FY23?", "SASOL Sustainability Report 2023 20-09_0", 41, "Scope 1 and Scope 2 emissions FY22 and FY23"),
    ("C20", "How did Sasol's greenhouse gas emissions intensity change between FY22 and FY23?", "SASOL Sustainability Report 2023 20-09_0", 41, "GHG intensity FY22 and FY23"),
]

columns = [
    "test_id",
    "query",
    "expected_document_id",
    "expected_page",
    "expected_evidence",
]

df = pd.DataFrame(rows, columns=columns)

output_path = Path("data/processed/document_corpus/expanded_retrieval_test_set.csv")
output_path.parent.mkdir(parents=True, exist_ok=True)
df.to_csv(output_path, index=False, encoding="utf-8")

print("Dataset created:", output_path)
print("Shape:", df.shape)
print("\nCategory counts:")
print(df["test_id"].str[0].value_counts().sort_index())
print("\nPreview:")
print(df.head(5).to_string(index=False))
