
import os
from pyiceberg.catalog import load_catalog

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
        "header.X-Iceberg-Access-Delegation": "none",
        "s3.endpoint": "http://localhost:9002",
        "s3.access-key-id": os.environ["MINIO_ACCESS_KEY"],
        "s3.secret-access-key": os.environ["MINIO_SECRET_KEY"],
        "s3.region": "us-east-1",
        "s3.path-style-access": "true",
        "py-io-impl": "pyiceberg.io.pyarrow.PyArrowFileIO",
    }
)

table = catalog.load_table(
    ("transactions", "transactions_iceberg_v2")
)

# Read all records through Iceberg
df = table.scan().to_arrow()

print("Total rows:", df.num_rows)
print("Columns:", df.column_names)

print("\nFirst 10 records:")
print(df.slice(0, 10).to_pandas().to_string(index=False))

print("\nTransaction status distribution:")
print(
    df.group_by("status")
      .aggregate([("transaction_id", "count")])
      .to_pandas()
)

print("\nSnapshot:")
print(table.current_snapshot())

