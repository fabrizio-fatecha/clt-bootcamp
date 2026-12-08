using FluentValidation;

namespace ProductsCqrs.Application.Products.Queries.GetProduct;

internal sealed class GetProductQueryValidator : AbstractValidator<GetProductQuery>
{
    public GetProductQueryValidator()
    {
        RuleFor(query => query.Id)
            .GreaterThan(0)
            .WithMessage("El id del producto debe ser mayor a cero.");
    }
}
