
from pathlib import Path
import warnings

import numpy as np
import pandas as pd


# --------------------------------------------------
# PATHS AND SETTINGS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_FILE = (
    PROJECT_ROOT
    / "DATA"
    / "MAIN DATASET"
    / "historical_cybercrime_totals_updated.csv"
)

OUTPUT_DIR = PROJECT_ROOT / "output"

OUTPUT_FILE = OUTPUT_DIR / "advanced_backtest_predictions.csv"

MIN_TRAIN_SIZE = 8
RECENT_WINDOW = 3

PHI_VALUES = [0.7, 0.8, 0.85]


# --------------------------------------------------
# MODEL 1: RECENT-WINDOW DRIFT
# --------------------------------------------------

def recent_window_drift_forecast(years, values, target_year):
    """
    Uses the average annual log growth over the
    most recent three observed intervals.
    """

    if len(values) < RECENT_WINDOW + 1:
        raise ValueError("Insufficient observations")

    recent_years = years[-(RECENT_WINDOW + 1):]
    recent_values = values[-(RECENT_WINDOW + 1):]

    log_values = np.log1p(recent_values)

    log_changes = np.diff(log_values)
    year_gaps = np.diff(recent_years)

    annual_growth = (
        np.sum(log_changes) / np.sum(year_gaps)
    )

    horizon = target_year - years[-1]

    prediction = np.expm1(
        np.log1p(values[-1]) + annual_growth * horizon
    )

    return float(max(0, prediction))


# --------------------------------------------------
# MODEL 2: DAMPED DRIFT
# --------------------------------------------------

def damped_drift_forecast(years, values, target_year, phi):
    """
    Uses full-history log drift with a damped trend.

    phi controls how quickly the growth effect fades.
    """

    log_values = np.log1p(values)

    log_changes = np.diff(log_values)
    year_gaps = np.diff(years)

    annual_growth = (
        np.sum(log_changes) / np.sum(year_gaps)
    )

    horizon = int(target_year - years[-1])

    damped_growth = sum(
        phi ** step for step in range(1, horizon + 1)
    )

    prediction = np.expm1(
        log_values[-1] + annual_growth * damped_growth
    )

    return float(max(0, prediction))


# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

def load_data():

    if not DATA_FILE.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATA_FILE}"
        )

    df = pd.read_csv(DATA_FILE)

    required_columns = ["year", "state", "reported_total"]

    missing = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing dataset columns: {missing}"
        )

    df = df[required_columns].copy()

    df["year"] = pd.to_numeric(df["year"], errors="coerce")
    df["reported_total"] = pd.to_numeric(
        df["reported_total"], errors="coerce"
    )

    df = df.dropna(
        subset=["year", "state", "reported_total"]
    )

    df["year"] = df["year"].astype(int)

    if (df["reported_total"] < 0).any():
        raise ValueError("Negative reported totals found")

    return df


# --------------------------------------------------
# EXPANDING-WINDOW BACKTESTING
# --------------------------------------------------

def run_backtesting(df):

    results = []

    locations = sorted(df["state"].unique())

    print("\nSCAMCAST - ADVANCED MODEL EXPERIMENT")
    print("------------------------------------")
    print(f"Locations found: {len(locations)}")

    for location in locations:

        print(f"Processing: {location}")

        location_data = (
            df[df["state"] == location]
            .sort_values("year")
        )

        years = location_data["year"].to_numpy(dtype=int)
        values = location_data["reported_total"].to_numpy(
            dtype=float
        )

        if len(values) <= MIN_TRAIN_SIZE:
            warnings.warn(
                f"Skipping {location}: insufficient observations."
            )
            continue

        for test_index in range(
            MIN_TRAIN_SIZE, len(values)
        ):

            train_years = years[:test_index]
            train_values = values[:test_index]

            test_year = int(years[test_index])
            actual = float(values[test_index])

            models = {
                "Recent-Window Drift": (
                    lambda: recent_window_drift_forecast(
                        train_years,
                        train_values,
                        test_year
                    )
                )
            }

            for phi in PHI_VALUES:
                models[f"Damped Drift (phi={phi})"] = (
                    lambda p=phi: damped_drift_forecast(
                        train_years,
                        train_values,
                        test_year,
                        p
                    )
                )

            for model_name, forecast_function in models.items():

                try:
                    predicted = forecast_function()

                    results.append({
                        "location": location,
                        "model": model_name,
                        "train_start": int(train_years[0]),
                        "train_end": int(train_years[-1]),
                        "test_year": test_year,
                        "actual": actual,
                        "predicted": predicted,
                        "absolute_error": abs(
                            actual - predicted
                        )
                    })

                except Exception as error:
                    warnings.warn(
                        f"{model_name} failed for {location}, "
                        f"{test_year}: {error}"
                    )

    return pd.DataFrame(results)


# --------------------------------------------------
# MAIN
# --------------------------------------------------

if __name__ == "__main__":

    data = load_data()

    print(f"Dataset loaded: {DATA_FILE}")
    print(f"Total records: {len(data)}")

    predictions = run_backtesting(data)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    predictions.to_csv(OUTPUT_FILE, index=False)

    print("\n------------------------------------")
    print("ADVANCED BACKTESTING COMPLETED")
    print("------------------------------------")
    print(f"Predictions generated: {len(predictions)}")
    print(f"Output saved to: {OUTPUT_FILE}")
