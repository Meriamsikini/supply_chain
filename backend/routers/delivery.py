from fastapi import APIRouter
from pydantic import BaseModel

from services.data_service import get_distinct_values
from services.ml_service import predict_delay

router = APIRouter()


class DeliveryInput(BaseModel):
    shipping_mode: str = "Standard Class"
    market: str = "USCA"
    order_region: str = "Central US"
    order_country: str = "United States"
    category_name: str = "Fishing"
    department_name: str = "Fan Shop"
    product_name: str = "Product"
    customer_segment: str = "Consumer"
    order_item_quantity: float = 2
    order_item_discount_rate: float = 0.0
    sales: float = 160.0
    days_for_shipment_scheduled: float = 3


@router.post("/predict")
def predict(body: DeliveryInput):
    return predict_delay(body.model_dump())


@router.get("/options")
def get_options():
    return {
        "shipping_modes": get_distinct_values("shipping_mode"),
        "markets": get_distinct_values("market"),
        "order_regions": get_distinct_values("order_region"),
        "order_countries": get_distinct_values("order_country"),
        "categories": get_distinct_values("category_name"),
        "departments": get_distinct_values("department_name"),
        "customer_segments": get_distinct_values("customer_segment"),
    }
