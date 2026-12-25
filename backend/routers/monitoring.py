import datetime

from fastapi import APIRouter

from services.data_service import get_model_metrics, reload_data
from services.ml_service import get_feature_importances, reload_models

router = APIRouter()

_TRAINING_HISTORY = [
    {"run_id": "run_001", "model": "delivery_delay", "date": "2025-01-10", "status": "success",
     "accuracy": 0.693, "f1": 0.673, "roc_auc": 0.734},
    {"run_id": "run_002", "model": "demand_forecasting", "date": "2025-01-10", "status": "success",
     "rmse": 82.99, "mae": 46.58, "r2": 0.601},
    {"run_id": "run_003", "model": "delivery_delay", "date": "2025-03-15", "status": "success",
     "accuracy": 0.693, "f1": 0.673, "roc_auc": 0.734},
    {"run_id": "run_004", "model": "demand_forecasting", "date": "2025-03-15", "status": "success",
     "rmse": 82.99, "mae": 46.58, "r2": 0.601},
]


@router.get("/models")
def get_models():
    metrics = get_model_metrics()
    result = []
    for name, data in metrics.items():
        entry = {
            "name": name,
            "type": "classifier" if name == "delivery_delay" else "regressor",
            "status": "active",
            "last_trained": "2025-01-10",
            "metrics": data,
        }
        result.append(entry)
    return result


@router.get("/metrics/{model_name}")
def get_metrics(model_name: str):
    metrics = get_model_metrics()
    if model_name not in metrics:
        return {"error": f"Model '{model_name}' not found"}
    return {
        "model": model_name,
        "metrics": metrics[model_name],
        "feature_importances": get_feature_importances(model_name),
    }


@router.get("/history")
def get_training_history():
    return _TRAINING_HISTORY


@router.get("/experiments")
def get_experiments():
    return [
        {
            "experiment_id": "exp_001",
            "name": "Delivery Delay Classifier",
            "model_type": "XGBClassifier",
            "n_estimators": 300,
            "max_depth": 6,
            "learning_rate": 0.05,
            "best_metric": "roc_auc",
            "best_value": 0.734,
            "created_at": "2025-01-10T09:00:00",
        },
        {
            "experiment_id": "exp_002",
            "name": "Demand Forecasting Regressor",
            "model_type": "XGBRegressor",
            "n_estimators": 1000,
            "max_depth": 4,
            "learning_rate": 0.03,
            "best_metric": "rmse",
            "best_value": 82.99,
            "created_at": "2025-01-10T10:30:00",
        },
    ]


@router.post("/reload")
def reload_models_and_data():
    """Vide les caches en mémoire (modèles ML + DataFrames) sans redémarrer
    le processus. Appelé par le DAG Airflow (`supplychain_bi_pipeline`)
    juste après le ré-entraînement des modèles, pour que l'API serve
    immédiatement les nouveaux artefacts (*.joblib, *_categories.json,
    *_metrics.json) et les données fraîchement rechargées depuis BigQuery.
    """
    reload_models()
    reload_data()
    return {"status": "reloaded", "reloaded_at": datetime.datetime.utcnow().isoformat()}
