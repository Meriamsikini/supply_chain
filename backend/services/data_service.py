"""
Data service — BigQuery comme source principale, Parquet en fallback.
Les DataFrames sont mis en cache en mémoire (lru_cache) pour éviter
de requêter BigQuery à chaque appel API.

FIX (voir README.md) :
    `_load_orders_fallback()` ne créait jamais la colonne `order_date`,
    utilisée par `revenue_trend`, `monthly_delay_rate` et
    `historical_demand_by_category`. Dès que le fallback Parquet était
    déclenché (BigQuery indisponible / échec de connexion), ces trois
    endpoints renvoyaient une 500 (`KeyError: ['order_date']`).
    On garantit maintenant la présence de `order_date` quelle que soit
    la source de données via `_ensure_order_date()`.
"""
import json
import os
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent.parent / ".env")

BASE_DIR = Path(__file__).parent.parent.parent
DATA_DIR = BASE_DIR / "data" / "cleaned"
ML_DIR   = BASE_DIR / "ml" / "artifacts"

PROJECT_ID    = os.getenv("GCP_PROJECT_ID", "supplychainproject-500320")
MARTS_DATASET = os.getenv("BQ_MARTS_DATASET", "supplychain_marts")

SEASON_BY_MONTH = {
    12: "winter", 1: "winter", 2: "winter",
    3: "spring", 4: "spring", 5: "spring",
    6: "summer", 7: "summer", 8: "summer",
    9: "autumn", 10: "autumn", 11: "autumn",
}

# ── BigQuery query (même que ml/data.py) ─────────────────────────────────────

BQ_QUERY = f"""
SELECT
    f.order_id,
    f.order_item_id,
    f.sales,
    f.benefit_per_order,
    f.order_item_quantity,
    f.order_item_discount,
    f.order_item_discount_rate,
    f.order_item_total,
    f.order_profit_per_order,
    f.days_for_shipping_real,
    f.days_for_shipment_scheduled,
    f.late_delivery_risk,
    p.product_key,
    p.product_name,
    p.category_name,
    p.department_name,
    p.product_price,
    c.customer_segment,
    r.market,
    r.order_region,
    r.order_country,
    d.date_key,
    d.full_date,
    d.year,
    d.month,
    d.week,
    d.weekday,
    s.shipping_mode,
    s.delivery_status
FROM `{PROJECT_ID}.{MARTS_DATASET}.fact_sales` f
JOIN `{PROJECT_ID}.{MARTS_DATASET}.dim_product`  p USING(product_key)
JOIN `{PROJECT_ID}.{MARTS_DATASET}.dim_customer` c USING(customer_key)
JOIN `{PROJECT_ID}.{MARTS_DATASET}.dim_region`   r USING(region_key)
JOIN `{PROJECT_ID}.{MARTS_DATASET}.dim_date`     d USING(date_key)
JOIN `{PROJECT_ID}.{MARTS_DATASET}.dim_shipping` s USING(shipping_key)
"""

WEB_QUERY = f"""
SELECT
    t.traffic_id,
    t.hour,
    t.page_views,
    t.add_to_cart,
    pg.url       AS page_url,
    pg.page_action,
    dep.department,
    dep.category,
    d.full_date
FROM `{PROJECT_ID}.{MARTS_DATASET}.fact_web_traffic` t
JOIN `{PROJECT_ID}.{MARTS_DATASET}.dim_page`       pg  USING(page_key)
JOIN `{PROJECT_ID}.{MARTS_DATASET}.dim_department` dep USING(department_key)
JOIN `{PROJECT_ID}.{MARTS_DATASET}.dim_date`       d   USING(date_key)
"""


def _load_from_bigquery(query: str) -> pd.DataFrame:
    """Charge un DataFrame depuis BigQuery."""
    from google.cloud import bigquery
    client = bigquery.Client(project=PROJECT_ID)
    df = client.query(query).to_dataframe()
    return df


def _ensure_order_date(df: pd.DataFrame) -> pd.DataFrame:
    """Garantit la présence d'une colonne `order_date` exploitable.

    Peu importe le chemin de chargement emprunté (BigQuery ou fallback
    Parquet), tout le reste du service (revenue_trend, monthly_delay_rate,
    historical_demand_by_category, ...) suppose l'existence de cette
    colonne. On la dérive de `full_date` si besoin, ce qui évite le
    `KeyError: ['order_date']` observé quand seul le fallback Parquet
    tournait correctement.
    """
    if "order_date" not in df.columns:
        if "full_date" in df.columns:
            df["order_date"] = df["full_date"]
        else:
            df["order_date"] = pd.NaT
    return df


def _load_orders_fallback() -> pd.DataFrame:
    """Fallback : lecture depuis Parquet local."""
    df = pd.read_parquet(DATA_DIR / "orders_clean.parquet")
    date_col = next((c for c in df.columns if "order_date" in c), None)
    if date_col:
        df["full_date"] = pd.to_datetime(df[date_col], errors="coerce")
    df = _ensure_order_date(df)
    return df


def _load_logs_fallback() -> pd.DataFrame:
    try:
        return pd.read_parquet(DATA_DIR / "logs_clean.parquet")
    except Exception:
        return pd.DataFrame()


# ── Chargement avec cache ─────────────────────────────────────────────────────

@lru_cache(maxsize=1)
def get_orders() -> pd.DataFrame:
    """Charge fact_sales + dimensions depuis BigQuery (ou Parquet en fallback)."""
    try:
        print("[data_service] Chargement depuis BigQuery...")
        df = _load_from_bigquery(BQ_QUERY)
        df["full_date"] = pd.to_datetime(df["full_date"], errors="coerce")
        df["order_date"] = df["full_date"]
        print(f"[data_service] BigQuery OK — {len(df):,} lignes chargées")
        return _ensure_order_date(df)
    except Exception as e:
        print(f"[data_service] BigQuery échoué ({e}), fallback Parquet")
        return _load_orders_fallback()


@lru_cache(maxsize=1)
def get_web_traffic() -> pd.DataFrame:
    """Charge fact_web_traffic depuis BigQuery."""
    try:
        print("[data_service] Chargement web traffic depuis BigQuery...")
        df = _load_from_bigquery(WEB_QUERY)
        df["full_date"] = pd.to_datetime(df["full_date"], errors="coerce")
        print(f"[data_service] Web traffic OK — {len(df):,} lignes")
        return df
    except Exception as e:
        print(f"[data_service] Web traffic échoué ({e}), fallback logs Parquet")
        return _load_logs_fallback()


@lru_cache(maxsize=1)
def get_model_metrics() -> dict:
    metrics: dict = {}
    for name in ["delivery_delay", "demand_forecasting"]:
        path = ML_DIR / f"{name}_metrics.json"
        if path.exists():
            with open(path) as f:
                metrics[name] = json.load(f)
    return metrics


def reload_data() -> None:
    """Vide les caches en mémoire pour forcer un rechargement des données.

    Utile après un ré-entraînement des modèles / un nouveau run dbt
    (voir `airflow/dags/supplychain_pipeline_dag.py` et
    `/api/monitoring/reload`) sans avoir à redémarrer le processus backend.
    """
    get_orders.cache_clear()
    get_web_traffic.cache_clear()
    get_model_metrics.cache_clear()


# ── Dashboard KPIs ────────────────────────────────────────────────────────────

def compute_kpis() -> dict:
    df = get_orders()
    return {
        "total_revenue":       round(float(df["sales"].sum()), 2),
        "total_profit":        round(float(df["order_profit_per_order"].sum()), 2),
        "total_orders":        int(df["order_id"].nunique()) if "order_id" in df.columns else len(df),
        "total_items":         int(df["order_item_quantity"].sum()),
        "delay_rate":          round(float(df["late_delivery_risk"].mean()) * 100, 2),
        "avg_shipping_days":   round(float(df["days_for_shipment_scheduled"].mean()), 1),
        "source": "BigQuery" if "product_key" in df.columns else "Parquet",
    }


def revenue_trend(granularity: str = "month") -> list[dict]:
    df = _ensure_order_date(get_orders()).dropna(subset=["order_date"])
    df["period"] = (
        df["order_date"].dt.to_period("M").astype(str)
        if granularity == "month"
        else df["order_date"].dt.to_period("Q").astype(str)
    )
    return (
        df.groupby("period")
        .agg(revenue=("sales", "sum"), profit=("order_profit_per_order", "sum"))
        .reset_index()
        .sort_values("period")
        .to_dict(orient="records")
    )


def orders_by_region() -> list[dict]:
    df = get_orders()
    col = "order_region" if "order_region" in df.columns else "market"
    return (
        df.groupby(col)["order_item_quantity"]
        .sum()
        .reset_index()
        .rename(columns={col: "region", "order_item_quantity": "orders"})
        .sort_values("orders", ascending=False)
        .head(10)
        .to_dict(orient="records")
    )


def orders_by_status() -> list[dict]:
    df = get_orders()
    col = next((c for c in ["delivery_status", "order_status", "type"] if c in df.columns), None)
    if col is None:
        return []
    return (
        df.groupby(col)
        .size()
        .reset_index(name="count")
        .rename(columns={col: "status"})
        .to_dict(orient="records")
    )


def monthly_delay_rate() -> list[dict]:
    df = _ensure_order_date(get_orders()).dropna(subset=["order_date"])
    df["period"] = df["order_date"].dt.to_period("M").astype(str)
    return (
        df.groupby("period")["late_delivery_risk"]
        .mean().mul(100).round(2)
        .reset_index()
        .rename(columns={"late_delivery_risk": "delay_rate"})
        .sort_values("period")
        .to_dict(orient="records")
    )


# ── Forecast ──────────────────────────────────────────────────────────────────

def historical_demand_by_category() -> list[dict]:
    df = _ensure_order_date(get_orders()).dropna(subset=["order_date"])
    df["period"] = df["order_date"].dt.to_period("M").astype(str)
    col = "category_name" if "category_name" in df.columns else "department_name"
    return (
        df.groupby(["period", col])["order_item_quantity"]
        .sum()
        .reset_index()
        .rename(columns={col: "category", "order_item_quantity": "quantity"})
        .sort_values("period")
        .to_dict(orient="records")
    )


def forecast_context_for_model() -> pd.DataFrame:
    df = get_orders()
    cat_cols = [c for c in ["category_name", "department_name", "market", "shipping_mode"] if c in df.columns]
    num_cols = [c for c in ["sales", "benefit_per_order", "order_item_discount"] if c in df.columns]
    if not cat_cols:
        return pd.DataFrame()
    return df.groupby(cat_cols)[num_cols].mean().reset_index()


# ── Inventory ─────────────────────────────────────────────────────────────────

def compute_inventory_risks(top_n: int = 50) -> list[dict]:
    df = get_orders()
    prod_col = "product_name" if "product_name" in df.columns else "product_card_id"
    cat_col  = "category_name" if "category_name" in df.columns else "department_name"

    group_cols = [prod_col] + ([cat_col] if cat_col in df.columns else [])
    grouped = df.groupby(group_cols).agg(
        avg_demand=("order_item_quantity", "mean"),
        std_demand=("order_item_quantity", "std"),
        total_sold=("order_item_quantity", "sum"),
        avg_lead_time=("days_for_shipment_scheduled", "mean"),
        delay_rate=("late_delivery_risk", "mean"),
    ).reset_index()

    grouped["std_demand"] = grouped["std_demand"].fillna(0)
    z = 1.65
    grouped["safety_stock"]  = (z * grouped["std_demand"] * np.sqrt(grouped["avg_lead_time"])).round(1)
    grouped["reorder_point"] = (grouped["avg_demand"] * grouped["avg_lead_time"] + grouped["safety_stock"]).round(1)
    grouped["stockout_risk_score"] = (
        grouped["delay_rate"] * 0.4 + (grouped["std_demand"] / (grouped["avg_demand"] + 1)) * 0.6
    ).round(3)

    grouped = grouped.sort_values("stockout_risk_score", ascending=False).head(top_n)
    grouped.rename(columns={prod_col: "product", cat_col: "category"}, inplace=True)
    return grouped.fillna(0).to_dict(orient="records")


# ── Web Analytics ─────────────────────────────────────────────────────────────

def compute_web_kpis() -> dict:
    df = get_web_traffic()
    if df.empty:
        return {"total_visits": 0, "total_page_views": 0, "total_add_to_cart": 0, "top_pages": [], "source": "none"}

    total_visits      = len(df)
    total_page_views  = int(df["page_views"].sum())  if "page_views"  in df.columns else 0
    total_add_to_cart = int(df["add_to_cart"].sum()) if "add_to_cart" in df.columns else 0

    top_pages = []
    if "page_url" in df.columns:
        top_pages = (
            df.groupby("page_url")["page_views"]
            .sum()
            .reset_index(name="visits")
            .sort_values("visits", ascending=False)
            .head(10)
            .rename(columns={"page_url": "page"})
            .to_dict(orient="records")
        )

    return {
        "total_visits":      total_visits,
        "total_page_views":  total_page_views,
        "total_add_to_cart": total_add_to_cart,
        "top_pages":         top_pages,
        "source":            "BigQuery",
    }


def web_traffic_over_time() -> list[dict]:
    df = get_web_traffic()
    if df.empty or "full_date" not in df.columns:
        return []
    df = df.dropna(subset=["full_date"]).copy()
    df["period"] = df["full_date"].dt.to_period("D").astype(str)
    return (
        df.groupby("period").size()
        .reset_index(name="visits")
        .sort_values("period")
        .to_dict(orient="records")
    )


def web_traffic_by_page_type() -> list[dict]:
    df = get_web_traffic()
    if df.empty or "page_type" not in df.columns:
        return []
    return (
        df.groupby("page_type").size()
        .reset_index(name="visits")
        .sort_values("visits", ascending=False)
        .to_dict(orient="records")
    )


# ── Top products ──────────────────────────────────────────────────────────────

def top_products_by_revenue() -> list[dict]:
    df = get_orders()
    col = "product_name" if "product_name" in df.columns else "product_key"
    return (
        df.groupby(col)["sales"]
        .sum()
        .reset_index()
        .rename(columns={col: "product", "sales": "revenue"})
        .sort_values("revenue", ascending=False)
        .head(10)
        .to_dict(orient="records")
    )


def get_distinct_values(column: str) -> list[str]:
    df = get_orders()
    if column not in df.columns:
        return []
    return sorted(df[column].dropna().unique().tolist())
