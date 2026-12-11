
import numpy as np
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from ml_dataset import load_ml_dataset


def evaluate_baseline():
    X_train, X_test, y_train, y_test = load_ml_dataset()

    # Predict the training median for every test record
    baseline_prediction = np.full(
        shape=len(y_test),
        fill_value=y_train.median()
    )

    mae = mean_absolute_error(y_test, baseline_prediction)
    rmse = np.sqrt(mean_squared_error(y_test, baseline_prediction))
    r2 = r2_score(y_test, baseline_prediction)

    print("Baseline Evaluation")
    print("-" * 40)
    print(f"Prediction value: {y_train.median():.2f} days")
    print(f"MAE: {mae:.2f} days")
    print(f"RMSE: {rmse:.2f} days")
    print(f"R2 Score: {r2:.4f}")


if __name__ == "__main__":
    evaluate_baseline()
