import os

import pandas as pd
from dotenv import load_dotenv
from google.cloud import bigquery

load_dotenv()

PROJECT_ID = os.getenv("GCP_PROJECT_ID")
MARTS_DATASET = os.getenv("BQ_MARTS_DATASET")

BASE_QUERY = f"""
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
JOIN `{PROJECT_ID}.{MARTS_DATASET}.dim_product` p USING(product_key)
JOIN `{PROJECT_ID}.{MARTS_DATASET}.dim_customer` c USING(customer_key)
JOIN `{PROJECT_ID}.{MARTS_DATASET}.dim_region` r USING(region_key)
JOIN `{PROJECT_ID}.{MARTS_DATASET}.dim_date` d USING(date_key)
JOIN `{PROJECT_ID}.{MARTS_DATASET}.dim_shipping` s USING(shipping_key)
"""


def get_base_dataframe() -> pd.DataFrame:
    client = bigquery.Client(project=PROJECT_ID)
    df = client.query(BASE_QUERY).to_dataframe()
    df["full_date"] = pd.to_datetime(df["full_date"])

    # Features temporelles supplémentaires (amélioration ML, voir README.md) :
    # la saisonnalité (mois / trimestre / jour de semaine) influe sur le
    # risque de retard de livraison et sur la demande, mais n'était pas
    # exploitée par les modèles d'origine.
    df["order_month"] = df["full_date"].dt.month
    df["order_quarter"] = df["full_date"].dt.quarter
    df["order_weekday"] = df["full_date"].dt.weekday  # 0 = lundi

    return df
