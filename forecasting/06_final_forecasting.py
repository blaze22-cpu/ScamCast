
"""
ScamCast - Final Forecasting
Generates 2025, 2026 and 2027 forecasts using the
final model selected for each location.

Inputs:
    DATA/MAIN DATASET/historical_cybercrime_totals_updated.csv
    output/best_model_by_location.csv

Outputs:
    output/forecasts.json
    output/forecasts.csv
"""

from pathlib import Path
import json
import numpy as np
import pandas as pd


# --------------------------------------------------
# 1. PROJECT PATHS AND SETTINGS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_FILE = (
    PROJECT_ROOT
    / "DATA"
    / "MAIN DATASET"
    / "historical_cybercrime_totals_updated.csv"
)

MODEL_FILE = PROJECT_ROOT / "output" / "best_model_by_location.csv"

OUTPUT_DIR = PROJECT_ROOT / "output"
JSON_FILE = OUTPUT_DIR / "forecasts.json"
CSV_FILE = OUTPUT_DIR / "forecasts.csv"

FORECAST_YEARS = [2025, 2026, 2027]
DAMPING_FACTOR = 0.7


# --------------------------------------------------
# 2. LOAD DATA
# --------------------------------------------------

def load_data():

    if not DATA_FILE.exists():
        raise FileNotFoundError(f"Historical dataset not found: {DATA_FILE}")

    if not MODEL_FILE.exists():
        raise FileNotFoundError(f"Model selection file not found: {MODEL_FILE}")

    historical = pd.read_csv(DATA_FILE)
    selected_models = pd.read_csv(MODEL_FILE)

    # Standardise column names
    historical.columns = historical.columns.str.strip().str.lower()
    selected_models.columns = selected_models.columns.str.strip().str.lower()

    # Support either 'state' or 'location' in historical data
    if "location" not in historical.columns and "state" in historical.columns:
        historical = historical.rename(columns={"state": "location"})

    required_historical = {"year", "location", "reported_total"}
    required_models = {"location", "selected_model"}

    if not required_historical.issubset(historical.columns):
        raise ValueError(
            f"Historical dataset must contain: {required_historical}"
        )

    if not required_models.issubset(selected_models.columns):
        raise ValueError(
            f"Model selection file must contain: {required_models}"
        )

    historical["year"] = pd.to_numeric(
        historical["year"], errors="coerce"
    )

    historical["reported_total"] = pd.to_numeric(
        historical["reported_total"], errors="coerce"
    )

    historical = historical.dropna(
        subset=["year", "location", "reported_total"]
    )

    historical["year"] = historical["year"].astype(int)

    historical = historical.sort_values(
        ["location", "year"]
    )

    return historical, selected_models


# --------------------------------------------------
# 3. FORECASTING METHODS
# --------------------------------------------------

def naive_forecast(values, horizon):

    # Assumes the latest observed value remains unchanged.
    return float(values[-1])


def log_drift_forecast(values, horizon):

    # Calculate average annual growth in log-transformed data.
    log_values = np.log1p(values)
    growth_rates = np.diff(log_values)

    average_growth = np.mean(growth_rates)

    forecast_log = log_values[-1] + (
        average_growth * horizon
    )

    return float(np.expm1(forecast_log))


def damped_drift_forecast(values, horizon):

    # Calculate historical average log growth.
    log_values = np.log1p(values)
    growth_rates = np.diff(log_values)

    average_growth = np.mean(growth_rates)

    # Gradually reduce the trend's influence.
    damped_growth = sum(
        DAMPING_FACTOR ** step
        for step in range(horizon)
    )

    forecast_log = (
        log_values[-1]
        + average_growth * damped_growth
    )

    return float(np.expm1(forecast_log))


# --------------------------------------------------
# 4. APPLY THE SELECTED MODEL
# --------------------------------------------------

def generate_forecast(values, model, horizon):

    model_name = str(model).strip().lower()

    if model_name == "naive":
        return naive_forecast(values, horizon)

    if model_name == "log-drift":
        return log_drift_forecast(values, horizon)

    if "damped" in model_name:
        return damped_drift_forecast(values, horizon)

    raise ValueError(
        f"Unsupported selected model: {model}"
    )


# --------------------------------------------------
# 5. GENERATE FORECASTS FOR ALL LOCATIONS
# --------------------------------------------------

def main():

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    historical, selected_models = load_data()

    forecast_records = []
    skipped_locations = []

    print("\nSCAMCAST - FINAL FORECASTING")
    print("=" * 55)

    for _, selection in selected_models.iterrows():

        location = selection["location"]
        selected_model = selection["selected_model"]

        location_data = historical[
            historical["location"].astype(str).str.strip()
            == str(location).strip()
        ].sort_values("year")

        if len(location_data) < 2:
            skipped_locations.append(location)
            print(f"Skipped: {location} (insufficient data)")
            continue

        values = location_data["reported_total"].to_numpy(dtype=float)

        if not np.isfinite(values).all() or (values < 0).any():
            skipped_locations.append(location)
            print(f"Skipped: {location} (invalid values)")
            continue

        latest_year = int(location_data["year"].max())

        if latest_year != 2024:
            print(
                f"Warning: {location} latest year is "
                f"{latest_year}, not 2024."
            )

        for forecast_year in FORECAST_YEARS:

            horizon = forecast_year - latest_year

            if horizon <= 0:
                continue

            predicted_value = generate_forecast(
                values,
                selected_model,
                horizon
            )

            # Reported crime counts cannot be negative.
            predicted_value = max(0, predicted_value)

            forecast_records.append({
                "location": location,
                "year": forecast_year,
                "forecast": round(predicted_value),
                "selected_model": selected_model,
                "damping_factor": (
                    DAMPING_FACTOR
                    if "damped" in str(selected_model).lower()
                    else None
                )
            })

        print(
            f"Processed: {location} | Model: {selected_model}"
        )

    # --------------------------------------------------
    # 6. SAVE OUTPUTS
    # --------------------------------------------------

    if not forecast_records:
        raise RuntimeError("No forecasts were generated.")

    forecast_df = pd.DataFrame(forecast_records)

    # Save CSV
    forecast_df.to_csv(CSV_FILE, index=False)

    # Save JSON
    json_records = forecast_df.astype(object).where(
        pd.notna(forecast_df), None
    ).to_dict(orient="records")

    with open(JSON_FILE, "w", encoding="utf-8") as file:
        json.dump(json_records, file, indent=4, ensure_ascii=False)

    # --------------------------------------------------
    # 7. SUMMARY
    # --------------------------------------------------

    print("\n" + "=" * 55)
    print("FORECASTING COMPLETED")
    print("=" * 55)

    print(f"Locations forecasted: {forecast_df['location'].nunique()}")
    print(f"Forecast records: {len(forecast_df)}")

    print("\nForecast years:")
    print(", ".join(map(str, FORECAST_YEARS)))

    print("\nSelected model counts:")
    print(
        selected_models["selected_model"].value_counts().to_string()
    )

    print("\nOutput files:")
    print(JSON_FILE)
    print(CSV_FILE)

    if skipped_locations:
        print("\nSkipped locations:")
        for location in skipped_locations:
            print(f"- {location}")

    print("\nAll done!")


if __name__ == "__main__":
    main()
