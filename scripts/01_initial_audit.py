
from pathlib import Path
import pandas as pd

# Locate project folders
PROJECT_DIR = Path(__file__).resolve().parent.parent

DATA_FILE = (
    PROJECT_DIR
    / "DATA"
    / "22359- Dataful"
    / "ncrb-cyber-crimes-year-state-and-crime-head-wise-number-of-cyber-crimes-committed-in-india-under-it-act-ipc-and-sll.csv"
)

REPORT_DIR = PROJECT_DIR / "reports"
REPORT_DIR.mkdir(exist_ok=True)

# Load dataset
print("Loading NCRB dataset...")

try:
    df = pd.read_csv(DATA_FILE, encoding="utf-8-sig")
except UnicodeDecodeError:
    df = pd.read_csv(DATA_FILE, encoding="cp1252")

print("\nDataset loaded successfully!")

# Basic dataset information
rows, columns = df.shape

print("\n========== DATASET OVERVIEW ==========")
print(f"Total rows: {rows}")
print(f"Total columns: {columns}")

print("\nColumn names:")
for column in df.columns:
    print(f"- {column}")

print("\nData types:")
print(df.dtypes)

# Missing values
missing = pd.DataFrame({
    "Column": df.columns,
    "Missing Values": df.isnull().sum().values,
    "Missing Percentage": (
        df.isnull().mean().values * 100
    ).round(2)
})

missing.to_csv(REPORT_DIR / "missing_values.csv", index=False)

# Column profile
profile = []

for column in df.columns:
    profile.append({
        "Column": column,
        "Data Type": str(df[column].dtype),
        "Unique Values": df[column].nunique(dropna=True),
        "Missing Values": df[column].isnull().sum()
    })

profile_df = pd.DataFrame(profile)
profile_df.to_csv(REPORT_DIR / "column_profile.csv", index=False)

# Duplicate analysis
exact_duplicates = df.duplicated().sum()

# Generate readable summary
summary = [
    "SCAMCAST - INITIAL DATA AUDIT",
    "=" * 40,
    f"Total rows: {rows}",
    f"Total columns: {columns}",
    f"Exact duplicate rows: {exact_duplicates}",
    "",
    "COLUMN INFORMATION",
    "-" * 40
]

for column in df.columns:
    summary.append(
        f"{column}: {df[column].nunique(dropna=True)} unique values"
    )

summary.extend([
    "",
    "MISSING VALUES",
    "-" * 40
])

for column in df.columns:
    summary.append(
        f"{column}: {df[column].isnull().sum()}"
    )

summary_text = "\n".join(summary)

with open(REPORT_DIR / "audit_summary.txt", "w", encoding="utf-8") as file:
    file.write(summary_text)

print("\n========== AUDIT COMPLETED ==========")
print(summary_text)

print("\nReports saved inside the reports folder.")
