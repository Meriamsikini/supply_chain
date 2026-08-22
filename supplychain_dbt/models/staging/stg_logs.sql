SELECT

    product,
    category,
    date,
    month,
    hour,
    department,
    ip,
    url

FROM {{ source('raw','raw_logs') }}