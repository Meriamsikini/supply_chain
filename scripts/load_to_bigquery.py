import io
import os

import pandas as pd
from dotenv import load_dotenv
from google.cloud import bigquery
from minio import Minio

# --------------------------------------------------
# Load Environment Variables
# --------------------------------------------------

load_dotenv()

PROJECT_ID = os.getenv("GCP_PROJECT_ID")
#DATASET_ID = os.getenv("BQ_DATASET")
RAW_DATASET = os.getenv("BQ_RAW_DATASET")

MINIO_ENDPOINT = os.getenv("MINIO_ENDPOINT")
MINIO_ACCESS_KEY = os.getenv("MINIO_ACCESS_KEY")
MINIO_SECRET_KEY = os.getenv("MINIO_SECRET_KEY")

BUCKET_NAME = os.getenv("BUCKET_NAME")

# --------------------------------------------------
# BigQuery Client
# --------------------------------------------------
print(os.getenv("GOOGLE_APPLICATION_CREDENTIALS"))
bq_client = bigquery.Client(
    project=PROJECT_ID
)

# --------------------------------------------------
# MinIO Client
# --------------------------------------------------

minio_client = Minio(
    MINIO_ENDPOINT,
    access_key=MINIO_ACCESS_KEY,
    secret_key=MINIO_SECRET_KEY,
    secure=False
)

# --------------------------------------------------
# Function
# --------------------------------------------------

def upload_parquet_to_bigquery(
    object_name: str,
    table_name: str
):

    print(f"\nDownloading {object_name} from MinIO...")

    response = minio_client.get_object(
        BUCKET_NAME,
        object_name
    )

    parquet_bytes = response.read()

    df = pd.read_parquet(
        io.BytesIO(parquet_bytes)
    )

    print(
        f"{len(df)} rows loaded from parquet."
    )

    
    full_table_id = (
       f"{PROJECT_ID}."
       f"{RAW_DATASET}."
       f"{table_name}"
    )
    job_config = bigquery.LoadJobConfig(
        write_disposition="WRITE_TRUNCATE"
    )

    print(
        f"Uploading to BigQuery table: "
        f"{full_table_id}"
    )

    load_job = bq_client.load_table_from_dataframe(
        df,
        full_table_id,
        job_config=job_config
    )

    load_job.result()

    table = bq_client.get_table(
        full_table_id
    )

    print(
        f"SUCCESS -> {table.num_rows} rows "
        f"loaded into {table_name}"
    )

# --------------------------------------------------
# Main
# --------------------------------------------------

if __name__ == "__main__":

    upload_parquet_to_bigquery(
        object_name="cleaned/orders_clean.parquet",
        table_name="raw_orders"
    )

    upload_parquet_to_bigquery(
        object_name="cleaned/logs_clean.parquet",
        table_name="raw_logs"
    )

    print("\nAll tables loaded successfully.")