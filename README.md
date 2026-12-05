# CLT BOOTCAMP NOV - 2026

Spanish :

    Products CQRS: API de productos en .NET 10 con Clean Architecture y CQRS, con PostgreSQL. Logs estructurados con Serilog y Seq. Corre con Docker Compose (con nginx) o en Kubernetes con minikube y Helm, que es lo que usa producción.

    Para Docker Compose y para desarrollar, primero se copia .env.example a .env y se completa la clave POSTGRES_PASSWORD. Ahí están todas las variables.

    Con Docker Compose: docker compose up -d --build, se abre http://localhost/scalar y los logs se ven en Seq: http://localhost:5341
    Para desarrollar: docker compose up -d db y después dotnet run --project src/ProductsCqrs.Api (http://localhost:5280/scalar)

    Cada IP puede hacer 50 lecturas y 1 escritura (crear, editar o borrar) por día. Los números se cambian en el .env, o en helm/products-cqrs/values.yaml con Kubernetes.

    La API está versionada: los endpoints viven bajo /v1/api/products (la ruta anterior /api/products ya no existe).

    Con Kubernetes (carpeta helm/products-cqrs): minikube start, helm install products-cqrs helm/products-cqrs -f helm/products-cqrs/values-dev.yaml y kubectl port-forward svc/products-cqrs-api 8080:80 (http://localhost:8080/scalar)
    La carpeta k8s/ tiene los manifiestos planos (Deployment, Service, ConfigMap, Ingress, base de datos y Seq) para aplicarlos con kubectl apply -f k8s/ (ver k8s/README.md). Son el mismo chart ya renderizado, no una configuración distinta: se generan con python3 scripts/generar-k8s.py y el CI verifica que coincidan.
    El Ingress ocupa el lugar del nginx. Desarrollo y producción usan el mismo chart y la misma configuración: solo cambian el host del Ingress y el origen del Secret. En producción el Secret (products-cqrs-secret) se crea a mano y no va en el repo; sus claves están en docs/cicd.md.
    Los pods de la API corren sin root, con el sistema de archivos de solo lectura y sin capabilities.

    La imagen se baja de Docker Hub: fabriziogiovannifatechavera/bootcamp-clt-api:1.1.0
    Es multiarquitectura: sirve para linux/amd64 y linux/arm64.

English :

    Products CQRS: A .NET 10 product API built using Clean Architecture and CQRS, with PostgreSQL. Structured logging with Serilog and Seq. It runs with Docker Compose (with Nginx) or on Kubernetes with minikube and Helm, which is what production uses.

    For Docker Compose and for development, first copy `.env.example` to `.env` and provide a value for the `POSTGRES_PASSWORD` key. All necessary variables are defined there.

    With Docker Compose: execute `docker compose up -d --build`, access `http://localhost/scalar`, and read the logs in Seq at `http://localhost:5341`.
    For development: run `docker compose up -d db`, then execute `dotnet run --project src/ProductsCqrs.Api` (available at `http://localhost:5280/scalar`).

    Each IP address is limited to 50 read operations and 1 write operation (create, edit, or delete) per day. These limits can be adjusted in the `.env` file, or in `helm/products-cqrs/values.yaml` on Kubernetes.

    The API is versioned: endpoints live under `/v1/api/products` (the previous `/api/products` route no longer exists).

    On Kubernetes (`helm/products-cqrs` folder): `minikube start`, `helm install products-cqrs helm/products-cqrs -f helm/products-cqrs/values-dev.yaml` and `kubectl port-forward svc/products-cqrs-api 8080:80` (http://localhost:8080/scalar)
    The `k8s/` folder holds the plain manifests (Deployment, Service, ConfigMap, Ingress, database and Seq) to apply with `kubectl apply -f k8s/` (see `k8s/README.md`). They are the same chart already rendered, not a different configuration: they are generated with `python3 scripts/generar-k8s.py` and CI checks they match.
    The Ingress takes the place of nginx. Development and production use the same chart and the same configuration: only the Ingress host and the origin of the Secret change. In production the Secret (`products-cqrs-secret`) is created by hand and is not in the repo; its keys are listed in `docs/cicd.md`.
    The API pods run as non-root, with a read-only filesystem and no capabilities.

    The image is pulled from Docker Hub: `fabriziogiovannifatechavera/bootcamp-clt-api:1.1.0`
    It is multi-architecture: it works on `linux/amd64` and `linux/arm64`.

<img src="images/demo.png" alt="Demo" width="70" align="middle"> Demo funcional / Functional demo : https://products.fatecha.com.py

## Logs / Logging

Spanish :

    La API escribe logs estructurados con Serilog (solo en la capa Api; Application usa Microsoft.Extensions.Logging). Van a la consola y, si existe SEQ_SERVER_URL, también a Seq.
    Cada evento lleva propiedades que se pueden filtrar: Application, Environment, MachineName (el pod), ClientIp, StatusCode, ProductId, Request, Policy.
    Niveles: Information para lo que salió bien y los eventos de negocio; Warning para fallos esperados (validación, 404, regla de dominio, límite diario excedido); Error solo para fallos inesperados (500) con su excepción; Fatal si la API no puede arrancar.
    En Kubernetes, Seq corre dentro del cluster y no se expone a internet: kubectl port-forward svc/products-cqrs-seq 8081:80 y se abre http://localhost:8081 (usuario admin).

English :

    The API writes structured logs with Serilog (in the Api layer only; Application uses Microsoft.Extensions.Logging). They go to the console and, if `SEQ_SERVER_URL` is set, to Seq as well.
    Every event carries filterable properties: Application, Environment, MachineName (the pod), ClientIp, StatusCode, ProductId, Request, Policy.
    Levels: Information for successful operations and business events; Warning for expected failures (validation, 404, domain rule, daily limit exceeded); Error only for unexpected failures (500) with their exception; Fatal if the API cannot start.
    On Kubernetes, Seq runs inside the cluster and is not exposed to the internet: `kubectl port-forward svc/products-cqrs-seq 8081:80` and open `http://localhost:8081` (user `admin`).

## CI/CD

Spanish :

    GitHub Actions (carpeta .github/workflows): ci.yml compila, valida el chart de Helm y construye la imagen en cada pull request y push a main. cd.yml publica la imagen en Docker Hub y despliega en producción al subir un tag vX.Y.Z.
    El repositorio es producción: el deploy aplica helm/products-cqrs con values-prod.yaml, sin ningún valor extra. Cómo publicar una versión, configurar GitHub y el runner del servidor: docs/cicd.md

English :

    GitHub Actions (`.github/workflows` folder): `ci.yml` builds, validates the Helm chart and builds the image on every pull request and push to main. `cd.yml` publishes the image to Docker Hub and deploys to production when a `vX.Y.Z` tag is pushed.
    The repository is production: the deploy applies `helm/products-cqrs` with `values-prod.yaml`, with no extra values. How to release a version, configure GitHub and the server runner: `docs/cicd.md`

## Capas / Layers

<img src="images/layers.png" alt="Capas / Layers" width="300">

Spanish :

<pre>
<b>Domain</b> — las reglas del negocio, no depende de nadie.
Ej: Product (con sus validaciones) e IProductRepository.

<b>Application</b> — los casos de uso: orquesta el dominio (comandos escriben, consultas leen).
Ej: CreateProductCommand con su handler y su validator, y GetProductQuery.

<b>Infrastructure</b> — implementa las interfaces y habla con el exterior.
Ej: ProductRepository y ProductReadStore con EF Core y PostgreSQL.

<b>Presentation / API</b> — la puerta de entrada: recibe y responde.
Ej: ProductEndpoints (Minimal API), manejo de errores y límite por IP.

Regla: las dependencias apuntan hacia adentro. Domain no conoce a nadie.
</pre>

<img src="images/architecture-es.png" alt="Arquitectura implementada" width="800">

English :

<pre>
<b>Domain</b> — the business rules, depends on nothing.
Ex: Product (with its validations) and IProductRepository.

<b>Application</b> — the use cases: orchestrates the domain (commands write, queries read).
Ex: CreateProductCommand with its handler and validator, and GetProductQuery.

<b>Infrastructure</b> — implements the interfaces and talks to the outside world.
Ex: ProductRepository and ProductReadStore using EF Core and PostgreSQL.

<b>Presentation / API</b> — the entry point: receives requests and responds.
Ex: ProductEndpoints (Minimal API), error handling and per-IP limits.

Rule: dependencies point inward. Domain knows nothing about the other layers.
</pre>

<img src="images/architecture-en.png" alt="Implemented architecture" width="800">
