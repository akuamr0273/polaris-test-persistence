import os
import pyarrow.parquet as pq
import pyarrow.fs as fs

# Ceph configuration
s3 = fs.S3FileSystem(
    access_key=os.environ["AWS_ACCESS_KEY_ID"],
    secret_key=os.environ["AWS_SECRET_ACCESS_KEY"],
    endpoint_override="poc26994-s3.wwtpoc.local",
    scheme="https",
    region="us-east-1",
    force_virtual_addressing=False,
    tls_verify=False
)

# Inspect exactly one file
file_path = (
    "poc26994-bucket/"
    "pinot-poc/realtime-data/"
    "part-00000-3ec56a15-d313-43c6-bb09-ce9231debc1f-c000.snappy.parquet"
)

print("Reading Parquet metadata...")

parquet_file = pq.ParquetFile(
    file_path,
    filesystem=s3
)

print("\n========== PARQUET SCHEMA ==========")
print(parquet_file.schema)

print("\n========== ARROW SCHEMA ==========")
print(parquet_file.schema_arrow)

print("\n========== FILE INFORMATION ==========")
print("Rows:", parquet_file.metadata.num_rows)
print("Columns:", parquet_file.metadata.num_columns)
print("Row groups:", parquet_file.metadata.num_row_groups)
print("Created by:", parquet_file.metadata.created_by)

print("\nInspection completed.")
