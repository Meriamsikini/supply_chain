{{ config(materialized='table') }}

WITH logs AS (

    SELECT *

    FROM {{ ref('stg_logs') }}

),

product AS (

    SELECT *

    FROM {{ ref('dim_product') }}

),

date_dim AS (

    SELECT *

    FROM {{ ref('dim_date') }}

),

department AS (

    SELECT *

    FROM {{ ref('dim_department') }}

),

page AS (

    SELECT *

    FROM {{ ref('dim_page') }}

)

SELECT

    --------------------------------------------------
    -- Fact Key
    --------------------------------------------------

    ROW_NUMBER() OVER (
    ORDER BY
        l.date,
        l.product,
        l.url,
        l.ip
) AS traffic_id,
    --------------------------------------------------
    -- Foreign Keys
    --------------------------------------------------

    d.date_key,

    p.product_key,

    dep.department_key,

    pg.page_key,

    --------------------------------------------------
    -- Dimensions dégénérées
    --------------------------------------------------

    l.hour,

    --------------------------------------------------
    -- Measures
    --------------------------------------------------

    1 AS page_views,

    CASE

        WHEN pg.page_action='Add To Cart'

        THEN 1

        ELSE 0

    END AS add_to_cart

FROM logs l

LEFT JOIN product p
ON l.product=p.product_name

LEFT JOIN date_dim d
ON DATE(l.date)=d.full_date

LEFT JOIN department dep
ON l.department=dep.department
AND l.category=dep.category

LEFT JOIN page pg
ON l.url=pg.url