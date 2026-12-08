# Products CQRS

[Español](README.md) · **English**

Product REST API in .NET 10, with Clean Architecture and CQRS, PostgreSQL and structured logs in Seq. It runs on Kubernetes (minikube) with Helm and is released with GitHub Actions.

- **Demo:** <https://products.fatecha.com.py/scalar>
- **Logs:** <https://seq.fatecha.com.py>

## Contents

1. [Architecture](#1-architecture)
2. [API](#2-api)
3. [Configuration](#3-configuration)
4. [Running](#4-running)
5. [Kubernetes](#5-kubernetes)
6. [Observability](#6-observability)
7. [CI/CD](#7-cicd)
8. [Repository layout](#8-repository-layout)

---

## 1. Architecture

### 1.1 Stack

- **Application:** .NET 10, Minimal API, OpenAPI and Scalar
- **Design:** Clean Architecture, CQRS with a custom mediator, FluentValidation
- **Data:** PostgreSQL 17 and EF Core
- **Observability:** Serilog and Seq
- **Containers:** multistage Docker, `linux/amd64` and `linux/arm64` image
- **Orchestration:** Kubernetes (minikube) and Helm
- **Delivery:** GitHub Actions with a self-hosted runner

### 1.2 Deployment

<img src="images/deployment.png" alt="Deployment diagram" width="900">

Traffic enters through an nginx on the server (HTTPS) and reaches the minikube Ingress. The pipeline publishes the image to Docker Hub and a runner on the server executes `helm upgrade`.

That nginx configuration lives in `edge/`.

### 1.3 Layers

<img src="images/layers.png" alt="Clean Architecture layers" width="420">

- **Domain:** business rules (`Product`) and contracts (`IProductRepository`, `IUnitOfWork`). It depends on no other layer.
- **Application:** use cases. Commands write, queries read, and validation and logging are mediator behaviors.
- **Infrastructure:** EF Core, PostgreSQL and repositories.
- **Api:** Minimal API, error handling, per-IP limits and Serilog.

Dependencies point inward.

### 1.4 Request flow

<img src="images/api-flow.png" alt="How a request travels through the API" width="760">

### 1.5 Edge protection

The server nginx is the first line of defense. Its configuration lives in `edge/`, one file per domain.

**`products.fatecha.com.py`** (`edge/products.fatecha.com.py.conf`)

- HTTPS only: port 80 redirects to 443 and only TLS 1.2 and 1.3 are accepted.
- Only the application's routes are accepted: `/v1/api/`, `/scalar` and `/openapi/`. Anything else (`/.env`, `/admin`, `/login`…) is dropped with `444`, with no response, and never reaches the cluster or Seq.
- Limit of 10 requests per second per IP, with a burst of 20 (429 when exceeded).

**`seq.fatecha.com.py`** (`edge/seq.fatecha.com.py.conf`)

- HTTPS only, with the same TLS versions.
- Login is limited to 5 attempts per minute per IP (429 when exceeded).
- Ingestion (`/api/events/raw` and `/ingest/`) returns 404: the API sends logs inside the cluster.

**Certificates:** Let's Encrypt, issued with certbot using the webroot method. A certbot container renews them automatically.

These limits are at the edge; the daily per-IP limit in section 2.3 is applied by the API itself.

---

## 2. API

All routes are versioned under `/v1/api/products`. Interactive documentation is at `/scalar` and the contract at `/openapi/v1.json`.

### 2.1 Endpoints

- `GET /v1/api/products`: list with name search and pagination (`search`, `page`, `pageSize`). Returns 200 or 400.
- `GET /v1/api/products/{id}`: get a product. Returns 200, 400 or 404.
- `POST /v1/api/products`: create a product. Returns 201, 400 or 422.
- `PUT /v1/api/products/{id}`: update a product. Returns 200, 400, 404 or 422.
- `DELETE /v1/api/products/{id}`: delete a product. Returns 204, 400 or 404.

### 2.2 Error handling

Every error is returned as `ProblemDetails` with no internal details.

- **400:** invalid input or duplicate name
- **404:** the product does not exist
- **422:** a business rule is violated
- **429:** the per-IP limit was exceeded
- **503:** PostgreSQL is unavailable
- **500:** unexpected error

### 2.3 Per-IP limit

Each IP can make 50 reads and 1 write (create, update or delete) per day. The values are changed in `helm/products-cqrs/values.yaml`.

---

## 3. Configuration

The API is configured only through environment variables. On Kubernetes they come from the chart's ConfigMap and Secret.

### 3.1 Database

- `POSTGRES_HOST` and `POSTGRES_PORT`: server (default `localhost:5432`)
- `POSTGRES_DB` and `POSTGRES_USER`: database and user
- `POSTGRES_PASSWORD`: password (comes from the Secret)

### 3.2 Per-IP limit

- `RATE_LIMIT_READS_PER_DAY`
- `RATE_LIMIT_WRITES_PER_DAY`

### 3.3 Seq

- `SEQ_SERVER_URL`: if unset, logs go to the console only
- `SEQ_API_KEY`: optional

---

## 4. Running

### 4.1 Requirements

.NET 10 SDK, Docker, minikube, kubectl and Helm.

### 4.2 Local development

1. Start the cluster and the database:

   ```bash
   minikube start
   helm install products-cqrs helm/products-cqrs -f helm/products-cqrs/values-dev.yaml
   kubectl port-forward svc/products-cqrs-db 5432:5432
   ```

2. In another terminal, set the variables from section 3 (the development password is in `values-dev.yaml`) and run:

   ```bash
   dotnet run --project src/ProductsCqrs.Api
   ```

The API is at <http://localhost:5280/scalar>. The `src/ProductsCqrs.Api/ProductsCqrs.http` file has one example per endpoint.

---

## 5. Kubernetes

The image is pulled from Docker Hub: `fabriziogiovannifatechavera/bootcamp-clt-api`, tag `X.Y.Z`.

### 5.1 With Helm

```bash
minikube start
helm install products-cqrs helm/products-cqrs -f helm/products-cqrs/values-dev.yaml
kubectl port-forward svc/products-cqrs-api 8080:80
```

The API is at <http://localhost:8080/scalar>.

Development and production use the same chart. Only the Ingress hosts and the origin of the Secret change, in `values-dev.yaml` and `values-prod.yaml`.

### 5.2 Without Helm

The `k8s/` folder holds the same manifests as the chart with `values-prod.yaml`:

- **API:** `configmap.yaml`, `deployment.yaml`, `service.yaml`, `ingress.yaml`
- **Database:** `db-statefulset.yaml`, `db-service.yaml`, `db-initdb-configmap.yaml`
- **Seq:** `seq-statefulset.yaml`, `seq-service.yaml`, `ingress-seq.yaml`
- **Secret:** `secret.yaml.example`

```bash
minikube start
kubectl create secret generic products-cqrs-secret \
  --from-literal=POSTGRES_PASSWORD='change-this-password' \
  --from-literal=SEQ_FIRSTRUN_ADMINPASSWORDHASH='<Seq password hash>'
kubectl apply -f k8s/
kubectl rollout status deployment/products-cqrs-api
kubectl port-forward svc/products-cqrs-api 8080:80
```

Deploy with kubectl or with Helm, not both on the same cluster: Helm does not adopt resources created with `kubectl apply`. Production uses Helm. If a file in `k8s/` changes, change it in the chart too.

### 5.3 Secret

The `products-cqrs-secret` Secret is created by hand and is not in the repo.

- `POSTGRES_PASSWORD`: required
- `SEQ_FIRSTRUN_ADMINPASSWORDHASH`: required; only applied the first time Seq starts with an empty volume
- `SEQ_API_KEY`: optional

### 5.4 Pod security

The API runs as non-root, with a read-only filesystem, no capabilities and the `RuntimeDefault` seccomp profile.

---

## 6. Observability

### 6.1 Structured logs

The API writes with Serilog, configured in the Api layer only. Logs go to the console and, if `SEQ_SERVER_URL` is set, to Seq.

Every event carries filterable properties: `Application`, `Environment`, `MachineName`, `ClientIp`, `StatusCode`, `ProductId`, `Request` and `Policy`.

### 6.2 Levels

- **Information:** successful operations and business events
- **Warning:** expected failures (validation, 404, domain rule, limit exceeded, database unavailable)
- **Error:** unexpected failures, with their exception
- **Fatal:** the API cannot start

### 6.3 Seq

Seq runs inside the cluster and is published at <https://seq.fatecha.com.py> with the user `admin`.

The server nginx (`edge/seq.fatecha.com.py.conf`) limits login to 5 attempts per minute per IP, returning 429 when exceeded. It does not expose ingestion (`/api/events/raw` and `/ingest/`), because the API sends logs inside the cluster.

To open it without going through the internet:

```bash
kubectl port-forward svc/products-cqrs-seq 8081:80
```

---

## 7. CI/CD

### 7.1 Workflows

They live in `.github/workflows`.

- **`ci.yml`:** on pull requests and pushes to `main`. Builds, validates the chart with `helm lint` and builds the image.
- **`cd.yml`:** when a `vX.Y.Z` tag is created. Publishes the multi-architecture image to Docker Hub and deploys with `helm upgrade --atomic`.

The repository is production: the deploy applies `helm/products-cqrs` with `values-prod.yaml` and only passes the image version.

### 7.2 GitHub setup

- `DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN` secrets
- `production` Environment, with required reviewers and a `v*` tag rule
- Self-hosted runner on the server with the `products-prod` label

### 7.3 Releasing a version

```bash
git tag vX.Y.Z
git push origin vX.Y.Z
```

The commit must be on `main`. Then approve the deployment in Actions.

To go back to the previous version:

```bash
helm rollback products-cqrs
```

---

## 8. Repository layout

```text
.github/workflows/   CI and CD
edge/                server nginx configuration
helm/products-cqrs/  Helm chart (values, values-dev, values-prod)
k8s/                 plain Kubernetes manifests
images/              README diagrams
src/                 Api, Application, Domain and Infrastructure
Dockerfile           multistage image
```
