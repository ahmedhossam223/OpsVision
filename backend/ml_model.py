
import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from ml_dataset import load_ml_dataset


def train_and_evaluate():

    X_train, X_test, y_train, y_test = load_ml_dataset()

    preprocessor = ColumnTransformer(
        transformers=[
            (
                "service",
                OneHotEncoder(handle_unknown="ignore"),
                ["service_entity"]
            ),
            (
                "dates",
                "passthrough",
                ["submission_year", "submission_month"]
            )
        ]
    )

    model = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            (
                "regressor",
                RandomForestRegressor(
                    n_estimators=100,
                    max_depth=15,
                    min_samples_leaf=5,
                    random_state=42,
                    n_jobs=-1
                )
            )
        ]
    )

    print("Training Random Forest...")
    model.fit(X_train, y_train)

    predictions = model.predict(X_test)

    print("\nOverall Evaluation")
    print("-" * 40)
    print(f"MAE: {mean_absolute_error(y_test, predictions):.2f}")
    print(f"RMSE: {np.sqrt(mean_squared_error(y_test, predictions)):.2f}")
    print(f"R2: {r2_score(y_test, predictions):.4f}")

    # Evaluate errors by service
    results = pd.DataFrame({
        "service_entity": X_test["service_entity"].values,
        "actual": y_test.values,
        "predicted": predictions
    })

    results["absolute_error"] = (
        results["actual"] - results["predicted"]
    ).abs()

    service_errors = results.groupby("service_entity").agg(
        records=("actual", "count"),
        actual_median=("actual", "median"),
        predicted_median=("predicted", "median"),
        MAE=("absolute_error", "mean")
    ).round(2)

    print("\nEvaluation by Service")
    print("-" * 70)
    print(service_errors.to_string())


if __name__ == "__main__":
    train_and_evaluate()
