SELECT

    order_id,
    order_item_id,

    customer_id,
    customer_fname,
    customer_lname,
    customer_segment,
    customer_city,
    customer_state,
    customer_country,
    customer_zipcode,

    product_card_id,
    product_name,
    product_category_id,
    category_id,
    category_name,
    department_id,
    department_name,
    product_price,
    product_status,

    order_date_dateorders,
    shipping_date_dateorders,

    market,
    order_region,
    order_country,
    order_state,

    shipping_mode,
    delivery_status,

    sales,
    sales_per_customer,
    benefit_per_order,

    order_item_quantity,
    order_item_discount,
    order_item_discount_rate,
    order_item_total,
    order_profit_per_order,
    order_item_profit_ratio,

    days_for_shipping_real,
    days_for_shipment_scheduled,
    late_delivery_risk

FROM {{ source('raw','raw_orders') }}