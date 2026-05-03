using Microsoft.EntityFrameworkCore;
using ECommercePlatform.Models;
using System.Collections.Concurrent;

namespace ECommercePlatform.Data.Repositories
{
    public class UnitOfWork : IUnitOfWork
    {
        private readonly ApplicationDbContext _context;
        private readonly ConcurrentDictionary<Type, object> _repositories;

        private IRepository<Store>? _stores;
        private IRepository<Product>? _products;
        private IRepository<Category>? _categories;
        private IRepository<ProductCategory>? _productCategories;
        private IRepository<Brand>? _brands;
        private IRepository<ProductImage>? _productImages;
        private IRepository<ProductAttribute>? _productAttributes;
        private IRepository<Tag>? _tags;
        private IRepository<ProductTag>? _productTags;
        private IRepository<Cart>? _carts;
        private IRepository<CartItem>? _cartItems;
        private IRepository<Order>? _orders;
        private IRepository<OrderItem>? _orderItems;
        private IRepository<OrderNote>? _orderNotes;
        private IRepository<Theme>? _themes;
        private IRepository<SeoMetadata>? _seoMetadatas;
        private IRepository<Coupon>? _coupons;
        private IRepository<CouponUsage>? _couponUsages;
        private IRepository<ApplicationUser>? _users;

        public UnitOfWork(ApplicationDbContext context)
        {
            _context = context;
            _repositories = new ConcurrentDictionary<Type, object>();
        }

        public IRepository<Store> Stores => _stores ??= new Repository<Store>(_context);
        public IRepository<Product> Products => _products ??= new Repository<Product>(_context);
        public IRepository<Category> Categories => _categories ??= new Repository<Category>(_context);
        public IRepository<ProductCategory> ProductCategories => _productCategories ??= new Repository<ProductCategory>(_context);
        public IRepository<Brand> Brands => _brands ??= new Repository<Brand>(_context);
        public IRepository<ProductImage> ProductImages => _productImages ??= new Repository<ProductImage>(_context);
        public IRepository<ProductAttribute> ProductAttributes => _productAttributes ??= new Repository<ProductAttribute>(_context);
        public IRepository<Tag> Tags => _tags ??= new Repository<Tag>(_context);
        public IRepository<ProductTag> ProductTags => _productTags ??= new Repository<ProductTag>(_context);
        public IRepository<Cart> Carts => _carts ??= new Repository<Cart>(_context);
        public IRepository<CartItem> CartItems => _cartItems ??= new Repository<CartItem>(_context);
        public IRepository<Order> Orders => _orders ??= new Repository<Order>(_context);
        public IRepository<OrderItem> OrderItems => _orderItems ??= new Repository<OrderItem>(_context);
        public IRepository<OrderNote> OrderNotes => _orderNotes ??= new Repository<OrderNote>(_context);
        public IRepository<Theme> Themes => _themes ??= new Repository<Theme>(_context);
        public IRepository<SeoMetadata> SeoMetadatas => _seoMetadatas ??= new Repository<SeoMetadata>(_context);
        public IRepository<Coupon> Coupons => _coupons ??= new Repository<Coupon>(_context);
        public IRepository<CouponUsage> CouponUsages => _couponUsages ??= new Repository<CouponUsage>(_context);
        public IRepository<ApplicationUser> Users => _users ??= new Repository<ApplicationUser>(_context);

        public IRepository<TEntity> GetRepository<TEntity>() where TEntity : class
        {
            return (IRepository<TEntity>)_repositories.GetOrAdd(typeof(TEntity), _ => new Repository<TEntity>(_context));
        }

        public async Task<int> SaveChangesAsync()
        {
            return await _context.SaveChangesAsync();
        }

        public async Task BeginTransactionAsync()
        {
            await _context.Database.BeginTransactionAsync();
        }

        public async Task CommitTransactionAsync()
        {
            await _context.Database.CommitTransactionAsync();
        }

        public async Task RollbackTransactionAsync()
        {
            await _context.Database.RollbackTransactionAsync();
        }

        public void Dispose()
        {
            _context.Dispose();
            GC.SuppressFinalize(this);
        }
    }
}
