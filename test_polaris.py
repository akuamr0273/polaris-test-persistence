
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
        "oauth2-server-uri": (
            "http://localhost:8181/api/catalog/v1/oauth/tokens"
        ),

        # Direct access to MinIO; no credential-vending header
        "s3.endpoint": "http://localhost:9002",
        "s3.access-key-id": os.environ["MINIO_ACCESS_KEY"],
        "s3.secret-access-key": os.environ["MINIO_SECRET_KEY"],
        "s3.region": "us-east-1",
        "s3.path-style-access": "true",

        "py-io-impl": "pyiceberg.io.pyarrow.PyArrowFileIO",
    }
)

print("Catalog:", catalog.name)
print("Namespaces:", catalog.list_namespaces())

