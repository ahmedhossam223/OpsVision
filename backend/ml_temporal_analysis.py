
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_PATH = (
    BASE_DIR
    / "data"
    / "processed"
    / "opsvision_cleaned.csv"
)

OUTPUT_DIR = BASE_DIR / "docs"

MIN_YEARLY_RECORDS = 100
LAST_COMPLETE_YEAR = 2025

def generate_temporal_analysis():

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"Cleaned dataset not found: {DATA_PATH}"
        )

    df = pd.read_csv(DATA_PATH)

    required_columns = [
        "application_submission_date",
        "processing_days",
        "service_entity"
    ]

    missing_columns = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    # Parse dates and processing durations.
    df["submission_date"] = pd.to_datetime(
        df["application_submission_date"],
        errors="coerce"
    )

    df["processing_days"] = pd.to_numeric(
        df["processing_days"],
        errors="coerce"
    )

    df["service_entity"] = (
        df["service_entity"]
        .astype("string")
        .str.strip()
    )

    # Extract submission year.
    df["year"] = df["submission_date"].dt.year

    # Keep records with valid processing durations.
    df = df.dropna(
        subset=[
            "processing_days",
            "year",
            "service_entity"
        ]
    ).copy()

    # Exclude negative durations and empty service names.
    df = df[
        (df["processing_days"] >= 0)
        & (df["service_entity"] != "")
    ].copy()

    # Exclude incomplete year 2026.
    df = df[
        df["year"] <= LAST_COMPLETE_YEAR
    ].copy()

    # Calculate annual statistics.
    yearly_stats = (
        df.groupby(["service_entity", "year"])
        ["processing_days"]
        .agg(
            application_count="count",
            median_days="median"
        )
        .reset_index()
    )

    # Require at least 100 valid records per service-year.
    yearly_stats = yearly_stats[
        yearly_stats["application_count"]
        >= MIN_YEARLY_RECORDS
    ].copy()

    if yearly_stats.empty:
        raise ValueError(
            "No service-year groups meet the minimum record threshold."
        )

    yearly_stats["year"] = (
        yearly_stats["year"].astype(int)
    )

    yearly_stats["application_count"] = (
        yearly_stats["application_count"].astype(int)
    )

    yearly_stats["median_days"] = (
        yearly_stats["median_days"].round(2)
    )

    yearly_stats = yearly_stats.sort_values(
        ["service_entity", "year"]
    )

    # Save results using the existing API-compatible column names.
    output_csv = OUTPUT_DIR / "annual_service_trends.csv"

    yearly_stats.to_csv(
        output_csv,
        index=False
    )

    services = sorted(
        yearly_stats["service_entity"].unique()
    )

    # Generate one chart per service.
    for index, service in enumerate(services, start=1):

        service_data = yearly_stats[
            yearly_stats["service_entity"] == service
        ].sort_values("year")

        fig, ax1 = plt.subplots(figsize=(10, 5))

        ax1.plot(
            service_data["year"],
            service_data["median_days"],
            marker="o",
            linewidth=2
        )

        ax1.set_title(
            f"Annual Processing Time - {service}",
            fontsize=11
        )

        ax1.set_xlabel("Year")
        ax1.set_ylabel("Median Processing Days")

        ax1.set_xticks(
            service_data["year"]
        )

        ax1.tick_params(
            axis="x",
            rotation=45
        )

        ax1.grid(
            True,
            alpha=0.3
        )

        # Application volume on secondary axis.
        ax2 = ax1.twinx()

        ax2.bar(
            service_data["year"],
            service_data["application_count"],
            alpha=0.15,
            width=0.5
        )

        ax2.set_ylabel(
            "Valid Completed Applications"
        )

        fig.tight_layout()

        safe_name = (
            service.replace("/", "_")
            .replace("\\", "_")
            .replace(" ", "_")
        )

        chart_path = (
            OUTPUT_DIR
            / f"service_trend_{index}_{safe_name}.png"
        )

        fig.savefig(
            chart_path,
            dpi=150,
            bbox_inches="tight"
        )

        plt.close(fig)

    print("Temporal analysis completed successfully")
    print("-" * 45)
    print("Services analyzed:", len(services))
    print("Service-year records:", len(yearly_stats))
    print("Minimum valid records:", MIN_YEARLY_RECORDS)
    print("Year range:", yearly_stats["year"].min(),
          "-", yearly_stats["year"].max())
    print("CSV saved:", output_csv)
    print("Charts saved in:", OUTPUT_DIR)

if __name__ == "__main__":
    generate_temporal_analysis()