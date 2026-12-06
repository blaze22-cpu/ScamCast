
from pathlib import Path

import numpy as np
import pandas as pd


# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[1]

PREDICTIONS_FILE = (
    PROJECT_ROOT / "output" / "baseline_backtest_predictions.csv"
)

OUTPUT_DIR = PROJECT_ROOT / "output"

# Load baseline predictions
df = pd.read_csv(PREDICTIONS_FILE)

required_columns = [
    "location",
    "model",
    "actual",
    "predicted",
    "absolute_error"
]

missing_columns = [
    col for col in required_columns if col not in df.columns
]

if missing_columns:
    raise ValueError(
        f"Missing required columns: {missing_columns}"
    )


# Calculate evaluation metrics
def calculate_metrics(group):

    actual = group["actual"].to_numpy(dtype=float)
    predicted = group["predicted"].to_numpy(dtype=float)

    errors = actual - predicted
    absolute_errors = np.abs(errors)

    mae = np.mean(absolute_errors)
    rmse = np.sqrt(np.mean(errors ** 2))

    total_actual = np.sum(np.abs(actual))

    if total_actual == 0:
        wape = np.nan
    else:
        wape = (
            np.sum(absolute_errors) / total_actual
        ) * 100

    return pd.Series({
        "MAE": mae,
        "RMSE": rmse,
        "WAPE (%)": wape,
        "Test Predictions": len(group)
    })


# Evaluate each model for each location
by_location = (
    df.groupby(["location", "model"])
    .apply(calculate_metrics)
    .reset_index()
)

# Calculate overall metrics for each model
overall = (
    df.groupby("model")
    .apply(calculate_metrics)
    .reset_index()
)

# Sort results by WAPE
by_location = by_location.sort_values(
    ["location", "WAPE (%)"]
)

overall = overall.sort_values("WAPE (%)")

# Save results
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

by_location.to_csv(
    OUTPUT_DIR / "model_metrics_by_location.csv",
    index=False
)

overall.to_csv(
    OUTPUT_DIR / "model_metrics_overall.csv",
    index=False
)


# Display results
print("\n------------------------------------")
print("SCAMCAST - MODEL EVALUATION")
print("------------------------------------")

print("\nOVERALL MODEL PERFORMANCE")
print(overall.to_string(index=False))

print("\nALL INDIA MODEL PERFORMANCE")
print(
    by_location[
        by_location["location"] == "All India"
    ].to_string(index=False)
)

print("\nKARNATAKA MODEL PERFORMANCE")
print(
    by_location[
        by_location["location"] == "Karnataka"
    ].to_string(index=False)
)

print("\n------------------------------------")
print("EVALUATION COMPLETED")
print("------------------------------------")

print("\nSaved:")
print("output/model_metrics_by_location.csv")
print("output/model_metrics_overall.csv")
