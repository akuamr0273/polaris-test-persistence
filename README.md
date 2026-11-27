# Apache Polaris 1.9.0 on Minikube --- Standalone Runbook

This README documents a standalone Apache Polaris 1.9.0 deployment on
Minikube/Kubernetes.

## Scope

-   Apache Polaris 1.9.0 on Minikube/Kubernetes
-   Polaris configuration, ConfigMap, Deployment, and Service
-   Polaris root principal credentials
-   Port forwarding and CLI connectivity
-   Catalog creation, namespace creation, and permission grants
-   Recovery after a Polaris pod restart
-   PyIceberg connectivity to Polaris, without configuring object
    storage

> **Persistence note:** This runbook describes the in-memory/test
> persistence setup. A Polaris pod restart can lose catalog metadata,
> namespaces, and grants. For persistent metadata across restarts, use a
> PostgreSQL metastore; keep that deployment in a separate runbook.

> **Object-storage note:** This runbook does not configure MinIO or Ceph
> RGW. A catalog intended for actual Iceberg table operations still
> needs a suitable storage configuration. Storage setup is intentionally
> out of scope here.

------------------------------------------------------------------------

## 1. Prerequisites

Install and make available:

-   Minikube
-   `kubectl`
-   Polaris CLI
-   Python and PyIceberg, if you plan to test the REST catalog from
    Python

Check the tools:

``` bash
minikube version
kubectl version --client
polaris --help
```

## 2. Initial installation

Start Minikube and create the namespace:

``` bash
minikube start

kubectl create namespace polaris
```

If the namespace already exists, continue.

Apply the Polaris configuration and Kubernetes manifests:

``` bash
kubectl apply -f polaris-config.yaml -n polaris
kubectl apply -f polaris-deployment.yaml -n polaris
kubectl apply -f polaris-service.yaml -n polaris
```

Verify the resources:

``` bash
kubectl get pods -n polaris
kubectl get deployments -n polaris
kubectl get services -n polaris

kubectl rollout status deployment/polaris -n polaris
```

Check the Polaris logs:

``` bash
kubectl logs deployment/polaris -n polaris
```

## 3. Port forwarding

Run this command in a dedicated terminal and leave it running:

``` bash
kubectl port-forward svc/polaris 8181:8181 -n polaris
```

Polaris endpoints exposed through the port-forward:

  -----------------------------------------------------------------------------------------
  Purpose                             Endpoint
  ----------------------------------- -----------------------------------------------------
  Polaris CLI base URL                <http://localhost:8181>

  REST catalog                        <http://localhost:8181/api/catalog>

  OAuth token endpoint                <http://localhost:8181/api/catalog/v1/oauth/tokens>
  -----------------------------------------------------------------------------------------

If the port-forward process stops, run the command again.

## 4. Retrieve root principal credentials

For the in-memory/test setup, retrieve the root principal credentials
from the Polaris logs:

``` bash
kubectl logs deployment/polaris -n polaris \
  | grep "root principal credentials"
```

Export the generated values in your shell:

``` bash
export CLIENT_ID="YOUR_CLIENT_ID"
export CLIENT_SECRET="YOUR_CLIENT_SECRET"
```

Keep these credentials private. Do not commit them to GitHub or place
them in README files.

## 5. Verify Polaris CLI connectivity

Use the Polaris CLI to list catalogs:

``` bash
polaris \
  --base-url http://localhost:8181 \
  --client-id "$CLIENT_ID" \
  --client-secret "$CLIENT_SECRET" \
  catalogs list
```

An empty result is expected before a catalog has been created.

## 6. Catalog, namespace, and permission setup

Catalog creation depends on the storage configuration selected for the
catalog. Since this runbook deliberately does not configure MinIO, Ceph
RGW, or another object store, it does not provide a storage-specific
`catalogs create` command.

Once a catalog has been created using the appropriate storage
configuration, the following commands show how to create a namespace and
grant catalog content-management permission.

Replace `CATALOG_NAME` with the actual catalog name:

``` bash
polaris \
  --base-url http://localhost:8181 \
  --client-id "$CLIENT_ID" \
  --client-secret "$CLIENT_SECRET" \
  namespaces create \
  --catalog CATALOG_NAME \
  transactions
```

Grant the catalog role permission to manage catalog content:

``` bash
polaris \
  --base-url http://localhost:8181 \
  --client-id "$CLIENT_ID" \
  --client-secret "$CLIENT_SECRET" \
  privileges catalog grant \
  --catalog CATALOG_NAME \
  --catalog-role catalog_admin \
  CATALOG_MANAGE_CONTENT
```

Verify the catalog and namespace:

``` bash
polaris \
  --base-url http://localhost:8181 \
  --client-id "$CLIENT_ID" \
  --client-secret "$CLIENT_SECRET" \
  catalogs list
```

``` bash
polaris \
  --base-url http://localhost:8181 \
  --client-id "$CLIENT_ID" \
  --client-secret "$CLIENT_SECRET" \
  namespaces list --catalog CATALOG_NAME
```

> The catalog name, storage settings, namespace location, and
> permissions must match the catalog configuration you actually create.
> Do not use a placeholder catalog name literally.

## 7. PyIceberg connectivity to Polaris

Install PyIceberg with the REST catalog support:

``` bash
python -m pip install "pyiceberg[pyarrow]"
```

Set the credentials in the same shell:

``` bash
export CLIENT_ID="YOUR_CLIENT_ID"
export CLIENT_SECRET="YOUR_CLIENT_SECRET"
```

A minimal REST catalog connectivity test:

``` python
import os
from pyiceberg.catalog import load_catalog

catalog = load_catalog(
    "polaris",
    **{
        "type": "rest",
        "uri": "http://localhost:8181/api/catalog",
        "credential": (
            f'{os.environ["CLIENT_ID"]}:'
            f'{os.environ["CLIENT_SECRET"]}'
        ),
        "scope": "PRINCIPAL_ROLE:ALL",
    },
)

print("Catalog connection successful")
print("Namespaces:", catalog.list_namespaces())
```

Save this as `test_polaris.py` and run:

``` bash
python test_polaris.py
```

This checks REST connectivity and authentication. It does not test
reading or writing Iceberg table data because object storage is not
configured in this runbook.

## 8. Recovery after a Polaris pod restart

With in-memory/test persistence, a Polaris restart can lose the catalog
metadata, namespaces, and grants.

Check the pod and deployment:

``` bash
kubectl get pods -n polaris

kubectl rollout status deployment/polaris -n polaris

kubectl logs deployment/polaris -n polaris --tail=100
```

Re-establish port forwarding in a separate terminal:

``` bash
kubectl port-forward svc/polaris 8181:8181 -n polaris
```

Retrieve the newly generated root principal credentials:

``` bash
kubectl logs deployment/polaris -n polaris \
  | grep "root principal credentials"
```

Export the new credentials:

``` bash
export CLIENT_ID="NEW_CLIENT_ID"
export CLIENT_SECRET="NEW_CLIENT_SECRET"
```

Verify connectivity:

``` bash
polaris \
  --base-url http://localhost:8181 \
  --client-id "$CLIENT_ID" \
  --client-secret "$CLIENT_SECRET" \
  catalogs list
```

Because the in-memory metadata may have been reset, recreate the
catalog, namespace, and grants using the commands in the previous
section and the appropriate storage configuration.

## 9. Useful troubleshooting commands

Inspect resources:

``` bash
kubectl get all -n polaris
kubectl get configmaps -n polaris
kubectl describe deployment polaris -n polaris
kubectl describe pods -n polaris
```

Inspect recent logs:

``` bash
kubectl logs deployment/polaris -n polaris --tail=200
```

Follow logs:

``` bash
kubectl logs -f deployment/polaris -n polaris
```

Check service endpoints:

``` bash
kubectl get endpoints polaris -n polaris
```

## 10. Future work: persistent metadata and object storage

For a more durable deployment:

1.  Configure PostgreSQL as the Polaris relational metastore. This
    prevents catalog metadata from depending on the lifetime of an
    in-memory process.
2.  Configure an object store separately for Iceberg data and metadata.
3.  For the planned Ceph RGW integration, configure its S3 endpoint,
    access credentials, bucket, permissions, and Polaris storage
    settings.
4.  Validate PyIceberg table creation, reads, writes, and recovery.

The Ceph RGW integration should be documented in a separate runbook. No
MinIO-specific assumptions or settings are required by this standalone
Polaris runbook.
