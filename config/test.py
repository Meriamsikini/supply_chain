from minio import Minio

client = Minio(
    "localhost:9000",
    access_key="admin",
    secret_key="admin12345",
    secure=False
)

print("Connected to MinIO successfully")