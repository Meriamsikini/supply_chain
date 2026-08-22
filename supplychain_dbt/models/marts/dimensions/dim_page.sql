{{ config(materialized='table') }}

SELECT DISTINCT

    {{ dbt_utils.generate_surrogate_key(['url']) }} AS page_key,

    url,

    CASE
        WHEN url LIKE '%add_to_cart%'
        THEN 'Add To Cart'

        ELSE 'View Product'
    END AS page_action

FROM {{ ref('stg_logs') }}