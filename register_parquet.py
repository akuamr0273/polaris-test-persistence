
import os
import pyarrow.fs as fs

from pyiceberg.catalog import load_catalog
from pyiceberg.schema import Schema
from pyiceberg.types import (
    NestedField,
    LongType,
    DoubleType,
    StringType,
    DateType,
)

# 1. Connect to MinIO to discover the existing files
s3 = fs.S3FileSystem(
    access_key=os.environ["MINIO_ACCESS_KEY"],
    secret_key=os.environ["MINIO_SECRET_KEY"],
    region="us-east-1",
    scheme="http",
    endpoint_override="localhost:9002",
)

prefix = "lakehouse/raw/transactions"

objects = s3.get_file_info(
    fs.FileSelector(prefix, recursive=False)
)

parquet_files = sorted([
    f"s3://{obj.path}"
    for obj in objects
    if obj.type == fs.FileType.File
    and obj.path.endswith(".parquet")
])

if not parquet_files:
    raise RuntimeError("No Parquet files found!")

print(f"Found {len(parquet_files)} Parquet files")

# 2. Connect to Polaris
catalog = load_catalog(
    "energy_catalog",
    **{
        "type": "rest",
        "uri": "http://localhost:8181/api/catalog",
        "warehouse": "energy_catalog",
        "credential": (
            f"{os.environ['CLIENT_ID']}:"
            f"{os.environ['CLIENT_SECRET']}"
        ),
        "scope": "PRINCIPAL_ROLE:ALL",
        "oauth2-server-uri":
            "http://localhost:8181/api/catalog/v1/oauth/tokens",

        # IMPORTANT: Do not request credentials from Polaris
        "header.X-Iceberg-Access-Delegation": "none",

        # PyIceberg authenticates directly to MinIO
        "s3.endpoint": "http://localhost:9002",
        "s3.access-key-id": os.environ["MINIO_ACCESS_KEY"],
        "s3.secret-access-key": os.environ["MINIO_SECRET_KEY"],
        "s3.region": "us-east-1",
        "s3.path-style-access": "true",

        "py-io-impl": "pyiceberg.io.pyarrow.PyArrowFileIO",
    }
)

# 3. Define the Iceberg schema
schema = Schema(
    NestedField(1, "transaction_id", LongType(), required=True),
    NestedField(2, "customer_id", LongType(), required=False),
    NestedField(3, "amount", DoubleType(), required=False),
    NestedField(4, "status", StringType(), required=True),
    NestedField(5, "transaction_date", DateType(), required=False),
    NestedField(6, "currency", StringType(), required=True),
)

identifier = ("transactions", "transactions_iceberg_v2")

# 4. Create the table
table = catalog.create_table(
    identifier=identifier,
    schema=schema,
)

print("\nIceberg table created:")
print(table)

# 5. Register existing Parquet files
table.add_files(
    file_paths=parquet_files,
    check_duplicate_files=True,
)

print("\nParquet files registered successfully!")

# 6. Reload and verify
table = catalog.load_table(identifier)

print("\nTable location:", table.location())
print("Current snapshot:", table.current_snapshot())
print("Table schema:")
print(table.schema())

