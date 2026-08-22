from __future__ import annotations

import warnings
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

ML_DIR = Path(__file__).parent.parent.parent / "ml" / "artifacts"

DELAY_CATEGORICAL = [
    "shipping_mode", "market", "order_region", "order_country",
    "category_name", "department_name", "product_name", "customer_segment",
]
DELAY_NUMERIC = [
    "order_item_quantity", "order_item_discount_rate", "sales", "days_for_shipment_scheduled",
]

FORECAST_CATEGORICAL = ["category_name", "department_name", "market", "shipping_mode", "season"]
FORECAST_NUMERIC = ["sales", "benefit_per_order", "order_item_discount", "week_of_year", "month", "year"]

SEASON_BY_MONTH = {
    12: "winter", 1: "winter", 2: "winter",
    3: "spring", 4: "spring", 5: "spring",
    6: "summer", 7: "summer", 8: "summer",
    9: "autumn", 10: "autumn", 11: "autumn",
}


@lru_cache(maxsize=1)
def get_delay_model():
    path = ML_DIR / "delivery_delay_model.joblib"
    return joblib.load(path) if path.exists() else None


@lru_cache(maxsize=1)
def get_forecast_model():
    path = ML_DIR / "demand_forecasting_model.joblib"
    return joblib.load(path) if path.exists() else None


def predict_delay(features: dict[str, Any]) -> dict:
    model = get_delay_model()
    if model is None:
        return {"error": "Model not loaded"}

    row = {k: features.get(k, "") for k in DELAY_CATEGORICAL}
    row.update({k: float(features.get(k, 0)) for k in DELAY_NUMERIC})
    df = pd.DataFrame([row])
    for col in DELAY_CATEGORICAL:
        df[col] = df[col].astype("category")

    proba = model.predict_proba(df)[0]
    delay_proba = float(proba[1])
    prediction = int(delay_proba >= 0.5)

    importances = pd.Series(model.feature_importances_, index=DELAY_CATEGORICAL + DELAY_NUMERIC)
    # Directional contribution: importance * normalised feature value
    contributions = _compute_contributions(df.iloc[0], importances, DELAY_NUMERIC)

    shap_values = _try_shap(model, df, DELAY_CATEGORICAL + DELAY_NUMERIC)

    return {
        "delay_probability": round(delay_proba * 100, 1),
        "prediction": prediction,
        "label": "Late Delivery Risk" if prediction == 1 else "On Time",
        "contributions": contributions,
        "shap_values": shap_values,
    }


def predict_demand(
    category: str,
    department: str,
    market: str,
    shipping_mode: str,
    avg_sales: float,
    avg_benefit: float,
    avg_discount: float,
    horizon_weeks: int = 4,
) -> list[dict]:
    model = get_forecast_model()
    if model is None:
        return []

    import datetime
    start = datetime.date.today()
    rows = []
    for w in range(horizon_weeks):
        future_date = start + datetime.timedelta(weeks=w)
        month = future_date.month
        iso_week = future_date.isocalendar()[1]
        year = future_date.year
        rows.append({
            "category_name": category,
            "department_name": department,
            "market": market,
            "shipping_mode": shipping_mode,
            "season": SEASON_BY_MONTH[month],
            "sales": avg_sales,
            "benefit_per_order": avg_benefit,
            "order_item_discount": avg_discount,
            "week_of_year": iso_week,
            "month": month,
            "year": year,
            "date": str(future_date),
        })

    df = pd.DataFrame(rows)
    for col in FORECAST_CATEGORICAL:
        df[col] = df[col].astype("category")

    features = FORECAST_CATEGORICAL + FORECAST_NUMERIC
    preds = model.predict(df[features])
    results = []
    for i, row in enumerate(rows):
        results.append({
            "date": row["date"],
            "week": int(row["week_of_year"]),
            "predicted_quantity": max(0, round(float(preds[i]), 1)),
        })
    return results


def get_feature_importances(model_name: str) -> list[dict]:
    if model_name == "delivery_delay":
        model = get_delay_model()
        features = DELAY_CATEGORICAL + DELAY_NUMERIC
    elif model_name == "demand_forecasting":
        model = get_forecast_model()
        features = FORECAST_CATEGORICAL + FORECAST_NUMERIC
    else:
        return []
    if model is None:
        return []
    importances = pd.Series(model.feature_importances_, index=features).sort_values(ascending=False)
    return [{"feature": k, "importance": round(float(v), 4)} for k, v in importances.items()]


def _compute_contributions(row: pd.Series, importances: pd.Series, numeric_cols: list) -> list[dict]:
    result = []
    for feat, imp in importances.sort_values(ascending=False).head(8).items():
        val = row.get(feat, 0)
        try:
            norm_val = float(val) if feat in numeric_cols else 1.0
        except (ValueError, TypeError):
            norm_val = 1.0
        result.append({
            "feature": feat,
            "value": str(val),
            "importance": round(float(imp), 4),
            "contribution": round(float(imp) * norm_val, 4),
        })
    return result


def _try_shap(model, df: pd.DataFrame, features: list) -> list[dict]:
    try:
        import shap
        explainer = shap.TreeExplainer(model)
        shap_output = explainer(df)
        vals = shap_output.values[0]
        if vals.ndim > 1:
            vals = vals[:, 1]
        return [
            {"feature": f, "shap_value": round(float(v), 4)}
            for f, v in sorted(zip(features, vals), key=lambda x: abs(x[1]), reverse=True)
        ][:8]
    except Exception:
        return []
