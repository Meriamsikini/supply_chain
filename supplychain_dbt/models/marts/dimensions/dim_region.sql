{{ config(materialized='table') }}

SELECT DISTINCT

    {{ dbt_utils.generate_surrogate_key([
        'market',
        'order_region',
        'order_country',
        'order_state'
    ]) }} AS region_key,

    market,
    order_region,
    order_country,
    order_state

FROM {{ ref('stg_orders') }}