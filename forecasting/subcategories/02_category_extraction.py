
import os
import pandas as pd


# --------------------------------------------------
# PATHS AND SETTINGS
# --------------------------------------------------

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

SOURCE_FILE = os.path.join(
    BASE_DIR,
    "DATA",
    "22359- Dataful",
    "ncrb-cyber-crimes-year-state-and-crime-head-wise-number-of-cyber-crimes-committed-in-india-under-it-act-ipc-and-sll.csv"
)

VOLUME_FILE = os.path.join(
    BASE_DIR,
    "output",
    "subcategories",
    "subcategory_volume_distribution.csv"
)

OUTPUT_FILE = os.path.join(
    BASE_DIR,
    "output",
    "subcategories",
    "subcategory_extraction_all_locations.csv"
)

VOLUME_THRESHOLD = 5000
YEARS = list(range(2016, 2024))


# --------------------------------------------------
# CURATED SPECIFIC CATEGORIES
# --------------------------------------------------

CURATED_CATEGORIES = {
    "Fraud (Sec.420 r/w Sec.465, 468-471 IPC)": [
        "OTP Frauds",
        "Online Banking Fraud",
        "ATMs",
        "Debit Card/Credit Card"
    ],

    "Computer Related Offences": [
        "Identity Theft (Sec.66C)",
        "Cheating by personation by using computer resource (Sec.66D)",
        "Computer Related Offences (Sec.66)-Ransomware",
        "Computer Related Offences (Sec.66)-Offences other than Ransomware",
        "Dishonestly receiving stolen computer resource or communication device (Sec.66B)",
        "Violation of Privacy (Sec.66E)"
    ],

    "Offences related to publication/transmission of obscene or sexually explicit material": [
        "Breach of Confidentiality/Privacy (Section 72) & Disclosure of Information in Breach of Lawful Contract (Section 72A)",
        "Other Sections 67 IT Act",
        "Preservation and retention of information by intermediaries (Sec.67C)",
        "Publishing or transmitting obscene material in Electronic Form",
        "Publishing or transmitting of material containing Sexually explicit act in electronic form (Sec.67A)",
        "Publishing or transmitting of material depicting children in Sexually explicit act in electronic form (Sec.67B)"
    ]
}


# --------------------------------------------------
# TEXT NORMALIZATION
# --------------------------------------------------

def clean_text(value):
    if pd.isna(value):
        return value

    return " ".join(str(value).split()).strip()


# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

print("Loading datasets...")

df = pd.read_csv(SOURCE_FILE)
volume_df = pd.read_csv(VOLUME_FILE)

# Normalize text columns
text_columns = [
    "state",
    "crime_head",
    "crime_type",
    "crime_category"
]

for column in text_columns:
    df[column] = df[column].apply(clean_text)

volume_df["location"] = volume_df["location"].apply(clean_text)


# --------------------------------------------------
# IDENTIFY ELIGIBLE LOCATIONS
# --------------------------------------------------

eligible_locations = volume_df.loc[
    volume_df["total_2016_2023"] >= VOLUME_THRESHOLD,
    "location"
].dropna().unique().tolist()

print("\nEligible locations:", len(eligible_locations))
print(eligible_locations)


# --------------------------------------------------
# FILTER SOURCE DATA
# --------------------------------------------------

df = df[
    (df["year"].isin(YEARS)) &
    (df["state"].isin(eligible_locations))
].copy()

# Exclude the overall aggregate crime head
df = df[
    df["crime_head"] !=
    "Total Cyber Crimes (IT Act, IPC r/w IT Act, and SLL r/w IT Act)"
].copy()

# Exclude parent crime-type totals
df = df[df["crime_type"] != "Total"].copy()


# --------------------------------------------------
# KEEP ONLY CURATED CATEGORIES
# --------------------------------------------------

category_rows = []

for parent_crime_type, categories in CURATED_CATEGORIES.items():

    selected = df[
        (df["crime_type"] == parent_crime_type) &
        (df["crime_category"].isin(categories))
    ].copy()

    category_rows.append(selected)

filtered_df = pd.concat(category_rows, ignore_index=True)

# The selected categories are specific child categories,
# so parent-level "Total" rows are not included.


# --------------------------------------------------
# HANDLE REPEATED RECORDS
# --------------------------------------------------

# Repeated keys are summed as a pragmatic aggregation rule.
# This does not establish that the source records are
# officially intended to be summed.

group_columns = [
    "state",
    "year",
    "crime_type",
    "crime_category"
]

aggregated_df = (
    filtered_df
    .groupby(group_columns, as_index=False)["value"]
    .sum()
)


# --------------------------------------------------
# PIVOT INTO YEAR-WISE FORMAT
# --------------------------------------------------

pivot = aggregated_df.pivot_table(
    index=["state", "crime_type", "crime_category"],
    columns="year",
    values="value",
    aggfunc="sum",
    dropna=True
)

# Restore all requested year columns, including missing years
pivot = pivot.reindex(columns=YEARS)

pivot = pivot.reset_index()

pivot.columns = [
    str(column) if isinstance(column, int) else column
    for column in pivot.columns
]

pivot = pivot.rename(columns={
    "state": "location",
    "crime_type": "parent_crime_type",
    "crime_category": "category"
})


# --------------------------------------------------
# REMOVE COMPLETELY EMPTY LOCATION-CATEGORY ROWS
# --------------------------------------------------

year_columns = [str(year) for year in YEARS]

before = len(pivot)

pivot = pivot.dropna(
    subset=year_columns,
    how="all"
)

removed_rows = before - len(pivot)

print("\nEmpty category rows removed:", removed_rows)


# --------------------------------------------------
# SORT AND EXPORT
# --------------------------------------------------

pivot = pivot.sort_values(
    by=["location", "parent_crime_type", "category"]
).reset_index(drop=True)

os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)

pivot.to_csv(OUTPUT_FILE, index=False)


# --------------------------------------------------
# SUMMARY
# --------------------------------------------------

print("\nExtraction completed.")
print("Output file:", OUTPUT_FILE)
print("Locations included:", pivot["location"].nunique())
print("Specific categories included:", pivot["category"].nunique())
print("Total location-category rows:", len(pivot))

print("\nCategory counts:")
print(pivot["category"].value_counts())

print("\nMissing values by year:")
print(pivot[year_columns].isna().sum())

print("\nFinal output preview:")
print(pivot.head(20).to_string(index=False))
