using Serilog;
using Serilog.Events;

namespace ProductsCqrs.Api.Logging;

public static class LoggingExtensions
{
    private const string ApplicationName = "products-cqrs";

    public static IHostBuilder UseStructuredLogging(this IHostBuilder host)
        => host.UseSerilog((context, services, logger) =>
        {
            logger
                .ReadFrom.Configuration(context.Configuration)
                .ReadFrom.Services(services)
                .Enrich.FromLogContext()
                .Enrich.WithMachineName()
                .Enrich.WithProperty("Application", ApplicationName)
                .Enrich.WithProperty("Environment", context.HostingEnvironment.EnvironmentName)
                .WriteTo.Console(outputTemplate: "{Timestamp:yyyy-MM-dd HH:mm:ss.fff} [{Level:u3}] {Message:lj}{NewLine}{Exception}");

            WriteToSeq(logger, context.Configuration);
        });

    public static IApplicationBuilder UseStructuredRequestLogging(this IApplicationBuilder app)
        => app.UseSerilogRequestLogging(options =>
        {
            options.GetLevel = (httpContext, _, exception) =>
            {
                if (exception is not null || httpContext.Response.StatusCode >= StatusCodes.Status500InternalServerError)
                    return LogEventLevel.Error;

                // Los probes de Kubernetes consultan el documento OpenAPI cada pocos segundos: no se registran.
                if (httpContext.Request.Path.StartsWithSegments("/openapi") && httpContext.Response.StatusCode < StatusCodes.Status400BadRequest)
                    return LogEventLevel.Verbose;

                return LogEventLevel.Information;
            };

            options.EnrichDiagnosticContext = (diagnosticContext, httpContext) =>
            {
                diagnosticContext.Set("ClientIp", ClientIp(httpContext));
                diagnosticContext.Set("RequestHost", httpContext.Request.Host.Value);
                diagnosticContext.Set("UserAgent", httpContext.Request.Headers.UserAgent.ToString());
            };
        });

    public static string ClientIp(HttpContext httpContext)
        => httpContext.Connection.RemoteIpAddress?.ToString() ?? "unknown";

    // Seq es opcional: sin SEQ_SERVER_URL la API solo escribe en la consola.
    // Si Seq no responde, el sink acumula en memoria y reintenta: la API nunca falla por eso.
    private static void WriteToSeq(LoggerConfiguration logger, IConfiguration configuration)
    {
        var serverUrl = configuration["SEQ_SERVER_URL"];

        if (string.IsNullOrWhiteSpace(serverUrl))
            return;

        var apiKey = configuration["SEQ_API_KEY"];

        logger.WriteTo.Seq(serverUrl, apiKey: string.IsNullOrWhiteSpace(apiKey) ? null : apiKey);
    }
}
