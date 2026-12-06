
from pathlib import Path
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent

DATA_FILE = (
    PROJECT_DIR / "DATA" / "22359- Dataful"
    / "ncrb-cyber-crimes-year-state-and-crime-head-wise-number-of-cyber-crimes-committed-in-india-under-it-act-ipc-and-sll.csv"
)

REPORT_DIR = PROJECT_DIR / "reports"
REPORT_DIR.mkdir(exist_ok=True)

df = pd.read_csv(DATA_FILE, encoding="utf-8-sig")

# Columns that define a classification record
key_columns = [
    "year",
    "state",
    "crime_head",
    "crime_type",
    "crime_category"
]

# Find repeated classification combinations
repeated = df[
    df.duplicated(subset=key_columns, keep=False)
].sort_values(key_columns)

print("========== REPEATED CLASSIFICATION GROUPS ==========")

if repeated.empty:
    print("No repeated classification combinations found.")
else:
    print(f"Repeated records found: {len(repeated)}")

    repeated.to_csv(
        REPORT_DIR / "repeated_classification_records.csv",
        index=False
    )

    group_summary = (
        repeated.groupby(key_columns, dropna=False)
        .agg(
            record_count=("value", "size"),
            values=("value", lambda x: list(x))
        )
        .reset_index()
    )

    group_summary.to_csv(
        REPORT_DIR / "repeated_classification_summary.csv",
        index=False
    )

    print("\nFirst 20 repeated groups:")
    print(group_summary.head(20).to_string(index=False))


# Check records labelled Total
print("\n========== TOTAL LABEL COUNTS ==========")

for column in ["crime_head", "crime_type", "crime_category"]:
    count = df[column].astype(str).str.strip().str.lower().eq("total").sum()
    print(f"{column}: {count}")


# Check whether repeated records have different values
if not repeated.empty:
    print("\n========== REPEATED GROUP VALUE CHECK ==========")

    for _, group in repeated.groupby(key_columns, dropna=False):
        if group["value"].nunique(dropna=False) > 1:
            print("\n", group[key_columns + ["value"]].to_string(index=False))
            break

print("\nAnalysis completed. Check the reports folder.")
