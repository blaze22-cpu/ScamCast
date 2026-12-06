
import pandas as pd
from pathlib import Path

# Project directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Input dataset
INPUT_FILE = (
    BASE_DIR
    / "DATA"
    / "22359- Dataful"
    / "ncrb-cyber-crimes-year-state-and-crime-head-wise-number-of-cyber-crimes-committed-in-india-under-it-act-ipc-and-sll.csv"
)

# Output file
OUTPUT_DIR = BASE_DIR / "DATA" / "processed"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "karnataka_cybercrime.csv"

# Read original dataset
df = pd.read_csv(INPUT_FILE)

# Extract Karnataka records
ka_df = df[
    df["state"].str.strip().str.upper() == "KARNATAKA"
].copy()

# Save extracted data
ka_df.to_csv(OUTPUT_FILE, index=False)

# Display results
print("Karnataka extraction completed!")
print("--------------------------------")
print(f"Original dataset rows : {len(df)}")
print(f"Karnataka records     : {len(ka_df)}")
print(f"Years covered         : {sorted(ka_df['year'].unique())}")
print(f"Output saved to       : {OUTPUT_FILE}")
