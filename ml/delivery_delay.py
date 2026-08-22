import json
from pathlib import Path

import joblib
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    accuracy_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from xgboost import XGBClassifier

from ml.data import get_base_dataframe

ARTIFACTS_DIR = Path(__file__).parent / "artifacts"
ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)

CATEGORICAL_FEATURES = [
    "shipping_mode", "market", "order_region", "order_country",
    "category_name", "department_name", "product_name", "customer_segment",
]
NUMERIC_FEATURES = ["order_item_quantity", "order_item_discount_rate", "sales", "days_for_shipment_scheduled"]
TARGET = "late_delivery_risk"


def prepare_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for col in CATEGORICAL_FEATURES:
        df[col] = df[col].astype("category")
    return df


def split_70_15_15(X, y):
    X_train, X_rest, y_train, y_rest = train_test_split(
        X, y, test_size=0.30, stratify=y, random_state=42
    )
    X_val, X_test, y_val, y_test = train_test_split(
        X_rest, y_rest, test_size=0.50, stratify=y_rest, random_state=42
    )
    return X_train, X_val, X_test, y_train, y_val, y_test


def evaluate(model, X, y) -> dict:
    preds = model.predict(X)
    proba = model.predict_proba(X)[:, 1]
    return {
        "accuracy": float(accuracy_score(y, preds)),
        "precision": float(precision_score(y, preds)),
        "recall": float(recall_score(y, preds)),
        "f1": float(f1_score(y, preds)),
        "roc_auc": float(roc_auc_score(y, proba)),
    }


def main():
    print("Chargement des données depuis BigQuery...")
    df = get_base_dataframe()
    df = prepare_features(df)

    features = CATEGORICAL_FEATURES + NUMERIC_FEATURES
    X, y = df[features], df[TARGET]

    print(f"Taux de classe positive (retard) : {y.mean():.3f}")

    X_train, X_val, X_test, y_train, y_val, y_test = split_70_15_15(X, y)
    print(f"Train: {len(X_train)} | Val: {len(X_val)} | Test: {len(X_test)}")

    model = XGBClassifier(
        n_estimators=300,
        max_depth=6,
        learning_rate=0.05,
        tree_method="hist",
        enable_categorical=True,
        eval_metric="logloss",
        random_state=42,
    )
    model.fit(X_train, y_train, eval_set=[(X_val, y_val)], verbose=False)

    metrics = {
        "train": evaluate(model, X_train, y_train),
        "validation": evaluate(model, X_val, y_val),
        "test": evaluate(model, X_test, y_test),
        "baseline_majority_class_rate": float(max(y.mean(), 1 - y.mean())),
    }
    print(json.dumps(metrics, indent=2))

    ConfusionMatrixDisplay.from_predictions(y_test, model.predict(X_test))
    plt.title("Delivery Delay — Confusion Matrix (Test)")
    plt.tight_layout()
    plt.savefig(ARTIFACTS_DIR / "delivery_delay_confusion_matrix.png")
    plt.close()

    importances = pd.Series(model.feature_importances_, index=features).sort_values()
    plt.figure(figsize=(8, 5))
    importances.plot(kind="barh")
    plt.title("Delivery Delay — Feature Importance")
    plt.tight_layout()
    plt.savefig(ARTIFACTS_DIR / "delivery_delay_feature_importance.png")
    plt.close()

    joblib.dump(model, ARTIFACTS_DIR / "delivery_delay_model.joblib")
    with open(ARTIFACTS_DIR / "delivery_delay_metrics.json", "w") as f:
        json.dump(metrics, f, indent=2)

    print(f"Artefacts sauvegardés dans {ARTIFACTS_DIR}")


if __name__ == "__main__":
    main()
