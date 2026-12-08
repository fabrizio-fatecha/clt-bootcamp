# CLT BOOTCAMP NOV - 2026

Spanish :

    Products CQRS: API de productos en .NET 10 con Clean Architecture y CQRS, con PostgreSQL. Logs estructurados con Serilog y Seq. Corre en Kubernetes con minikube y Helm, que es lo que usa producción.

    Las variables de entorno de la API viven en el ConfigMap y el Secret del chart (helm/products-cqrs/values.yaml), no en la imagen.

    Para desarrollar: con minikube corriendo, kubectl port-forward svc/products-cqrs-db 5432:5432 y después dotnet run --project src/ProductsCqrs.Api (http://localhost:5280/scalar)

    Cada IP puede hacer 50 lecturas y 1 escritura (crear, editar o borrar) por día. Los números se cambian en helm/products-cqrs/values.yaml.

    La API está versionada: los endpoints viven bajo /v1/api/products (la ruta anterior /api/products ya no existe).

    Con Kubernetes (carpeta helm/products-cqrs): minikube start, helm install products-cqrs helm/products-cqrs -f helm/products-cqrs/values-dev.yaml y kubectl port-forward svc/products-cqrs-api 8080:80 (http://localhost:8080/scalar)
    La carpeta k8s/ tiene los manifiestos planos (Deployment, Service, ConfigMap, Ingress, base de datos y Seq) para aplicarlos con kubectl apply -f k8s/ (ver la sección Kubernetes sin Helm). Son la misma configuración que el chart de Helm, no una distinta.
    La configuración del nginx que recibe el HTTPS público y reenvía al Ingress de minikube está en edge/products.fatecha.com.py.conf (es la misma que corre en el servidor).
    El Ingress ocupa el lugar del nginx. Desarrollo y producción usan el mismo chart y la misma configuración: solo cambian el host del Ingress y el origen del Secret. En producción el Secret (products-cqrs-secret) se crea a mano y no va en el repo; sus claves están en k8s/secret.yaml.example.
    Los pods de la API corren sin root, con el sistema de archivos de solo lectura y sin capabilities.

    La imagen se baja de Docker Hub: fabriziogiovannifatechavera/bootcamp-clt-api:1.1.0
    Es multiarquitectura: sirve para linux/amd64 y linux/arm64.

English :

    Products CQRS: A .NET 10 product API built using Clean Architecture and CQRS, with PostgreSQL. Structured logging with Serilog and Seq. It runs on Kubernetes with minikube and Helm, which is what production uses.

    The API environment variables live in the chart's ConfigMap and Secret (`helm/products-cqrs/values.yaml`), not in the image.

    For development: with minikube running, `kubectl port-forward svc/products-cqrs-db 5432:5432`, then `dotnet run --project src/ProductsCqrs.Api` (available at `http://localhost:5280/scalar`).

    Each IP address is limited to 50 read operations and 1 write operation (create, edit, or delete) per day. These limits can be adjusted in `helm/products-cqrs/values.yaml`.

    The API is versioned: endpoints live under `/v1/api/products` (the previous `/api/products` route no longer exists).

    On Kubernetes (`helm/products-cqrs` folder): `minikube start`, `helm install products-cqrs helm/products-cqrs -f helm/products-cqrs/values-dev.yaml` and `kubectl port-forward svc/products-cqrs-api 8080:80` (http://localhost:8080/scalar)
    The `k8s/` folder holds the plain manifests (Deployment, Service, ConfigMap, Ingress, database and Seq) to apply with `kubectl apply -f k8s/` (see the Kubernetes without Helm section). They are the same configuration as the Helm chart, not a different one.
    The nginx configuration that terminates public HTTPS and forwards to the minikube Ingress is in `edge/products.fatecha.com.py.conf` (the same one running on the server).
    The Ingress takes the place of nginx. Development and production use the same chart and the same configuration: only the Ingress host and the origin of the Secret change. In production the Secret (`products-cqrs-secret`) is created by hand and is not in the repo; its keys are listed in `k8s/secret.yaml.example`.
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

## Kubernetes sin Helm / Kubernetes without Helm

Spanish :

    La carpeta k8s/ es la misma configuración que el chart con values-prod.yaml. Archivos: configmap.yaml (puerto, base de datos, límites por IP y Seq), deployment.yaml (probes, recursos y securityContext), service.yaml, ingress.yaml, db-statefulset.yaml, db-service.yaml y db-initdb-configmap.yaml (PostgreSQL con su volumen y los SQL iniciales), seq-service.yaml y seq-statefulset.yaml, y secret.yaml.example (solo la forma del Secret; kubectl apply -f k8s/ no lo aplica).
    Claves del Secret products-cqrs-secret: POSTGRES_PASSWORD y SEQ_FIRSTRUN_ADMINPASSWORDHASH (obligatorias), y SEQ_API_KEY (opcional).

        minikube start
        kubectl create secret generic products-cqrs-secret --from-literal=POSTGRES_PASSWORD='cambiar-esta-clave' --from-literal=SEQ_FIRSTRUN_ADMINPASSWORDHASH='<hash de la clave de Seq>'
        kubectl apply -f k8s/
        kubectl rollout status deployment/products-cqrs-api
        kubectl port-forward svc/products-cqrs-api 8080:80

    La documentación de la API queda en http://localhost:8080/scalar.
    Se despliega con kubectl o con Helm, no con los dos sobre el mismo cluster: Helm no adopta recursos creados con kubectl apply. Producción usa Helm (helm upgrade desde el CD). Si se cambia un archivo de k8s/, hay que cambiarlo también en el chart.

English :

    The `k8s/` folder is the same configuration as the chart with `values-prod.yaml`. Files: `configmap.yaml` (port, database, per-IP limits and Seq), `deployment.yaml` (probes, resources and securityContext), `service.yaml`, `ingress.yaml`, `db-statefulset.yaml`, `db-service.yaml` and `db-initdb-configmap.yaml` (PostgreSQL with its volume and the initial SQL), `seq-service.yaml` and `seq-statefulset.yaml`, and `secret.yaml.example` (only the shape of the Secret; `kubectl apply -f k8s/` does not apply it).
    Keys of the `products-cqrs-secret` Secret: `POSTGRES_PASSWORD` and `SEQ_FIRSTRUN_ADMINPASSWORDHASH` (required), and `SEQ_API_KEY` (optional).

        minikube start
        kubectl create secret generic products-cqrs-secret --from-literal=POSTGRES_PASSWORD='change-this-password' --from-literal=SEQ_FIRSTRUN_ADMINPASSWORDHASH='<Seq password hash>'
        kubectl apply -f k8s/
        kubectl rollout status deployment/products-cqrs-api
        kubectl port-forward svc/products-cqrs-api 8080:80

    The API documentation is at http://localhost:8080/scalar.
    Deploy with kubectl or with Helm, not both on the same cluster: Helm does not adopt resources created with `kubectl apply`. Production uses Helm (`helm upgrade` from the CD). If a file in `k8s/` changes, change it in the chart too.

## CI/CD

Spanish :

    GitHub Actions (carpeta .github/workflows): ci.yml compila, valida el chart de Helm y construye la imagen en cada pull request y push a main. cd.yml publica la imagen en Docker Hub y despliega en producción al subir un tag vX.Y.Z.
    El repositorio es producción: el deploy aplica helm/products-cqrs con values-prod.yaml y solo le pasa la versión de la imagen.
    Configuración en GitHub: secrets DOCKERHUB_TOKEN y DOCKERHUB_USERNAME, un Environment llamado production con revisores obligatorios y regla de tags v*, y un runner self-hosted en el servidor con la etiqueta products-prod. Para publicar: git tag vX.Y.Z y git push origin vX.Y.Z (el commit debe estar en main), y aprobar el despliegue en Actions. Volver atrás: helm rollback products-cqrs.

English :

    GitHub Actions (`.github/workflows` folder): `ci.yml` builds, validates the Helm chart and builds the image on every pull request and push to main. `cd.yml` publishes the image to Docker Hub and deploys to production when a `vX.Y.Z` tag is pushed.
    The repository is production: the deploy applies `helm/products-cqrs` with `values-prod.yaml` and only passes the image version.
    GitHub setup: `DOCKERHUB_TOKEN` and `DOCKERHUB_USERNAME` secrets, an Environment named `production` with required reviewers and a `v*` tag rule, and a self-hosted runner on the server with the `products-prod` label. To release: `git tag vX.Y.Z` and `git push origin vX.Y.Z` (the commit must be on main), then approve the deployment in Actions. Rollback: `helm rollback products-cqrs`.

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
