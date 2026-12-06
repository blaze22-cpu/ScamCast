
"""
ScamCast - Baseline Forecasting Models

Models:
1. Naive
2. Moving Average (3 years)
3. Log-Drift
4. OLS (Log-Linear Regression)

Uses expanding-window, one-year-ahead backtesting.
Automatically processes All India and every available state/UT.
"""

from pathlib import Path
import warnings

import numpy as np
import pandas as pd


# --------------------------------------------------
# 1. PROJECT PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

POSSIBLE_DATA_PATHS = [
    PROJECT_ROOT / "DATA" / "MAIN DATASET" / "historical_cybercrime_totals_updated.csv",
    PROJECT_ROOT / "DATA" / "historical_cybercrime_totals_updated.csv",
]

DATA_PATH = next(
    (path for path in POSSIBLE_DATA_PATHS if path.is_file()),
    None
)

OUTPUT_DIR = PROJECT_ROOT / "output"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "baseline_backtest_predictions.csv"

MIN_TRAIN_SIZE = 8
MOVING_AVERAGE_WINDOW = 3


# --------------------------------------------------
# 2. LOAD DATA
# --------------------------------------------------

def load_data():

    if DATA_PATH is None:
        raise FileNotFoundError(
            "Primary dataset not found. Check the DATA folder."
        )

    df = pd.read_csv(DATA_PATH)

    required_columns = {"year", "state", "reported_total"}

    if not required_columns.issubset(df.columns):
        raise ValueError(
            f"Dataset must contain: {required_columns}. "
            f"Found: {list(df.columns)}"
        )

    df = df[["year", "state", "reported_total"]].copy()

    df["year"] = pd.to_numeric(df["year"], errors="coerce")
    df["reported_total"] = pd.to_numeric(
        df["reported_total"], errors="coerce"
    )

    df["state"] = df["state"].astype("string").str.strip()

    df = df.dropna(
        subset=["year", "state", "reported_total"]
    )

    df["year"] = df["year"].astype(int)

    if (df["reported_total"] < 0).any():
        raise ValueError("Negative reported totals found in dataset.")

    return df


# --------------------------------------------------
# 3. BASELINE MODELS
# --------------------------------------------------

def naive_forecast(values):
    """Predict the next value using the latest observation."""

    return float(values[-1])


def moving_average_forecast(values):
    """Predict using the average of the last three observations."""

    recent_values = values[-MOVING_AVERAGE_WINDOW:]

    return float(np.mean(recent_values))


def log_drift_forecast(years, values, target_year):
    """Forecast using average annual log growth."""

  
    log_values = np.log1p(values)

    log_changes = np.diff(log_values)
    year_gaps = np.diff(years)

    annual_growth = np.sum(log_changes) / np.sum(year_gaps)

    horizon = target_year - years[-1]

    prediction = np.expm1(
        log_values[-1] + annual_growth * horizon
    )

    return float(max(0, prediction))


def ols_forecast(years, values, target_year):
    """Fit a linear regression to log-transformed values."""

  
    log_values = np.log1p(values)

    slope, intercept = np.polyfit(
        years,
        log_values,
        1
    )

    prediction = np.expm1(
        intercept + slope * target_year
    )

    return float(max(0, prediction))


# --------------------------------------------------
# 4. BACKTESTING
# --------------------------------------------------

def backtest_location(location, location_data):

    location_data = location_data.sort_values("year")

    years = location_data["year"].to_numpy(dtype=int)
    values = location_data["reported_total"].to_numpy(dtype=float)

    if len(years) <= MIN_TRAIN_SIZE:
        warnings.warn(
            f"Skipping {location}: insufficient observations."
        )
        return []

    if len(np.unique(years)) != len(years):
        raise ValueError(
            f"Duplicate years found for {location}."
        )

    results = []

    # Expanding-window backtesting:
    # Train on earlier years, predict the next year.

    for test_index in range(MIN_TRAIN_SIZE, len(years)):

        train_years = years[:test_index]
        train_values = values[:test_index]

        actual_year = int(years[test_index])
        actual_value = float(values[test_index])

        models = {
            "Naive": lambda: naive_forecast(train_values),

            "Moving Average": lambda: moving_average_forecast(
                train_values
            ),

            "Log-Drift": lambda: log_drift_forecast(
                train_years,
                train_values,
                actual_year
            ),

            "OLS": lambda: ols_forecast(
                train_years,
                train_values,
                actual_year
            ),
        }

        for model_name, model_function in models.items():

            try:
                prediction = model_function()

                results.append({
                    "location": location,
                    "model": model_name,
                    "train_start": int(train_years[0]),
                    "train_end": int(train_years[-1]),
                    "test_year": actual_year,
                    "actual": actual_value,
                    "predicted": prediction,
                    "absolute_error": abs(
                        actual_value - prediction
                    ),
                })

            except (ValueError, FloatingPointError) as error:

                warnings.warn(
                    f"{model_name} failed for {location}, "
                    f"{actual_year}: {error}"
                )

    return results


# --------------------------------------------------
# 5. RUN ALL LOCATIONS
# --------------------------------------------------

def main():

    print("\nSCAMCAST - BASELINE MODEL EXPERIMENT")
    print("------------------------------------")

    df = load_data()

    print(f"Dataset loaded: {DATA_PATH}")
    print(f"Total records: {len(df)}")

    locations = sorted(df["state"].dropna().unique())

    print(f"Locations found: {len(locations)}")

    all_results = []

    for location in locations:

        location_data = df[df["state"] == location]

        print(f"Processing: {location}")

        results = backtest_location(
            location,
            location_data
        )

        all_results.extend(results)

    if not all_results:
        raise RuntimeError("No backtesting results were generated.")

    results_df = pd.DataFrame(all_results)

    results_df.to_csv(
        OUTPUT_FILE,
        index=False
    )

    print("\n------------------------------------")
    print("BASELINE BACKTESTING COMPLETED")
    print("------------------------------------")

    print(f"Locations processed: {len(locations)}")
    print(f"Predictions generated: {len(results_df)}")
    print(f"Output saved to: {OUTPUT_FILE}")

    print("\nSample results:")
    print(results_df.head(12).to_string(index=False))


if __name__ == "__main__":
    main()
