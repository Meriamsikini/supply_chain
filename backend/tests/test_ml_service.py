"""
Test de non-régression pour le bug XGBoost
`Found a category not in the training set: 'Central US'`
(voir README.md, section "Bugs corrigés").

Avant le fix, `predict_delay()` faisait `df[col] = df[col].astype("category")`
sur un DataFrame d'une seule ligne : pandas ne connaissait alors que la
valeur de cette ligne comme catégorie, ce qui ne correspondait plus à
l'encodage appris par XGBoost pendant `fit()` sur l'ensemble
d'entraînement, et la prédiction plantait — même pour des valeurs
parfaitement valides comme "Central US".

Exécution :
    cd backend && pytest tests/test_ml_service.py -v
"""
import sys
from pathlib import Path

import pandas as pd

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from services import ml_service  # noqa: E402


def test_apply_training_categories_reuses_full_training_category_set():
    # Catégories vues à l'entraînement (bien plus nombreuses qu'une seule
    # ligne d'inférence n'en verra jamais).
    categories = {
        "order_region": ["Central US", "West US", "East US", "South US"],
        "market": ["USCA", "Europe", "LATAM"],
    }

    # DataFrame d'une seule ligne, comme reçu depuis l'API /delivery/predict.
    df = pd.DataFrame([{"order_region": "Central US", "market": "USCA"}])

    out = ml_service._apply_training_categories(df, ["order_region", "market"], categories)

    # Avant le fix : `astype("category")` aurait donné à `order_region`
    # la seule catégorie ["Central US"], différente de l'encodage
    # d'entraînement -> XGBoost aurait rejeté la valeur.
    assert list(out["order_region"].cat.categories) == categories["order_region"]
    assert list(out["market"].cat.categories) == categories["market"]
    assert out["order_region"].iloc[0] == "Central US"


def test_apply_training_categories_handles_unseen_value_gracefully():
    categories = {"order_region": ["Central US", "West US"]}
    df = pd.DataFrame([{"order_region": "Région jamais vue à l'entraînement"}])

    out = ml_service._apply_training_categories(df, ["order_region"], categories)

    # Une valeur inconnue ne doit plus jamais faire planter l'API : on
    # retombe sur la catégorie la plus fréquente à l'entraînement plutôt
    # que de laisser XGBoost lever une exception.
    assert out["order_region"].iloc[0] == "Central US"
    assert list(out["order_region"].cat.categories) == categories["order_region"]
