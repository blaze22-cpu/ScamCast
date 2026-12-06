
from pathlib import Path
import pandas as pd

# Project paths
ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output"

BASELINE_FILE = OUTPUT / "baseline_backtest_predictions.csv"
ADVANCED_FILE = OUTPUT / "advanced_backtest_predictions.csv"

LOCATIONS = ["All India", "Karnataka"]

MODELS = [
    "Naive",
    "Log-Drift",
    "Damped Drift (phi=0.7)"
]


def load_predictions():
    baseline = pd.read_csv(BASELINE_FILE)
    advanced = pd.read_csv(ADVANCED_FILE)

    data = pd.concat([baseline, advanced], ignore_index=True)

    # Keep only the three models being compared
    data = data[
        data["model"].isin(MODELS)
        & data["location"].isin(LOCATIONS)
    ].copy()

    if data.empty:
        raise ValueError("No matching predictions found.")

    # Ensure numeric columns
    data["test_year"] = pd.to_numeric(data["test_year"])
    data["actual"] = pd.to_numeric(data["actual"])
    data["predicted"] = pd.to_numeric(data["predicted"])

    data["absolute_error"] = (
        data["actual"] - data["predicted"]
    ).abs()

    return data


def analyse_location(data, location):
    subset = data[data["location"] == location].copy()

    if subset.empty:
        print(f"\nNo data found for {location}")
        return None, None

    # One row per year, with each model's error
    yearly = subset.pivot_table(
        index="test_year",
        columns="model",
        values="absolute_error"
    ).sort_index()

    # Keep years where all three models have results
    yearly = yearly.dropna(subset=MODELS)

    # Find the model with the lowest error each year
    yearly["winner"] = yearly[MODELS].idxmin(axis=1)

    # Most recent five common test years
    recent_years = yearly.tail(5)

    # Summary metrics
    summary_rows = []

    for model in MODELS:
        full_errors = yearly[model]
        recent_errors = recent_years[model]

        # Actual values for WAPE calculation
        actuals = (
            subset.drop_duplicates("test_year")
            .set_index("test_year")["actual"]
        )

        full_actuals = actuals.loc[yearly.index]
        recent_actuals = actuals.loc[recent_years.index]

        full_wape = (
            full_errors.sum() / full_actuals.sum()
        ) * 100

        recent_wape = (
            recent_errors.sum() / recent_actuals.sum()
        ) * 100

        summary_rows.append({
            "location": location,
            "model": model,
            "full_period_MAE": full_errors.mean(),
            "recent_5_year_MAE": recent_errors.mean(),
            "full_period_WAPE_percent": full_wape,
            "recent_5_year_WAPE_percent": recent_wape,
            "yearly_wins": (yearly["winner"] == model).sum()
        })

    summary = pd.DataFrame(summary_rows)

    print("\n" + "=" * 65)
    print(f"LOCATION: {location}")
    print("=" * 65)

    print("\nYEAR-BY-YEAR ABSOLUTE ERRORS")
    print(yearly.round(2).to_string())

    print("\nMODEL SUMMARY")
    print(summary.round(2).to_string(index=False))

    return yearly, summary


def main():
    data = load_predictions()

    all_yearly = []
    all_summaries = []

    for location in LOCATIONS:
        yearly, summary = analyse_location(data, location)

        if yearly is not None:
            yearly = yearly.reset_index()
            yearly.insert(1, "location", location)
            all_yearly.append(yearly)

        if summary is not None:
            all_summaries.append(summary)

    # Save results
    if all_yearly:
        pd.concat(all_yearly, ignore_index=True).to_csv(
            OUTPUT / "recent_validation_yearly.csv",
            index=False
        )

    if all_summaries:
        pd.concat(all_summaries, ignore_index=True).to_csv(
            OUTPUT / "recent_validation_summary.csv",
            index=False
        )

    print("\nValidation complete.")
    print("Saved:")
    print("output/recent_validation_yearly.csv")
    print("output/recent_validation_summary.csv")


if __name__ == "__main__":
    main()
