from __future__ import annotations

import json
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
    "order_month", "order_quarter", "order_weekday",
]

FORECAST_CATEGORICAL = ["category_name", "department_name", "market", "shipping_mode", "season"]
FORECAST_NUMERIC = [
    "sales", "benefit_per_order", "order_item_discount", "week_of_year", "month", "year",
    "week_sin", "week_cos", "lag_1_quantity", "rolling_mean_4_quantity",
]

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


def _load_categories(filename: str) -> dict[str, list]:
    """Charge la liste des catégories vues par le modèle à l'entraînement.

    FIX (voir README.md) : XGBoost avec `enable_categorical=True` encode
    chaque colonne catégorielle en s'appuyant sur le `CategoricalDtype`
    pandas rencontré pendant `fit()`. Si, au moment de la prédiction, on
    reconstruit un DataFrame d'une seule ligne puis qu'on fait
    `.astype("category")` dessus, pandas ne connaît que la valeur unique
    de cette ligne : l'encodage ne correspond plus à celui de
    l'entraînement et XGBoost lève
    `XGBoostError: Found a category not in the training set`, même pour
    une valeur parfaitement valide (ex. "Central US").
    On sauvegarde donc, à l'entraînement, la liste figée des catégories
    par colonne (`*_categories.json`) et on la réapplique ici avec
    `pd.Categorical(..., categories=...)`.
    """
    path = ML_DIR / filename
    if path.exists():
        with open(path) as f:
            return json.load(f)
    return {}


@lru_cache(maxsize=1)
def get_delay_categories() -> dict[str, list]:
    return _load_categories("delivery_delay_categories.json")


@lru_cache(maxsize=1)
def get_forecast_categories() -> dict[str, list]:
    return _load_categories("demand_forecasting_categories.json")


def reload_models() -> None:
    """Vide les caches des modèles / catégories (à appeler après un ré-entraînement)."""
    get_delay_model.cache_clear()
    get_forecast_model.cache_clear()
    get_delay_categories.cache_clear()
    get_forecast_categories.cache_clear()


def _apply_training_categories(df: pd.DataFrame, columns: list[str], categories: dict[str, list]) -> pd.DataFrame:
    """Recode chaque colonne catégorielle avec exactement les catégories
    vues à l'entraînement (dans le même ordre). Toute valeur inconnue au
    moment de l'inférence (catégorie jamais vue à l'entraînement) est
    repliée sur la catégorie la plus fréquente plutôt que de planter.
    """
    for col in columns:
        cats = categories.get(col)
        if not cats:
            # Pas de métadonnées sauvegardées (ancien artefact de modèle) :
            # on retombe sur l'ancien comportement, au mieux.
            df[col] = df[col].astype("category")
            continue
        df[col] = df[col].where(df[col].isin(cats), cats[0])
        df[col] = pd.Categorical(df[col], categories=cats)
    return df


def predict_delay(features: dict[str, Any]) -> dict:
    model = get_delay_model()
    if model is None:
        return {"error": "Model not loaded"}

    categories = get_delay_categories()

    import datetime
    today = datetime.date.today()

    row = {k: features.get(k, "") for k in DELAY_CATEGORICAL}
    row.update({k: float(features.get(k, 0)) for k in DELAY_NUMERIC if k not in ("order_month", "order_quarter", "order_weekday")})
    row["order_month"] = float(features.get("order_month", today.month))
    row["order_quarter"] = float(features.get("order_quarter", (today.month - 1) // 3 + 1))
    row["order_weekday"] = float(features.get("order_weekday", today.weekday()))

    df = pd.DataFrame([row])
    df = _apply_training_categories(df, DELAY_CATEGORICAL, categories)
    # Ordre explicite des colonnes = ordre utilisé à l'entraînement
    # (ml/delivery_delay.py: `features = CATEGORICAL_FEATURES + NUMERIC_FEATURES`).
    df = df[DELAY_CATEGORICAL + DELAY_NUMERIC]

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
    recent_avg_quantity: float | None = None,
) -> list[dict]:
    model = get_forecast_model()
    if model is None:
        return []

    categories = get_forecast_categories()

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
            "week_sin": np.sin(2 * np.pi * iso_week / 52),
            "week_cos": np.cos(2 * np.pi * iso_week / 52),
            # Pas d'historique produit-par-produit disponible à cet horizon :
            # on utilise la moyenne récente fournie par l'appelant (ou 0)
            # comme approximation du lag / de la moyenne glissante appris
            # à l'entraînement.
            "lag_1_quantity": recent_avg_quantity if recent_avg_quantity is not None else 0.0,
            "rolling_mean_4_quantity": recent_avg_quantity if recent_avg_quantity is not None else 0.0,
            "date": str(future_date),
        })

    df = pd.DataFrame(rows)
    df = _apply_training_categories(df, FORECAST_CATEGORICAL, categories)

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
