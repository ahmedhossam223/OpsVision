
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from ml_dataset import load_ml_dataset


def evaluate_rolling_baseline():
    X_train, X_test, y_train, y_test = load_ml_dataset()

    train = X_train.copy()
    train["processing_days"] = y_train
    train["date"] = pd.to_datetime(
        train["submission_year"].astype(str)
        + "-"
        + train["submission_month"].astype(str)
        + "-01"
    )

    test = X_test.copy()
    test["date"] = pd.to_datetime(
        test["submission_year"].astype(str)
        + "-"
        + test["submission_month"].astype(str)
        + "-01"
    )
    test["actual_days"] = y_test

    # Calculate historical medians using training data only.
    monthly = (
        train.groupby(["service_entity", "date"])["processing_days"]
        .agg(["median", "count"])
        .reset_index()
        .sort_values("date")
    )

    # For each service, use only months before the prediction month.
    monthly["historical_median"] = (
        monthly.groupby("service_entity")["median"]
        .transform(lambda s: s.shift(1).expanding().median())
    )

    service_fallback = train.groupby("service_entity")[
        "processing_days"
    ].median()

    test = test.merge(
        monthly[["service_entity", "date", "historical_median"]],
        on=["service_entity", "date"],
        how="left"
    )

    test["prediction"] = test["historical_median"]

    test["prediction"] = test.apply(
        lambda row: (
            service_fallback[row["service_entity"]]
            if pd.isna(row["prediction"])
            else row["prediction"]
        ),
        axis=1
    )

    predictions = test["prediction"].to_numpy()

    print("Rolling Historical Baseline Evaluation")
    print("-" * 45)
    print(f"MAE: {mean_absolute_error(y_test, predictions):.2f} days")
    print(f"RMSE: {np.sqrt(mean_squared_error(y_test, predictions)):.2f} days")
    print(f"R2 Score: {r2_score(y_test, predictions):.4f}")


if __name__ == "__main__":
    evaluate_rolling_baseline()
