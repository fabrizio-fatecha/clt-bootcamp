using FluentValidation;
using FluentValidation.Results;
using Microsoft.EntityFrameworkCore;
using Npgsql;
using ProductsCqrs.Domain.Common;
using ProductsCqrs.Domain.Products;

namespace ProductsCqrs.Infrastructure.Persistence;

public sealed class ProductsDbContext(DbContextOptions<ProductsDbContext> options) : DbContext(options), IUnitOfWork
{
    private const string UniqueNameIndex = "ux_products_name_lower";

    public DbSet<Product> Products => Set<Product>();

    protected override void OnModelCreating(ModelBuilder modelBuilder)
        => modelBuilder.ApplyConfigurationsFromAssembly(typeof(ProductsDbContext).Assembly);

    public override async Task<int> SaveChangesAsync(bool acceptAllChangesOnSuccess, CancellationToken cancellationToken = default)
    {
        try
        {
            return await base.SaveChangesAsync(acceptAllChangesOnSuccess, cancellationToken);
        }
        catch (DbUpdateException exception) when (exception.InnerException is PostgresException
        {
            SqlState: PostgresErrorCodes.UniqueViolation,
            ConstraintName: UniqueNameIndex
        })
        {
            throw new ValidationException(
                "La solicitud no superó la validación. Ya existe un producto con este nombre.",
                [new ValidationFailure(nameof(Product.Name), "Ya existe un producto con este nombre.")]);
        }
    }
}
