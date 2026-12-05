using System.Diagnostics;
using FluentValidation;
using Microsoft.Extensions.Logging;
using ProductsCqrs.Application.Abstractions.Messaging;
using ProductsCqrs.Application.Common;
using ProductsCqrs.Domain.Common;

namespace ProductsCqrs.Application.Behaviors;

internal sealed class LoggingBehavior<TRequest, TResponse>(ILogger<LoggingBehavior<TRequest, TResponse>> logger)
    : IPipelineBehavior<TRequest, TResponse>
    where TRequest : IRequest<TResponse>
{
    public async Task<TResponse> Handle(TRequest request, RequestHandlerDelegate<TResponse> next, CancellationToken ct)
    {
        var requestName = typeof(TRequest).Name;
        var startedAt = Stopwatch.GetTimestamp();

        try
        {
            var response = await next();
            logger.LogInformation("{Request} completado en {Milliseconds:N1} ms", requestName, ElapsedMilliseconds(startedAt));
            return response;
        }
        catch (Exception exception) when (exception is ValidationException or NotFoundException or DomainException)
        {
            // Fallo esperado (error del cliente): Warning. Cualquier otra excepción es un error
            // inesperado y se registra una sola vez como Error en el GlobalExceptionHandler.
            logger.LogWarning("{Request} rechazado en {Milliseconds:N1} ms: {Reason}", requestName, ElapsedMilliseconds(startedAt), exception.Message);
            throw;
        }
    }

    private static double ElapsedMilliseconds(long startedAt)
        => Stopwatch.GetElapsedTime(startedAt).TotalMilliseconds;
}
