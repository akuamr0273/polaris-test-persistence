
import os

from pyiceberg.catalog import load_catalog
from pyiceberg.schema import Schema
from pyiceberg.types import (
    NestedField,
    StringType,
    IntegerType,
    LongType,
)

# --------------------------------------------------
# 1. Configuration
# --------------------------------------------------

TABLE_IDENTIFIER = "pinot_poc.realtime_events"

PARQUET_FILE = (
    "s3://poc26994-bucket/pinot-poc/realtime-data/"
    "part-00000-f479caf2-5b62-442e-a621-b018005d8e65-c000.snappy.parquet"
)

client_id = os.environ["POLARIS_CLIENT_ID"]
client_secret = os.environ["POLARIS_CLIENT_SECRET"]

s3_access_key = os.environ["S3_ACCESS_KEY"]
s3_secret_key = os.environ["S3_SECRET_KEY"]

# --------------------------------------------------
# 2. Connect to Polaris REST catalog
# --------------------------------------------------

print("Connecting to Polaris...")

catalog = load_catalog(
    "polaris",
    type="rest",
    uri="http://polaris.polaris-poc.svc.cluster.local:8181/api/catalog",
    warehouse="iceberg_poc_catalog",
    credential=f"{client_id}:{client_secret}",
    scope="PRINCIPAL_ROLE:ALL",
    **{
        "header.X-Iceberg-Access-Delegation": "none",
        "s3.endpoint": "https://poc26994-s3.wwtpoc.local",
        "s3.access-key-id": s3_access_key,
        "s3.secret-access-key": s3_secret_key,
        "s3.region": "us-east-1",
        "s3.force-virtual-addressing": "false",
    }
)

print("Connected to Polaris.")

# --------------------------------------------------
# 3. Define schema from existing Parquet file
# --------------------------------------------------

schema = Schema(
    NestedField(1, "tlc_id", StringType(), required=False),
    NestedField(2, "event_id", StringType(), required=False),
    NestedField(3, "event_version", StringType(), required=False),
    NestedField(4, "msg_relay_id", StringType(), required=False),
    NestedField(5, "attempt_nbr", IntegerType(), required=False),
    NestedField(6, "msg_function", StringType(), required=False),
    NestedField(7, "msg_type", StringType(), required=False),
    NestedField(8, "pan", StringType(), required=False),
    NestedField(9, "trace_id", StringType(), required=False),
    NestedField(10, "ssn", StringType(), required=False),
    NestedField(11, "stan", StringType(), required=False),
    NestedField(12, "txn_amount", StringType(), required=False),
    NestedField(13, "txn_type", StringType(), required=False),
    NestedField(14, "txn_attribute", StringType(), required=False),
    NestedField(15, "acquirer_id", StringType(), required=False),
    NestedField(16, "terminal_id", StringType(), required=False),
    NestedField(17, "cardholder_issuer_id", StringType(), required=False),
    NestedField(18, "receiver_processor_id", StringType(), required=False),
    NestedField(19, "sender_processor_id", StringType(), required=False),
    NestedField(20, "iss_setl_ica", StringType(), required=False),
    NestedField(21, "acq_setl_ica", StringType(), required=False),
    NestedField(22, "payload", StringType(), required=False),
    NestedField(23, "creation_date", LongType(), required=False),
    NestedField(24, "updated_date", LongType(), required=False),
)

# --------------------------------------------------
# 4. Create a separate Iceberg table
# --------------------------------------------------

if catalog.table_exists(TABLE_IDENTIFIER):
    print("Table already exists. Loading existing table...")

    table = catalog.load_table(TABLE_IDENTIFIER)

    if table.schema() != schema:
        raise RuntimeError(
            "Existing table schema differs from expected schema. "
            "Stopping to avoid registering incompatible data."
        )

    if table.current_snapshot() is not None:
        raise RuntimeError(
            "Table already has a snapshot. "
            "Stopping to avoid registering the file twice."
        )

else:
    print("Creating Iceberg table...")

    table = catalog.create_table(
        identifier=TABLE_IDENTIFIER,
        schema=schema,
    )

print("Table ready:", TABLE_IDENTIFIER)
print("Table location:", table.location())

# --------------------------------------------------
# 5. Register existing Parquet file
# --------------------------------------------------

print("\nRegistering existing Parquet file...")

table.add_files(
    file_paths=[PARQUET_FILE]
)

print("Parquet file registered successfully.")

# --------------------------------------------------
# 6. Reload table and verify snapshot
# --------------------------------------------------

table = catalog.load_table(TABLE_IDENTIFIER)

snapshot = table.current_snapshot()

if snapshot is None:
    raise RuntimeError("Iceberg snapshot was not created.")

print("\n========== ICEBERG SNAPSHOT ==========")
print("Snapshot ID:", snapshot.snapshot_id)
print("Operation:", snapshot.summary.operation)

# --------------------------------------------------
# 7. Verify data
# --------------------------------------------------

print("\nReading registered Parquet data...")

arrow_table = table.scan().to_arrow()

print("Rows:", arrow_table.num_rows)
print("Columns:", arrow_table.num_columns)

print("\nSchema:")
print(arrow_table.schema)

print("\nFirst 5 records:")
print(arrow_table.slice(0, 5).to_pydict())

print("\nRegistration and verification completed.")
