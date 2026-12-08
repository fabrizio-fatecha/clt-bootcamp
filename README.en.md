# Products CQRS

[Español](README.md) · **English**

A product REST API in .NET 10 with Clean Architecture and CQRS, PostgreSQL, and structured logging with Serilog and Seq. It runs on Kubernetes (minikube) with Helm and is released with GitHub Actions.

Production demo: <https://products.fatecha.com.py/scalar>

## Contents

- [Architecture](#architecture)
- [Technologies](#technologies)
- [API](#api)
- [Configuration](#configuration)
- [Local development](#local-development)
- [Kubernetes and Helm](#kubernetes-and-helm)
- [Observability](#observability)
- [CI/CD](#cicd)
- [Repository layout](#repository-layout)

## Architecture

### Deployment

<img src="images/deployment.png" alt="Deployment diagram" width="900">

Traffic enters through an nginx on the server (HTTPS) and reaches the minikube Ingress. That nginx configuration lives in `edge/products.fatecha.com.py.conf`. The pipeline publishes the image to Docker Hub and a runner on the server executes `helm upgrade`.

### Layers

<img src="images/layers.png" alt="Clean Architecture layers" width="420">

| Layer | Responsibility |
|---|---|
| Domain | Business rules (`Product`) and contracts (`IProductRepository`, `IUnitOfWork`). Depends on nothing. |
| Application | Use cases: commands that write and queries that read, with validation (FluentValidation) and logging as behaviors. |
| Infrastructure | EF Core, PostgreSQL, repositories and the read store. |
| Api | Minimal API, error handling, per-IP limits and Serilog. |

Dependencies point inward: Domain knows nothing about the other layers.

### Request flow

<img src="images/api-flow.png" alt="How a request travels through the API" width="760">

## Technologies

| Area | Tools |
|---|---|
| API | .NET 10, Minimal API, OpenAPI and Scalar |
| Design | Clean Architecture, CQRS with a custom mediator, FluentValidation |
| Data | PostgreSQL 17, EF Core |
| Observability | Serilog and Seq |
| Containers | Docker (multistage, multi-architecture `linux/amd64` and `linux/arm64`) |
| Orchestration | Kubernetes with minikube, Helm |
| CI/CD | GitHub Actions with a self-hosted runner |

## API

Endpoints are versioned under `/v1/api/products`.

| Method | Path | Description | Responses |
|---|---|---|---|
| GET | `/v1/api/products` | List with name search and pagination (`search`, `page`, `pageSize`) | 200, 400 |
| GET | `/v1/api/products/{id}` | Get a product | 200, 400, 404 |
| POST | `/v1/api/products` | Create a product | 201, 400, 422 |
| PUT | `/v1/api/products/{id}` | Update a product | 200, 400, 404, 422 |
| DELETE | `/v1/api/products/{id}` | Delete a product | 204, 400, 404 |

Interactive documentation is at `/scalar` and the contract at `/openapi/v1.json`.

**Errors.** Every error response uses `ProblemDetails` and exposes no internal details:

| Code | When |
|---|---|
| 400 | Invalid input or duplicate name |
| 404 | The product does not exist |
| 422 | A business rule is violated |
| 429 | The daily per-IP limit was exceeded |
| 503 | PostgreSQL is unavailable |
| 500 | Unexpected error (no detail) |

**Per-IP limit.** Each IP can make 50 reads and 1 write (create, update or delete) per day. The values are changed in `helm/products-cqrs/values.yaml`.

## Configuration

The API is configured only through environment variables. On Kubernetes they come from the chart's ConfigMap and Secret; nothing is baked into the image.

| Variable | Description |
|---|---|
| `POSTGRES_HOST`, `POSTGRES_PORT` | PostgreSQL server (default `localhost:5432`) |
| `POSTGRES_DB`, `POSTGRES_USER` | Database and user |
| `POSTGRES_PASSWORD` | Database password (Secret) |
| `RATE_LIMIT_READS_PER_DAY`, `RATE_LIMIT_WRITES_PER_DAY` | Per-IP limits |
| `SEQ_SERVER_URL` | Seq URL; if unset, logs go to the console only |
| `SEQ_API_KEY` | Seq API key (optional) |

## Local development

Requirements: .NET 10 SDK, Docker, minikube, kubectl and Helm.

1. Start the cluster and the database:

   ```bash
   minikube start
   helm install products-cqrs helm/products-cqrs -f helm/products-cqrs/values-dev.yaml
   kubectl port-forward svc/products-cqrs-db 5432:5432
   ```

2. In another terminal, set the variables from the table above (the development password is in `values-dev.yaml`) and run:

   ```bash
   dotnet run --project src/ProductsCqrs.Api
   ```

   The API is at <http://localhost:5280/scalar>. The `src/ProductsCqrs.Api/ProductsCqrs.http` file has an example for each endpoint.

## Kubernetes and Helm

The image is pulled from Docker Hub: `fabriziogiovannifatechavera/bootcamp-clt-api` (tag `X.Y.Z`).

### With Helm

```bash
minikube start
helm install products-cqrs helm/products-cqrs -f helm/products-cqrs/values-dev.yaml
kubectl port-forward svc/products-cqrs-api 8080:80
```

The API is at <http://localhost:8080/scalar>. Development and production use the same chart: only the Ingress host and the origin of the Secret change (`values-dev.yaml` and `values-prod.yaml`).

### Without Helm

The `k8s/` folder holds the same manifests as the chart with `values-prod.yaml`: `configmap.yaml`, `deployment.yaml`, `service.yaml`, `ingress.yaml`, `db-statefulset.yaml`, `db-service.yaml`, `db-initdb-configmap.yaml`, `seq-statefulset.yaml`, `seq-service.yaml`, `ingress-seq.yaml` and `secret.yaml.example`.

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

### Secret

The `products-cqrs-secret` Secret is created by hand and is not in the repo.

| Key | Required |
|---|---|
| `POSTGRES_PASSWORD` | Yes |
| `SEQ_FIRSTRUN_ADMINPASSWORDHASH` | Yes (only applied the first time Seq starts with an empty volume) |
| `SEQ_API_KEY` | No |

### Pod security

The API runs as non-root, with a read-only filesystem, no capabilities and the `RuntimeDefault` seccomp profile.

## Observability

The API writes structured logs with Serilog (in the Api layer only; Application uses `Microsoft.Extensions.Logging`). They go to the console and, if `SEQ_SERVER_URL` is set, to Seq as well.

Every event carries filterable properties: `Application`, `Environment`, `MachineName` (the pod), `ClientIp`, `StatusCode`, `ProductId`, `Request` and `Policy`.

| Level | Use |
|---|---|
| Information | Successful operations and business events |
| Warning | Expected failures: validation, 404, domain rule, limit exceeded, database unavailable |
| Error | Unexpected failures (500), with their exception |
| Fatal | The API cannot start |

Seq is published at <https://seq.fatecha.com.py> with the user `admin`. The server nginx (`edge/seq.fatecha.com.py.conf`) limits login to 5 attempts per minute per IP (429 when exceeded) and does not expose ingestion (`/api/events`), because the API sends logs inside the cluster.

To open it without going through the internet:

```bash
kubectl port-forward svc/products-cqrs-seq 8081:80
```

## CI/CD

GitHub Actions, in `.github/workflows`:

| Workflow | When | What it does |
|---|---|---|
| `ci.yml` | Pull request and push to `main` | Builds, validates the chart with `helm lint` and builds the image |
| `cd.yml` | Tag `vX.Y.Z` | Publishes the multi-architecture image to Docker Hub and deploys with `helm upgrade --atomic` |

The repository is production: the deploy applies `helm/products-cqrs` with `values-prod.yaml` and only passes the image version.

**GitHub setup:** `DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN` secrets, a `production` Environment with required reviewers and a `v*` tag rule, and a self-hosted runner on the server with the `products-prod` label.

**Releasing a version:**

```bash
git tag vX.Y.Z
git push origin vX.Y.Z
```

The commit must be on `main`. Then approve the deployment in Actions. To roll back: `helm rollback products-cqrs`.

## Repository layout

```text
.github/workflows/   CI and CD
edge/                server nginx configuration
helm/products-cqrs/  Helm chart (values, values-dev, values-prod)
k8s/                 plain Kubernetes manifests
images/              README diagrams
src/                 Api, Application, Domain and Infrastructure
Dockerfile           multistage image
```
