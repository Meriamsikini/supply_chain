{{ config(materialized='table') }}

SELECT DISTINCT

    {{ dbt_utils.generate_surrogate_key(
        ["CAST(DATE(order_date_dateorders) AS STRING)"]
    ) }} AS date_key,

    DATE(order_date_dateorders) AS full_date,

    EXTRACT(YEAR FROM order_date_dateorders) AS year,

    EXTRACT(QUARTER FROM order_date_dateorders) AS quarter,

    EXTRACT(MONTH FROM order_date_dateorders) AS month,

    FORMAT_DATE('%B', DATE(order_date_dateorders)) AS month_name,

    EXTRACT(WEEK FROM order_date_dateorders) AS week,

    EXTRACT(DAY FROM order_date_dateorders) AS day,

    EXTRACT(DAYOFWEEK FROM order_date_dateorders) AS weekday

FROM {{ ref('stg_orders') }}