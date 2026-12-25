"""
Entraînement du modèle de classification "retard de livraison".

Changements par rapport à la version d'origine (voir README.md) :
  1. Sauvegarde des catégories vues à l'entraînement
     (`delivery_delay_categories.json`) pour que l'API backend puisse
     encoder ses features exactement comme à l'entraînement. C'est ce qui
     provoquait l'erreur XGBoost
     `Found a category not in the training set: 'Central US'` en
     production.
  2. Nouvelles features temporelles (mois / trimestre / jour de semaine)
     en plus des features d'origine.
  3. `scale_pos_weight` pour corriger le déséquilibre de classes
     (retards minoritaires).
  4. Recherche d'hyperparamètres (`RandomizedSearchCV`, validation
     croisée stratifiée, optimisation du ROC-AUC) au lieu de valeurs
     fixées à la main.
  5. Ajout du early stopping (absent du modèle d'origine) et de métriques
     supplémentaires (PR-AUC), plus utiles qu'accuracy/F1 seuls sur un
     problème déséquilibré.
"""
import json
from pathlib import Path

import joblib
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    accuracy_score,
    average_precision_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import RandomizedSearchCV, StratifiedKFold, train_test_split
from xgboost import XGBClassifier

from ml.data import get_base_dataframe

ARTIFACTS_DIR = Path(__file__).parent / "artifacts"
ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)

RANDOM_STATE = 42

CATEGORICAL_FEATURES = [
    "shipping_mode", "market", "order_region", "order_country",
    "category_name", "department_name", "product_name", "customer_segment",
]
NUMERIC_FEATURES = [
    "order_item_quantity", "order_item_discount_rate", "sales", "days_for_shipment_scheduled",
    "order_month", "order_quarter", "order_weekday",
]
TARGET = "late_delivery_risk"


def prepare_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for col in CATEGORICAL_FEATURES:
        df[col] = df[col].astype("category")
    return df


def save_category_mappings(df: pd.DataFrame) -> None:
    """Fige l'encodage catégoriel appris à l'entraînement.

    XGBoost (`enable_categorical=True`) valide, au moment de la
    prédiction, que les catégories rencontrées font bien partie de
    celles vues pendant `fit()`. Reconstruire un DataFrame d'une seule
    ligne côté API et lui appliquer `.astype("category")` ne conserve
    que la valeur de cette ligne : l'encodage change et XGBoost rejette
    des valeurs pourtant valides. On exporte donc ici, une bonne fois
    pour toutes, la liste ordonnée des catégories par colonne.
    """
    mapping = {col: df[col].cat.categories.tolist() for col in CATEGORICAL_FEATURES}
    with open(ARTIFACTS_DIR / "delivery_delay_categories.json", "w") as f:
        json.dump(mapping, f, indent=2)


def split_70_15_15(X, y):
    X_train, X_rest, y_train, y_rest = train_test_split(
        X, y, test_size=0.30, stratify=y, random_state=RANDOM_STATE
    )
    X_val, X_test, y_val, y_test = train_test_split(
        X_rest, y_rest, test_size=0.50, stratify=y_rest, random_state=RANDOM_STATE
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
        "pr_auc": float(average_precision_score(y, proba)),
    }


def tune_hyperparameters(X_train, y_train, scale_pos_weight: float) -> dict:
    param_distributions = {
        "n_estimators": [200, 300, 400, 600, 800],
        "max_depth": [3, 4, 5, 6, 8],
        "learning_rate": [0.01, 0.02, 0.05, 0.08, 0.1],
        "subsample": [0.6, 0.7, 0.8, 0.9, 1.0],
        "colsample_bytree": [0.6, 0.7, 0.8, 0.9, 1.0],
        "min_child_weight": [1, 3, 5, 7, 10],
        "reg_lambda": [0.5, 1.0, 2.0, 5.0, 10.0],
        "reg_alpha": [0, 0.1, 0.5, 1.0],
        "gamma": [0, 0.1, 0.5, 1.0],
    }

    base_model = XGBClassifier(
        tree_method="hist",
        enable_categorical=True,
        eval_metric="logloss",
        scale_pos_weight=scale_pos_weight,
        random_state=RANDOM_STATE,
    )

    search = RandomizedSearchCV(
        base_model,
        param_distributions=param_distributions,
        n_iter=30,
        scoring="roc_auc",
        cv=StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE),
        random_state=RANDOM_STATE,
        n_jobs=-1,
        verbose=1,
    )
    search.fit(X_train, y_train)
    print(f"Meilleurs hyperparamètres : {search.best_params_}")
    print(f"Meilleur ROC-AUC (validation croisée) : {search.best_score_:.4f}")
    return search.best_params_


def main():
    print("Chargement des données depuis BigQuery...")
    df = get_base_dataframe()
    df = prepare_features(df)
    save_category_mappings(df)

    features = CATEGORICAL_FEATURES + NUMERIC_FEATURES
    X, y = df[features], df[TARGET]

    print(f"Taux de classe positive (retard) : {y.mean():.3f}")
    scale_pos_weight = float((y == 0).sum() / max((y == 1).sum(), 1))
    print(f"scale_pos_weight utilisé : {scale_pos_weight:.3f}")

    X_train, X_val, X_test, y_train, y_val, y_test = split_70_15_15(X, y)
    print(f"Train: {len(X_train)} | Val: {len(X_val)} | Test: {len(X_test)}")

    best_params = tune_hyperparameters(X_train, y_train, scale_pos_weight)

    model = XGBClassifier(
        **best_params,
        tree_method="hist",
        enable_categorical=True,
        eval_metric="logloss",
        scale_pos_weight=scale_pos_weight,
        early_stopping_rounds=30,
        random_state=RANDOM_STATE,
    )
    model.fit(X_train, y_train, eval_set=[(X_val, y_val)], verbose=False)
    print(f"Arrêt anticipé à l'itération : {model.best_iteration}")

    metrics = {
        "train": evaluate(model, X_train, y_train),
        "validation": evaluate(model, X_val, y_val),
        "test": evaluate(model, X_test, y_test),
        "baseline_majority_class_rate": float(max(y.mean(), 1 - y.mean())),
        "best_params": best_params,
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
