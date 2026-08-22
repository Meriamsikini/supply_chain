from fastapi import APIRouter

from services.data_service import (
    compute_kpis,
    monthly_delay_rate,
    orders_by_region,
    orders_by_status,
    revenue_trend,
    top_products_by_revenue,
)

router = APIRouter()


@router.get("/kpis")
def get_kpis():
    return compute_kpis()


@router.get("/revenue-trend")
def get_revenue_trend(granularity: str = "month"):
    return revenue_trend(granularity)


@router.get("/orders-by-region")
def get_orders_by_region():
    return orders_by_region()


@router.get("/orders-by-status")
def get_orders_by_status():
    return orders_by_status()


@router.get("/delay-trend")
def get_delay_trend():
    return monthly_delay_rate()


@router.get("/top-products")
def get_top_products():
    return top_products_by_revenue()
