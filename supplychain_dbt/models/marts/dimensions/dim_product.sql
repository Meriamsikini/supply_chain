{{ config(materialized='table') }}

SELECT DISTINCT

    {{ dbt_utils.generate_surrogate_key(['product_card_id']) }} AS product_key,

    product_card_id,
    product_name,
    category_id,
    category_name,
    department_id,
    department_name,
    product_category_id,
    product_price,
    product_status

FROM {{ ref('stg_orders') }}