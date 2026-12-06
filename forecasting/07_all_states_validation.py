
from pathlib import Path
import pandas as pd

# --------------------------------------------------
# PATHS AND SETTINGS
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output"

BASELINE_FILE = OUTPUT / "baseline_backtest_predictions.csv"
ADVANCED_FILE = OUTPUT / "advanced_backtest_predictions.csv"

MODELS = [
    "Naive",
    "Log-Drift",
    "Damped Drift (phi=0.7)"
]

RECENT_YEARS = 5
NAIVE_TIE_THRESHOLD = 3.0  # Percentage points


# --------------------------------------------------
# LOAD AND COMBINE PREDICTIONS
# --------------------------------------------------

def load_predictions():

    baseline = pd.read_csv(BASELINE_FILE)
    advanced = pd.read_csv(ADVANCED_FILE)

    data = pd.concat(
        [baseline, advanced],
        ignore_index=True
    )

    data = data[data["model"].isin(MODELS)].copy()

    required_columns = [
        "location",
        "test_year",
        "actual",
        "predicted",
        "model"
    ]

    missing = set(required_columns) - set(data.columns)

    if missing:
        raise ValueError(
            f"Missing columns: {missing}"
        )

    for column in ["test_year", "actual", "predicted"]:
        data[column] = pd.to_numeric(
            data[column],
            errors="coerce"
        )

    data = data.dropna(
        subset=required_columns
    )

    data["absolute_error"] = (
        data["actual"] - data["predicted"]
    ).abs()

    return data


# --------------------------------------------------
# VALIDATE ONE LOCATION
# --------------------------------------------------

def validate_location(data, location):

    subset = data[
        data["location"] == location
    ].copy()

    actuals = (
        subset[["test_year", "actual"]]
        .drop_duplicates()
        .set_index("test_year")["actual"]
    )

    yearly = subset.pivot_table(
        index="test_year",
        columns="model",
        values="absolute_error"
    ).sort_index()

    yearly = yearly.dropna(
        subset=MODELS
    )

    if yearly.empty:
        return None, None

    yearly["winner"] = yearly[MODELS].idxmin(axis=1)

    recent = yearly.tail(RECENT_YEARS)

    full_actuals = actuals.loc[yearly.index]
    recent_actuals = actuals.loc[recent.index]

    summary_rows = []

    for model in MODELS:

        full_errors = yearly[model]
        recent_errors = recent[model]

        full_wape = (
            full_errors.sum() / full_actuals.sum()
        ) * 100 if full_actuals.sum() != 0 else float("nan")

        recent_wape = (
            recent_errors.sum() / recent_actuals.sum()
        ) * 100 if recent_actuals.sum() != 0 else float("nan")

        summary_rows.append({

            "location": location,
            "model": model,

            "test_years": len(yearly),
            "recent_test_years": len(recent),

            "full_period_MAE": full_errors.mean(),
            "recent_5_year_MAE": recent_errors.mean(),

            "full_period_WAPE_percent": full_wape,
            "recent_5_year_WAPE_percent": recent_wape,

            "yearly_wins": (
                yearly["winner"] == model
            ).sum()
        })

    summary = pd.DataFrame(summary_rows)

    return yearly, summary


# --------------------------------------------------
# MAIN VALIDATION
# --------------------------------------------------

def main():

    data = load_predictions()

    locations = sorted(
        data["location"].unique()
    )

    all_yearly = []
    all_summaries = []

    print(f"\nLocations found: {len(locations)}")

    for location in locations:

        yearly, summary = validate_location(
            data,
            location
        )

        if yearly is None:
            print(f"Skipped: {location}")
            continue

        yearly = yearly.reset_index()
        yearly.insert(1, "location", location)

        all_yearly.append(yearly)
        all_summaries.append(summary)

        print(
            f"Validated: {location} "
            f"({len(yearly)} test years)"
        )

    if not all_summaries:
        raise ValueError("No locations could be validated.")

    yearly_results = pd.concat(
        all_yearly,
        ignore_index=True
    )

    summary_results = pd.concat(
        all_summaries,
        ignore_index=True
    )

    # --------------------------------------------------
    # SELECT MODEL PER LOCATION
    # --------------------------------------------------

    selected_models = []

    for location, group in summary_results.groupby("location"):

        # Prefer locations with at least 5 recent test years
        eligible = group[
            group["recent_test_years"] >= RECENT_YEARS
        ]

        if eligible.empty:
            eligible = group

            selection_status = (
                "Provisional - fewer than 5 recent test years"
            )
        else:
            selection_status = (
                "Selected using recent 5-year WAPE"
            )

        # Rank models by recent WAPE, then full WAPE, then MAE
        eligible = eligible.sort_values(
            by=[
                "recent_5_year_WAPE_percent",
                "full_period_WAPE_percent",
                "full_period_MAE"
            ]
        )

        best = eligible.iloc[0]

        # --------------------------------------------------
        # NAIVE TIE-BREAK RULE
        # If the selected model is within 3 percentage
        # points of Naive, prefer Naive.
        # --------------------------------------------------

        naive_row = eligible[
            eligible["model"] == "Naive"
        ]

        if (
            not naive_row.empty
            and best["model"] != "Naive"
        ):

            naive = naive_row.iloc[0]

            gap = abs(
                best["recent_5_year_WAPE_percent"]
                - naive["recent_5_year_WAPE_percent"]
            )

            if gap <= NAIVE_TIE_THRESHOLD:

                print(
                    f"Tie-break: {location} | "
                    f"{best['model']} -> Naive | "
                    f"Gap: {gap:.3f} pp"
                )

                best = naive

        selected_models.append({

            "location": location,
            "selected_model": best["model"],
            "selection_status": selection_status,

            "recent_5_year_WAPE_percent":
                best["recent_5_year_WAPE_percent"],

            "full_period_WAPE_percent":
                best["full_period_WAPE_percent"],

            "yearly_wins": best["yearly_wins"],

            "test_years": best["test_years"]
        })

    best_models = pd.DataFrame(selected_models)

    # --------------------------------------------------
    # SAVE OUTPUT FILES
    # --------------------------------------------------

    yearly_results.to_csv(
        OUTPUT / "all_states_validation_yearly.csv",
        index=False
    )

    summary_results.to_csv(
        OUTPUT / "all_states_validation_summary.csv",
        index=False
    )

    best_models.to_csv(
        OUTPUT / "best_model_by_location.csv",
        index=False
    )

    # --------------------------------------------------
    # DISPLAY RESULTS
    # --------------------------------------------------

    print("\n" + "=" * 65)
    print("MODEL SELECTION BY LOCATION")
    print("=" * 65)

    print(
        best_models.to_string(index=False)
    )

    print("\n" + "=" * 65)
    print("MODEL WIN COUNTS ACROSS LOCATIONS")
    print("=" * 65)

    print(
        best_models["selected_model"]
        .value_counts()
        .to_string()
    )

    print("\nValidation completed successfully.")

    print("\nFiles saved:")
    print("1. all_states_validation_yearly.csv")
    print("2. all_states_validation_summary.csv")
    print("3. best_model_by_location.csv")


if __name__ == "__main__":
    main()
