using Microsoft.EntityFrameworkCore;
using ECommercePlatform.Models;

namespace ECommercePlatform.Data
{
    public static class DataSeeder
    {
        public static async Task InitializeAsync(IServiceProvider serviceProvider)
        {
            var context = serviceProvider.GetRequiredService<ApplicationDbContext>();

            await context.Database.MigrateAsync();

            if (await context.Stores.AnyAsync())
            {
                return;
            }

            var theme = new Theme
            {
                Name = "Default Theme",
                SystemName = "default",
                Description = "The default theme for the e-commerce platform",
                Version = "1.0.0",
                Author = "ECommercePlatform",
                PrimaryColor = "#007bff",
                SecondaryColor = "#6c757d",
                SuccessColor = "#28a745",
                DangerColor = "#dc3545",
                WarningColor = "#ffc107",
                InfoColor = "#17a2b8",
                LightColor = "#f8f9fa",
                DarkColor = "#343a40",
                BodyBgColor = "#ffffff",
                BodyTextColor = "#212529",
                LinkColor = "#007bff",
                HeaderBgColor = "#ffffff",
                FooterBgColor = "#343a40",
                SidebarBgColor = "#f8f9fa",
                IsActive = true,
                IsDefault = true,
                DisplayOrder = 1,
                CreatedAt = DateTime.UtcNow,
                UpdatedAt = DateTime.UtcNow
            };

            await context.Themes.AddAsync(theme);
            await context.SaveChangesAsync();

            var store = new Store
            {
                Name = "Demo Store",
                Description = "A demo e-commerce store built with ASP.NET Core MVC",
                Slug = "default",
                Currency = "CNY",
                CurrencySymbol = "¥",
                IsActive = true,
                ThemeId = theme.Id,
                CreatedAt = DateTime.UtcNow,
                UpdatedAt = DateTime.UtcNow
            };

            await context.Stores.AddAsync(store);
            await context.SaveChangesAsync();

            var categories = new List<Category>
            {
                new()
                {
                    Name = "Electronics",
                    Description = "Electronic devices and gadgets",
                    Slug = "electronics",
                    StoreId = store.Id,
                    IsActive = true,
                    IsFeatured = true,
                    DisplayOrder = 1,
                    CreatedAt = DateTime.UtcNow,
                    UpdatedAt = DateTime.UtcNow
                },
                new()
                {
                    Name = "Clothing",
                    Description = "Fashion and apparel",
                    Slug = "clothing",
                    StoreId = store.Id,
                    IsActive = true,
                    IsFeatured = true,
                    DisplayOrder = 2,
                    CreatedAt = DateTime.UtcNow,
                    UpdatedAt = DateTime.UtcNow
                },
                new()
                {
                    Name = "Home & Garden",
                    Description = "Home decor and garden supplies",
                    Slug = "home-garden",
                    StoreId = store.Id,
                    IsActive = true,
                    IsFeatured = false,
                    DisplayOrder = 3,
                    CreatedAt = DateTime.UtcNow,
                    UpdatedAt = DateTime.UtcNow
                }
            };

            await context.Categories.AddRangeAsync(categories);
            await context.SaveChangesAsync();

            var brands = new List<Brand>
            {
                new()
                {
                    Name = "TechPro",
                    Description = "Professional electronics brand",
                    Slug = "techpro",
                    StoreId = store.Id,
                    IsActive = true,
                    IsFeatured = true,
                    DisplayOrder = 1,
                    CreatedAt = DateTime.UtcNow,
                    UpdatedAt = DateTime.UtcNow
                },
                new()
                {
                    Name = "FashionStyle",
                    Description = "Trendy fashion brand",
                    Slug = "fashionstyle",
                    StoreId = store.Id,
                    IsActive = true,
                    IsFeatured = true,
                    DisplayOrder = 2,
                    CreatedAt = DateTime.UtcNow,
                    UpdatedAt = DateTime.UtcNow
                }
            };

            await context.Brands.AddRangeAsync(brands);
            await context.SaveChangesAsync();

            var products = new List<Product>
            {
                new()
                {
                    Name = "Wireless Headphones Pro",
                    Description = "Premium wireless headphones with active noise cancellation",
                    FullDescription = "Experience crystal-clear audio with our premium wireless headphones. Featuring advanced active noise cancellation technology, 30-hour battery life, and comfortable over-ear design.",
                    Slug = "wireless-headphones-pro",
                    Price = 899.00m,
                    OriginalPrice = 1299.00m,
                    SpecialPrice = 799.00m,
                    SpecialPriceStart = DateTime.UtcNow.AddDays(-1),
                    SpecialPriceEnd = DateTime.UtcNow.AddDays(30),
                    Sku = "PRO-001",
                    StockQuantity = 50,
                    IsActive = true,
                    IsFeatured = true,
                    ManageStock = true,
                    StoreId = store.Id,
                    BrandId = brands[0].Id,
                    DisplayOrder = 1,
                    CreatedAt = DateTime.UtcNow,
                    UpdatedAt = DateTime.UtcNow
                },
                new()
                {
                    Name = "Smart Watch Series 5",
                    Description = "Advanced smartwatch with health tracking",
                    FullDescription = "Stay connected and monitor your health with our latest smartwatch. Features include heart rate monitoring, sleep tracking, GPS, and 7-day battery life.",
                    Slug = "smart-watch-series-5",
                    Price = 2499.00m,
                    Sku = "PRO-002",
                    StockQuantity = 30,
                    IsActive = true,
                    IsFeatured = true,
                    ManageStock = true,
                    StoreId = store.Id,
                    BrandId = brands[0].Id,
                    DisplayOrder = 2,
                    CreatedAt = DateTime.UtcNow,
                    UpdatedAt = DateTime.UtcNow
                },
                new()
                {
                    Name = "Bluetooth Speaker Portable",
                    Description = "Waterproof portable Bluetooth speaker",
                    FullDescription = "Take your music anywhere with this waterproof portable speaker. 360-degree sound, 24-hour playtime, and IPX7 waterproof rating.",
                    Slug = "bluetooth-speaker-portable",
                    Price = 399.00m,
                    OriginalPrice = 499.00m,
                    Sku = "PRO-003",
                    StockQuantity = 100,
                    IsActive = true,
                    IsFeatured = false,
                    ManageStock = true,
                    StoreId = store.Id,
                    BrandId = brands[0].Id,
                    DisplayOrder = 3,
                    CreatedAt = DateTime.UtcNow.AddDays(-2),
                    UpdatedAt = DateTime.UtcNow
                },
                new()
                {
                    Name = "Cotton T-Shirt Classic",
                    Description = "100% cotton classic t-shirt",
                    FullDescription = "Comfortable and stylish classic t-shirt made from premium 100% cotton. Available in multiple colors and sizes.",
                    Slug = "cotton-t-shirt-classic",
                    Price = 99.00m,
                    Sku = "FS-001",
                    StockQuantity = 200,
                    IsActive = true,
                    IsFeatured = true,
                    ManageStock = true,
                    StoreId = store.Id,
                    BrandId = brands[1].Id,
                    DisplayOrder = 4,
                    CreatedAt = DateTime.UtcNow.AddDays(-5),
                    UpdatedAt = DateTime.UtcNow
                },
                new()
                {
                    Name = "Denim Jeans Slim Fit",
                    Description = "Slim fit premium denim jeans",
                    FullDescription = "Modern slim fit jeans made from high-quality denim. Perfect for casual and semi-formal occasions.",
                    Slug = "denim-jeans-slim-fit",
                    Price = 299.00m,
                    OriginalPrice = 399.00m,
                    SpecialPrice = 249.00m,
                    SpecialPriceStart = DateTime.UtcNow.AddDays(-3),
                    SpecialPriceEnd = DateTime.UtcNow.AddDays(15),
                    Sku = "FS-002",
                    StockQuantity = 75,
                    IsActive = true,
                    IsFeatured = false,
                    ManageStock = true,
                    StoreId = store.Id,
                    BrandId = brands[1].Id,
                    DisplayOrder = 5,
                    CreatedAt = DateTime.UtcNow,
                    UpdatedAt = DateTime.UtcNow
                },
                new()
                {
                    Name = "Leather Jacket Premium",
                    Description = "Premium genuine leather jacket",
                    FullDescription = "Handcrafted premium leather jacket with classic design. Features multiple pockets, YKK zippers, and quilted lining for comfort.",
                    Slug = "leather-jacket-premium",
                    Price = 1999.00m,
                    Sku = "FS-003",
                    StockQuantity = 20,
                    IsActive = true,
                    IsFeatured = true,
                    ManageStock = true,
                    StoreId = store.Id,
                    BrandId = brands[1].Id,
                    DisplayOrder = 6,
                    CreatedAt = DateTime.UtcNow.AddDays(-1),
                    UpdatedAt = DateTime.UtcNow
                }
            };

            await context.Products.AddRangeAsync(products);
            await context.SaveChangesAsync();

            var productCategories = new List<ProductCategory>
            {
                new() { ProductId = products[0].Id, CategoryId = categories[0].Id, DisplayOrder = 1 },
                new() { ProductId = products[1].Id, CategoryId = categories[0].Id, DisplayOrder = 2 },
                new() { ProductId = products[2].Id, CategoryId = categories[0].Id, DisplayOrder = 3 },
                new() { ProductId = products[3].Id, CategoryId = categories[1].Id, DisplayOrder = 1 },
                new() { ProductId = products[4].Id, CategoryId = categories[1].Id, DisplayOrder = 2 },
                new() { ProductId = products[5].Id, CategoryId = categories[1].Id, DisplayOrder = 3 }
            };

            await context.ProductCategories.AddRangeAsync(productCategories);
            await context.SaveChangesAsync();

            var coupons = new List<Coupon>
            {
                new()
                {
                    StoreId = store.Id,
                    Code = "WELCOME10",
                    Name = "Welcome Discount",
                    Description = "10% discount for new customers",
                    Type = CouponType.Percentage,
                    DiscountPercentage = 10,
                    AppliesTo = DiscountApplication.OrderTotal,
                    MinimumOrderAmount = 100,
                    UsageLimit = 100,
                    UsageCount = 0,
                    IsActive = true,
                    StartDate = DateTime.UtcNow,
                    EndDate = DateTime.UtcNow.AddDays(30),
                    CreatedAt = DateTime.UtcNow,
                    UpdatedAt = DateTime.UtcNow
                },
                new()
                {
                    StoreId = store.Id,
                    Code = "SAVE50",
                    Name = "Fixed Amount Discount",
                    Description = "Save ¥50 on orders over ¥500",
                    Type = CouponType.FixedAmount,
                    DiscountAmount = 50,
                    AppliesTo = DiscountApplication.OrderTotal,
                    MinimumOrderAmount = 500,
                    UsageLimit = 50,
                    UsageCount = 0,
                    IsActive = true,
                    StartDate = DateTime.UtcNow,
                    EndDate = DateTime.UtcNow.AddDays(60),
                    CreatedAt = DateTime.UtcNow,
                    UpdatedAt = DateTime.UtcNow
                }
            };

            await context.Coupons.AddRangeAsync(coupons);
            await context.SaveChangesAsync();

            var seoMetadata = new SeoMetadata
            {
                StoreId = store.Id,
                SeoTitle = "Demo Store - Quality Products at Great Prices",
                SeoDescription = "Shop the best selection of electronics, clothing, and more at Demo Store. Free shipping on orders over ¥299.",
                SeoKeywords = "e-commerce, online store, electronics, clothing, shopping",
                OgTitle = "Demo Store - Quality Products at Great Prices",
                OgDescription = "Shop the best selection of electronics, clothing, and more.",
                OgType = "website",
                TwitterCardType = "summary_large_image",
                CreatedAt = DateTime.UtcNow,
                UpdatedAt = DateTime.UtcNow
            };

            await context.SeoMetadatas.AddAsync(seoMetadata);
            await context.SaveChangesAsync();
        }
    }
}
