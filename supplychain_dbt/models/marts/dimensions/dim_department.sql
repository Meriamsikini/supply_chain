{{ config(materialized='table') }}

SELECT DISTINCT

    {{ dbt_utils.generate_surrogate_key([
        'department',
        'category'
    ]) }} AS department_key,

    department,
    category

FROM {{ ref('stg_logs') }}