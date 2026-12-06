
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent

FILES = [
    "output/forecasts.json",
    "output/forecasts.csv",
    "output/best_model_by_location.csv",
    "output/historical_cybercrime_totals_updated.csv",
    "output/subcategories/subcategory_forecasts.csv",
    "output/subcategories/subcategory_model_metrics.csv",
]


def inspect_json(path):
    print(f"\n{'=' * 75}")
    print(f"FILE: {path.name}")
    print("=" * 75)

    with path.open("r", encoding="utf-8-sig") as f:
        data = json.load(f)

    print("Top-level type:", type(data).__name__)

    if isinstance(data, dict):
        print("Top-level keys:", list(data.keys()))

        for key, value in data.items():
            print(f"\nKey: {key}")
            print("Value type:", type(value).__name__)

            if isinstance(value, list):
                print("Number of items:", len(value))
                if value:
                    print("First item:", value[0])

            elif isinstance(value, dict):
                print("Nested keys:", list(value.keys()))
                print("Sample:", dict(list(value.items())[:3]))

            else:
                print("Value:", value)

    elif isinstance(data, list):
        print("Number of items:", len(data))
        if data:
            print("First item:", data[0])


def inspect_csv(path):
    print(f"\n{'=' * 75}")
    print(f"FILE: {path.name}")
    print("=" * 75)

    df = pd.read_csv(path)

    print("Rows:", len(df))
    print("Columns:", len(df.columns))
    print("\nColumn names:")
    print(list(df.columns))

    print("\nData types:")
    print(df.dtypes.to_string())

    print("\nMissing values:")
    print(df.isnull().sum().to_string())

    print("\nFirst 2 rows:")
    print(df.head(2).to_string(index=False))


for filename in FILES:
    path = ROOT / filename

    if not path.exists():
        print(f"\nMISSING FILE: {filename}")
        continue

    try:
        if path.suffix.lower() == ".json":
            inspect_json(path)
        else:
            inspect_csv(path)

    except Exception as error:
        print(f"\nERROR inspecting {filename}: {error}")

print("\n\nINSPECTION COMPLETE. No source files were modified.")
