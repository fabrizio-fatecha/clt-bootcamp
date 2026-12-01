namespace ProductsCqrs.Api.Documentation;

internal static class ApiDescription
{
    public const string Text = """
        Catálogo de productos construido con Clean Architecture y CQRS.

        Código fuente: https://github.com/fabrizio-fatecha/clt-bootcamp

        ### Arquitectura

        - Clean Architecture en cuatro capas: `Domain`, `Application`, `Infrastructure` y `Api`.
        - CQRS con un mediador propio, sin MediatR: los comandos escriben y las consultas leen.
        - Cada pedido pasa por `LoggingBehavior` y `ValidationBehavior` antes de llegar a su handler.
        - Las escrituras usan repositorio y unidad de trabajo; las lecturas usan proyecciones de solo lectura.

        ### Imagen de Docker

        - `fabriziogiovannifatechavera/bootcamp-clt-api` en Docker Hub.
        - Multiarquitectura: `linux/amd64` y `linux/arm64`.

        ### Librerías

        - ASP.NET Core Minimal API sobre .NET 10, con `Microsoft.AspNetCore.OpenApi`.
        - Entity Framework Core con `Npgsql` para PostgreSQL.
        - `FluentValidation` para validar los pedidos.
        - `Scalar.AspNetCore` para esta documentación.
        - `DotNetEnv` para leer el archivo `.env`.
        """;
}
