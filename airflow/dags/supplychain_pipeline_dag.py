"""
DAG Airflow orchestrant le pipeline Supply Chain BI de bout en bout :

    1. ETL           : nettoyage des CSV bruts -> Parquet (scripts/etl.py)
    2. MinIO         : upload des Parquet nettoyés (scripts/minio_loader.py)
    3. BigQuery      : chargement de MinIO vers les tables raw
                       (scripts/load_to_bigquery.py)
    4. dbt           : dbt deps -> dbt run -> dbt test
                       (construction des tables staging + marts,
                       supplychain_dbt/)
    5. Machine Learning : ré-entraînement des deux modèles
                       (ml/delivery_delay.py, ml/demand_forecasting.py)
    6. Reload        : appel de l'API backend (POST /api/monitoring/reload)
                       pour que les nouveaux artefacts (*.joblib,
                       *_categories.json, *_metrics.json) et les données
                       soient pris en compte sans redémarrer le service.

Pré-requis :
    - Airflow >= 2.7 (utilise le paramètre `schedule`).
    - Les variables d'environnement du projet (GCP_PROJECT_ID,
      BQ_RAW_DATASET, BQ_MARTS_DATASET, MINIO_*, GOOGLE_APPLICATION_CREDENTIALS,
      ...) doivent être accessibles depuis l'environnement où tournent le
      scheduler et les workers Airflow (via `.env`, Airflow Connections/
      Variables, ou des secrets montés dans le conteneur).
    - `SUPPLYCHAIN_PROJECT_ROOT` doit pointer vers la racine du repo
      Supplychain-platform (là où se trouvent `scripts/`, `ml/` et
      `supplychain_dbt/`).
    - dbt (dbt-core + dbt-bigquery) et les dépendances Python du projet
      (backend/requirements.txt) doivent être installés dans l'environnement
      d'exécution des tâches (venv, image Docker custom, ou KubernetesPodOperator
      selon votre setup Airflow).

Ce DAG utilise volontairement des BashOperator plutôt que des imports
Python directs : cela évite de faire dépendre le scheduler Airflow des
lourdes dépendances ML (xgboost, shap, google-cloud-bigquery, ...) et
respecte le découpage du repo (scripts/, ml/, supplychain_dbt/ restent
indépendants d'Airflow).
"""
from __future__ import annotations

import os
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.bash import BashOperator

# ---------------------------------------------------------------------------
# Configuration (surchargeable via variables d'environnement Airflow)
# ---------------------------------------------------------------------------

PROJECT_ROOT = os.environ.get("SUPPLYCHAIN_PROJECT_ROOT", "/opt/supplychain-platform")
PYTHON_BIN = os.environ.get("SUPPLYCHAIN_PYTHON_BIN", "python")
DBT_BIN = os.environ.get("SUPPLYCHAIN_DBT_BIN", "dbt")
DBT_PROJECT_DIR = f"{PROJECT_ROOT}/supplychain_dbt"
DBT_PROFILES_DIR = os.environ.get("DBT_PROFILES_DIR", os.path.expanduser("~/.dbt"))
BACKEND_URL = os.environ.get("SUPPLYCHAIN_BACKEND_URL", "http://backend:8000")

default_args = {
    "owner": "data-platform",
    "depends_on_past": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
    "email_on_failure": False,
}

with DAG(
    dag_id="supplychain_bi_pipeline",
    description="ETL -> MinIO -> BigQuery -> dbt -> entraînement des modèles ML -> reload API",
    default_args=default_args,
    schedule="0 3 * * *",  # tous les jours à 3h du matin
    start_date=datetime(2025, 1, 1),
    catchup=False,
    max_active_runs=1,
    tags=["supplychain", "etl", "dbt", "ml"],
) as dag:

    etl = BashOperator(
        task_id="etl_clean_raw_data",
        bash_command=f"cd '{PROJECT_ROOT}' && {PYTHON_BIN} scripts/etl.py",
    )

    upload_to_minio = BashOperator(
        task_id="upload_parquet_to_minio",
        bash_command=f"cd '{PROJECT_ROOT}' && {PYTHON_BIN} scripts/minio_loader.py",
    )

    load_to_bigquery = BashOperator(
        task_id="load_minio_to_bigquery",
        bash_command=f"cd '{PROJECT_ROOT}' && {PYTHON_BIN} scripts/load_to_bigquery.py",
    )

    dbt_deps = BashOperator(
        task_id="dbt_deps",
        bash_command=f"cd '{DBT_PROJECT_DIR}' && '{DBT_BIN}' deps --profiles-dir '{DBT_PROFILES_DIR}'",
    )

    dbt_run = BashOperator(
        task_id="dbt_run",
        bash_command=f"cd '{DBT_PROJECT_DIR}' && '{DBT_BIN}' run --profiles-dir '{DBT_PROFILES_DIR}'",
    )

    dbt_test = BashOperator(
        task_id="dbt_test",
        bash_command=f"cd '{DBT_PROJECT_DIR}' && '{DBT_BIN}' test --profiles-dir '{DBT_PROFILES_DIR}'",
    )

    train_delivery_delay = BashOperator(
        task_id="train_delivery_delay_model",
        bash_command=f"cd '{PROJECT_ROOT}' && {PYTHON_BIN} -m ml.delivery_delay",
    )

    train_demand_forecasting = BashOperator(
        task_id="train_demand_forecasting_model",
        bash_command=f"cd '{PROJECT_ROOT}' && {PYTHON_BIN} -m ml.demand_forecasting",
    )

    reload_backend = BashOperator(
        task_id="reload_backend_models",
        bash_command=(
            f"{PYTHON_BIN} -c \"import urllib.request; "
            f"urllib.request.urlopen(urllib.request.Request("
            f"'{BACKEND_URL}/api/monitoring/reload', method='POST'), "
            f"timeout=30).read()\""
        ),
        # Si le backend n'est pas joignable (ex. environnement de dev sans
        # API démarrée), on ne fait pas échouer tout le DAG pour autant.
        trigger_rule="all_done",
    )

    (
        etl
        >> upload_to_minio
        >> load_to_bigquery
        >> dbt_deps
        >> dbt_run
        >> dbt_test
        >> [train_delivery_delay, train_demand_forecasting]
        >> reload_backend
    )
