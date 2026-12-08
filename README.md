# Products CQRS

**Español** · [English](README.en.md)

API REST de productos en .NET 10, con Clean Architecture y CQRS, PostgreSQL y logs estructurados en Seq. Se despliega en Kubernetes (minikube) con Helm y se publica con GitHub Actions.

- **Demo:** <https://products.fatecha.com.py/scalar>
- **Logs:** <https://seq.fatecha.com.py>

## Índice

1. [Arquitectura](#1-arquitectura)
2. [API](#2-api)
3. [Configuración](#3-configuración)
4. [Ejecución](#4-ejecución)
5. [Kubernetes](#5-kubernetes)
6. [Observabilidad](#6-observabilidad)
7. [CI/CD](#7-cicd)
8. [Estructura del repositorio](#8-estructura-del-repositorio)

---

## 1. Arquitectura

### 1.1 Stack

- **Aplicación:** .NET 10, Minimal API, OpenAPI y Scalar
- **Diseño:** Clean Architecture, CQRS con mediator propio, FluentValidation
- **Datos:** PostgreSQL 17 y EF Core
- **Observabilidad:** Serilog y Seq
- **Contenedores:** Docker multistage, imagen `linux/amd64` y `linux/arm64`
- **Orquestación:** Kubernetes (minikube) y Helm
- **Entrega:** GitHub Actions con runner self-hosted

### 1.2 Despliegue

<img src="images/deployment.png" alt="Diagrama de despliegue" width="900">

El tráfico entra por un nginx en el servidor (HTTPS) y llega al Ingress de minikube. El pipeline publica la imagen en Docker Hub y un runner en el servidor ejecuta `helm upgrade`.

La configuración de ese nginx está en `edge/`.

### 1.3 Capas

<img src="images/layers.png" alt="Capas de Clean Architecture" width="420">

- **Domain:** reglas del negocio (`Product`) y contratos (`IProductRepository`, `IUnitOfWork`). No depende de ninguna otra capa.
- **Application:** casos de uso. Los comandos escriben, las consultas leen, y la validación y el logging son behaviors del mediator.
- **Infrastructure:** EF Core, PostgreSQL y repositorios.
- **Api:** Minimal API, manejo de errores, límite por IP y Serilog.

Las dependencias apuntan hacia adentro.

### 1.4 Recorrido de una solicitud

<img src="images/api-flow.png" alt="Recorrido de una solicitud dentro de la API" width="760">

### 1.5 Protección en el borde

El nginx del servidor es la primera capa de defensa. Su configuración está en `edge/`, un archivo por dominio.

**`products.fatecha.com.py`** (`edge/products.fatecha.com.py.conf`)

- HTTPS obligatorio: el puerto 80 redirige a 443 y solo se aceptan TLS 1.2 y 1.3.
- Solo se aceptan las rutas de la aplicación: `/v1/api/`, `/scalar` y `/openapi/`. Cualquier otra (`/.env`, `/admin`, `/login`…) se corta con `444`, sin respuesta, y no llega al cluster ni a Seq.
- Límite de 10 solicitudes por segundo por IP, con ráfaga de 20 (429 al excederlo).

**`seq.fatecha.com.py`** (`edge/seq.fatecha.com.py.conf`)

- HTTPS obligatorio, con las mismas versiones de TLS.
- El login se limita a 5 intentos por minuto y por IP (429 al excederlo).
- La ingesta (`/api/events/raw` e `/ingest/`) devuelve 404: la API envía los logs por dentro del cluster.

**Certificados:** Let's Encrypt, emitidos con certbot por el método webroot. Un contenedor de certbot los renueva solo.

Estos límites son del borde; el límite diario por IP de la sección 2.3 lo aplica la propia API.

---

## 2. API

Todas las rutas están versionadas bajo `/v1/api/products`. La documentación interactiva está en `/scalar` y el contrato en `/openapi/v1.json`.

### 2.1 Endpoints

- `GET /v1/api/products`: lista con búsqueda por nombre y paginación (`search`, `page`, `pageSize`). Responde 200 o 400.
- `GET /v1/api/products/{id}`: obtiene un producto. Responde 200, 400 o 404.
- `POST /v1/api/products`: crea un producto. Responde 201, 400 o 422.
- `PUT /v1/api/products/{id}`: actualiza un producto. Responde 200, 400, 404 o 422.
- `DELETE /v1/api/products/{id}`: elimina un producto. Responde 204, 400 o 404.

### 2.2 Manejo de errores

Todo error se devuelve como `ProblemDetails` y sin detalles internos.

- **400:** datos inválidos o nombre duplicado
- **404:** el producto no existe
- **422:** se viola una regla de negocio
- **429:** se superó el límite por IP
- **503:** PostgreSQL no está disponible
- **500:** error inesperado

### 2.3 Límite por IP

Cada IP puede hacer 50 lecturas y 1 escritura (crear, editar o borrar) por día. Los valores se cambian en `helm/products-cqrs/values.yaml`.

---

## 3. Configuración

La API se configura solo con variables de entorno. En Kubernetes las aportan el ConfigMap y el Secret del chart.

### 3.1 Base de datos

- `POSTGRES_HOST` y `POSTGRES_PORT`: servidor (por defecto `localhost:5432`)
- `POSTGRES_DB` y `POSTGRES_USER`: base y usuario
- `POSTGRES_PASSWORD`: clave (viene del Secret)

### 3.2 Límite por IP

- `RATE_LIMIT_READS_PER_DAY`
- `RATE_LIMIT_WRITES_PER_DAY`

### 3.3 Seq

- `SEQ_SERVER_URL`: si no existe, los logs van solo a la consola
- `SEQ_API_KEY`: opcional

---

## 4. Ejecución

### 4.1 Requisitos

.NET 10 SDK, Docker, minikube, kubectl y Helm.

### 4.2 Desarrollo local

1. Levantar el cluster y la base:

   ```bash
   minikube start
   helm install products-cqrs helm/products-cqrs -f helm/products-cqrs/values-dev.yaml
   kubectl port-forward svc/products-cqrs-db 5432:5432
   ```

2. En otra terminal, definir las variables de la sección 3 (la clave de desarrollo está en `values-dev.yaml`) y ejecutar:

   ```bash
   dotnet run --project src/ProductsCqrs.Api
   ```

La API queda en <http://localhost:5280/scalar>. El archivo `src/ProductsCqrs.Api/ProductsCqrs.http` trae un ejemplo por endpoint.

---

## 5. Kubernetes

La imagen se descarga de Docker Hub: `fabriziogiovannifatechavera/bootcamp-clt-api`, con la etiqueta `X.Y.Z`.

### 5.1 Con Helm

```bash
minikube start
helm install products-cqrs helm/products-cqrs -f helm/products-cqrs/values-dev.yaml
kubectl port-forward svc/products-cqrs-api 8080:80
```

La API queda en <http://localhost:8080/scalar>.

Desarrollo y producción usan el mismo chart. Solo cambian los hosts del Ingress y el origen del Secret, en `values-dev.yaml` y `values-prod.yaml`.

### 5.2 Sin Helm

La carpeta `k8s/` contiene los mismos manifiestos que el chart con `values-prod.yaml`:

- **API:** `configmap.yaml`, `deployment.yaml`, `service.yaml`, `ingress.yaml`
- **Base de datos:** `db-statefulset.yaml`, `db-service.yaml`, `db-initdb-configmap.yaml`
- **Seq:** `seq-statefulset.yaml`, `seq-service.yaml`, `ingress-seq.yaml`
- **Secret:** `secret.yaml.example`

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

### 5.3 Secret

El Secret `products-cqrs-secret` se crea a mano y no está en el repo.

- `POSTGRES_PASSWORD`: obligatoria
- `SEQ_FIRSTRUN_ADMINPASSWORDHASH`: obligatoria; solo se aplica la primera vez que Seq arranca con el volumen vacío
- `SEQ_API_KEY`: opcional

### 5.4 Seguridad de los pods

La API corre sin root, con el sistema de archivos de solo lectura, sin capabilities y con el perfil seccomp `RuntimeDefault`.

---

## 6. Observabilidad

### 6.1 Logs estructurados

La API escribe con Serilog, configurado solo en la capa Api. Los logs van a la consola y, si existe `SEQ_SERVER_URL`, a Seq.

Cada evento lleva propiedades filtrables: `Application`, `Environment`, `MachineName`, `ClientIp`, `StatusCode`, `ProductId`, `Request` y `Policy`.

### 6.2 Niveles

- **Information:** operaciones correctas y eventos de negocio
- **Warning:** fallos esperados (validación, 404, regla de dominio, límite excedido, base no disponible)
- **Error:** fallos inesperados, con su excepción
- **Fatal:** la API no puede arrancar

### 6.3 Seq

Seq corre dentro del cluster y se publica en <https://seq.fatecha.com.py> con el usuario `admin`.

El nginx del servidor (`edge/seq.fatecha.com.py.conf`) limita el login a 5 intentos por minuto y por IP, con 429 al excederlo. No expone la ingesta (`/api/events/raw` e `/ingest/`), porque la API envía los logs por dentro del cluster.

Para abrirlo sin pasar por internet:

```bash
kubectl port-forward svc/products-cqrs-seq 8081:80
```

---

## 7. CI/CD

### 7.1 Workflows

Están en `.github/workflows`.

- **`ci.yml`:** en pull requests y en push a `main`. Compila, valida el chart con `helm lint` y construye la imagen.
- **`cd.yml`:** al crear un tag `vX.Y.Z`. Publica la imagen multiarquitectura en Docker Hub y despliega con `helm upgrade --atomic`.

El repositorio es producción: el deploy aplica `helm/products-cqrs` con `values-prod.yaml` y solo le pasa la versión de la imagen.

### 7.2 Configuración en GitHub

- Secrets `DOCKERHUB_USERNAME` y `DOCKERHUB_TOKEN`
- Environment `production`, con revisores obligatorios y regla de tags `v*`
- Runner self-hosted en el servidor con la etiqueta `products-prod`

### 7.3 Publicar una versión

```bash
git tag vX.Y.Z
git push origin vX.Y.Z
```

El commit debe estar en `main`. Después se aprueba el despliegue en Actions.

Para volver a la versión anterior:

```bash
helm rollback products-cqrs
```

---

## 8. Estructura del repositorio

```text
.github/workflows/   CI y CD
edge/                configuración del nginx del servidor
helm/products-cqrs/  chart de Helm (values, values-dev, values-prod)
k8s/                 manifiestos planos de Kubernetes
images/              diagramas del README
src/                 Api, Application, Domain e Infrastructure
Dockerfile           imagen multistage
```
