
import numpy as np
import pandas as pd

from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from ml_dataset import load_ml_dataset


def evaluate_service_baseline():

    X_train, X_test, y_train, y_test = load_ml_dataset()

    # Calculate median processing time for each service
    train_data = X_train.copy()
    train_data["processing_days"] = y_train

    service_medians = train_data.groupby(
        "service_entity"
    )["processing_days"].median()

    # Predict using the training median of each service
    predictions = X_test["service_entity"].map(service_medians)

    # Handle any unseen service with the global training median
    predictions = predictions.fillna(y_train.median())

    mae = mean_absolute_error(y_test, predictions)
    rmse = np.sqrt(mean_squared_error(y_test, predictions))
    r2 = r2_score(y_test, predictions)

    print("Service-Based Baseline Evaluation")
    print("-" * 45)
    print(f"MAE: {mae:.2f} days")
    print(f"RMSE: {rmse:.2f} days")
    print(f"R2 Score: {r2:.4f}")

    results = pd.DataFrame({
        "service_entity": X_test["service_entity"].values,
        "actual": y_test.values,
        "predicted": predictions.values
    })

    results["absolute_error"] = (
        results["actual"] - results["predicted"]
    ).abs()

    print("\nEvaluation by Service")
    print("-" * 65)

    print(
        results.groupby("service_entity").agg(
            records=("actual", "count"),
            actual_median=("actual", "median"),
            predicted_median=("predicted", "median"),
            MAE=("absolute_error", "mean")
        ).round(2).to_string()
    )


if __name__ == "__main__":
    evaluate_service_baseline()
