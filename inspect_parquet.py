
import os
import pyarrow as pa
import pyarrow.parquet as pq
import pyarrow.fs as fs

s3 = fs.S3FileSystem(
    access_key=os.environ["MINIO_ACCESS_KEY"],
    secret_key=os.environ["MINIO_SECRET_KEY"],
    region="us-east-1",
    scheme="http",
    endpoint_override="localhost:9002",
)

prefix = "lakehouse/raw/transactions"

# List existing Parquet objects
objects = s3.get_file_info(
    fs.FileSelector(prefix, recursive=False)
)

files = [
    obj.path for obj in objects
    if obj.type == fs.FileType.File
    and obj.path.endswith(".parquet")
]

print(f"\nFound {len(files)} Parquet files")

reference_schema = None

for file_path in sorted(files):
    parquet_file = pq.ParquetFile(file_path, filesystem=s3)
    schema = parquet_file.schema_arrow

    print(f"\nFile: {file_path}")
    print(f"Rows: {parquet_file.metadata.num_rows}")
    print("Schema:")
    print(schema)

    if reference_schema is None:
        reference_schema = schema
    elif not schema.equals(reference_schema):
        print("WARNING: Schema differs from the first file!")

print("\nInspection completed.")

