using ECommercePlatform.Models;

namespace ECommercePlatform.Data.Repositories
{
    public interface IUnitOfWork : IDisposable
    {
        IRepository<Store> Stores { get; }
        IRepository<Product> Products { get; }
        IRepository<Category> Categories { get; }
        IRepository<ProductCategory> ProductCategories { get; }
        IRepository<Brand> Brands { get; }
        IRepository<ProductImage> ProductImages { get; }
        IRepository<ProductAttribute> ProductAttributes { get; }
        IRepository<Tag> Tags { get; }
        IRepository<ProductTag> ProductTags { get; }
        IRepository<Cart> Carts { get; }
        IRepository<CartItem> CartItems { get; }
        IRepository<Order> Orders { get; }
        IRepository<OrderItem> OrderItems { get; }
        IRepository<OrderNote> OrderNotes { get; }
        IRepository<Theme> Themes { get; }
        IRepository<SeoMetadata> SeoMetadatas { get; }
        IRepository<Coupon> Coupons { get; }
        IRepository<CouponUsage> CouponUsages { get; }
        IRepository<ApplicationUser> Users { get; }

        IRepository<TEntity> GetRepository<TEntity>() where TEntity : class;

        Task<int> SaveChangesAsync();
        Task BeginTransactionAsync();
        Task CommitTransactionAsync();
        Task RollbackTransactionAsync();
    }
}
