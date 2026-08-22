import pandas as pd
import re
from pathlib import Path

RAW_PATH = Path("data/raw")
CLEANED_PATH = Path("data/cleaned")

CLEANED_PATH.mkdir(parents=True, exist_ok=True)

# ====================================================
# Utility Functions
# ====================================================

def clean_column_names(df):
    """
    Convert column names to BigQuery/dbt friendly format
    """

    new_columns = []

    for col in df.columns:

        col = col.strip().lower()

        # remove parentheses
        col = re.sub(r"[()]", "", col)

        # replace special chars with _
        col = re.sub(r"[^a-zA-Z0-9]", "_", col)

        # remove duplicated _
        col = re.sub(r"_+", "_", col)

        col = col.strip("_")

        new_columns.append(col)

    df.columns = new_columns

    return df


def trim_string_columns(df):

    obj_cols = df.select_dtypes(
        include=["object", "string"]
    ).columns

    for col in obj_cols:
        df[col] = df[col].astype(str).str.strip()

    return df


# ====================================================
# Load Data
# ====================================================

print("Loading datasets...")

orders = pd.read_csv(
    RAW_PATH / "DataCoSupplyChainDataset.csv",
    encoding="latin1"
)

logs = pd.read_csv(
    RAW_PATH / "Tokenized_access_logs.csv",
    encoding="latin1"
)

# ====================================================
# Normalize Column Names
# ====================================================

orders = clean_column_names(orders)
logs = clean_column_names(logs)

# ====================================================
# Orders Cleaning
# ====================================================

print("Cleaning orders...")

# remove duplicates
orders = orders.drop_duplicates()

# trim strings
orders = trim_string_columns(orders)

# dates

if "order_date_dateorders" in orders.columns:

    orders["order_date_dateorders"] = pd.to_datetime(
        orders["order_date_dateorders"],
        errors="coerce"
    )

if "shipping_date_dateorders" in orders.columns:

    orders["shipping_date_dateorders"] = pd.to_datetime(
        orders["shipping_date_dateorders"],
        errors="coerce"
    )

# remove sensitive / useless columns

cols_to_remove = [
    "customer_email",
    "customer_password",
    "product_image"
]

orders = orders.drop(
    columns=cols_to_remove,
    errors="ignore"
)

# numeric columns

num_cols = orders.select_dtypes(
    include=["number"]
).columns

# categorical columns

cat_cols = orders.select_dtypes(
    include=["object", "string"]
).columns

# fill missing numeric values

orders[num_cols] = orders[num_cols].fillna(
    orders[num_cols].median()
)

# fill missing categorical values

orders[cat_cols] = orders[cat_cols].fillna(
    "Unknown"
)

# ====================================================
# Logs Cleaning
# ====================================================

print("Cleaning logs...")

logs = logs.drop_duplicates()

logs = trim_string_columns(logs)

if "date" in logs.columns:

    logs["date"] = pd.to_datetime(
        logs["date"],
        errors="coerce"
    )

num_cols_logs = logs.select_dtypes(
    include=["number"]
).columns

cat_cols_logs = logs.select_dtypes(
    include=["object", "string"]
).columns

logs[num_cols_logs] = logs[num_cols_logs].fillna(
    logs[num_cols_logs].median()
)

logs[cat_cols_logs] = logs[cat_cols_logs].fillna(
    "Unknown"
)

# ====================================================
# Data Quality Report
# ====================================================

print("\nOrders shape:", orders.shape)
print("Logs shape:", logs.shape)

print("\nOrders columns:")
print(orders.columns.tolist())

print("\nLogs columns:")
print(logs.columns.tolist())

# ====================================================
# Save Parquet
# ====================================================

print("\nSaving parquet files...")

orders.to_parquet(
    CLEANED_PATH / "orders_clean.parquet",
    index=False
)

logs.to_parquet(
    CLEANED_PATH / "logs_clean.parquet",
    index=False
)

print("\nETL completed successfully.")