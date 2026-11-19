
from src.models.predict import (
    load_models,
    load_dataset,
    get_companies,
    get_latest_company_data,
    predict_risk
)

# Load dataset and models
df = load_dataset()
models = load_models()

# Get available companies
companies = get_companies(df)

print("Total companies:", len(companies))
print("Available companies:", companies)

# Select Adobe for testing
ticker = "ADBE"

financial_inputs, period = get_latest_company_data(df, ticker)

print("\nSelected company:", ticker)
print("Financial period:", period)
print("\nFinancial inputs:")
for feature, value in financial_inputs.items():
    print(f"{feature}: {value}")

# Generate predictions using all four models
print("\nMODEL PREDICTIONS")

for model_name, model in models.items():
    result = predict_risk(
        model,
        financial_inputs,
        threshold=0.5
    )

    print(f"\n{model_name}")
    print("Prediction:", result["label"])
    print("Deterioration probability:",
          round(result["probability"] * 100, 2), "%")
