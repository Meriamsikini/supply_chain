from fastapi import APIRouter, Query

from services.data_service import compute_inventory_risks, get_orders

router = APIRouter()


@router.get("/risks")
def get_risks(top_n: int = Query(default=50)):
    return compute_inventory_risks(top_n)


@router.get("/summary")
def get_summary():
    risks = compute_inventory_risks(200)
    high_risk = [r for r in risks if r.get("stockout_risk_score", 0) > 0.6]
    overstock = [r for r in risks if r.get("std_demand", 0) < 1 and r.get("total_sold", 0) > 100]
    df = get_orders()
    return {
        "total_products": int(df["product_name"].nunique()) if "product_name" in df.columns else 0,
        "high_risk_count": len(high_risk),
        "overstock_count": len(overstock),
        "avg_safety_stock": round(
            sum(r.get("safety_stock", 0) for r in risks) / max(len(risks), 1), 1
        ),
    }
