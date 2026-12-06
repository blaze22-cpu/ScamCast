import json
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

DATA_DIR = r"C:\Users\MOKSHAGNA\Desktop\Scamcast\DATA"
MASTER_CSV = os.path.join(
    DATA_DIR,
    "22359- Dataful",
    "ncrb-cyber-crimes-year-state-and-crime-head-wise-number-of-cyber-crimes-committed-in-india-under-it-act-ipc-and-sll.csv",
)
KA_CLEAN_CSV = os.path.join(DATA_DIR, "processed", "karnataka_cybercrime_clean.csv")
XLSX_2024 = os.path.join(DATA_DIR, "A12 2024.xlsx")
OUTPUT_DIR = r"C:\Users\MOKSHAGNA\Desktop\Scamcast\output"

YEARS_HIST_CSV = list(range(2016, 2024))
YEARS_HIST = list(range(2016, 2025))
YEARS_BACKTEST = list(range(2020, 2025))
YEARS_FORECAST = [2025, 2026, 2027]

AGGREGATE_CRIME_TYPES = {
    "Total Cyber Crimes",
    "All Cyber Crimes",
    "Total",
    "Other Sections of IT Act",
}


def load_2024_xlsx(ka_df_2023, ai_df_2023):
    raw = pd.read_excel(XLSX_2024, sheet_name="CIIReport", header=2)
    raw.columns = [str(c).strip() for c in raw.columns]
    raw = raw[raw["State/UT"].astype(str).str.strip() != "[2]"].copy()

    state_norm = raw["State/UT"].astype(str).str.strip().str.lower()
    matched = raw[state_norm.isin(["karnataka", "total all india"])].copy()

    print("=== Matched 2024 A12.xlsx Rows ===")
    print("Headers:", list(matched.columns))
    print(matched.to_string(index=False))

    ka_row = matched[matched["State/UT"].astype(str).str.strip().str.lower() == "karnataka"].iloc[0]
    ai_row = matched[matched["State/UT"].astype(str).str.strip().str.lower() == "total all india"].iloc[0]

    # Assert exact 2024 values
    assert int(ka_row["2024"]) == 21993, f"Unexpected KA 2024: {ka_row['2024']}"
    assert float(ka_row["Rate of Total Cyber Crimes (2024)"]) == 32.2
    assert float(ka_row["Chargesheeting Rate (2024)"]) == 22.1
    assert float(ka_row["Mid-Year Projected Population (in Lakhs)"]) == 682.6

    assert int(ai_row["2024"]) == 101928, f"Unexpected AI 2024: {ai_row['2024']}"
    assert float(ai_row["Rate of Total Cyber Crimes (2024)"]) == 7.3
    assert float(ai_row["Chargesheeting Rate (2024)"]) == 31.9
    assert float(ai_row["Mid-Year Projected Population (in Lakhs)"]) == 14049.1

    # Cross-check 2023 exact match and warn if 2022 differs
    ka_2023_csv = int(round(ka_df_2023.loc[ka_df_2023["year"] == 2023, "value"].iloc[0]))
    ai_2023_csv = int(round(ai_df_2023.loc[ai_df_2023["year"] == 2023, "value"].iloc[0]))
    assert int(ka_row["2023"]) == ka_2023_csv == 21889, f"KA 2023 mismatch: {ka_row['2023']} vs {ka_2023_csv}"
    assert int(ai_row["2023"]) == ai_2023_csv == 86420, f"AI 2023 mismatch: {ai_row['2023']} vs {ai_2023_csv}"

    ka_2022_csv = int(round(ka_df_2023.loc[ka_df_2023["year"] == 2022, "value"].iloc[0]))
    ai_2022_csv = int(round(ai_df_2023.loc[ai_df_2023["year"] == 2022, "value"].iloc[0]))
    if int(ka_row["2022"]) != ka_2022_csv:
        print(f"WARNING: KA 2022 differs (xlsx={int(ka_row['2022'])}, csv={ka_2022_csv})")
    if int(ai_row["2022"]) != ai_2022_csv:
        print(f"WARNING: AI 2022 differs (xlsx={int(ai_row['2022'])}, csv={ai_2022_csv})")

    ka_stats = {
        "crime_rate_2024": float(ka_row["Rate of Total Cyber Crimes (2024)"]),
        "chargesheeting_rate_2024": float(ka_row["Chargesheeting Rate (2024)"]),
        "population_lakhs_2024": float(ka_row["Mid-Year Projected Population (in Lakhs)"]),
    }
    ai_stats = {
        "crime_rate_2024": float(ai_row["Rate of Total Cyber Crimes (2024)"]),
        "chargesheeting_rate_2024": float(ai_row["Chargesheeting Rate (2024)"]),
        "population_lakhs_2024": float(ai_row["Mid-Year Projected Population (in Lakhs)"]),
    }
    return int(ka_row["2024"]), int(ai_row["2024"]), ka_stats, ai_stats


def load_data():
    master = pd.read_csv(MASTER_CSV)
    ai_df = (
        master[
            (master["state"] == "All India")
            & (master["crime_head"] == "Total Cyber Crimes (IT Act, IPC r/w IT Act, and SLL r/w IT Act)")
            & (master["crime_type"] == "Total")
            & (master["crime_category"] == "Total")
            & (master["year"].isin(YEARS_HIST_CSV))
        ][["year", "value"]]
        .drop_duplicates(subset=["year"])
        .sort_values("year")
        .reset_index(drop=True)
    )

    ka_raw = pd.read_csv(KA_CLEAN_CSV)
    ka_df = (
        ka_raw[
            (ka_raw["record_type"] == "Annual Total")
            & (ka_raw["crime_head"] == "Total Cyber Crimes")
            & (ka_raw["crime_type"] == "All Cyber Crimes")
            & (ka_raw["crime_category"] == "Total")
            & (ka_raw["year"].isin(YEARS_HIST_CSV))
        ][["year", "value"]]
        .drop_duplicates(subset=["year"])
        .sort_values("year")
        .reset_index(drop=True)
    )

    assert list(ai_df["year"]) == YEARS_HIST_CSV, f"All India years mismatch: {list(ai_df['year'])}"
    assert list(ka_df["year"]) == YEARS_HIST_CSV, f"Karnataka years mismatch: {list(ka_df['year'])}"

    ka_2024, ai_2024, ka_stats, ai_stats = load_2024_xlsx(ka_df, ai_df)
    ka_df = pd.concat([ka_df, pd.DataFrame([{"year": 2024, "value": float(ka_2024)}])], ignore_index=True)
    ai_df = pd.concat([ai_df, pd.DataFrame([{"year": 2024, "value": float(ai_2024)}])], ignore_index=True)

    assert list(ai_df["year"]) == YEARS_HIST
    assert list(ka_df["year"]) == YEARS_HIST
    assert not ai_df["value"].isna().any(), "NaN in All India historical values"
    assert not ka_df["value"].isna().any(), "NaN in Karnataka historical values"

    # Sub-categories (2016-2023): exclude Total Cyber Crimes and aggregate/parent rows
    ka_cat = ka_raw[
        (ka_raw["record_type"] == "Category Breakdown")
        & (ka_raw["crime_category"] == "Total")
        & (ka_raw["crime_head"] != "Total Cyber Crimes")
        & (~ka_raw["crime_type"].isin(AGGREGATE_CRIME_TYPES))
        & (ka_raw["year"].isin(YEARS_HIST_CSV))
    ].copy()

    ranked_types = (
        ka_cat.groupby("crime_type")["value"]
        .sum()
        .sort_values(ascending=False)
        .index.tolist()
    )
    top5_names = ranked_types[:5]
    remaining_names = ranked_types[5:]

    pivot_all = (
        ka_cat.pivot_table(index="year", columns="crime_type", values="value", aggfunc="sum", fill_value=0.0)
        .reindex(YEARS_HIST_CSV, fill_value=0.0)
    )

    print("\nTop 5 Karnataka crime_type sub-categories (2016 vs 2023):")
    subcategories = {}
    for name in top5_names:
        v2016 = int(round(pivot_all.loc[2016, name]))
        v2023 = int(round(pivot_all.loc[2023, name]))
        print(f"  - {name}: 2016={v2016:,}, 2023={v2023:,}")
        subcategories[name] = [
            {"year": int(y), "value": int(round(pivot_all.loc[y, name]))} for y in YEARS_HIST_CSV
        ]

    others_series = []
    for y in YEARS_HIST_CSV:
        rem_sum = sum(pivot_all.loc[y, name] for name in remaining_names)
        others_series.append({"year": int(y), "value": int(round(rem_sum))})
    subcategories["Others"] = others_series

    return ai_df, ka_df, subcategories, ka_stats, ai_stats


def compute_metrics(actuals, preds):
    actuals = np.asarray(actuals, dtype=float)
    preds = np.asarray(preds, dtype=float)
    mape = float(np.mean(np.abs(actuals - preds) / actuals) * 100.0)
    mae = float(np.mean(np.abs(actuals - preds)))
    return {"mape": round(mape, 4), "mae": round(mae, 2)}


def run_backtest(ka_df, ai_df):
    years = np.array(YEARS_HIST, dtype=float)
    y_ka = ka_df["value"].to_numpy(dtype=float)
    y_ai = ai_df["value"].to_numpy(dtype=float)

    ka_preds = {"log_drift": [], "log_linear_ols": [], "shrunk_log_drift": []}
    ai_preds = {"log_drift": [], "log_linear_ols": []}
    ka_actuals = []
    ai_actuals = []

    for test_year in YEARS_BACKTEST:
        idx = YEARS_HIST.index(test_year)
        tr_years = years[:idx]
        tr_ka = y_ka[:idx]
        tr_ai = y_ai[:idx]

        g_ka = float(np.mean(np.diff(np.log(tr_ka))))
        g_ai = float(np.mean(np.diff(np.log(tr_ai))))
        g_shrunk = 0.65 * g_ka + 0.35 * g_ai

        ka_preds["log_drift"].append(float(tr_ka[-1] * np.exp(g_ka)))
        slope_ka, intercept_ka = np.polyfit(tr_years, np.log(tr_ka), 1)
        ka_preds["log_linear_ols"].append(float(np.exp(intercept_ka + slope_ka * test_year)))
        ka_preds["shrunk_log_drift"].append(float(tr_ka[-1] * np.exp(g_shrunk)))
        ka_actuals.append(float(y_ka[idx]))

        ai_preds["log_drift"].append(float(tr_ai[-1] * np.exp(g_ai)))
        slope_ai, intercept_ai = np.polyfit(tr_years, np.log(tr_ai), 1)
        ai_preds["log_linear_ols"].append(float(np.exp(intercept_ai + slope_ai * test_year)))
        ai_actuals.append(float(y_ai[idx]))

    print("\n=== Per-Year 1-Step Backtest Errors (2020–2024) ===")
    for region, actuals, preds_dict in [
        ("Karnataka", ka_actuals, ka_preds),
        ("All India", ai_actuals, ai_preds),
    ]:
        print(f"\n[{region}]")
        for m, preds in preds_dict.items():
            print(f"  Model: {m}")
            for yr, act, pr in zip(YEARS_BACKTEST, actuals, preds):
                err = pr - act
                pct = abs(err) / act * 100.0
                print(f"    {yr}: actual={act:>8,.0f} | pred={pr:>9,.1f} | err={err:>+9,.1f} | abs_pct={pct:>6.2f}%")

    validation = {
        "karnataka": {m: compute_metrics(ka_actuals, p) for m, p in ka_preds.items()},
        "all_india": {m: compute_metrics(ai_actuals, p) for m, p in ai_preds.items()},
    }
    return validation, ka_actuals, ka_preds, ai_actuals, ai_preds


def plot_validation_charts(validation, ka_actuals, ka_preds, ai_actuals, ai_preds):
    # 1. validation_metrics.png
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    ka_models = ["log_drift", "log_linear_ols", "shrunk_log_drift"]
    ka_labels = ["Log-Drift", "Log-Linear OLS", "Shrunk Log-Drift"]
    ai_models = ["log_drift", "log_linear_ols"]

    x_ka = np.arange(len(ka_models))
    x_ai = np.arange(len(ai_models))
    width = 0.36

    axes[0].bar(x_ka - width / 2, [validation["karnataka"][m]["mape"] for m in ka_models], width, label="Karnataka", color="#1f77b4")
    axes[0].bar(x_ai + width / 2, [validation["all_india"][m]["mape"] for m in ai_models], width, label="All India", color="#ff7f0e")
    axes[0].set_title("1-Step Backtest MAPE (2020–2024)")
    axes[0].set_ylabel("MAPE (%)")
    axes[0].set_xticks(x_ka)
    axes[0].set_xticklabels(ka_labels, rotation=12, ha="right")
    axes[0].legend()
    axes[0].grid(axis="y", alpha=0.3)

    axes[1].bar(x_ka - width / 2, [validation["karnataka"][m]["mae"] for m in ka_models], width, label="Karnataka", color="#1f77b4")
    axes[1].bar(x_ai + width / 2, [validation["all_india"][m]["mae"] for m in ai_models], width, label="All India", color="#ff7f0e")
    axes[1].set_title("1-Step Backtest MAE (2020–2024)")
    axes[1].set_ylabel("MAE (Cases)")
    axes[1].set_xticks(x_ka)
    axes[1].set_xticklabels(ka_labels, rotation=12, ha="right")
    axes[1].legend()
    axes[1].grid(axis="y", alpha=0.3)

    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_DIR, "validation_metrics.png"), dpi=150)
    plt.close(fig)

    # 2. expanding_origin_backtest.png
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    axes[0].plot(YEARS_BACKTEST, ka_actuals, marker="o", linewidth=2.2, color="black", label="Actual")
    axes[0].plot(YEARS_BACKTEST, ka_preds["log_drift"], marker="s", linestyle="--", label="Log-Drift")
    axes[0].plot(YEARS_BACKTEST, ka_preds["log_linear_ols"], marker="^", linestyle=":", label="Log-Linear OLS")
    axes[0].plot(YEARS_BACKTEST, ka_preds["shrunk_log_drift"], marker="D", linestyle="-.", label="Shrunk Log-Drift")
    axes[0].set_title("Karnataka: Actual vs 1-Step Predicted (2020–2024)")
    axes[0].set_xlabel("Year")
    axes[0].set_ylabel("Cyber Crime Cases")
    axes[0].set_xticks(YEARS_BACKTEST)
    axes[0].legend()
    axes[0].grid(alpha=0.3)

    axes[1].plot(YEARS_BACKTEST, ai_actuals, marker="o", linewidth=2.2, color="black", label="Actual")
    axes[1].plot(YEARS_BACKTEST, ai_preds["log_drift"], marker="s", linestyle="--", label="Log-Drift")
    axes[1].plot(YEARS_BACKTEST, ai_preds["log_linear_ols"], marker="^", linestyle=":", label="Log-Linear OLS")
    axes[1].set_title("All India: Actual vs 1-Step Predicted (2020–2024)")
    axes[1].set_xlabel("Year")
    axes[1].set_ylabel("Cyber Crime Cases")
    axes[1].set_xticks(YEARS_BACKTEST)
    axes[1].legend()
    axes[1].grid(alpha=0.3)

    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_DIR, "expanding_origin_backtest.png"), dpi=150)
    plt.close(fig)


def project_scenarios(ka_df, ai_df):
    y_ka = ka_df["value"].to_numpy(dtype=float)
    y_ai = ai_df["value"].to_numpy(dtype=float)

    dlog_ka = np.diff(np.log(y_ka))
    dlog_ai = np.diff(np.log(y_ai))

    g_ka_mean = float(np.mean(dlog_ka))
    g_ai_mean = float(np.mean(dlog_ai))

    ka_base = 0.65 * g_ka_mean + 0.35 * g_ai_mean
    ka_rates = {
        "low": 0.65 * ka_base,
        "base": ka_base,
        "high": ka_base + 0.5 * float(np.std(dlog_ka)),
        "flat": 0.0,
        "last_growth": float(dlog_ka[-1]),
    }

    ai_base = g_ai_mean
    ai_rates = {
        "low": 0.65 * ai_base,
        "base": ai_base,
        "high": ai_base + 0.5 * float(np.std(dlog_ai)),
        "flat": 0.0,
        "last_growth": float(dlog_ai[-1]),
    }

    print("\n=== Growth Rates Used (log-scale per year, 2016–2024) ===")
    print(
        f"  Karnataka -> low: {ka_rates['low']:.6f}, base: {ka_rates['base']:.6f}, "
        f"high: {ka_rates['high']:.6f}, flat: {ka_rates['flat']:.6f}, last_growth: {ka_rates['last_growth']:.6f}"
    )
    print(
        f"  All India -> low: {ai_rates['low']:.6f}, base: {ai_rates['base']:.6f}, "
        f"high: {ai_rates['high']:.6f}, flat: {ai_rates['flat']:.6f}, last_growth: {ai_rates['last_growth']:.6f}"
    )

    def build_traj(last_y, rates):
        traj = {"low": [], "base": [], "high": [], "flat": [], "last_growth": []}
        for h, yr in enumerate(YEARS_FORECAST, start=1):
            low_v = int(round(last_y * np.exp(rates["low"] * h)))
            base_v = int(round(last_y * np.exp(rates["base"] * h)))
            high_v = int(round(last_y * np.exp(rates["high"] * h)))
            assert low_v < base_v < high_v, f"Strict ordering violated for {yr}: {low_v}, {base_v}, {high_v}"
            traj["low"].append({"year": yr, "value": low_v})
            traj["base"].append({"year": yr, "value": base_v})
            traj["high"].append({"year": yr, "value": high_v})
            traj["flat"].append({"year": yr, "value": int(round(last_y))})
            traj["last_growth"].append({"year": yr, "value": int(round(last_y * np.exp(rates["last_growth"] * h)))})
        return traj

    ka_scenarios = build_traj(y_ka[-1], ka_rates)
    ai_scenarios = build_traj(y_ai[-1], ai_rates)
    return ka_scenarios, ai_scenarios


def to_series_list(df):
    return [{"year": int(r["year"]), "value": int(round(r["value"]))} for _, r in df.iterrows()]


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    ai_df, ka_df, subcategories, ka_stats, ai_stats = load_data()
    validation, ka_actuals, ka_preds, ai_actuals, ai_preds = run_backtest(ka_df, ai_df)
    plot_validation_charts(validation, ka_actuals, ka_preds, ai_actuals, ai_preds)
    ka_scenarios, ai_scenarios = project_scenarios(ka_df, ai_df)

    payload = {
        "metadata": {
            "window": "2016-2024",
            "horizon": "2025-2027",
            "subcategories_window": "2016-2023",
            "caveat": (
                "Projections are based on NCRB FIR-registered cyber crime counts over a 9-point "
                "annual sample (2016-2024) and reflect reporting/recording dynamics as well as "
                "underlying incidence; small-sample uncertainty is high. Note that 2024 Karnataka "
                "year-over-year growth was ~0.5% (21,889 to 21,993)."
            ),
            "scenario_note": "Scenario bands are illustrative assumptions around the base growth rate, not statistical intervals.",
            "subcategory_note": "sub-category counts may overlap and need not sum to the total",
        },
        "validation": validation,
        "karnataka": {
            "historical": to_series_list(ka_df),
            **ka_stats,
            "scenarios": ka_scenarios,
            "subcategories": subcategories,
        },
        "all_india": {
            "historical": to_series_list(ai_df),
            **ai_stats,
            "scenarios": ai_scenarios,
        },
    }

    json_path = os.path.join(OUTPUT_DIR, "forecasts.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    print("\n=== Expanding-Origin Validation Summary (2020–2024) ===")
    for region, models in validation.items():
        print(f"\n[{region}]")
        for m, scores in models.items():
            print(f"  {m:<18} MAPE: {scores['mape']:>7.2f}% | MAE: {scores['mae']:>10.2f}")

    print("\n=== 2025–2027 Scenario Projections ===")
    for region, data in [("Karnataka", ka_scenarios), ("All India", ai_scenarios)]:
        print(f"\n[{region}]")
        for i, yr in enumerate(YEARS_FORECAST):
            lo = data["low"][i]["value"]
            ba = data["base"][i]["value"]
            hi = data["high"][i]["value"]
            fl = data["flat"][i]["value"]
            lg = data["last_growth"][i]["value"]
            print(f"  {yr}: Low={lo:,} | Base={ba:,} | High={hi:,} | Flat={fl:,} | LastGrowth={lg:,}")

    for fname in ["forecasts.json", "validation_metrics.png", "expanding_origin_backtest.png"]:
        fpath = os.path.join(OUTPUT_DIR, fname)
        assert os.path.exists(fpath) and os.path.getsize(fpath) > 0, f"Missing or empty: {fpath}"

    with open(json_path, "r", encoding="utf-8") as f:
        reloaded = json.load(f)

    assert len(reloaded["karnataka"]["historical"]) == 9
    assert len(reloaded["all_india"]["historical"]) == 9
    assert len(reloaded["karnataka"]["subcategories"]) == 6
    for sc in ["low", "base", "high", "flat", "last_growth"]:
        assert len(reloaded["karnataka"]["scenarios"][sc]) == 3
        assert len(reloaded["all_india"]["scenarios"][sc]) == 3

    for i in range(3):
        assert (
            reloaded["karnataka"]["scenarios"]["low"][i]["value"]
            < reloaded["karnataka"]["scenarios"]["base"][i]["value"]
            < reloaded["karnataka"]["scenarios"]["high"][i]["value"]
        )
        assert (
            reloaded["all_india"]["scenarios"]["low"][i]["value"]
            < reloaded["all_india"]["scenarios"]["base"][i]["value"]
            < reloaded["all_india"]["scenarios"]["high"][i]["value"]
        )

    print("\nAll verification checks passed.")


if __name__ == "__main__":
    main()
