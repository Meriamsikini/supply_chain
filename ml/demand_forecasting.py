"""
Entraînement du modèle de régression "prévision de la demande".

Changements par rapport à la version d'origine (voir README.md) :
  1. Sauvegarde des catégories vues à l'entraînement
     (`demand_forecasting_categories.json`), pour la même raison que le
     modèle de retard de livraison (cf. ml/delivery_delay.py).
  2. Nouvelles features :
       - `lag_1_quantity` / `rolling_mean_4_quantity` : demande passée du
         même produit (feature la plus prédictive pour une série
         temporelle, absente du modèle d'origine).
       - `week_sin` / `week_cos` : encodage cyclique de la semaine de
         l'année (évite que la semaine 52 et la semaine 1 soient traitées
         comme "loin" l'une de l'autre).
  3. Recherche d'hyperparamètres avec `TimeSeriesSplit` (au lieu de
     valeurs fixées à la main), pour respecter la nature chronologique
     des données pendant la validation croisée.
  4. Ajout du MAPE aux métriques (RMSE/MAE ne disent pas si l'erreur est
     grande ou petite *relativement* à la demande réelle).
"""
import json
from pathlib import Path

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_absolute_percentage_error, mean_squared_error, r2_score
from sklearn.model_selection import RandomizedSearchCV, TimeSeriesSplit
from xgboost import XGBRegressor

from ml.data import get_base_dataframe

ARTIFACTS_DIR = Path(__file__).parent / "artifacts"
ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)

RANDOM_STATE = 42

CATEGORICAL_FEATURES = ["category_name", "department_name", "market", "shipping_mode", "season"]
NUMERIC_FEATURES = [
    "sales", "benefit_per_order", "order_item_discount", "week_of_year", "month", "year",
    "week_sin", "week_cos", "lag_1_quantity", "rolling_mean_4_quantity",
]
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


def add_engineered_features(df: pd.DataFrame) -> pd.DataFrame:
    """Ajoute les features de séries temporelles (lag, moyenne glissante,
    encodage cyclique). Le tri par produit/semaine est indispensable ici :
    `shift(1)` garantit qu'on n'utilise jamais que le passé de chaque
    produit (pas de fuite d'information depuis le futur).
    """
    df = df.sort_values(["product_key", "iso_year", "iso_week"]).reset_index(drop=True)

    df["lag_1_quantity"] = df.groupby("product_key")["order_item_quantity"].shift(1)
    df["rolling_mean_4_quantity"] = df.groupby("product_key")["order_item_quantity"].transform(
        lambda s: s.shift(1).rolling(window=4, min_periods=1).mean()
    )

    # Produits sans historique (première semaine observée) : on retombe
    # sur la moyenne globale plutôt que de laisser un NaN.
    global_mean = float(df["order_item_quantity"].mean())
    df["lag_1_quantity"] = (
    df["lag_1_quantity"]
    .astype(float)
    .fillna(global_mean)
)
    df["rolling_mean_4_quantity"] = df["rolling_mean_4_quantity"].fillna(global_mean)

    df["week_sin"] = np.sin(2 * np.pi * df["week_of_year"] / 52)
    df["week_cos"] = np.cos(2 * np.pi * df["week_of_year"] / 52)

    return df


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


def save_category_mappings(df: pd.DataFrame) -> None:
    """Voir ml/delivery_delay.py::save_category_mappings pour le détail du
    problème que ceci résout côté API (backend/services/ml_service.py).
    """
    mapping = {col: df[col].cat.categories.tolist() for col in CATEGORICAL_FEATURES}
    with open(ARTIFACTS_DIR / "demand_forecasting_categories.json", "w") as f:
        json.dump(mapping, f, indent=2)


def evaluate(model, X, y) -> dict:
    preds = model.predict(X)
    metrics = {
        "rmse": float(np.sqrt(mean_squared_error(y, preds))),
        "mae": float(mean_absolute_error(y, preds)),
        "r2": float(r2_score(y, preds)),
    }
    try:
        # MAPE explose si beaucoup de valeurs réelles sont proches de 0 ;
        # on l'expose quand même (utile pour comparer des runs entre eux)
        # mais on ne bloque jamais l'entraînement dessus.
        metrics["mape"] = float(mean_absolute_percentage_error(y, preds))
    except Exception:
        metrics["mape"] = None
    return metrics


def tune_hyperparameters(X_train, y_train) -> dict:
    param_distributions = {
        "n_estimators": [300, 500, 800, 1000, 1500],
        "max_depth": [3, 4, 5, 6, 8],
        "learning_rate": [0.01, 0.02, 0.03, 0.05, 0.08],
        "subsample": [0.6, 0.7, 0.8, 0.9, 1.0],
        "colsample_bytree": [0.6, 0.7, 0.8, 0.9, 1.0],
        "min_child_weight": [1, 3, 5, 7, 10],
        "reg_lambda": [0.5, 1.0, 2.0, 5.0, 10.0],
        "reg_alpha": [0, 0.1, 0.5, 1.0],
    }

    base_model = XGBRegressor(
        tree_method="hist",
        enable_categorical=True,
        random_state=RANDOM_STATE,
    )

    # TimeSeriesSplit respecte l'ordre chronologique : chaque pli de
    # validation ne contient que des semaines postérieures à son
    # pli d'entraînement, contrairement à un KFold classique qui
    # mélangerait passé et futur pendant la recherche d'hyperparamètres.
    search = RandomizedSearchCV(
        base_model,
        param_distributions=param_distributions,
        n_iter=30,
        scoring="neg_root_mean_squared_error",
        cv=TimeSeriesSplit(n_splits=5),
        random_state=RANDOM_STATE,
        n_jobs=-1,
        verbose=1,
    )
    search.fit(X_train, y_train)
    print(f"Meilleurs hyperparamètres : {search.best_params_}")
    print(f"Meilleur RMSE (validation croisée) : {-search.best_score_:.3f}")
    return search.best_params_


def main():
    print("Chargement des données depuis BigQuery...")
    raw = get_base_dataframe()

    print("Agrégation hebdomadaire par produit...")
    weekly = build_weekly_demand(raw)
    weekly = add_engineered_features(weekly)
    print(f"{len(weekly)} lignes (produit x semaine)")

    weekly = prepare_features(weekly)
    save_category_mappings(weekly)

    train, val, test = chronological_split(weekly)
    print(f"Train: {len(train)} | Val: {len(val)} | Test: {len(test)}")

    features = CATEGORICAL_FEATURES + NUMERIC_FEATURES

    X_train, y_train = train[features], train[TARGET]
    X_val, y_val = val[features], val[TARGET]
    X_test, y_test = test[features], test[TARGET]

    best_params = tune_hyperparameters(X_train, y_train)

    model = XGBRegressor(
        **best_params,
        tree_method="hist",
        enable_categorical=True,
        early_stopping_rounds=30,
        random_state=RANDOM_STATE,
    )
    model.fit(X_train, y_train, eval_set=[(X_val, y_val)], verbose=False)
    print(f"Arrêt anticipé à l'itération : {model.best_iteration}")

    metrics = {
        "train": evaluate(model, X_train, y_train),
        "validation": evaluate(model, X_val, y_val),
        "test": evaluate(model, X_test, y_test),
        "best_params": best_params,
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
