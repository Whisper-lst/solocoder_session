using Microsoft.AspNetCore.Identity.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore;
using ECommercePlatform.Models;

namespace ECommercePlatform.Data
{
    public class ApplicationDbContext : IdentityDbContext<ApplicationUser>
    {
        public ApplicationDbContext(DbContextOptions<ApplicationDbContext> options)
            : base(options)
        {
        }

        public DbSet<Store> Stores { get; set; }
        public DbSet<Product> Products { get; set; }
        public DbSet<Category> Categories { get; set; }
        public DbSet<ProductCategory> ProductCategories { get; set; }
        public DbSet<Brand> Brands { get; set; }
        public DbSet<ProductImage> ProductImages { get; set; }
        public DbSet<ProductAttribute> ProductAttributes { get; set; }
        public DbSet<Tag> Tags { get; set; }
        public DbSet<ProductTag> ProductTags { get; set; }
        public DbSet<Cart> Carts { get; set; }
        public DbSet<CartItem> CartItems { get; set; }
        public DbSet<Order> Orders { get; set; }
        public DbSet<OrderItem> OrderItems { get; set; }
        public DbSet<OrderNote> OrderNotes { get; set; }
        public DbSet<Theme> Themes { get; set; }
        public DbSet<SeoMetadata> SeoMetadatas { get; set; }
        public DbSet<Coupon> Coupons { get; set; }
        public DbSet<CouponUsage> CouponUsages { get; set; }

        protected override void OnModelCreating(ModelBuilder builder)
        {
            base.OnModelCreating(builder);

            builder.Entity<ProductCategory>()
                .HasOne(pc => pc.Product)
                .WithMany(p => p.ProductCategories)
                .HasForeignKey(pc => pc.ProductId)
                .OnDelete(DeleteBehavior.Restrict);

            builder.Entity<ProductCategory>()
                .HasOne(pc => pc.Category)
                .WithMany(c => c.ProductCategories)
                .HasForeignKey(pc => pc.CategoryId)
                .OnDelete(DeleteBehavior.Restrict);

            builder.Entity<ProductTag>()
                .HasOne(pt => pt.Product)
                .WithMany(p => p.ProductTags)
                .HasForeignKey(pt => pt.ProductId)
                .OnDelete(DeleteBehavior.Restrict);

            builder.Entity<ProductTag>()
                .HasOne(pt => pt.Tag)
                .WithMany(t => t.ProductTags)
                .HasForeignKey(pt => pt.TagId)
                .OnDelete(DeleteBehavior.Restrict);

            builder.Entity<CartItem>()
                .HasOne(ci => ci.Cart)
                .WithMany(c => c.CartItems)
                .HasForeignKey(ci => ci.CartId)
                .OnDelete(DeleteBehavior.Cascade);

            builder.Entity<CartItem>()
                .HasOne(ci => ci.Product)
                .WithMany(p => p.CartItems)
                .HasForeignKey(ci => ci.ProductId)
                .OnDelete(DeleteBehavior.Restrict);

            builder.Entity<OrderItem>()
                .HasOne(oi => oi.Order)
                .WithMany(o => o.OrderItems)
                .HasForeignKey(oi => oi.OrderId)
                .OnDelete(DeleteBehavior.Cascade);

            builder.Entity<OrderItem>()
                .HasOne(oi => oi.Product)
                .WithMany(p => p.OrderItems)
                .HasForeignKey(oi => oi.ProductId)
                .OnDelete(DeleteBehavior.Restrict);

            builder.Entity<OrderNote>()
                .HasOne(on => on.Order)
                .WithMany(o => o.OrderNotes)
                .HasForeignKey(on => on.OrderId)
                .OnDelete(DeleteBehavior.Cascade);

            builder.Entity<CouponUsage>()
                .HasOne(cu => cu.Coupon)
                .WithMany()
                .HasForeignKey(cu => cu.CouponId)
                .OnDelete(DeleteBehavior.Restrict);

            builder.Entity<CouponUsage>()
                .HasOne(cu => cu.Order)
                .WithMany()
                .HasForeignKey(cu => cu.OrderId)
                .OnDelete(DeleteBehavior.SetNull);

            builder.Entity<SeoMetadata>()
                .HasOne(sm => sm.Store)
                .WithOne(s => s.SeoMetadata)
                .HasForeignKey<SeoMetadata>(sm => sm.StoreId)
                .OnDelete(DeleteBehavior.Cascade);

            builder.Entity<SeoMetadata>()
                .HasOne(sm => sm.Product)
                .WithOne(p => p.SeoMetadata)
                .HasForeignKey<SeoMetadata>(sm => sm.ProductId)
                .OnDelete(DeleteBehavior.Cascade);

            builder.Entity<SeoMetadata>()
                .HasOne(sm => sm.Category)
                .WithOne(c => c.SeoMetadata)
                .HasForeignKey<SeoMetadata>(sm => sm.CategoryId)
                .OnDelete(DeleteBehavior.Cascade);

            builder.Entity<SeoMetadata>()
                .HasOne(sm => sm.Brand)
                .WithOne(b => b.SeoMetadata)
                .HasForeignKey<SeoMetadata>(sm => sm.BrandId)
                .OnDelete(DeleteBehavior.Cascade);

            builder.Entity<Store>()
                .HasIndex(s => s.Slug)
                .IsUnique();

            builder.Entity<Store>()
                .HasIndex(s => s.Name);

            builder.Entity<Product>()
                .HasIndex(p => p.Slug);

            builder.Entity<Product>()
                .HasIndex(p => p.Name);

            builder.Entity<Product>()
                .HasIndex(p => p.Sku)
                .IsUnique();

            builder.Entity<Product>()
                .HasIndex(p => p.StoreId);

            builder.Entity<Product>()
                .HasIndex(p => p.IsActive);

            builder.Entity<Product>()
                .HasIndex(p => p.IsFeatured);

            builder.Entity<Category>()
                .HasIndex(c => c.Slug);

            builder.Entity<Category>()
                .HasIndex(c => c.Name);

            builder.Entity<Category>()
                .HasIndex(c => c.StoreId);

            builder.Entity<Brand>()
                .HasIndex(b => b.Slug);

            builder.Entity<Brand>()
                .HasIndex(b => b.Name);

            builder.Entity<Brand>()
                .HasIndex(b => b.StoreId);

            builder.Entity<Tag>()
                .HasIndex(t => t.Slug)
                .IsUnique();

            builder.Entity<Tag>()
                .HasIndex(t => t.Name);

            builder.Entity<Cart>()
                .HasIndex(c => c.SessionId);

            builder.Entity<Cart>()
                .HasIndex(c => c.CustomerId);

            builder.Entity<Cart>()
                .HasIndex(c => c.StoreId);

            builder.Entity<Order>()
                .HasIndex(o => o.OrderNumber)
                .IsUnique();

            builder.Entity<Order>()
                .HasIndex(o => o.CustomerId);

            builder.Entity<Order>()
                .HasIndex(o => o.StoreId);

            builder.Entity<Order>()
                .HasIndex(o => o.Status);

            builder.Entity<Order>()
                .HasIndex(o => o.CreatedAt);

            builder.Entity<Coupon>()
                .HasIndex(c => c.Code);

            builder.Entity<Coupon>()
                .HasIndex(c => c.StoreId);

            builder.Entity<Coupon>()
                .HasIndex(c => c.IsActive);

            builder.Entity<Theme>()
                .HasIndex(t => t.SystemName)
                .IsUnique();

            builder.Entity<Theme>()
                .HasIndex(t => t.IsActive);

            builder.Entity<Theme>()
                .HasIndex(t => t.IsDefault);
        }
    }
}
