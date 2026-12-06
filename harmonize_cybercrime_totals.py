import os
import numpy as np
import pandas as pd

BASE_DIR = r"C:\Users\MOKSHAGNA\Desktop\Scamcast"
DATA_DIR = os.path.join(BASE_DIR, "DATA")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")

MASTER_CSV = os.path.join(
    DATA_DIR,
    "22359- Dataful",
    "ncrb-cyber-crimes-year-state-and-crime-head-wise-number-of-cyber-crimes-committed-in-india-under-it-act-ipc-and-sll.csv",
)
XLS_2012 = os.path.join(DATA_DIR, "Cases-registered-under-Cyber-crime - 2012.xls")
XLSX_2014_15 = os.path.join(
    DATA_DIR,
    "2-Data-Analysis-on-Cyber-Crimes-under-6-Heads during 2014-2015(Crimehead).xlsx",
)
XLSX_2014_15_STATEUT = os.path.join(
    DATA_DIR,
    "1-Cases-Reported-Under-Cyber-Crimes-during-2014-2015(StateUT)_0.xlsx",
)
XLSX_A12_2024 = os.path.join(DATA_DIR, "A12 2024.xlsx")
XLSX_2024_HEADS = os.path.join(DATA_DIR, "NCRB_2024_Cyber_Crime_IT_Act_IPC_BNS.xlsx")

OUT_HISTORICAL = os.path.join(OUTPUT_DIR, "historical_cybercrime_totals_updated.csv")
OUT_HARMONIZED = os.path.join(OUTPUT_DIR, "harmonized_cybercrime_totals.csv")
OUT_REPORT = os.path.join(OUTPUT_DIR, "harmonization_validation.txt")

DEFINITION = "IT_Act_plus_IPC_excl_SLL"

STATE_MAP = {
    "A&N ISLANDS": "Andaman and Nicobar Islands",
    "ANDHRA PRADESH": "Andhra Pradesh",
    "ARUNACHAL PRADESH": "Arunachal Pradesh",
    "ASSAM": "Assam",
    "BIHAR": "Bihar",
    "CHANDIGARH": "Chandigarh",
    "CHHATTISGARH": "Chhattisgarh",
    "D&N HAVELI": "Dadra and Nagar Haveli",
    "DADRA AND NAGAR HAVELI": "Dadra and Nagar Haveli",
    "D&N HAVELI AND DAMAN & DIU": "Dadra and Nagar Haveli and Daman and Diu",
    "DADRA AND NAGAR HAVELI AND DAMAN AND DIU": "Dadra and Nagar Haveli and Daman and Diu",
    "DAMAN & DIU": "Daman and Diu",
    "DAMAN AND DIU": "Daman and Diu",
    "DELHI": "Delhi",
    "GOA": "Goa",
    "GUJARAT": "Gujarat",
    "HARYANA": "Haryana",
    "HIMACHAL PRADESH": "Himachal Pradesh",
    "JAMMU & KASHMIR": "Jammu and Kashmir",
    "JAMMU AND KASHMIR": "Jammu and Kashmir",
    "JHARKHAND": "Jharkhand",
    "KARNATAKA": "Karnataka",
    "KERALA": "Kerala",
    "LADAKH": "Ladakh",
    "LAKSHADWEEP": "Lakshadweep",
    "MADHYA PRADESH": "Madhya Pradesh",
    "MAHARASHTRA": "Maharashtra",
    "MANIPUR": "Manipur",
    "MEGHALAYA": "Meghalaya",
    "MIZORAM": "Mizoram",
    "NAGALAND": "Nagaland",
    "ODISHA": "Odisha",
    "PUDUCHERRY": "Puducherry",
    "PUNJAB": "Punjab",
    "RAJASTHAN": "Rajasthan",
    "SIKKIM": "Sikkim",
    "TAMIL NADU": "Tamil Nadu",
    "TELANGANA": "Telangana",
    "TRIPURA": "Tripura",
    "UTTAR PRADESH": "Uttar Pradesh",
    "UTTARAKHAND": "Uttarakhand",
    "WEST BENGAL": "West Bengal",
    "TOTAL (ALL-INDIA)": "All India",
    "TOTAL (ALL INDIA)": "All India",
    "TOTAL ALL INDIA": "All India",
    "ALL INDIA": "All India",
}

SKIP_STATES = {"[2]", "TOTAL (STATES)", "TOTAL (UTS)", "TOTAL STATE(S)", "TOTAL UT(S)", "TOTAL (UTs)"}


def norm_state(name):
    s = str(name).strip()
    su = s.upper()
    if su in SKIP_STATES:
        return None
    if su in STATE_MAP:
        return STATE_MAP[su]
    return s


def extract_dataful(master):
    sub = master[master["crime_category"] == "Total"].copy()
    hist_rows = []
    harm_rows = []
    check_rows = []

    # 2003-2011, 2013 (drop 2002)
    pre = sub[sub["year"].between(2003, 2013)]
    for (yr, st), g in pre.groupby(["year", "state"]):
        it_g = g[g["crime_head"] == "Offences Under IT Act"]
        it_tot_row = float(it_g[it_g["crime_type"] == "Total"]["value"].sum())
        it_det_sum = float(it_g[it_g["crime_type"] != "Total"]["value"].sum())

        ipc_g = g[g["crime_head"].str.startswith("Offences under IPC", na=False)]
        ipc_tot_row = float(ipc_g[ipc_g["crime_type"] == "Total"]["value"].sum())
        ipc_det_sum = float(ipc_g["value"].sum())  # verified rule: sum all IPC rows

        if st in ("All India", "Karnataka") and yr in (2003, 2010, 2011, 2013):
            check_rows.append(
                {
                    "source": "dataful_csv",
                    "year": int(yr),
                    "state": st,
                    "head": "IT_Act",
                    "total_row": it_tot_row,
                    "detail_sum": it_det_sum,
                    "used": it_tot_row,
                    "note": "Total row matches detail sum" if it_tot_row == it_det_sum else "Mismatch",
                }
            )
            check_rows.append(
                {
                    "source": "dataful_csv",
                    "year": int(yr),
                    "state": st,
                    "head": "IPC",
                    "total_row": ipc_tot_row,
                    "detail_sum": ipc_det_sum,
                    "used": ipc_det_sum,
                    "note": "IPC Total row unreliable pre-2016; used sum of IPC rows",
                }
            )

        total_val = int(round(it_tot_row + ipc_det_sum))
        hist_rows.append(
            {"year": int(yr), "state": st, "reported_total": total_val, "source": "dataful_csv"}
        )
        harm_rows.append(
            {
                "year": int(yr),
                "state": st,
                "it_act_total": int(round(it_tot_row)),
                "ipc_total": int(round(ipc_det_sum)),
                "harmonized_total": total_val,
                "definition": DEFINITION,
            }
        )

    # 2016-2023
    post = sub[sub["year"].between(2016, 2023)]
    for (yr, st), g in post.groupby(["year", "state"]):
        rep_tot = float(
            g[
                (g["crime_head"] == "Total Cyber Crimes (IT Act, IPC r/w IT Act, and SLL r/w IT Act)")
                & (g["crime_type"] == "Total")
            ]["value"].sum()
        )
        sll_tot = float(
            g[
                (g["crime_head"].str.startswith("Offences under SLL", na=False))
                & (g["crime_type"] == "Total")
            ]["value"].sum()
        )

        it_g = g[g["crime_head"] == "Offences Under IT Act"]
        ipc_g = g[g["crime_head"].str.startswith("Offences under IPC", na=False)]

        if yr == 2016:
            it_tot_row = float(it_g[it_g["crime_type"] == "Total"]["value"].sum())
            # Note: in 2016 Publication/... has a duplicate row equal to IT total; exclude dup for detail check
            it_det_clean = float(
                it_g[it_g["crime_type"] != "Total"]
                .groupby("crime_type")["value"]
                .min()
                .sum()
            )
            ipc_tot_row = float(ipc_g[ipc_g["crime_type"] == "Total"]["value"].sum())
            ipc_det_sum = float(ipc_g[ipc_g["crime_type"] != "Total"]["value"].sum())
            it_used = it_tot_row
            ipc_used = ipc_det_sum
            it_note = "2016 IT Total row used (Publication row contains dup total)"
            ipc_note = "2016 IPC Total row matches detail sum"
        else:
            # In 2017-2023, crime_type=='Total' is absent (=0); the section total row is mislabeled
            # as a duplicate 'Other Sections of IT Act' (for IT) or 'Other Offences (r/w  IT Act)' (for IPC).
            it_tot_row = float(it_g[it_g["crime_type"] == "Total"]["value"].sum())  # 0
            it_dups = it_g[it_g["crime_type"] == "Other Sections of IT Act"]["value"].tolist()
            it_section_total = float(max(it_dups)) if it_dups else 0.0
            it_other_leaf = float(min(it_dups)) if len(it_dups) == 2 else (float(it_dups[0]) if it_dups else 0.0)
            it_det_clean = float(
                it_g[it_g["crime_type"] != "Other Sections of IT Act"]
                .groupby("crime_type")["value"]
                .min()
                .sum()
                + it_other_leaf
            )
            it_used = it_det_clean if abs(it_det_clean - it_section_total) < 1e-6 else it_section_total
            it_note = (
                f"crime_type=='Total' is 0; mislabeled total={it_section_total:.0f}, "
                f"clean detail sum={it_det_clean:.0f}; verified IT+IPC+SLL={rep_tot:.0f}"
            )

            ipc_tot_row = float(ipc_g[ipc_g["crime_type"] == "Total"]["value"].sum())  # 0
            ipc_dups = ipc_g[ipc_g["crime_type"].str.startswith("Other Offences", na=False)]["value"].tolist()
            ipc_section_total = float(max(ipc_dups)) if ipc_dups else 0.0
            ipc_other_leaf = float(min(ipc_dups)) if len(ipc_dups) == 2 else (float(ipc_dups[0]) if ipc_dups else 0.0)
            ipc_det_clean = float(
                ipc_g[~ipc_g["crime_type"].str.startswith("Other Offences", na=False)]["value"].sum()
                + ipc_other_leaf
            )
            ipc_naive_sum = float(ipc_g["value"].sum())
            ipc_used = ipc_det_clean
            ipc_note = (
                f"crime_type=='Total' is 0; naive all-row sum={ipc_naive_sum:.0f} (2x double-count), "
                f"clean detail sum={ipc_det_clean:.0f} == section total={ipc_section_total:.0f}"
            )

        assert abs((it_used + ipc_used + sll_tot) - rep_tot) < 1e-6, (
            f"2016-2023 identity failed for {yr} {st}: {it_used}+{ipc_used}+{sll_tot} != {rep_tot}"
        )

        if st in ("All India", "Karnataka") and yr in (2016, 2017, 2019, 2023):
            check_rows.append(
                {
                    "source": "dataful_csv",
                    "year": int(yr),
                    "state": st,
                    "head": "IT_Act",
                    "total_row": it_tot_row,
                    "detail_sum": it_det_clean,
                    "used": it_used,
                    "note": it_note,
                }
            )
            check_rows.append(
                {
                    "source": "dataful_csv",
                    "year": int(yr),
                    "state": st,
                    "head": "IPC",
                    "total_row": ipc_tot_row,
                    "detail_sum": ipc_det_sum if yr == 2016 else ipc_det_clean,
                    "used": ipc_used,
                    "note": ipc_note,
                }
            )

        hist_rows.append(
            {"year": int(yr), "state": st, "reported_total": int(round(rep_tot)), "source": "dataful_csv"}
        )
        harm_rows.append(
            {
                "year": int(yr),
                "state": st,
                "it_act_total": int(round(it_used)),
                "ipc_total": int(round(ipc_used)),
                "harmonized_total": int(round(it_used + ipc_used)),
                "definition": DEFINITION,
            }
        )

    return hist_rows, harm_rows, check_rows


def extract_2012():
    d = pd.read_excel(XLS_2012, sheet_name="2012", header=None)
    # IT Act rows 6..44 (cols 2..13 details, col 14 Total)
    it_map = {}
    check_rows = []
    for r in range(6, 45):
        raw_st = d.iloc[r, 1]
        if pd.isna(raw_st):
            continue
        st = norm_state(raw_st)
        if st is None:
            continue
        det_sum = float(pd.to_numeric(d.iloc[r, 2:14], errors="coerce").fillna(0).sum())
        tot_col = float(d.iloc[r, 14])
        assert abs(det_sum - tot_col) < 1e-6, f"2012 IT mismatch for {st}: {det_sum} vs {tot_col}"
        it_map[st] = int(round(det_sum))
        if st in ("All India", "Karnataka"):
            check_rows.append(
                {
                    "source": "ncrb_2012_xls",
                    "year": 2012,
                    "state": st,
                    "head": "IT_Act",
                    "total_row": tot_col,
                    "detail_sum": det_sum,
                    "used": tot_col,
                    "note": "Exact match: col 14 Total == sum(cols 2..13)",
                }
            )

    # IPC rows 51..89 (cols 2..9 details, col 10 Total)
    ipc_map = {}
    for r in range(51, 90):
        raw_st = d.iloc[r, 1]
        if pd.isna(raw_st):
            continue
        st = norm_state(raw_st)
        if st is None:
            continue
        det_sum = float(pd.to_numeric(d.iloc[r, 2:10], errors="coerce").fillna(0).sum())
        tot_col = float(d.iloc[r, 10])
        assert abs(det_sum - tot_col) < 1e-6, f"2012 IPC mismatch for {st}: {det_sum} vs {tot_col}"
        ipc_map[st] = int(round(det_sum))
        if st in ("All India", "Karnataka"):
            check_rows.append(
                {
                    "source": "ncrb_2012_xls",
                    "year": 2012,
                    "state": st,
                    "head": "IPC",
                    "total_row": tot_col,
                    "detail_sum": det_sum,
                    "used": tot_col,
                    "note": "Exact match: col 10 Total == sum(cols 2..9)",
                }
            )

    assert set(it_map.keys()) == set(ipc_map.keys())
    hist_rows = []
    harm_rows = []
    for st in sorted(it_map.keys()):
        it_v = it_map[st]
        ipc_v = ipc_map[st]
        tot_v = it_v + ipc_v
        hist_rows.append(
            {"year": 2012, "state": st, "reported_total": tot_v, "source": "ncrb_2012_xls"}
        )
        harm_rows.append(
            {
                "year": 2012,
                "state": st,
                "it_act_total": it_v,
                "ipc_total": ipc_v,
                "harmonized_total": tot_v,
                "definition": DEFINITION,
            }
        )
    return hist_rows, harm_rows, check_rows


def extract_2014_2015():
    xl_state = pd.ExcelFile(XLSX_2014_15_STATEUT)
    hist_rows = []
    harm_rows = []
    check_rows = []

    for yr_str, yr in [("2014", 2014), ("2015", 2015)]:
        d = xl_state.parse(yr_str, header=None)
        assert str(d.iloc[2, 17]).strip() == "Total Offences under IT Act"
        assert str(d.iloc[2, 28]).strip() == "Total Offences under IPC"
        assert str(d.iloc[2, 32]).strip() == "Total SLL Offences"

        for r in range(3, len(d)):
            raw_st = d.iloc[r, 1]
            if pd.isna(raw_st) or str(raw_st).strip().startswith("Source"):
                continue
            st = norm_state(raw_st)
            if st is None:
                continue

            it_sum = float(pd.to_numeric(d.iloc[r, 2:17], errors="coerce").fillna(0).sum())
            it_tot = float(d.iloc[r, 17])
            assert abs(it_sum - it_tot) < 1e-6, f"{yr} IT mismatch for {st}: {it_sum} vs {it_tot}"

            ipc_sum = float(pd.to_numeric(d.iloc[r, 20:28], errors="coerce").fillna(0).sum())
            ipc_tot = float(d.iloc[r, 28])
            assert abs(ipc_sum - ipc_tot) < 1e-6, f"{yr} IPC mismatch for {st}: {ipc_sum} vs {ipc_tot}"

            sll_sum = float(pd.to_numeric(d.iloc[r, 29:32], errors="coerce").fillna(0).sum())
            sll_tot = float(d.iloc[r, 32])
            assert abs(sll_sum - sll_tot) < 1e-6, f"{yr} SLL mismatch for {st}: {sll_sum} vs {sll_tot}"

            if st in ("All India", "Karnataka"):
                check_rows.append(
                    {
                        "source": "ncrb_2014_15_stateut_xlsx",
                        "year": yr,
                        "state": st,
                        "head": "IT_Act",
                        "total_row": it_tot,
                        "detail_sum": it_sum,
                        "used": it_tot,
                        "note": "Exact match: col 17 Total == sum(cols 2..16)",
                    }
                )
                check_rows.append(
                    {
                        "source": "ncrb_2014_15_stateut_xlsx",
                        "year": yr,
                        "state": st,
                        "head": "IPC",
                        "total_row": ipc_tot,
                        "detail_sum": ipc_sum,
                        "used": ipc_tot,
                        "note": "Exact match: col 28 Total == sum(cols 20..27)",
                    }
                )

            rep_tot = int(round(it_tot + ipc_tot + sll_tot))
            harm_tot = int(round(it_tot + ipc_tot))
            hist_rows.append(
                {"year": yr, "state": st, "reported_total": rep_tot, "source": "ncrb_2014_15_stateut_xlsx"}
            )
            harm_rows.append(
                {
                    "year": yr,
                    "state": st,
                    "it_act_total": int(round(it_tot)),
                    "ipc_total": int(round(ipc_tot)),
                    "harmonized_total": harm_tot,
                    "definition": DEFINITION,
                }
            )

    return hist_rows, harm_rows, check_rows


def extract_2024():
    a12 = pd.read_excel(XLSX_A12_2024, sheet_name="CIIReport", header=2)
    a12.columns = [str(c).strip() for c in a12.columns]

    hist_rows = []
    harm_rows = []
    for _, row in a12.iterrows():
        if pd.isna(row["State/UT"]) or pd.isna(row["2024"]):
            continue
        st = norm_state(row["State/UT"])
        if st is None:
            continue
        val_2024 = int(round(float(row["2024"])))
        hist_rows.append(
            {"year": 2024, "state": st, "reported_total": val_2024, "source": "a12_2024_xlsx"}
        )

    # All India IT Act + IPC/BNS from NCRB_2024_Cyber_Crime_IT_Act_IPC_BNS.xlsx
    xl24 = pd.ExcelFile(XLSX_2024_HEADS)
    it24 = xl24.parse("2024_IT_Act_Only", header=None)
    it24_det_rows = it24[pd.to_numeric(it24[0], errors="coerce").notna()]
    it24_tot_rows = it24[it24[1].astype(str).str.contains("Total Offences under I.T. Act", na=False)]
    it24_det_sum = float(pd.to_numeric(it24_det_rows[2], errors="coerce").sum())
    it24_tot_val = float(it24_tot_rows[2].iloc[0])
    assert int(round(it24_det_sum)) == int(round(it24_tot_val)) == 44872

    ipc24 = xl24.parse("2024_IPC_BNS_Only", header=None)
    ipc24_det_rows = ipc24[pd.to_numeric(ipc24[0], errors="coerce").notna()]
    ipc24_tot_rows = ipc24[ipc24[1].astype(str).str.contains("Total Offences under IPC/BNS", na=False)]
    ipc24_det_sum = float(pd.to_numeric(ipc24_det_rows[2], errors="coerce").sum())
    ipc24_tot_val = float(ipc24_tot_rows[2].iloc[0])
    assert int(round(ipc24_det_sum)) == int(round(ipc24_tot_val)) == 56747

    check_rows = [
        {
            "source": "ncrb_2024_it_ipc_xlsx",
            "year": 2024,
            "state": "All India",
            "head": "IT_Act",
            "total_row": it24_tot_val,
            "detail_sum": it24_det_sum,
            "used": it24_tot_val,
            "note": "Exact match (2024_IT_Act_Only, All India only)",
        },
        {
            "source": "ncrb_2024_it_ipc_xlsx",
            "year": 2024,
            "state": "All India",
            "head": "IPC",
            "total_row": ipc24_tot_val,
            "detail_sum": ipc24_det_sum,
            "used": ipc24_tot_val,
            "note": "Exact match (2024_IPC_BNS_Only, All India only)",
        },
    ]

    for r in hist_rows:
        st = r["state"]
        if st == "All India":
            harm_rows.append(
                {
                    "year": 2024,
                    "state": "All India",
                    "it_act_total": 44872,
                    "ipc_total": 56747,
                    "harmonized_total": 44872 + 56747,
                    "definition": DEFINITION,
                }
            )
        else:
            harm_rows.append(
                {
                    "year": 2024,
                    "state": st,
                    "it_act_total": np.nan,
                    "ipc_total": np.nan,
                    "harmonized_total": np.nan,
                    "definition": DEFINITION,
                }
            )

    return hist_rows, harm_rows, check_rows


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    master = pd.read_csv(MASTER_CSV)

    h1, m1, c1 = extract_dataful(master)
    h2, m2, c2 = extract_2012()
    h3, m3, c3 = extract_2014_2015()
    h4, m4, c4 = extract_2024()

    hist_df = pd.DataFrame(h1 + h2 + h3 + h4)
    harm_df = pd.DataFrame(m1 + m2 + m3 + m4)

    hist_df = hist_df.sort_values(["state", "year"]).reset_index(drop=True)
    harm_df = harm_df.sort_values(["state", "year"]).reset_index(drop=True)

    # Nullable integer formatting on CSV write where non-NaN
    hist_df["reported_total"] = hist_df["reported_total"].astype("Int64")
    for col in ["it_act_total", "ipc_total", "harmonized_total"]:
        harm_df[col] = harm_df[col].astype("Int64")

    # Duplicate year+state check
    dup_hist = int(hist_df.duplicated(subset=["year", "state"]).sum())
    dup_harm = int(harm_df.duplicated(subset=["year", "state"]).sum())
    assert dup_hist == 0 and dup_harm == 0, f"Duplicates found: {dup_hist}, {dup_harm}"

    # Verify harmonized_total == it_act_total + ipc_total for every non-NaN row
    non_na = harm_df.dropna(subset=["it_act_total", "ipc_total", "harmonized_total"])
    assert (non_na["harmonized_total"] == non_na["it_act_total"] + non_na["ipc_total"]).all()

    hist_df.to_csv(OUT_HISTORICAL, index=False, encoding="utf-8")
    harm_df.to_csv(OUT_HARMONIZED, index=False, encoding="utf-8")

    check_df = pd.DataFrame(c1 + c2 + c3 + c4)

    # Build validation report
    lines = []
    lines.append("HARMONIZATION & DATA RECONSTRUCTION VALIDATION REPORT")
    lines.append("=" * 72)
    lines.append("")
    lines.append("1. TOTAL-ROW VS DETAIL-ROW-SUM CHECKS (BY SOURCE, SAMPLE YEARS/STATES)")
    lines.append("-" * 72)
    lines.append(check_df.to_string(index=False))
    lines.append("")

    # 2016-2024 reported_total vs harmonized_total (SLL exclusion)
    merged = pd.merge(hist_df, harm_df, on=["year", "state"], how="outer")
    sll_ai = merged[(merged["state"] == "All India") & (merged["year"].between(2016, 2024))].copy()
    sll_ai["sll_diff"] = sll_ai["reported_total"].astype(float) - sll_ai["harmonized_total"].astype(float)
    sll_ai["sll_pct"] = (sll_ai["sll_diff"] / sll_ai["reported_total"].astype(float) * 100.0).round(3)

    sll_ka = merged[(merged["state"] == "Karnataka") & (merged["year"].between(2016, 2024))].copy()
    sll_ka["sll_diff"] = sll_ka["reported_total"].astype(float) - sll_ka["harmonized_total"].astype(float)
    sll_ka["sll_pct"] = (sll_ka["sll_diff"] / sll_ka["reported_total"].astype(float) * 100.0).round(3)

    lines.append("2. REPORTED_TOTAL VS HARMONIZED_TOTAL (2016-2024) — SLL EXCLUSION IMPACT")
    lines.append("-" * 72)
    lines.append("[All India]")
    lines.append(sll_ai[["year", "reported_total", "harmonized_total", "sll_diff", "sll_pct"]].to_string(index=False))
    lines.append("")
    ai_2024_rem = 101928 - 44872 - 56747
    ai_2024_pct = ai_2024_rem / 101928 * 100.0
    lines.append(f"All India 2024 implied SLL remainder: 101928 - 44872 - 56747 = {ai_2024_rem} ({ai_2024_pct:.4f}% of reported total)")
    lines.append("")
    lines.append("[Karnataka]")
    lines.append(sll_ka[["year", "reported_total", "harmonized_total", "sll_diff", "sll_pct"]].to_string(index=False))
    lines.append("")

    # Side-by-side Karnataka and All India 2003-2024
    ka_side = merged[merged["state"] == "Karnataka"][
        ["year", "reported_total", "source", "it_act_total", "ipc_total", "harmonized_total"]
    ].sort_values("year")
    ai_side = merged[merged["state"] == "All India"][
        ["year", "reported_total", "source", "it_act_total", "ipc_total", "harmonized_total"]
    ].sort_values("year")

    lines.append("3. SIDE-BY-SIDE CONTINUITY TABLE (2003-2024)")
    lines.append("-" * 72)
    lines.append("[Karnataka]")
    lines.append(ka_side.to_string(index=False))
    lines.append("")
    lines.append("[All India]")
    lines.append(ai_side.to_string(index=False))
    lines.append("")

    # Missing values
    lines.append("4. MISSING VALUES (NaN) AND REASONS")
    lines.append("-" * 72)
    hist_na = hist_df[hist_df["reported_total"].isna()]
    harm_na = harm_df[harm_df["harmonized_total"].isna()]
    lines.append(f"historical_cybercrime_totals_updated.csv NaN rows: {len(hist_na)}")
    lines.append(f"harmonized_cybercrime_totals.csv NaN rows: {len(harm_na)}")
    lines.append("  - 2024 all 36 states/UTs (including Karnataka): A12 2024.xlsx has combined totals only; NCRB_2024_Cyber_Crime_IT_Act_IPC_BNS.xlsx has All India IT/IPC totals only.")
    lines.append("")

    lines.append("5. INTEGRITY & IDENTITY CHECKS")
    lines.append("-" * 72)
    lines.append(f"Duplicate year+state rows -> historical: {dup_hist}, harmonized: {dup_harm}")
    lines.append(f"harmonized_total == it_act_total + ipc_total verified across all {len(non_na)} non-NaN rows: PASS")
    lines.append("")
    lines.append("6. FLAGGED STATE-IDENTITY & RECONSTRUCTION AMBIGUITIES (NOT SILENTLY MERGED)")
    lines.append("-" * 72)
    lines.append("- Telangana / Andhra Pradesh: Telangana was formed in June 2014. Andhra Pradesh pre-2014 includes Telangana; Telangana appears from 2014 onward.")
    lines.append("- Jammu and Kashmir / Ladakh: Ladakh became a separate UT in Oct 2019. Pre-2019 J&K includes Ladakh; Ladakh appears from 2019/2020 onward.")
    lines.append("- Dadra & Nagar Haveli / Daman & Diu: Merged into 'Dadra and Nagar Haveli and Daman and Diu' in Jan 2020; kept separate pre-2020 and merged post-2020.")
    lines.append("- Unreconstructed figures (left NaN, not estimated): 2024 state-level IT Act vs IPC/BNS splits.")
    lines.append("- 2002 excluded from series due to suspect IPC values in Dataful CSV.")

    report_text = "\n".join(lines)
    with open(OUT_REPORT, "w", encoding="utf-8") as f:
        f.write(report_text)

    for p in (OUT_HISTORICAL, OUT_HARMONIZED, OUT_REPORT):
        assert os.path.exists(p) and os.path.getsize(p) > 0, f"Missing or empty: {p}"

    print("=== TOTAL-ROW VS DETAIL-ROW-SUM CHECKS ===")
    print(check_df.to_string(index=False))
    print("\n=== KARNATAKA (2003-2024) ===")
    print(ka_side.to_string(index=False))
    print("\n=== ALL INDIA (2003-2024) ===")
    print(ai_side.to_string(index=False))
    print(f"\nAll India 2024 implied SLL remainder: {ai_2024_rem} ({ai_2024_pct:.4f}%)")
    print(f"Files written: {OUT_HISTORICAL}, {OUT_HARMONIZED}, {OUT_REPORT}")


if __name__ == "__main__":
    main()
