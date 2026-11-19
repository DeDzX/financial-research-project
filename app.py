
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go

from src.models.predict import (
    load_models,
    load_dataset,
    get_companies,
    get_latest_company_data,
    predict_risk,
)

# Page configuration
st.set_page_config(
    page_title="Financial Risk Intelligence",
    page_icon="📊",
    layout="wide"
)

# Load models and dataset
@st.cache_resource
def get_models():
    return load_models()

@st.cache_data
def get_data():
    return load_dataset()

models = get_models()
df = get_data()
companies = get_companies(df)

# Page heading
st.title("AI Financial Risk Intelligence")
st.caption("Interactive financial deterioration prediction")



st.divider()

st.subheader("1. Select Company")

selected_ticker = st.selectbox(
    "Choose a company",
    companies,
    index=companies.index("ADBE") if "ADBE" in companies else 0
)

# Load the company's latest financial data
financial_inputs, financial_period = get_latest_company_data(
    df,
    selected_ticker
)

st.write(f"**Selected Company:** {selected_ticker}")
st.write(f"**Latest Financial Period:** {financial_period.strftime('%Y-%m-%d')}")




st.divider()

st.subheader("2. Edit Financial Inputs")

st.caption(
    "Values are prefilled from the company's latest available financial record. "
    "You can modify them before running a prediction."
)

FEATURE_LABELS = {
    "gross_margin": "Gross Margin (%)",
    "operating_margin_ttm": "Operating Margin TTM (%)",
    "ocf_margin_ttm": "Operating Cash Flow Margin TTM (%)",
    "rd_intensity": "R&D Intensity (%)",
    "sm_intensity": "Sales & Marketing Intensity (%)",
    "ga_intensity": "General & Administrative Intensity (%)",
    "sbc_intensity": "Stock-Based Compensation Intensity (%)",
    "capex_intensity": "Capital Expenditure Intensity (%)",
    "revenue_yoy_growth_pct": "Revenue YoY Growth (%)"
}

edited_inputs = {}

col1, col2, col3 = st.columns(3)

for i, (feature, label) in enumerate(FEATURE_LABELS.items()):
    column = [col1, col2, col3][i % 3]

    raw_value = financial_inputs[feature]

    # Convert decimal ratios into percentage values for display.
    if feature != "revenue_yoy_growth_pct":
        display_value = raw_value * 100 if pd.notna(raw_value) else np.nan
    else:
        display_value = raw_value

    # Use a model's training median when the source value is missing.
    if pd.isna(display_value):
        median_value = models["Random Forest"].named_steps["imputer"].statistics_[i]
        if feature != "revenue_yoy_growth_pct":
            display_value = median_value * 100
        else:
            display_value = median_value

        column.warning(f"{label} is missing. Using training median.")

    edited_value = column.number_input(
        label,
        value=float(display_value),
        format="%.2f",
        key=f"{selected_ticker}_{feature}"
    )

    # Convert percentage display back to the model's expected scale.
    if feature != "revenue_yoy_growth_pct":
        edited_inputs[feature] = edited_value / 100
    else:
        edited_inputs[feature] = edited_value



st.divider()

st.subheader("3. Run Risk Prediction")

selected_model_name = st.selectbox(
    "Select Machine Learning Model",
    list(models.keys()),
    index=1  # Random Forest by default
)

threshold = st.slider(
    "Prediction Threshold",
    min_value=0.10,
    max_value=0.90,
    value=0.50,
    step=0.05,
    help="A company is classified as showing deterioration when its predicted probability reaches this threshold."
)

if st.button("Run Prediction", type="primary"):
    selected_model = models[selected_model_name]

    result = predict_risk(
        selected_model,
        edited_inputs,
        threshold=threshold
    )

    st.divider()
    st.subheader("4. Prediction Results")

    st.write(f"**Company:** {selected_ticker}")
    st.write(f"**Model:** {selected_model_name}")
    st.write(f"**Financial Period:** {financial_period.strftime('%Y-%m-%d')}")

    probability = result["probability"] * 100

    metric1, metric2 = st.columns(2)

    metric1.metric(
        "Predicted Risk",
        result["label"]
    )

    metric2.metric(
        "Deterioration Probability",
        f"{probability:.2f}%"
    )

    st.progress(result["probability"])

    st.caption(f"Classification threshold: {threshold:.2f}")

    st.warning(
        "Experimental prediction: the current models showed weak "
        "generalisation on the held-out test set. This result should "
        "not be treated as a reliable financial forecast or investment advice."
    )


# ----------------------------------
# MODEL EVALUATION - CONFUSION MATRIX
# ----------------------------------

st.divider()
st.header("Model Evaluation")
st.subheader("Random Forest - Test Confusion Matrix")

st.caption(
    "Performance on the held-out test dataset "
    "(171 observations, classification threshold = 0.50)"
)

# Actual test results from Week 2
confusion_matrix = [
    [75, 62],
    [17, 17]
]

fig = go.Figure(
    data=go.Heatmap(
        z=confusion_matrix,
        x=["Predicted: No Deterioration", "Predicted: Deterioration"],
        y=["Actual: No Deterioration", "Actual: Deterioration"],
        text=confusion_matrix,
        texttemplate="%{text}",
        colorscale="Blues",
        showscale=True
    )
)

fig.update_layout(
    title="Confusion Matrix",
    xaxis_title="Predicted Class",
    yaxis_title="Actual Class",
    height=450,
    template="plotly_white"
)

st.plotly_chart(fig, use_container_width=True)

# Display evaluation metrics
metric1, metric2, metric3, metric4 = st.columns(4)

metric1.metric("Accuracy", "53.8%")
metric2.metric("Precision", "21.5%")
metric3.metric("Recall", "50.0%")
metric4.metric("F1 Score", "30.1%")
