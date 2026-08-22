{{ config(materialized='table') }}

SELECT DISTINCT
     {{ dbt_utils.generate_surrogate_key(['customer_id']) }} AS customer_key,

    customer_id,
    customer_fname,
    customer_lname,
    customer_segment,
    customer_city,
    customer_state,
    customer_country,
    customer_zipcode

FROM {{ ref('stg_orders') }}