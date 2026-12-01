# CLT BOOTCAMP NOV - 2026

Spanish :

    Products CQRS: API de productos en .NET 10 con Clean Architecture y CQRS, PostgreSQL y nginx, todo en Docker.

    Primero se copia .env.example a .env y se completa la clave POSTGRES_PASSWORD. Ahí están todas las variables.

    Para correr todo: docker compose up -d --build y se abre http://localhost/scalar
    Para desarrollar: docker compose up -d db y después dotnet run --project src/ProductsCqrs.Api (http://localhost:5280/scalar)

    Cada IP puede hacer 50 lecturas y 1 escritura (crear, editar o borrar) por día. Los números se cambian en el .env.

    En producción corre en Kubernetes con minikube y Helm (carpeta helm/products-cqrs). El Ingress ocupa el lugar del nginx.

    La imagen se baja de Docker Hub: fabriziogiovannifatechavera/bootcamp-clt-api:1.0.2
    Es multiarquitectura: sirve para linux/amd64 y linux/arm64.
    Para probarlo en local: minikube start, helm install products-cqrs helm/products-cqrs -f helm/products-cqrs/values-dev.yaml y kubectl port-forward svc/products-cqrs-api 8080:80 (http://localhost:8080/scalar)

    En prod la clave de la base va en un Secret creado a mano (products-cqrs-secret), no en el repo.

English :

    Products CQRS: A .NET 10 product API built using Clean Architecture and CQRS, with PostgreSQL and Nginx—all containerized via Docker.

    First, copy `.env.example` to `.env` and provide a value for the `POSTGRES_PASSWORD` key. All necessary variables are defined there.

    To run the entire setup: execute `docker compose up -d --build` and access `http://localhost/scalar`.
    For development: run `docker compose up -d db`, then execute `dotnet run --project src/ProductsCqrs.Api` (available at `http://localhost:5280/scalar`).

    Each IP address is limited to 50 read operations and 1 write operation (create, edit, or delete) per day. These limits can be adjusted in the `.env` file.

    In production it runs on Kubernetes with minikube and Helm (`helm/products-cqrs` folder). The Ingress takes the place of nginx.

    The image is pulled from Docker Hub: `fabriziogiovannifatechavera/bootcamp-clt-api:1.0.2`
    It is multi-architecture: it works on `linux/amd64` and `linux/arm64`.
    To try it locally: `minikube start`, `helm install products-cqrs helm/products-cqrs -f helm/products-cqrs/values-dev.yaml` and `kubectl port-forward svc/products-cqrs-api 8080:80` (http://localhost:8080/scalar)

    In prod the database password goes in a Secret created by hand (`products-cqrs-secret`), not in the repo.

<img src="images/demo.png" alt="Demo" width="70" align="middle"> Demo funcional / Functional demo : https://products.fatecha.com.py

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
