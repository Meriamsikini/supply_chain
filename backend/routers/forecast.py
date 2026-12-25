from fastapi import APIRouter, Query

from services.data_service import (
    forecast_context_for_model,
    get_distinct_values,
    get_orders,
    historical_demand_by_category,
)
from services.ml_service import predict_demand

router = APIRouter()


@router.get("/demand")
def get_demand_forecast(
    category: str = Query(default=""),
    department: str = Query(default=""),
    market: str = Query(default=""),
    shipping_mode: str = Query(default="Standard Class"),
    horizon: int = Query(default=30, description="Horizon in days (7, 30 or 90)"),
):
    horizon_weeks = max(1, horizon // 7)
    ctx = forecast_context_for_model()

    # Filter context to get representative avg values
    df = get_orders()
    mask = df.get("category_name", "").astype(str).str.lower() != "nan"
    if category and "category_name" in df.columns:
        mask &= df["category_name"] == category
    if market and "market" in df.columns:
        mask &= df["market"] == market
    sub = df[mask] if mask.any() else df

    avg_sales = float(sub["sales"].mean()) if "sales" in sub.columns else 100.0
    avg_benefit = float(sub["benefit_per_order"].mean()) if "benefit_per_order" in sub.columns else 10.0
    avg_discount = float(sub["order_item_discount"].mean()) if "order_item_discount" in sub.columns else 5.0
    # Alimente les features "lag_1_quantity" / "rolling_mean_4_quantity" du
    # nouveau modèle de prévision avec la demande moyenne récente observée
    # pour ce filtre (catégorie / marché). Voir ml/demand_forecasting.py.
    recent_avg_quantity = (
        float(sub["order_item_quantity"].mean()) if "order_item_quantity" in sub.columns else None
    )

    cat = category or (df["category_name"].mode()[0] if "category_name" in df.columns else "Fishing")
    dept = department or (df["department_name"].mode()[0] if "department_name" in df.columns else "Fan Shop")
    mkt = market or (df["market"].mode()[0] if "market" in df.columns else "USCA")
    ship = shipping_mode or "Standard Class"

    forecast = predict_demand(
        cat, dept, mkt, ship, avg_sales, avg_benefit, avg_discount, horizon_weeks,
        recent_avg_quantity=recent_avg_quantity,
    )
    return {"category": cat, "market": mkt, "horizon_days": horizon, "forecast": forecast}


@router.get("/historical")
def get_historical_demand():
    return historical_demand_by_category()


@router.get("/options")
def get_filter_options():
    return {
        "categories": get_distinct_values("category_name"),
        "markets": get_distinct_values("market"),
        "departments": get_distinct_values("department_name"),
        "shipping_modes": get_distinct_values("shipping_mode"),
    }
