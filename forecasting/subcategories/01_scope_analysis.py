
from pathlib import Path
import pandas as pd

# Project paths
BASE_DIR = Path(__file__).resolve().parents[2]

DATA_FILE = BASE_DIR / "DATA" / "MAIN DATASET" / "historical_cybercrime_totals_updated.csv"
MODEL_FILE = BASE_DIR / "output" / "best_model_by_location.csv"
OUTPUT_DIR = BASE_DIR / "output" / "subcategories"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

print("\nSCAMCAST - SUBCATEGORY VOLUME ANALYSIS")
print("=" * 55)

# Load datasets
data = pd.read_csv(DATA_FILE)
model_locations = pd.read_csv(MODEL_FILE)

# Validate required columns
required_data = {"year", "state", "reported_total"}
required_models = {"location"}

if not required_data.issubset(data.columns):
    raise ValueError(f"Missing columns in main dataset: {required_data - set(data.columns)}")

if not required_models.issubset(model_locations.columns):
    raise ValueError(f"Missing columns in model selection file: {required_models - set(model_locations.columns)}")

# Select the same 37 locations used in overall forecasting
locations = model_locations["location"].dropna().unique()

# Filter data to 2016-2023
data["year"] = pd.to_numeric(data["year"], errors="coerce")
data["reported_total"] = pd.to_numeric(data["reported_total"], errors="coerce")

period_data = data[
    (data["year"] >= 2016) &
    (data["year"] <= 2023) &
    (data["state"].isin(locations))
]

# Calculate total reported cases per location
volume = (
    period_data.groupby("state")["reported_total"]
    .sum()
    .reindex(locations, fill_value=0)
    .reset_index()
)

volume.columns = ["location", "total_2016_2023"]
volume = volume.sort_values(
    "total_2016_2023", ascending=False
).reset_index(drop=True)

# Display results
print(f"\nLocations examined: {len(volume)}")
print("\n2016-2023 reported cybercrime totals:\n")
print(volume.to_string(index=False))

# Save distribution for threshold selection
output_file = OUTPUT_DIR / "subcategory_volume_distribution.csv"
volume.to_csv(output_file, index=False)

print("\n" + "=" * 55)
print("VOLUME ANALYSIS COMPLETED")
print(f"Saved: {output_file}")
print("\nNo locations have been included or excluded yet.")
print("We will decide the threshold after inspecting these results.")
