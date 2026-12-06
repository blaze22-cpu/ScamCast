
import os
import warnings
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")


# ==================================================
# SETTINGS
# ==================================================

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)

INPUT_FILE = os.path.join(
    BASE_DIR, "output", "subcategories",
    "subcategory_extraction_all_locations.csv"
)

OUTPUT_DIR = os.path.join(
    BASE_DIR, "output", "subcategories"
)

FORECAST_FILE = os.path.join(
    OUTPUT_DIR, "subcategory_forecasts.csv"
)

METRICS_FILE = os.path.join(
    OUTPUT_DIR, "subcategory_model_metrics.csv"
)

YEARS = list(range(2016, 2024))

FORECAST_HORIZON = 3
MIN_TRAINING_POINTS = 4
MIN_TOTAL_POINTS = 5

DAMPING_FACTOR = 0.7
NAIVE_TIE_BREAK_PP = 3.0
RECENT_BACKTEST_ORIGINS = 5

SEC66D = (
    "Cheating by personation by using computer resource (Sec.66D)"
)


# ==================================================
# FORECASTING MODELS
# ==================================================

def naive_forecast(values, horizon=1):
    return [float(values[-1])] * horizon


def moving_average_forecast(values, horizon=1):
    prediction = float(np.mean(values[-3:]))
    return [prediction] * horizon


def log_drift_forecast(values, horizon=1):
    values = np.asarray(values, dtype=float)

    if len(values) < 2:
        return naive_forecast(values, horizon)

    y = np.log1p(values)
    x = np.arange(len(y))
    slope, intercept = np.polyfit(x, y, 1)

    predictions = []

    for step in range(1, horizon + 1):
        prediction = np.expm1(
            intercept + slope * (len(y) - 1 + step)
        )
        predictions.append(max(0.0, float(prediction)))

    return predictions


def damped_drift_forecast(values, horizon=1):
    values = np.asarray(values, dtype=float)

    if len(values) < 2:
        return naive_forecast(values, horizon)

    y = np.log1p(values)
    x = np.arange(len(y))
    slope, intercept = np.polyfit(x, y, 1)

    last_log_value = float(y[-1])
    accumulated_change = 0.0
    predictions = []

    for step in range(1, horizon + 1):
        accumulated_change += (
            slope * (DAMPING_FACTOR ** (step - 1))
        )

        prediction = np.expm1(
            last_log_value + accumulated_change
        )

        predictions.append(max(0.0, float(prediction)))

    return predictions


MODELS = {
    "Naive": naive_forecast,
    "Moving Average": moving_average_forecast,
    "Log-Drift": log_drift_forecast,
    "Damped Drift": damped_drift_forecast
}


# ==================================================
# METRICS
# ==================================================

def calculate_mae(actual, predicted):
    return float(np.mean(np.abs(
        np.asarray(actual, dtype=float)
        - np.asarray(predicted, dtype=float)
    )))


def calculate_wape(actual, predicted):
    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)

    denominator = np.sum(np.abs(actual))

    if denominator == 0:
        return np.nan

    return float(
        np.sum(np.abs(actual - predicted))
        / denominator * 100
    )


# ==================================================
# BACKTESTING
# ==================================================

def backtest_model(years, values, model_function):
    actual = []
    predicted = []
    test_years = []

    for split in range(MIN_TRAINING_POINTS, len(values)):
        training = values[:split]
        test_value = values[split]
        test_year = years[split]

        prediction = model_function(
            training, horizon=1
        )[0]

        actual.append(test_value)
        predicted.append(prediction)
        test_years.append(test_year)

    if not actual:
        return None

    recent_actual = actual[-RECENT_BACKTEST_ORIGINS:]
    recent_predicted = predicted[-RECENT_BACKTEST_ORIGINS:]

    return {
        "mae": calculate_mae(actual, predicted),
        "wape": calculate_wape(actual, predicted),
        "recent_mae": calculate_mae(
            recent_actual, recent_predicted
        ),
        "recent_wape": calculate_wape(
            recent_actual, recent_predicted
        ),
        "test_origins": len(actual),
        "recent_test_origins": len(recent_actual),
        "test_years": ",".join(map(str, test_years))
    }


# ==================================================
# MODEL SELECTION
# ==================================================

def select_model(values, years):
    results = []

    for model_name, model_function in MODELS.items():
        metrics = backtest_model(
            years, values, model_function
        )

        if metrics is None:
            continue

        results.append({
            "model": model_name,
            **metrics
        })

    valid_results = [
        result for result in results
        if pd.notna(result["recent_wape"])
    ]

    if not valid_results:
        return None, results

    best = min(
        valid_results,
        key=lambda result: result["recent_wape"]
    )

    naive_result = next(
        (
            result for result in valid_results
            if result["model"] == "Naive"
        ),
        None
    )

    if (
        naive_result is not None
        and best["model"] != "Naive"
        and naive_result["recent_wape"]
        <= best["recent_wape"] + NAIVE_TIE_BREAK_PP
    ):
        best = naive_result

    return best, results


# ==================================================
# MAIN
# ==================================================

def main():

    print("Loading extracted subcategory data...")

    df = pd.read_csv(INPUT_FILE)
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    forecast_records = []
    metric_records = []

    middle_gap_series = []
    leading_gap_series = []
    zero_history_series = []
    unresolved_series = []

    print("Total location-category series:", len(df))

    for _, row in df.iterrows():

        location = row["location"]
        parent_type = row["parent_crime_type"]
        category = row["category"]

        year_values = {}

        for year in YEARS:
            value = pd.to_numeric(
                pd.Series([row[str(year)]]),
                errors="coerce"
            ).iloc[0]

            year_values[year] = (
                float(value) if pd.notna(value) else np.nan
            )

        available_years = [
            year for year, value in year_values.items()
            if pd.notna(value)
        ]

        if not available_years:
            unresolved_series.append({
                "location": location,
                "category": category,
                "reason": "No historical observations"
            })
            continue

        first_year = min(available_years)
        last_year = max(available_years)

        missing_middle_years = [
            year for year in range(first_year, last_year + 1)
            if pd.isna(year_values[year])
        ]

        missing_leading_years = [
            year for year in YEARS if year < first_year
        ]

        if missing_middle_years:
            middle_gap_series.append({
                "location": location,
                "category": category,
                "missing_years": missing_middle_years
            })

            unresolved_series.append({
                "location": location,
                "category": category,
                "reason": "Middle-year gap"
            })
            continue

        if missing_leading_years:
            leading_gap_series.append({
                "location": location,
                "category": category,
                "missing_years": missing_leading_years
            })

        series_years = available_years
        values = [
            year_values[year] for year in series_years
        ]

        if len(values) < MIN_TOTAL_POINTS:
            unresolved_series.append({
                "location": location,
                "category": category,
                "reason": "Insufficient observations"
            })
            continue

        # Backtest actuals are the observations after the
        # initial training window.
        backtest_actuals = values[MIN_TRAINING_POINTS:]

        zero_history = (
            len(backtest_actuals) > 0
            and all(value == 0 for value in backtest_actuals)
        )

        if zero_history:
            # Do not compare models when every backtest
            # actual is zero and WAPE is undefined.
            selected_model = "Naive"
            best = None
            model_results = []

            zero_history_series.append({
                "location": location,
                "parent_crime_type": parent_type,
                "category": category,
                "backtest_years": series_years[
                    MIN_TRAINING_POINTS:
                ],
                "backtest_actuals": backtest_actuals
            })

        else:
            best, model_results = select_model(
                values, series_years
            )

            if best is None:
                unresolved_series.append({
                    "location": location,
                    "category": category,
                    "reason": "No valid model metrics; not all backtest actuals are zero"
                })
                continue

            selected_model = best["model"]

        # Confidence flag based on the number of
        # walk-forward backtest origins.
        if zero_history:
            backtest_origins = len(backtest_actuals)
        else:
            backtest_origins = best["test_origins"]

        confidence = (
            "low" if backtest_origins <= 4 else "standard"
        )

        # Special explicit flag for All India Sec.66D.
        if location == "All India" and category == SEC66D:
            confidence = "low"

        if zero_history:
            metric_records.append({
                "location": location,
                "parent_crime_type": parent_type,
                "category": category,
                "observations": len(values),
                "selected_model": "Naive",
                "model": "N/A - zero history",
                "mae": np.nan,
                "wape": np.nan,
                "recent_mae": np.nan,
                "recent_wape": np.nan,
                "test_origins": backtest_origins,
                "recent_test_origins": backtest_origins,
                "test_years": ",".join(map(str, series_years[
                    MIN_TRAINING_POINTS:
                ])),
                "zero_history": True,
                "confidence": confidence
            })

        else:
            for result in model_results:
                metric_records.append({
                    "location": location,
                    "parent_crime_type": parent_type,
                    "category": category,
                    "observations": len(values),
                    "selected_model": selected_model,
                    "model": result["model"],
                    "mae": result["mae"],
                    "wape": result["wape"],
                    "recent_mae": result["recent_mae"],
                    "recent_wape": result["recent_wape"],
                    "test_origins": result["test_origins"],
                    "recent_test_origins": result[
                        "recent_test_origins"
                    ],
                    "test_years": result["test_years"],
                    "zero_history": False,
                    "confidence": confidence
                })

        # Forecast immediately after the last actual year.
        forecast_years = list(range(
            last_year + 1,
            last_year + 1 + FORECAST_HORIZON
        ))

        predictions = MODELS[selected_model](
            values, horizon=FORECAST_HORIZON
        )

        for year, prediction in zip(
            forecast_years, predictions
        ):
            forecast_records.append({
                "location": location,
                "parent_crime_type": parent_type,
                "category": category,
                "year": year,
                "forecast": max(0, int(round(prediction))),
                "selected_model": selected_model,
                "backtest_origins": backtest_origins,
                "confidence": confidence,
                "zero_history": zero_history,
                "damping_factor": (
                    DAMPING_FACTOR
                    if selected_model == "Damped Drift"
                    else np.nan
                )
            })

    # ==================================================
    # EXPORT
    # ==================================================

    forecasts_df = pd.DataFrame(forecast_records)
    metrics_df = pd.DataFrame(metric_records)

    forecasts_df.to_csv(FORECAST_FILE, index=False)
    metrics_df.to_csv(METRICS_FILE, index=False)

    print("\nSubcategory forecasting completed.")
    print("Forecast file:", FORECAST_FILE)
    print("Metrics file:", METRICS_FILE)

    print("\nForecast records:", len(forecasts_df))
    if not forecasts_df.empty:
        print("Forecast years:",
              sorted(forecasts_df["year"].unique()))

    # Count each location-category series only once.
    selected_series = forecasts_df.drop_duplicates(
        subset=["location", "parent_crime_type", "category"]
    )

    print("\nSelected model distribution (unique series):")
    print(
        selected_series["selected_model"]
        .value_counts()
        .to_string()
    )

    print("\nSeries with zero backtest history:", 
          len(zero_history_series))

    for item in zero_history_series:
        print(
            item["location"], "|",
            item["category"], "|",
            "Years:", item["backtest_years"], "|",
            "Actuals:", item["backtest_actuals"]
        )

    print("\nMiddle-year gaps detected:",
          len(middle_gap_series))
    for item in middle_gap_series:
        print(item)

    print("\nLeading gaps detected:",
          len(leading_gap_series))
    for item in leading_gap_series:
        print(item)

    print("\nUnresolved series:", len(unresolved_series))
    for item in unresolved_series:
        print(item)

    # ==================================================
    # ALL INDIA SEC.66D CHECK
    # ==================================================

    target = selected_series[
        (selected_series["location"] == "All India") &
        (selected_series["category"] == SEC66D)
    ]

    print("\nALL INDIA - SEC.66D CONFIDENCE CHECK")

    if target.empty:
        print("Sec.66D forecast not found.")
    else:
        print(target[[
            "selected_model",
            "backtest_origins",
            "confidence",
            "zero_history"
        ]].to_string(index=False))

    # ==================================================
    # FINAL VALIDATION
    # ==================================================

    expected_series = len(df)
    selected_count = len(selected_series)
    unresolved_count = len(unresolved_series)

    print("\nFINAL VALIDATION")
    print("Input series:", expected_series)
    print("Selected series:", selected_count)
    print("Unresolved series:", unresolved_count)

    if selected_count == expected_series and unresolved_count == 0:
        print("SUCCESS: Every input series has a selected model.")
    else:
        print("WARNING: Not every input series received a forecast.")

    if len(zero_history_series) > 0:
        print(
            "Zero-history rule verified:",
            all(
                all(value == 0 for value in item["backtest_actuals"])
                for item in zero_history_series
            )
        )


if __name__ == "__main__":
    main()
