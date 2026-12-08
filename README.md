# Products CQRS

**Español** · [English](README.en.md)

API REST de productos en .NET 10 con Clean Architecture y CQRS, PostgreSQL y logs estructurados con Serilog y Seq. Se despliega en Kubernetes (minikube) con Helm y se publica con GitHub Actions.

Demo en producción: <https://products.fatecha.com.py/scalar>

## Contenido

- [Arquitectura](#arquitectura)
- [Tecnologías](#tecnologías)
- [API](#api)
- [Configuración](#configuración)
- [Desarrollo local](#desarrollo-local)
- [Kubernetes y Helm](#kubernetes-y-helm)
- [Observabilidad](#observabilidad)
- [CI/CD](#cicd)
- [Estructura del repositorio](#estructura-del-repositorio)

## Arquitectura

### Despliegue

<img src="images/deployment.png" alt="Diagrama de despliegue" width="900">

El tráfico entra por un nginx en el servidor (HTTPS) y llega al Ingress de minikube. La configuración de ese nginx está en `edge/products.fatecha.com.py.conf`. El pipeline publica la imagen en Docker Hub y un runner en el servidor ejecuta `helm upgrade`.

### Capas

<img src="images/layers.png" alt="Capas de Clean Architecture" width="420">

| Capa | Responsabilidad |
|---|---|
| Domain | Reglas del negocio (`Product`) y contratos (`IProductRepository`, `IUnitOfWork`). No depende de nadie. |
| Application | Casos de uso: comandos que escriben y consultas que leen, con validación (FluentValidation) y logging como behaviors. |
| Infrastructure | EF Core, PostgreSQL, repositorios y el almacén de lectura. |
| Api | Minimal API, manejo de errores, límite por IP y Serilog. |

Las dependencias apuntan hacia adentro: Domain no conoce a las demás capas.

### Recorrido de una solicitud

<img src="images/api-flow.png" alt="Recorrido de una solicitud dentro de la API" width="760">

## Tecnologías

| Área | Herramientas |
|---|---|
| API | .NET 10, Minimal API, OpenAPI y Scalar |
| Diseño | Clean Architecture, CQRS con mediator propio, FluentValidation |
| Datos | PostgreSQL 17, EF Core |
| Observabilidad | Serilog y Seq |
| Contenedores | Docker (multistage, multiarquitectura `linux/amd64` y `linux/arm64`) |
| Orquestación | Kubernetes con minikube, Helm |
| CI/CD | GitHub Actions con runner self-hosted |

## API

Los endpoints están versionados bajo `/v1/api/products`.

| Método | Ruta | Descripción | Respuestas |
|---|---|---|---|
| GET | `/v1/api/products` | Lista con búsqueda por nombre y paginación (`search`, `page`, `pageSize`) | 200, 400 |
| GET | `/v1/api/products/{id}` | Obtiene un producto | 200, 400, 404 |
| POST | `/v1/api/products` | Crea un producto | 201, 400, 422 |
| PUT | `/v1/api/products/{id}` | Actualiza un producto | 200, 400, 404, 422 |
| DELETE | `/v1/api/products/{id}` | Elimina un producto | 204, 400, 404 |

La documentación interactiva está en `/scalar` y el contrato en `/openapi/v1.json`.

**Errores.** Todas las respuestas de error usan `ProblemDetails` y no exponen detalles internos:

| Código | Cuándo |
|---|---|
| 400 | Datos de entrada inválidos o duplicado de nombre |
| 404 | El producto no existe |
| 422 | Se viola una regla de negocio |
| 429 | Se superó el límite diario por IP |
| 503 | PostgreSQL no está disponible |
| 500 | Error inesperado (sin detalle) |

**Límite por IP.** Cada IP puede hacer 50 lecturas y 1 escritura (crear, editar o borrar) por día. Los valores se cambian en `helm/products-cqrs/values.yaml`.

## Configuración

La API se configura solo con variables de entorno. En Kubernetes las aporta el ConfigMap y el Secret del chart; no hay valores dentro de la imagen.

| Variable | Descripción |
|---|---|
| `POSTGRES_HOST`, `POSTGRES_PORT` | Servidor de PostgreSQL (por defecto `localhost:5432`) |
| `POSTGRES_DB`, `POSTGRES_USER` | Base y usuario |
| `POSTGRES_PASSWORD` | Clave de la base (Secret) |
| `RATE_LIMIT_READS_PER_DAY`, `RATE_LIMIT_WRITES_PER_DAY` | Límites por IP |
| `SEQ_SERVER_URL` | URL de Seq; si no existe, los logs van solo a la consola |
| `SEQ_API_KEY` | API key de Seq (opcional) |

## Desarrollo local

Requisitos: .NET 10 SDK, Docker, minikube, kubectl y Helm.

1. Levantar el cluster y la base:

   ```bash
   minikube start
   helm install products-cqrs helm/products-cqrs -f helm/products-cqrs/values-dev.yaml
   kubectl port-forward svc/products-cqrs-db 5432:5432
   ```

2. En otra terminal, definir las variables de la tabla anterior (la clave de desarrollo está en `values-dev.yaml`) y ejecutar:

   ```bash
   dotnet run --project src/ProductsCqrs.Api
   ```

   La API queda en <http://localhost:5280/scalar>. El archivo `src/ProductsCqrs.Api/ProductsCqrs.http` trae ejemplos de cada endpoint.

## Kubernetes y Helm

La imagen se descarga de Docker Hub: `fabriziogiovannifatechavera/bootcamp-clt-api` (etiqueta `X.Y.Z`).

### Con Helm

```bash
minikube start
helm install products-cqrs helm/products-cqrs -f helm/products-cqrs/values-dev.yaml
kubectl port-forward svc/products-cqrs-api 8080:80
```

La API queda en <http://localhost:8080/scalar>. Desarrollo y producción usan el mismo chart: solo cambian el host del Ingress y el origen del Secret (`values-dev.yaml` y `values-prod.yaml`).

### Sin Helm

La carpeta `k8s/` tiene los mismos manifiestos que el chart con `values-prod.yaml`: `configmap.yaml`, `deployment.yaml`, `service.yaml`, `ingress.yaml`, `db-statefulset.yaml`, `db-service.yaml`, `db-initdb-configmap.yaml`, `seq-statefulset.yaml`, `seq-service.yaml`, `ingress-seq.yaml` y `secret.yaml.example`.

```bash
minikube start
kubectl create secret generic products-cqrs-secret \
  --from-literal=POSTGRES_PASSWORD='cambiar-esta-clave' \
  --from-literal=SEQ_FIRSTRUN_ADMINPASSWORDHASH='<hash de la clave de Seq>'
kubectl apply -f k8s/
kubectl rollout status deployment/products-cqrs-api
kubectl port-forward svc/products-cqrs-api 8080:80
```

Se despliega con kubectl o con Helm, no con los dos sobre el mismo cluster: Helm no adopta recursos creados con `kubectl apply`. Producción usa Helm. Si cambia un archivo de `k8s/`, hay que cambiarlo también en el chart.

### Secret

El Secret `products-cqrs-secret` se crea a mano y no está en el repo.

| Clave | Obligatoria |
|---|---|
| `POSTGRES_PASSWORD` | Sí |
| `SEQ_FIRSTRUN_ADMINPASSWORDHASH` | Sí (solo se aplica la primera vez que Seq arranca con el volumen vacío) |
| `SEQ_API_KEY` | No |

### Seguridad de los pods

La API corre sin root, con el sistema de archivos de solo lectura, sin capabilities y con perfil seccomp `RuntimeDefault`.

## Observabilidad

La API escribe logs estructurados con Serilog (solo en la capa Api; Application usa `Microsoft.Extensions.Logging`). Van a la consola y, si existe `SEQ_SERVER_URL`, también a Seq.

Cada evento lleva propiedades filtrables: `Application`, `Environment`, `MachineName` (el pod), `ClientIp`, `StatusCode`, `ProductId`, `Request` y `Policy`.

| Nivel | Uso |
|---|---|
| Information | Operaciones correctas y eventos de negocio |
| Warning | Fallos esperados: validación, 404, regla de dominio, límite excedido, base no disponible |
| Error | Fallos inesperados (500), con su excepción |
| Fatal | La API no puede arrancar |

Seq se publica en <https://seq.fatecha.com.py> con el usuario `admin`. El nginx del servidor (`edge/seq.fatecha.com.py.conf`) limita el login a 5 intentos por minuto y por IP (429 al excederlo) y no expone la ingesta (`/api/events`), porque la API envía los logs por dentro del cluster.

Para abrirlo sin pasar por internet:

```bash
kubectl port-forward svc/products-cqrs-seq 8081:80
```

## CI/CD

GitHub Actions, en `.github/workflows`:

| Workflow | Cuándo | Qué hace |
|---|---|---|
| `ci.yml` | Pull request y push a `main` | Compila, valida el chart con `helm lint` y construye la imagen |
| `cd.yml` | Tag `vX.Y.Z` | Publica la imagen multiarquitectura en Docker Hub y despliega con `helm upgrade --atomic` |

El repositorio es producción: el deploy aplica `helm/products-cqrs` con `values-prod.yaml` y solo le pasa la versión de la imagen.

**Configuración en GitHub:** secrets `DOCKERHUB_USERNAME` y `DOCKERHUB_TOKEN`, un Environment `production` con revisores obligatorios y regla de tags `v*`, y un runner self-hosted en el servidor con la etiqueta `products-prod`.

**Publicar una versión:**

```bash
git tag vX.Y.Z
git push origin vX.Y.Z
```

El commit debe estar en `main`. Después se aprueba el despliegue en Actions. Para volver atrás: `helm rollback products-cqrs`.

## Estructura del repositorio

```text
.github/workflows/   CI y CD
edge/                configuración del nginx del servidor
helm/products-cqrs/  chart de Helm (values, values-dev, values-prod)
k8s/                 manifiestos planos de Kubernetes
images/              diagramas del README
src/                 Api, Application, Domain e Infrastructure
Dockerfile           imagen multistage
```
