
from pathlib import Path

import numpy as np
import pandas as pd


# --------------------------------------------------
# PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

OUTPUT_DIR = PROJECT_ROOT / "output"

BASELINE_FILE = (
    OUTPUT_DIR / "baseline_backtest_predictions.csv"
)

ADVANCED_FILE = (
    OUTPUT_DIR / "advanced_backtest_predictions.csv"
)


# --------------------------------------------------
# LOAD PREDICTIONS
# --------------------------------------------------

def load_predictions():

    for file in [BASELINE_FILE, ADVANCED_FILE]:
        if not file.exists():
            raise FileNotFoundError(
                f"Prediction file not found: {file}"
            )

    baseline = pd.read_csv(BASELINE_FILE)
    advanced = pd.read_csv(ADVANCED_FILE)

    required_columns = [
        "location",
        "model",
        "actual",
        "predicted"
    ]

    for name, frame in [
        ("Baseline", baseline),
        ("Advanced", advanced)
    ]:
        missing = [
            col for col in required_columns
            if col not in frame.columns
        ]

        if missing:
            raise ValueError(
                f"{name} predictions missing columns: {missing}"
            )

    combined = pd.concat(
        [baseline, advanced],
        ignore_index=True
    )

    combined = combined.dropna(
        subset=["actual", "predicted"]
    )

    return combined


# --------------------------------------------------
# METRICS
# --------------------------------------------------

def calculate_metrics(group):

    actual = group["actual"].to_numpy(dtype=float)
    predicted = group["predicted"].to_numpy(dtype=float)

    errors = actual - predicted
    absolute_errors = np.abs(errors)

    mae = np.mean(absolute_errors)

    rmse = np.sqrt(
        np.mean(errors ** 2)
    )

    total_actual = np.sum(np.abs(actual))

    wape = (
        np.sum(absolute_errors) / total_actual * 100
        if total_actual != 0
        else np.nan
    )

    return {
        "MAE": mae,
        "RMSE": rmse,
        "WAPE (%)": wape,
        "Test Predictions": len(group)
    }


# --------------------------------------------------
# EVALUATION
# --------------------------------------------------

def evaluate_models(df):

    location_results = []
    overall_results = []

    for (location, model), group in df.groupby(
        ["location", "model"]
    ):

        metrics = calculate_metrics(group)

        location_results.append({
            "location": location,
            "model": model,
            **metrics
        })

    for model, group in df.groupby("model"):

        metrics = calculate_metrics(group)

        overall_results.append({
            "model": model,
            **metrics
        })

    by_location = pd.DataFrame(location_results)
    overall = pd.DataFrame(overall_results)

    by_location = by_location.sort_values(
        ["location", "WAPE (%)"]
    )

    overall = overall.sort_values("WAPE (%)")

    return by_location, overall


# --------------------------------------------------
# BEST MODEL PER LOCATION
# --------------------------------------------------

def get_location_winners(by_location):

    valid = by_location.dropna(
        subset=["WAPE (%)"]
    )

    winners = (
        valid.sort_values("WAPE (%)")
        .groupby("location", as_index=False)
        .first()
    )

    return winners[
        ["location", "model", "WAPE (%)", "Test Predictions"]
    ]


# --------------------------------------------------
# MAIN
# --------------------------------------------------

if __name__ == "__main__":

    df = load_predictions()

    by_location, overall = evaluate_models(df)

    winners = get_location_winners(by_location)

    by_location.to_csv(
        OUTPUT_DIR / "advanced_comparison_by_location.csv",
        index=False
    )

    overall.to_csv(
        OUTPUT_DIR / "advanced_comparison_overall.csv",
        index=False
    )

    winners.to_csv(
        OUTPUT_DIR / "best_model_by_location.csv",
        index=False
    )

    print("\n------------------------------------")
    print("SCAMCAST - ADVANCED MODEL EVALUATION")
    print("------------------------------------")

    print("\nOVERALL MODEL PERFORMANCE")
    print(overall.to_string(index=False))

    print("\nALL INDIA PERFORMANCE")
    print(
        by_location[
            by_location["location"] == "All India"
        ].to_string(index=False)
    )

    print("\nKARNATAKA PERFORMANCE")
    print(
        by_location[
            by_location["location"] == "Karnataka"
        ].to_string(index=False)
    )

    print("\nBEST MODEL BY LOCATION")
    print(winners.to_string(index=False))

    print("\n------------------------------------")
    print("EVALUATION COMPLETED")
    print("------------------------------------")

    print("\nFiles saved:")
    print("advanced_comparison_by_location.csv")
    print("advanced_comparison_overall.csv")
    print("best_model_by_location.csv")
