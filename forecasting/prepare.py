"""Prepare historical cybercrime totals for later forecasting.

Expected source: DATA/MAIN DATASET/historical_cybercrime_totals_updated.csv
The source file is read only. No missing observations are filled or invented.

Run this file directly to perform lightweight checks for All India and
Karnataka. You may also import ``load_data`` and ``prepare_series`` from it.
"""

from __future__ import annotations

import argparse
import re
import warnings
from pathlib import Path
from typing import Iterable

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CSV = PROJECT_ROOT / "DATA" / "MAIN DATASET" / "historical_cybercrime_totals_updated.csv"

# Column names vary between harmonized releases; aliases are deliberately
# explicit so an unexpected schema fails with a useful message.
ALIASES = {
    "year": ("year", "calendar_year", "reporting_year", "financial_year"),
    "location": ("state_ut", "state/ut", "state", "state_name", "location", "region"),
    "total": ("reported_total", "total", "total_cases", "cases", "total_cyber_crimes", "cybercrime_total"),
}


def _normalized(value: object) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(value).strip().lower())


def _find_column(columns: Iterable[object], field: str) -> object:
    normalized = {_normalized(col): col for col in columns}
    for alias in ALIASES[field]:
        if _normalized(alias) in normalized:
            return normalized[_normalized(alias)]
    raise ValueError(
        f"Could not identify the {field!r} column. Available columns: "
        f"{list(columns)}. Expected one of: {', '.join(ALIASES[field])}."
    )


def _year_value(value: object) -> int | None:
    """Parse a 4-digit year, including labels such as '2019-20'."""
    if pd.isna(value):
        return None
    match = re.search(r"(?:19|20)\d{2}", str(value))
    return int(match.group(0)) if match else None


def load_data(csv_path: str | Path = DEFAULT_CSV) -> pd.DataFrame:
    """Read CSV and normalize its three required fields without altering source."""
    path = Path(csv_path)
    if not path.is_file():
        raise FileNotFoundError(f"Primary CSV not found: {path}")
    raw = pd.read_csv(path)
    year_col = _find_column(raw.columns, "year")
    location_col = _find_column(raw.columns, "location")
    total_col = _find_column(raw.columns, "total")
    data = pd.DataFrame({
        "year": raw[year_col].map(_year_value),
        "location": raw[location_col].astype("string").str.strip(),
        "reported_total": pd.to_numeric(raw[total_col], errors="coerce"),
    })
    invalid_year = data["year"].isna()
    if invalid_year.any():
        warnings.warn(f"Ignoring {int(invalid_year.sum())} row(s) with unparseable years.", stacklevel=2)
    data = data.loc[~invalid_year].copy()
    data["year"] = data["year"].astype("int64")
    missing_location = data["location"].isna() | data["location"].eq("")
    if missing_location.any():
        warnings.warn(f"Ignoring {int(missing_location.sum())} row(s) with missing locations.", stacklevel=2)
    return data.loc[~missing_location].reset_index(drop=True)


def _location_mask(locations: pd.Series, requested: str) -> pd.Series:
    key = _normalized(requested)
    values = locations.map(_normalized)
    aliases = {"allindia": {"allindia", "india"}, "india": {"allindia", "india"}}
    return values.isin(aliases.get(key, {key}))


def prepare_series(data: pd.DataFrame, location: str = "All India") -> pd.DataFrame:
    """Return sorted year/reported_total observations for one exact location.

    Duplicate year rows are reported as an error rather than silently summed,
    since their meaning depends on the source schema. Missing totals remain NA.
    """
    required = {"year", "location", "reported_total"}
    missing_columns = required.difference(data.columns)
    if missing_columns:
        raise ValueError(f"Input data is missing normalized columns: {sorted(missing_columns)}")
    selected = data.loc[_location_mask(data["location"].astype("string"), location), ["year", "reported_total"]].copy()
    if selected.empty:
        raise ValueError(f"No rows found for {location!r}. Check the location name in the CSV.")
    selected["year"] = pd.to_numeric(selected["year"], errors="coerce")
    selected["reported_total"] = pd.to_numeric(selected["reported_total"], errors="coerce")
    selected = selected.dropna(subset=["year"])
    selected["year"] = selected["year"].astype("int64")
    selected = selected.sort_values("year").reset_index(drop=True)
    duplicates = selected.loc[selected["year"].duplicated(keep=False), "year"].unique()
    if len(duplicates):
        raise ValueError(f"Multiple rows for {location!r} in year(s) {sorted(duplicates.tolist())}; resolve using source documentation.")
    years = selected["year"].tolist()
    missing_years = sorted(set(range(years[0], years[-1] + 1)).difference(years))
    missing_values = selected.loc[selected["reported_total"].isna(), "year"].tolist()
    if missing_years:
        warnings.warn(f"{location}: missing year(s): {missing_years}. They are not filled.", stacklevel=2)
    if missing_values:
        warnings.warn(f"{location}: missing reported_total for year(s): {missing_values}. Values are not filled.", stacklevel=2)
    if len(selected) < 3:
        warnings.warn(f"{location}: only {len(selected)} usable year(s); this may be insufficient for forecasting.", stacklevel=2)
    return selected


def prepare_location(location: str, csv_path: str | Path = DEFAULT_CSV) -> pd.DataFrame:
    """Convenience function: load the primary CSV and prepare one location."""
    return prepare_series(load_data(csv_path), location)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV, help="Optional path to the primary historical totals CSV.")
    args = parser.parse_args()
    data = load_data(args.csv)
    print(f"Loaded {len(data)} valid row(s) from {args.csv}")
    for location in ("All India", "Karnataka"):
        try:
            result = prepare_series(data, location)
            print(f"\n{location}: {len(result)} row(s), years {result['year'].min()}–{result['year'].max()}")
            print(result.to_string(index=False))
        except ValueError as exc:
            warnings.warn(f"Check for {location} could not run: {exc}", stacklevel=1)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
