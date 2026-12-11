
from pathlib import Path

import pandas as pd


# --------------------------------------------------
# Project Configuration
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_FILE = (
    BASE_DIR
    / "data"
    / "processed"
    / "opsvision_cleaned.csv"
)

OUTPUT_DIR = BASE_DIR / "data" / "analytics"

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True,
)


# --------------------------------------------------
# Data Loading
# --------------------------------------------------

def load_data():
    """Load and validate the processed dataset."""

    if not DATA_FILE.exists():
        raise FileNotFoundError(
            f"Processed dataset not found: {DATA_FILE}"
        )

    df = pd.read_csv(DATA_FILE)

    required_columns = [
        "application_no",
        "service_entity",
        "final_status",
        "application_submission_date",
        "processing_days",
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    df["processing_days"] = pd.to_numeric(
        df["processing_days"],
        errors="coerce",
    )

    df["application_submission_date"] = pd.to_datetime(
        df["application_submission_date"],
        errors="coerce",
    )

    # Exclude negative processing durations.
    df.loc[
        df["processing_days"] < 0,
        "processing_days"
    ] = pd.NA

    # Normalize text columns.
    for column in ["service_entity", "final_status"]:
        df[column] = (
            df[column]
            .astype("string")
            .str.strip()
        )

    # Preserve records with missing status under Unknown.
    df["final_status"] = df["final_status"].fillna(
        "Unknown"
    )

    # Empty service names are not valid service groups.
    df.loc[
        df["service_entity"] == "",
        "service_entity"
    ] = pd.NA

    return df


# --------------------------------------------------
# Service Entity Analysis
# --------------------------------------------------

def analyze_service_entities(df):
    """Analyze valid processing durations by service."""

    valid = df.dropna(
        subset=[
            "service_entity",
            "processing_days",
        ]
    ).copy()

    result = (
        valid.groupby("service_entity")
        .agg(
            total_valid_applications=(
                "processing_days",
                "count",
            ),
            mean_processing_days=(
                "processing_days",
                "mean",
            ),
            median_processing_days=(
                "processing_days",
                "median",
            ),
        )
        .round(2)
        .sort_values(
            "median_processing_days",
            ascending=False,
        )
        .reset_index()
    )

    return result


# --------------------------------------------------
# Final Status Analysis
# --------------------------------------------------

def analyze_final_status(df):
    """Analyze application outcomes and valid durations."""

    result = (
        df.groupby("final_status", dropna=False)
        .agg(
            total_applications=(
                "final_status",
                "size",
            ),
            valid_durations=(
                "processing_days",
                "count",
            ),
            median_processing_days=(
                "processing_days",
                "median",
            ),
        )
        .round(2)
        .sort_values(
            "total_applications",
            ascending=False,
        )
        .reset_index()
    )

    return result


# --------------------------------------------------
# Yearly Trends
# --------------------------------------------------

def analyze_yearly_trends(df):
    """Analyze valid processing durations by submission year."""

    valid = df.dropna(
        subset=[
            "processing_days",
            "application_submission_date",
        ]
    ).copy()

    valid["submission_year"] = (
        valid["application_submission_date"].dt.year
    )

    valid = valid.dropna(
        subset=["submission_year"]
    )

    valid["submission_year"] = (
        valid["submission_year"].astype(int)
    )

    result = (
        valid.groupby("submission_year")
        .agg(
            total_applications=(
                "processing_days",
                "count",
            ),
            mean_processing_days=(
                "processing_days",
                "mean",
            ),
            median_processing_days=(
                "processing_days",
                "median",
            ),
        )
        .round(2)
        .reset_index()
        .sort_values("submission_year")
    )

    return result


# --------------------------------------------------
# Save Analytics
# --------------------------------------------------

def main():

    print("Loading OpsVision data...")

    df = load_data()

    print("Total source records:", len(df))

    valid_durations = df[
        df["processing_days"].notna()
    ]

    print(
        "Valid processing durations:",
        len(valid_durations),
    )

    print(
        "Invalid or missing durations:",
        df["processing_days"].isna().sum(),
    )

    service_analysis = analyze_service_entities(df)

    status_analysis = analyze_final_status(df)

    yearly_analysis = analyze_yearly_trends(df)

    # Save service analysis.
    service_analysis.to_csv(
        OUTPUT_DIR / "service_entity_analysis.csv",
        index=False,
    )

    # Save status analysis.
    status_analysis.to_csv(
        OUTPUT_DIR / "final_status_analysis.csv",
        index=False,
    )

    # Save yearly analysis.
    yearly_analysis.to_csv(
        OUTPUT_DIR / "yearly_trends.csv",
        index=False,
    )

    print("\nSERVICE ENTITY ANALYSIS")
    print(service_analysis.to_string(index=False))

    print("\nFINAL STATUS ANALYSIS")
    print(status_analysis.to_string(index=False))

    print("\nYEARLY TRENDS")
    print(yearly_analysis.to_string(index=False))

    print("\nSUMMARY")
    print("-" * 45)

    print("Total source records:", len(df))

    print(
        "Total valid processing durations:",
        int(df["processing_days"].count()),
    )

    print(
        "Number of services:",
        service_analysis["service_entity"].nunique(),
    )

    print(
        "Number of status categories:",
        len(status_analysis),
    )

    print(
        "Year range:",
        yearly_analysis["submission_year"].min(),
        "-",
        yearly_analysis["submission_year"].max(),
    )

    print("\nAnalytics files saved successfully.")
    print("Output directory:", OUTPUT_DIR)


if __name__ == "__main__":
    main()
