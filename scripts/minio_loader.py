import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from minio import Minio
from config.settings import *

client = Minio(
    MINIO_ENDPOINT,
    access_key=MINIO_ACCESS_KEY,
    secret_key=MINIO_SECRET_KEY,
    secure=False
)

if not client.bucket_exists(BUCKET_NAME):
    client.make_bucket(BUCKET_NAME)

client.fput_object(
    BUCKET_NAME,
    "cleaned/orders_clean.parquet",
    "data/cleaned/orders_clean.parquet"
)

client.fput_object(
    BUCKET_NAME,
    "cleaned/logs_clean.parquet",
    "data/cleaned/logs_clean.parquet"
)

print("Files uploaded successfully.")