{{ config(materialized='table') }}

WITH orders AS (

    SELECT *

    FROM {{ ref('stg_orders') }}

),

customer AS (

    SELECT *

    FROM {{ ref('dim_customer') }}

),

product AS (

    SELECT *

    FROM {{ ref('dim_product') }}

),

date_dim AS (

    SELECT *

    FROM {{ ref('dim_date') }}

),

region AS (

    SELECT *

    FROM {{ ref('dim_region') }}

),

shipping AS (

    SELECT *

    FROM {{ ref('dim_shipping') }}

)

SELECT

    --------------------------------------------------
    -- Business Keys
    --------------------------------------------------

    o.order_id,

    o.order_item_id,

    --------------------------------------------------
    -- Foreign Keys
    --------------------------------------------------

    c.customer_key,

    p.product_key,

    d.date_key,

    r.region_key,

    s.shipping_key,

    --------------------------------------------------
    -- Measures
    --------------------------------------------------

    o.sales,

    o.sales_per_customer,

    o.benefit_per_order,

    o.order_item_quantity,

    o.order_item_discount,

    o.order_item_discount_rate,

    o.order_item_total,

    o.order_profit_per_order,

    o.order_item_profit_ratio,

    o.days_for_shipping_real,

    o.days_for_shipment_scheduled,

    o.late_delivery_risk

FROM orders o

LEFT JOIN customer c
ON o.customer_id = c.customer_id

LEFT JOIN product p
ON o.product_card_id = p.product_card_id

LEFT JOIN date_dim d
ON DATE(o.order_date_dateorders)=d.full_date

LEFT JOIN region r
ON o.market=r.market
AND o.order_region=r.order_region
AND o.order_country=r.order_country
AND o.order_state=r.order_state

LEFT JOIN shipping s
ON o.shipping_mode=s.shipping_mode
AND o.delivery_status=s.delivery_status