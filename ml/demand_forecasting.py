import json
from pathlib import Path

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from xgboost import XGBRegressor

from ml.data import get_base_dataframe

ARTIFACTS_DIR = Path(__file__).parent / "artifacts"
ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)

CATEGORICAL_FEATURES = ["category_name", "department_name", "market", "shipping_mode", "season"]
NUMERIC_FEATURES = ["sales", "benefit_per_order", "order_item_discount", "week_of_year", "month", "year"]
TARGET = "order_item_quantity"

SEASON_BY_MONTH = {
    12: "winter", 1: "winter", 2: "winter",
    3: "spring", 4: "spring", 5: "spring",
    6: "summer", 7: "summer", 8: "summer",
    9: "autumn", 10: "autumn", 11: "autumn",
}


def mode_or_first(series: pd.Series):
    modes = series.mode()
    return modes.iloc[0] if not modes.empty else series.iloc[0]


def build_weekly_demand(df: pd.DataFrame) -> pd.DataFrame:
    iso = df["full_date"].dt.isocalendar()
    df = df.assign(iso_year=iso["year"], iso_week=iso["week"])

    grouped = df.groupby(["product_key", "iso_year", "iso_week"]).agg(
        order_item_quantity=("order_item_quantity", "sum"),
        sales=("sales", "sum"),
        benefit_per_order=("benefit_per_order", "sum"),
        order_item_discount=("order_item_discount", "sum"),
        category_name=("category_name", mode_or_first),
        department_name=("department_name", mode_or_first),
        market=("market", mode_or_first),
        shipping_mode=("shipping_mode", mode_or_first),
        month=("month", mode_or_first),
    ).reset_index()

    grouped["week_of_year"] = grouped["iso_week"]
    grouped["year"] = grouped["iso_year"]
    grouped["season"] = grouped["month"].map(SEASON_BY_MONTH)

    return grouped.sort_values(["iso_year", "iso_week"]).reset_index(drop=True)


def chronological_split(df: pd.DataFrame):
    periods = df[["iso_year", "iso_week"]].drop_duplicates().sort_values(["iso_year", "iso_week"])
    n = len(periods)
    train_cutoff = periods.iloc[int(n * 0.70)]
    val_cutoff = periods.iloc[int(n * 0.85)]

    def period_key(frame):
        return frame["iso_year"] * 100 + frame["iso_week"]

    train_key = train_cutoff["iso_year"] * 100 + train_cutoff["iso_week"]
    val_key = val_cutoff["iso_year"] * 100 + val_cutoff["iso_week"]
    key = period_key(df)

    train = df[key < train_key]
    val = df[(key >= train_key) & (key < val_key)]
    test = df[key >= val_key]
    return train, val, test


def prepare_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for col in CATEGORICAL_FEATURES:
        df[col] = df[col].astype("category")
    return df


def evaluate(model, X, y) -> dict:
    preds = model.predict(X)
    return {
        "rmse": float(np.sqrt(mean_squared_error(y, preds))),
        "mae": float(mean_absolute_error(y, preds)),
        "r2": float(r2_score(y, preds)),
    }


def main():
    print("Chargement des données depuis BigQuery...")
    raw = get_base_dataframe()

    print("Agrégation hebdomadaire par produit...")
    weekly = build_weekly_demand(raw)
    print(f"{len(weekly)} lignes (produit x semaine)")

    weekly = prepare_features(weekly)
    train, val, test = chronological_split(weekly)
    print(f"Train: {len(train)} | Val: {len(val)} | Test: {len(test)}")

    features = CATEGORICAL_FEATURES + NUMERIC_FEATURES

    X_train, y_train = train[features], train[TARGET]
    X_val, y_val = val[features], val[TARGET]
    X_test, y_test = test[features], test[TARGET]

    model = XGBRegressor(
        n_estimators=1000,
        max_depth=4,
        learning_rate=0.03,
        subsample=0.8,
        colsample_bytree=0.8,
        min_child_weight=5,
        reg_lambda=5.0,
        tree_method="hist",
        enable_categorical=True,
        early_stopping_rounds=30,
        random_state=42,
    )
    model.fit(X_train, y_train, eval_set=[(X_val, y_val)], verbose=False)
    print(f"Arrêt anticipé à l'itération : {model.best_iteration}")

    metrics = {
        "train": evaluate(model, X_train, y_train),
        "validation": evaluate(model, X_val, y_val),
        "test": evaluate(model, X_test, y_test),
    }
    print(json.dumps(metrics, indent=2))

    importances = pd.Series(model.feature_importances_, index=features).sort_values()
    plt.figure(figsize=(8, 5))
    importances.plot(kind="barh")
    plt.title("Demand Forecasting — Feature Importance")
    plt.tight_layout()
    plt.savefig(ARTIFACTS_DIR / "demand_forecasting_feature_importance.png")
    plt.close()

    joblib.dump(model, ARTIFACTS_DIR / "demand_forecasting_model.joblib")
    with open(ARTIFACTS_DIR / "demand_forecasting_metrics.json", "w") as f:
        json.dump(metrics, f, indent=2)

    print(f"Artefacts sauvegardés dans {ARTIFACTS_DIR}")


if __name__ == "__main__":
    main()
