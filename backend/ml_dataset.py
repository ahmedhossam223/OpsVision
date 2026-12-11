
from pathlib import Path

import pandas as pd


# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "processed" / "opsvision_cleaned.csv"


def load_ml_dataset():
    # Load cleaned dataset
    df = pd.read_csv(DATA_PATH)

    # Parse submission date
    df["submission_date"] = pd.to_datetime(
        df["application_submission_date"],
        errors="coerce"
    )

    # Keep records with valid target and submission date
    df = df.dropna(
        subset=["processing_days", "submission_date"]
    ).copy()

    # Create prediction features
    df["submission_year"] = df["submission_date"].dt.year
    df["submission_month"] = df["submission_date"].dt.month

    # Select features and target
    features = df[
        [
            "service_entity",
            "submission_year",
            "submission_month",
        ]
    ].copy()

    target = df["processing_days"].copy()

    # Time-based split
    train_mask = df["submission_year"] <= 2024
    test_mask = df["submission_year"] >= 2025

    X_train = features.loc[train_mask]
    X_test = features.loc[test_mask]

    y_train = target.loc[train_mask]
    y_test = target.loc[test_mask]

    return X_train, X_test, y_train, y_test


if __name__ == "__main__":
    X_train, X_test, y_train, y_test = load_ml_dataset()

    print("ML Dataset prepared successfully")
    print("-" * 40)

    print("Training records:", len(X_train))
    print("Testing records:", len(X_test))

    print("\nFeatures:")
    print(X_train.columns.tolist())

    print("\nTarget:")
    print("processing_days")

    print("\nTraining target median:", y_train.median())
    print("Testing target median:", y_test.median())

    print("\nMissing values in training features:")
    print(X_train.isna().sum().to_string())

    print("\nMissing values in testing features:")
    print(X_test.isna().sum().to_string())
