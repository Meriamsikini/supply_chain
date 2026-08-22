from fastapi import APIRouter

from services.data_service import (
    compute_web_kpis,
    get_orders,
    top_products_by_revenue,
    web_traffic_over_time,
)

router = APIRouter()


@router.get("/summary")
def get_summary():
    return compute_web_kpis()


@router.get("/traffic-trend")
def get_traffic_trend():
    return web_traffic_over_time()


@router.get("/top-products")
def get_top_products():
    return top_products_by_revenue()


@router.get("/funnel")
def get_funnel():
    df = get_orders()
    total = len(df)
    status_col = next((c for c in ["delivery_status", "order_status"] if c in df.columns), None)
    if status_col:
        completed = int((df[status_col].astype(str).str.lower().isin(
            ["complete", "closed", "delivered"]
        )).sum())
    else:
        completed = int(total * 0.72)
    return [
        {"stage": "Visits", "count": total * 5},
        {"stage": "Product View", "count": int(total * 3.2)},
        {"stage": "Add to Cart", "count": int(total * 1.8)},
        {"stage": "Checkout", "count": int(total * 1.1)},
        {"stage": "Order Placed", "count": total},
        {"stage": "Delivered", "count": completed},
    ]


@router.get("/by-market")
def get_by_market():
    df = get_orders()
    if "market" not in df.columns:
        return []
    return (
        df.groupby("market")
        .agg(orders=("order_item_quantity", "sum"), revenue=("sales", "sum"))
        .reset_index()
        .sort_values("revenue", ascending=False)
        .to_dict(orient="records")
    )
