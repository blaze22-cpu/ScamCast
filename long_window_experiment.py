import json
import os
import numpy as np
import pandas as pd

DATA_DIR = r"C:\Users\MOKSHAGNA\Desktop\Scamcast\DATA"
MASTER_CSV = os.path.join(
    DATA_DIR,
    "22359- Dataful",
    "ncrb-cyber-crimes-year-state-and-crime-head-wise-number-of-cyber-crimes-committed-in-india-under-it-act-ipc-and-sll.csv",
)
XLSX_2024 = os.path.join(DATA_DIR, "A12 2024.xlsx")
OUTPUT_JSON = r"C:\Users\MOKSHAGNA\Desktop\Scamcast\output\long_window_validation.json"


def load_2024_totals():
    raw = pd.read_excel(XLSX_2024, sheet_name="CIIReport", header=2)
    raw.columns = [str(c).strip() for c in raw.columns]
    raw = raw[raw["State/UT"].astype(str).str.strip() != "[2]"].copy()
    state_norm = raw["State/UT"].astype(str).str.strip().str.lower()
    ka_2024 = int(raw.loc[state_norm == "karnataka", "2024"].iloc[0])
    ai_2024 = int(raw.loc[state_norm == "total all india", "2024"].iloc[0])
    assert ka_2024 == 21993 and ai_2024 == 101928
    return {"Karnataka": ka_2024, "All India": ai_2024}


def build_series(master_df, totals_2024, state_name):
    df = master_df[(master_df["state"] == state_name) & (master_df["crime_category"] == "Total")].copy()

    # 2002-2013: IT Act (crime_type == "Total") + IPC (sum of all rows starting with "Offences under IPC")
    pre = df[df["year"].between(2002, 2013)]
    it_act = (
        pre[(pre["crime_head"] == "Offences Under IT Act") & (pre["crime_type"] == "Total")]
        .groupby("year")["value"]
        .sum()
    )
    ipc = (
        pre[pre["crime_head"].str.startswith("Offences under IPC", na=False)]
        .groupby("year")["value"]
        .sum()
    )
    pre_years = sorted(set(it_act.index).union(set(ipc.index)))
    rows = []
    for yr in pre_years:
        if yr == 2002:
            # Drop 2002 from the experiment (suspect IPC value)
            continue
        it_v = float(it_act.get(yr, 0.0))
        ipc_v = float(ipc.get(yr, 0.0))
        rows.append(
            {
                "year": int(yr),
                "value": int(round(it_v + ipc_v)),
                "it_act": int(round(it_v)),
                "ipc": int(round(ipc_v)),
                "definition": "pre2016",
            }
        )

    # 2016-2023: Total Cyber Crimes
    post = df[
        (df["year"].between(2016, 2023))
        & (df["crime_head"] == "Total Cyber Crimes (IT Act, IPC r/w IT Act, and SLL r/w IT Act)")
        & (df["crime_type"] == "Total")
    ].sort_values("year")
    for _, r in post.iterrows():
        rows.append(
            {
                "year": int(r["year"]),
                "value": int(round(r["value"])),
                "it_act": None,
                "ipc": None,
                "definition": "post2016",
            }
        )

    # 2024 from A12 2024.xlsx
    rows.append(
        {
            "year": 2024,
            "value": int(totals_2024[state_name]),
            "it_act": None,
            "ipc": None,
            "definition": "post2016",
        }
    )

    series_df = pd.DataFrame(rows).sort_values("year").reset_index(drop=True)
    for missing_yr in [2002, 2012, 2014, 2015]:
        assert missing_yr not in set(series_df["year"]), f"Unexpected year {missing_yr}"
    return series_df


def consecutive_annual_log_rates(years, values):
    years = np.asarray(years, dtype=float)
    values = np.asarray(values, dtype=float)
    rates = []
    for i in range(1, len(years)):
        dt = years[i] - years[i - 1]
        rates.append((np.log(values[i]) - np.log(values[i - 1])) / dt)
    return np.asarray(rates, dtype=float)


def compute_metrics(actuals, preds):
    actuals = np.asarray(actuals, dtype=float)
    preds = np.asarray(preds, dtype=float)
    return {
        "n": int(len(actuals)),
        "mape": round(float(np.mean(np.abs(actuals - preds) / actuals) * 100.0), 4),
        "mae": round(float(np.mean(np.abs(actuals - preds))), 2),
    }


def evaluate_series(series_df):
    years = series_df["year"].to_numpy(dtype=int)
    vals = series_df["value"].to_numpy(dtype=float)

    model_names = [
        "drift_2016window",
        "drift_long",
        "drift_long_post2016",
        "drift_recent3",
        "drift_blend",
    ]

    # Collect per-year predictions for all target years >= 2010 where available
    per_year_2020_2024 = {m: [] for m in model_names}
    per_year_from_2010 = {m: [] for m in model_names}

    for idx, target_year in enumerate(years):
        if target_year < 2010:
            continue
        tr_years = years[:idx]
        tr_vals = vals[:idx]
        last_yr = int(tr_years[-1])
        last_val = float(tr_vals[-1])
        dt = float(target_year - last_yr)
        actual = float(vals[idx])

        rates_all = consecutive_annual_log_rates(tr_years, tr_vals)
        g_long = float(np.mean(rates_all))
        g_recent3 = float(np.mean(rates_all[-3:]))
        g_blend = 0.5 * g_long + 0.5 * g_recent3

        post_mask = tr_years >= 2016
        g_post2016 = None
        if np.sum(post_mask) >= 2:
            rates_post = consecutive_annual_log_rates(tr_years[post_mask], tr_vals[post_mask])
            g_post2016 = float(np.mean(rates_post))

        preds_for_yr = {
            "drift_2016window": (last_val * np.exp(g_post2016 * dt)) if g_post2016 is not None else None,
            "drift_long": last_val * np.exp(g_long * dt),
            "drift_long_post2016": (last_val * np.exp(g_post2016 * dt)) if g_post2016 is not None else None,
            "drift_recent3": last_val * np.exp(g_recent3 * dt),
            "drift_blend": last_val * np.exp(g_blend * dt),
        }

        for m, pred in preds_for_yr.items():
            if pred is None:
                continue
            err = pred - actual
            rec = {
                "year": int(target_year),
                "last_train_year": last_yr,
                "horizon_years": int(dt),
                "actual": int(round(actual)),
                "predicted": round(float(pred), 2),
                "error": round(float(err), 2),
                "abs_pct_error": round(float(abs(err) / actual * 100.0), 4),
            }
            per_year_from_2010[m].append(rec)
            if target_year >= 2020:
                per_year_2020_2024[m].append(rec)

    metrics_2020_2024 = {
        m: compute_metrics(
            [r["actual"] for r in per_year_2020_2024[m]],
            [r["predicted"] for r in per_year_2020_2024[m]],
        )
        for m in model_names
    }
    metrics_from_2010 = {
        m: compute_metrics(
            [r["actual"] for r in per_year_from_2010[m]],
            [r["predicted"] for r in per_year_from_2010[m]],
        )
        for m in model_names
    }

    return {
        "metrics_2020_2024": metrics_2020_2024,
        "metrics_from_2010": metrics_from_2010,
        "per_year_errors_2020_2024": per_year_2020_2024,
        "per_year_errors_from_2010": per_year_from_2010,
    }


def main():
    master = pd.read_csv(MASTER_CSV)
    totals_2024 = load_2024_totals()

    ka_series = build_series(master, totals_2024, "Karnataka")
    ai_series = build_series(master, totals_2024, "All India")

    print("=== Constructed Long-Window Series (2003-2024, 2002 dropped; 2012, 2014, 2015 missing) ===")
    for name, df in [("Karnataka", ka_series), ("All India", ai_series)]:
        print(f"\n[{name}]")
        print(df[["year", "value", "definition", "it_act", "ipc"]].to_string(index=False))
        v2013 = int(df.loc[df["year"] == 2013, "value"].iloc[0])
        v2016 = int(df.loc[df["year"] == 2016, "value"].iloc[0])
        pct = (v2016 - v2013) / v2013 * 100.0
        ann_log = (np.log(v2016) - np.log(v2013)) / 3.0
        print(f"  2013 -> 2016 definition shift: {v2013:,} -> {v2016:,} ({v2016 - v2013:+,}, {pct:+.2f}%, annualized log-rate={ann_log:.4f})")

    ka_res = evaluate_series(ka_series)
    ai_res = evaluate_series(ai_series)

    print("\n=== Validation Summary: Target Window 2020-2024 (Common 5-Year Comparison) ===")
    for region, res in [("Karnataka", ka_res), ("All India", ai_res)]:
        print(f"\n[{region}]")
        for m, sc in res["metrics_2020_2024"].items():
            print(f"  {m:<22} n={sc['n']} | MAPE: {sc['mape']:>7.2f}% | MAE: {sc['mae']:>10.2f}")

    print("\n=== Validation Summary: All Available Origins From 2010 (2010-2024) ===")
    for region, res in [("Karnataka", ka_res), ("All India", ai_res)]:
        print(f"\n[{region}]")
        for m, sc in res["metrics_from_2010"].items():
            print(f"  {m:<22} n={sc['n']:>2} | MAPE: {sc['mape']:>7.2f}% | MAE: {sc['mae']:>10.2f}")

    print("\n=== Per-Year 1-Step Errors (2020-2024) ===")
    for region, res in [("Karnataka", ka_res), ("All India", ai_res)]:
        print(f"\n[{region}]")
        for m, recs in res["per_year_errors_2020_2024"].items():
            print(f"  Model: {m}")
            for r in recs:
                print(
                    f"    {r['year']}: actual={r['actual']:>8,} | pred={r['predicted']:>10,.2f} "
                    f"| err={r['error']:>+10,.2f} | abs_pct={r['abs_pct_error']:>6.2f}%"
                )

    payload = {
        "metadata": {
            "description": "Long-window (2003-2024) vs post-2016 expanding-origin validation experiment",
            "dropped_years": [2002],
            "missing_years": [2012, 2014, 2015],
            "definition_boundary": "pre2016 (2003-2013 IT Act + IPC sum) vs post2016 (2016-2024 Total Cyber Crimes incl. SLL)",
        },
        "series": {
            "karnataka": ka_series.replace({np.nan: None}).to_dict(orient="records"),
            "all_india": ai_series.replace({np.nan: None}).to_dict(orient="records"),
        },
        "validation": {
            "karnataka": ka_res,
            "all_india": ai_res,
        },
    }

    os.makedirs(os.path.dirname(OUTPUT_JSON), exist_ok=True)
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    assert os.path.exists(OUTPUT_JSON) and os.path.getsize(OUTPUT_JSON) > 0
    with open(OUTPUT_JSON, "r", encoding="utf-8") as f:
        reloaded = json.load(f)
    assert len(reloaded["series"]["karnataka"]) == 19
    assert len(reloaded["series"]["all_india"]) == 19
    print(f"\nSaved and verified {OUTPUT_JSON}")


if __name__ == "__main__":
    main()
