{{ config(materialized='table') }}

SELECT DISTINCT

    {{ dbt_utils.generate_surrogate_key([
        'shipping_mode',
        'delivery_status'
    ]) }} AS shipping_key,

    shipping_mode,
    delivery_status

FROM {{ ref('stg_orders') }}