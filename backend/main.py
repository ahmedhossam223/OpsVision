import os
import json
import math
from functools import lru_cache
from pathlib import Path
from typing import Optional

import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware


# --------------------------------------------------
# Application Configuration
# --------------------------------------------------

app = FastAPI(
    title="OpsVision API",
    description=(
        "Operations Intelligence Platform "
        "for historical service performance analysis."
    ),
    version="1.2.0",
)


allowed_origins = [
    origin.strip()
    for origin in os.getenv(
        "ALLOWED_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --------------------------------------------------
# Project Paths
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

ANALYTICS_DIR = BASE_DIR / "data" / "analytics"
DOCS_DIR = BASE_DIR / "docs"


# --------------------------------------------------
# Required Dataset Columns
# --------------------------------------------------

OVERVIEW_COLUMNS = {
    "services": [
        "service_entity",
        "total_valid_applications",
        "mean_processing_days",
        "median_processing_days",
    ],
    "statuses": [
        "final_status",
        "total_applications",
        "valid_durations",
    ],
    "yearly": [
        "submission_year",
        "median_processing_days",
    ],
}


BOTTLENECK_COLUMNS = [
    "service_entity",
    "total_valid_applications",
    "median_processing_days",
]


TEMPORAL_COLUMNS = [
    "service_entity",
    "year",
    "application_count",
    "median_days",
]


# --------------------------------------------------
# Data Loading Utilities
# --------------------------------------------------

def load_csv(
    filename: str,
    required_columns=None,
) -> pd.DataFrame:

    file_path = ANALYTICS_DIR / filename

    if not file_path.exists():
        raise HTTPException(
            status_code=503,
            detail=f"Required analytics file is missing: {filename}",
        )

    try:
        dataframe = pd.read_csv(file_path)

    except (
        pd.errors.EmptyDataError,
        pd.errors.ParserError,
        UnicodeDecodeError,
    ) as error:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to read analytics file: {filename}",
        ) from error

    if required_columns:
        missing_columns = [
            column
            for column in required_columns
            if column not in dataframe.columns
        ]

        if missing_columns:
            raise HTTPException(
                status_code=500,
                detail={
                    "message": f"Invalid dataset structure: {filename}",
                    "missing_columns": missing_columns,
                },
            )

    return dataframe


def dataframe_to_records(
    dataframe: pd.DataFrame,
) -> list:

    clean_dataframe = dataframe.astype(object).where(
        pd.notna(dataframe),
        None,
    )

    return clean_dataframe.to_dict(
        orient="records"
    )


def load_dataset_summary() -> dict:

    file_path = ANALYTICS_DIR / "dataset_summary.json"

    if not file_path.exists():
        raise HTTPException(
            status_code=503,
            detail="Dataset summary is missing.",
        )

    try:
        summary = json.loads(
            file_path.read_text(encoding="utf-8-sig")
        )

        valid_durations = int(
            summary["valid_durations"]
        )

        overall_median_days = float(
            summary["overall_median_days"]
        )

    except (
        OSError,
        UnicodeDecodeError,
        json.JSONDecodeError,
        KeyError,
        TypeError,
        ValueError,
        OverflowError,
    ) as error:
        raise HTTPException(
            status_code=500,
            detail="Unable to read the dataset summary.",
        ) from error

    if (
        valid_durations <= 0
        or not math.isfinite(overall_median_days)
        or overall_median_days < 0
    ):
        raise HTTPException(
            status_code=500,
            detail="Dataset summary contains invalid values.",
        )

    return {
        "valid_durations": valid_durations,
        "overall_median_days": overall_median_days,
    }


@lru_cache(maxsize=1)
def get_overall_median() -> float:

    summary = load_dataset_summary()

    return summary["overall_median_days"]


# --------------------------------------------------
# Health Check
# --------------------------------------------------

@app.get("/")
def home():

    return {
        "message": "OpsVision API is running successfully",
        "version": app.version,
    }


@app.get("/health")
def health_check():

    required_files = [
        ANALYTICS_DIR / "service_entity_analysis.csv",
        ANALYTICS_DIR / "final_status_analysis.csv",
        ANALYTICS_DIR / "yearly_trends.csv",
        ANALYTICS_DIR / "dataset_summary.json",
        DOCS_DIR / "annual_service_trends.csv",
    ]

    missing_files = [
        str(file_path.relative_to(BASE_DIR))
        for file_path in required_files
        if not file_path.exists()
    ]

    if missing_files:
        raise HTTPException(
            status_code=503,
            detail={
                "status": "degraded",
                "missing_files": missing_files,
            },
        )

    try:
        load_dataset_summary()

    except HTTPException as error:
        raise HTTPException(
            status_code=503,
            detail={
                "status": "degraded",
                "reason": error.detail,
            },
        ) from error

    return {
        "status": "healthy",
        "service": "OpsVision API",
        "version": app.version,
    }


# --------------------------------------------------
# Dashboard Overview
# --------------------------------------------------

@app.get("/api/overview")
def get_overview():

    services = load_csv(
        "service_entity_analysis.csv",
        OVERVIEW_COLUMNS["services"],
    )

    statuses = load_csv(
        "final_status_analysis.csv",
        OVERVIEW_COLUMNS["statuses"],
    )

    yearly = load_csv(
        "yearly_trends.csv",
        OVERVIEW_COLUMNS["yearly"],
    )

    try:
        total_applications = int(
            pd.to_numeric(
                statuses["total_applications"],
                errors="coerce",
            ).fillna(0).sum()
        )

        valid_durations = int(
            pd.to_numeric(
                statuses["valid_durations"],
                errors="coerce",
            ).fillna(0).sum()
        )

        median_days = get_overall_median()

    except (
        ValueError,
        TypeError,
    ) as error:
        raise HTTPException(
            status_code=500,
            detail="Unable to calculate dashboard statistics.",
        ) from error

    return {
        "total_applications": total_applications,
        "valid_durations": valid_durations,
        "median_processing_days": round(
            median_days,
            2,
        ),
        "service_entities_count": int(
            services["service_entity"].nunique()
        ),
        "statuses": dataframe_to_records(statuses),
        "services": dataframe_to_records(services),
        "yearly_trends": dataframe_to_records(yearly),
    }


# --------------------------------------------------
# Operational Bottlenecks
# --------------------------------------------------

@app.get("/api/bottlenecks")
def detect_bottlenecks():

    services = load_csv(
        "service_entity_analysis.csv",
        BOTTLENECK_COLUMNS,
    ).copy()

    overall_median = get_overall_median()

    if overall_median <= 0:
        raise HTTPException(
            status_code=500,
            detail="Overall median must be greater than zero.",
        )

    services["median_processing_days"] = pd.to_numeric(
        services["median_processing_days"],
        errors="coerce",
    )

    services["total_valid_applications"] = pd.to_numeric(
        services["total_valid_applications"],
        errors="coerce",
    )

    services = services.dropna(
        subset=[
            "median_processing_days",
            "total_valid_applications",
        ]
    ).copy()

    # Exclude invalid service statistics.
    services = services[
        (services["median_processing_days"] >= 0)
        & (services["total_valid_applications"] >= 100)
    ].copy()

    services["delay_difference"] = (
        services["median_processing_days"]
        - overall_median
    )

    services["delay_ratio"] = (
        services["median_processing_days"]
        / overall_median
    )

    bottlenecks = services[
        services["median_processing_days"] > overall_median
    ].copy()

    bottlenecks = bottlenecks.sort_values(
        by="median_processing_days",
        ascending=False,
    )

    results = []

    for _, row in bottlenecks.iterrows():

        ratio = float(
            row["delay_ratio"]
        )

        if ratio >= 2:
            severity = "High"

        elif ratio >= 1.5:
            severity = "Medium"

        else:
            severity = "Low"

        results.append({
            "service_entity": str(
                row["service_entity"]
            ).strip(),

            "valid_applications": int(
                row["total_valid_applications"]
            ),

            "median_processing_days": round(
                float(row["median_processing_days"]),
                1,
            ),

            "overall_median_days": round(
                overall_median,
                1,
            ),

            "days_above_overall": round(
                float(row["delay_difference"]),
                1,
            ),

            "delay_ratio": round(
                ratio,
                2,
            ),

            "severity": severity,
        })

    return {
        "overall_median_days": round(
            overall_median,
            1,
        ),

        "bottlenecks_count": len(results),

        "severity_summary": {
            "high": sum(
                item["severity"] == "High"
                for item in results
            ),

            "medium": sum(
                item["severity"] == "Medium"
                for item in results
            ),

            "low": sum(
                item["severity"] == "Low"
                for item in results
            ),
        },

        "bottlenecks": results,
    }


# --------------------------------------------------
# Annual Service Trends
# --------------------------------------------------

@app.get("/api/temporal-trends")
def get_temporal_trends(
    service_entity: Optional[str] = Query(
        default=None,
        min_length=1,
    )
):

    file_path = DOCS_DIR / "annual_service_trends.csv"

    if not file_path.exists():
        raise HTTPException(
            status_code=503,
            detail="Annual service trends dataset is missing.",
        )

    try:
        trends = pd.read_csv(file_path)

    except (
        pd.errors.EmptyDataError,
        pd.errors.ParserError,
        UnicodeDecodeError,
    ) as error:
        raise HTTPException(
            status_code=500,
            detail="Unable to read annual service trends.",
        ) from error

    missing_columns = [
        column
        for column in TEMPORAL_COLUMNS
        if column not in trends.columns
    ]

    if missing_columns:
        raise HTTPException(
            status_code=500,
            detail={
                "message": "Invalid annual trends dataset structure.",
                "missing_columns": missing_columns,
            },
        )

    trends["service_entity"] = (
        trends["service_entity"]
        .astype("string")
        .str.strip()
    )

    trends["year"] = pd.to_numeric(
        trends["year"],
        errors="coerce",
    )

    trends["application_count"] = pd.to_numeric(
        trends["application_count"],
        errors="coerce",
    )

    trends["median_days"] = pd.to_numeric(
        trends["median_days"],
        errors="coerce",
    )

    trends = trends.dropna(
        subset=[
            "service_entity",
            "year",
            "application_count",
            "median_days",
        ]
    ).copy()

    # Validate annual statistics.
    trends = trends[
        (trends["service_entity"] != "")
        & (trends["year"] % 1 == 0)
        & (trends["year"] >= 2011)
        & (trends["year"] <= 2025)
        & (trends["application_count"] >= 100)
        & (trends["application_count"] % 1 == 0)
        & (trends["median_days"] >= 0)
    ].copy()

    if service_entity:
        trends = trends[
            trends["service_entity"].str.casefold()
            == service_entity.strip().casefold()
        ]

    trends["year"] = (
        trends["year"].astype(int)
    )

    trends["application_count"] = (
        trends["application_count"].astype(int)
    )

    trends = trends.sort_values(
        by=["service_entity", "year"]
    )

    services = sorted(
        trends["service_entity"].unique().tolist()
    )

    return {
        "services": services,
        "total_records": len(trends),
        "trends": dataframe_to_records(trends),
    }
