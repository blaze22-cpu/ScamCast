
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

# 1. Examine unique classification labels
for column in ["crime_head", "crime_type", "crime_category"]:
    print(f"\n========== {column.upper()} ==========")

    values = sorted(df[column].dropna().unique())

    for value in values:
        print(value)

    print(f"\nTotal unique labels: {len(values)}")


# 2. Examine the classification hierarchy
hierarchy = (
    df.groupby(
        ["crime_head", "crime_type", "crime_category"],
        dropna=False
    )
    .size()
    .reset_index(name="record_count")
)

hierarchy.to_csv(
    REPORT_DIR / "classification_hierarchy.csv",
    index=False
)


# 3. Identify records containing the word Total
total_records = df[
    df["crime_head"].str.contains("total", case=False, na=False)
    | df["crime_type"].str.contains("total", case=False, na=False)
    | df["crime_category"].str.contains("total", case=False, na=False)
]

total_records.to_csv(
    REPORT_DIR / "total_records.csv",
    index=False
)


# 4. Check missing years
all_years = sorted(df["year"].unique())

print("\n========== AVAILABLE YEARS ==========")
print(all_years)

print("\n========== STATE COUNT PER YEAR ==========")

state_counts = (
    df.groupby("year")["state"]
    .nunique()
    .reset_index(name="state_count")
)

print(state_counts.to_string(index=False))

state_counts.to_csv(
    REPORT_DIR / "state_count_per_year.csv",
    index=False
)


# 5. Check missing values in the actual crime counts
missing_values = df[df["value"].isna()]

missing_values.to_csv(
    REPORT_DIR / "records_with_missing_values.csv",
    index=False
)

print("\n========== MISSING VALUE RECORDS ==========")
print(f"Records with missing values: {len(missing_values)}")

print("\nClassification analysis completed.")
print("Check the reports folder for generated files.")
