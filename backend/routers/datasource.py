"""
Endpoint de transparence : prouve que le backend est connecté à BigQuery.
Retourne les informations de connexion, les tables interrogées et les comptes de lignes.
"""
import os
import time
from pathlib import Path

from fastapi import APIRouter

from services.data_service import PROJECT_ID, MARTS_DATASET, get_orders, get_web_traffic

router = APIRouter()


@router.get("/info")
def get_datasource_info():
    """Retourne les métadonnées de la connexion BigQuery."""
    creds_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "non défini")
    df = get_orders()

    # Détecter si les données viennent de BigQuery ou Parquet
    is_bigquery = "product_key" in df.columns  # colonne présente seulement via BQ JOIN

    return {
        "source": "BigQuery" if is_bigquery else "Parquet (fallback)",
        "gcp_project":  PROJECT_ID,
        "bq_dataset":   MARTS_DATASET,
        "credentials_file": Path(creds_path).name if creds_path != "non défini" else "non défini",
        "tables_used": [
            "fact_sales",
            "dim_product",
            "dim_customer",
            "dim_region",
            "dim_date",
            "dim_shipping",
            "fact_web_traffic",
            "dim_page",
        ],
        "rows_loaded": {
            "fact_sales_joined": len(df),
        },
        "columns_available": sorted(df.columns.tolist()),
    }


@router.get("/tables")
def get_table_stats():
    """Interroge BigQuery en temps réel pour retourner les statistiques des tables."""
    start = time.time()
    try:
        from google.cloud import bigquery
        client = bigquery.Client(project=PROJECT_ID)

        tables = ["fact_sales", "fact_web_traffic", "dim_product",
                  "dim_customer", "dim_region", "dim_date", "dim_shipping", "dim_page"]

        stats = []
        for table in tables:
            query = f"SELECT COUNT(*) as n FROM `{PROJECT_ID}.{MARTS_DATASET}.{table}`"
            result = list(client.query(query).result())
            stats.append({
                "table": f"{PROJECT_ID}.{MARTS_DATASET}.{table}",
                "row_count": result[0].n,
            })

        return {
            "status": "connected",
            "gcp_project": PROJECT_ID,
            "dataset": MARTS_DATASET,
            "query_time_sec": round(time.time() - start, 2),
            "tables": stats,
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}


@router.get("/live-query")
def run_live_query():
    """Exécute une requête BigQuery en direct et retourne le résultat (preuve de connexion live)."""
    try:
        from google.cloud import bigquery
        client = bigquery.Client(project=PROJECT_ID)

        query = f"""
        SELECT
            s.delivery_status,
            COUNT(*) as nb_commandes,
            ROUND(SUM(f.sales), 2) as ca_total,
            ROUND(AVG(f.late_delivery_risk) * 100, 2) as taux_retard_pct
        FROM `{PROJECT_ID}.{MARTS_DATASET}.fact_sales` f
        JOIN `{PROJECT_ID}.{MARTS_DATASET}.dim_shipping` s USING(shipping_key)
        GROUP BY s.delivery_status
        ORDER BY nb_commandes DESC
        """
        rows = list(client.query(query).result())
        return {
            "status": "live_query_success",
            "source": f"BigQuery — {PROJECT_ID}.{MARTS_DATASET}",
            "query_description": "GROUP BY delivery_status sur fact_sales JOIN dim_shipping",
            "results": [dict(row) for row in rows],
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}
