
import os
import pyarrow as pa
import pyarrow.parquet as pq
import pyarrow.fs as fs

# --------------------------------------------------
# 1. Ceph S3 configuration
# --------------------------------------------------

ENDPOINT = "poc26994-s3.wwtpoc.local"
REGION = "us-east-1"

BUCKET = "poc26994-bucket"

PREFIX = "pinot-poc/realtime-data"

# --------------------------------------------------
# 2. Validate credentials
# --------------------------------------------------

access_key = os.environ.get("AWS_ACCESS_KEY_ID")
secret_key = os.environ.get("AWS_SECRET_ACCESS_KEY")

if not access_key or not secret_key:
    raise RuntimeError(
        "AWS_ACCESS_KEY_ID or AWS_SECRET_ACCESS_KEY is missing"
    )

# --------------------------------------------------
# 3. Connect to Ceph S3
# --------------------------------------------------

print("Connecting to Ceph RGW...")

s3 = fs.S3FileSystem(
    access_key=access_key,
    secret_key=secret_key,
    endpoint_override=ENDPOINT,
    scheme="https",
    region=REGION,
    force_virtual_addressing=False
)

print("Connected successfully.")

# --------------------------------------------------
# 4. List Parquet files
# --------------------------------------------------

print(f"\nListing Parquet files in {BUCKET}/{PREFIX}...")

selector = fs.FileSelector(
    f"{BUCKET}/{PREFIX}",
    recursive=False
)

files = s3.get_file_info(selector)

parquet_files = [
    f for f in files
    if f.type == fs.FileType.File
    and f.path.lower().endswith(".parquet")
]

if not parquet_files:
    print("No Parquet files found.")
    raise SystemExit(0)

print(f"\nFound {len(parquet_files)} Parquet files.")

# --------------------------------------------------
# 5. Inspect schema and metadata
# --------------------------------------------------

for index, file_info in enumerate(parquet_files, start=1):

    print("\n" + "=" * 70)
    print(f"FILE {index}: {file_info.path}")
    print("=" * 70)

    print(f"File size: {file_info.size:,} bytes")

    try:
        # Reads Parquet footer and metadata using S3 range requests
        parquet_file = pq.ParquetFile(
            file_info.path,
            filesystem=s3
        )

        metadata = parquet_file.metadata

        print("\n--- PARQUET SCHEMA ---")
        print(parquet_file.schema)

        print("\n--- ARROW SCHEMA ---")
        print(parquet_file.schema_arrow)

        print("\n--- FILE STATISTICS ---")
        print("Rows:", metadata.num_rows)
        print("Columns:", metadata.num_columns)
        print("Row groups:", metadata.num_row_groups)
        print("Created by:", metadata.created_by)

    except Exception as exc:
        print(f"\nERROR inspecting file: {exc}")

print("\nInspection completed.")
