
from pathlib import Path
import pandas as pd

# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = DATA_DIR / "processed"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Find source CSV
csv_files = list(DATA_DIR.glob("*.csv"))

if not csv_files:
    raise FileNotFoundError("No CSV dataset found in the data directory.")

INPUT_FILE = csv_files[0]

print("Loading dataset...")
df = pd.read_csv(INPUT_FILE, low_memory=False)

print(f"Original rows: {len(df):,}")

# Preserve original values
df["final_status_original"] = df["final_status"]
df["initial_status_original"] = df["initial_status"]

# Normalize status labels for analysis
df["final_status"] = df["final_status"].str.strip().str.upper()
df["initial_status"] = df["initial_status"].str.strip().str.upper()

# Parse date columns
date_columns = [
    "app_completion_date",
    "application_submission_date",
    "final_status_decision_date",
]

for column in date_columns:
    df[column] = pd.to_datetime(df[column], errors="coerce")

    # Treat year 0001 as an invalid/sentinel date
    df.loc[df[column].dt.year == 1, column] = pd.NaT

# Calculate processing duration
df["processing_days"] = (
    df["app_completion_date"] - df["application_submission_date"]
).dt.days

# Flag data-quality issues
df["missing_completion_date"] = df["app_completion_date"].isna()

df["negative_duration"] = df["processing_days"] < 0

df["inconsistent_in_process_status"] = (
    (df["final_status"] == "IN PROCESS")
    & df["app_completion_date"].notna()
)

# Keep invalid durations visible, but do not use them in duration analysis
df.loc[df["negative_duration"], "processing_days"] = pd.NA

# Save cleaned dataset
output_file = OUTPUT_DIR / "opsvision_cleaned.csv"
df.to_csv(output_file, index=False)

# Print quality report
print("\nDATA QUALITY REPORT")
print("-------------------")
print(f"Total records: {len(df):,}")
print(f"Missing completion dates: {df['missing_completion_date'].sum():,}")
print(f"Negative durations: {df['negative_duration'].sum():,}")
print(
    "IN PROCESS with completion date:",
    f"{df['inconsistent_in_process_status'].sum():,}"
)
print(f"Valid processing durations: {df['processing_days'].notna().sum():,}")

print(f"\nCleaned dataset saved to: {output_file}")
