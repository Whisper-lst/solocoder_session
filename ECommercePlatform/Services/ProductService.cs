using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Caching.Memory;
using ECommercePlatform.Data.Repositories;
using ECommercePlatform.Models;

namespace ECommercePlatform.Services
{
    public class ProductService : IProductService
    {
        private readonly IUnitOfWork _unitOfWork;
        private readonly IMemoryCache _cache;
        private readonly TimeSpan _cacheDuration = TimeSpan.FromMinutes(10);

        private const string CachePrefix = "ECommerce_";
        private const string ProductCachePrefix = CachePrefix + "Product_";
        private const string AllProductsCachePrefix = CachePrefix + "AllProducts_";
        private const string AllActiveProductsCachePrefix = CachePrefix + "AllActiveProducts_";
        private const string FeaturedProductsCachePrefix = CachePrefix + "FeaturedProducts_";
        private const string NewProductsCachePrefix = CachePrefix + "NewProducts_";
        private const string BestSellingProductsCachePrefix = CachePrefix + "BestSellingProducts_";

        private readonly HashSet<string> _cacheKeys = new();
        private readonly object _cacheKeysLock = new();

        public ProductService(IUnitOfWork unitOfWork, IMemoryCache cache)
        {
            _unitOfWork = unitOfWork;
            _cache = cache;
        }

        public async Task<Product?> GetProductByIdAsync(int productId)
        {
            return await _unitOfWork.Products.GetByIdAsync(productId);
        }

        public async Task<Product?> GetProductBySlugAsync(int storeId, string slug)
        {
            var cacheKey = $"{ProductCachePrefix}{storeId}_{slug}";
            TrackCacheKey(cacheKey);
            
            if (_cache.TryGetValue(cacheKey, out Product? cachedProduct))
            {
                return cachedProduct;
            }

            var product = await _unitOfWork.Products.FirstOrDefaultAsync(
                p => p.StoreId == storeId && p.Slug == slug
            );

            if (product != null)
            {
                _cache.Set(cacheKey, product, _cacheDuration);
            }

            return product;
        }

        public async Task<IEnumerable<Product>> GetAllProductsAsync(int storeId, bool includeInactive = false)
        {
            var cacheKey = includeInactive 
                ? $"{AllProductsCachePrefix}{storeId}" 
                : $"{AllActiveProductsCachePrefix}{storeId}";
            TrackCacheKey(cacheKey);
            
            if (_cache.TryGetValue(cacheKey, out IEnumerable<Product>? cachedProducts))
            {
                return cachedProducts;
            }

            var products = includeInactive
                ? await _unitOfWork.Products.FindAsync(p => p.StoreId == storeId)
                : await _unitOfWork.Products.FindAsync(p => p.StoreId == storeId && p.IsActive);

            var sortedProducts = products.OrderBy(p => p.DisplayOrder).ThenByDescending(p => p.CreatedAt).ToList();
            _cache.Set(cacheKey, sortedProducts, _cacheDuration);

            return sortedProducts;
        }

        public async Task<(IEnumerable<Product> Items, int TotalCount)> GetPagedProductsAsync(
            int storeId,
            int pageIndex,
            int pageSize,
            int? categoryId = null,
            int? brandId = null,
            string? searchTerm = null,
            bool? featuredOnly = null,
            bool? onSaleOnly = null,
            string? sortBy = null)
        {
            var result = await _unitOfWork.Products.GetPagedWithCountAsync(
                pageIndex,
                pageSize,
                predicate: p =>
                    p.StoreId == storeId &&
                    p.IsActive &&
                    (!categoryId.HasValue || p.ProductCategories.Any(pc => pc.CategoryId == categoryId.Value)) &&
                    (!brandId.HasValue || p.BrandId == brandId.Value) &&
                    (string.IsNullOrEmpty(searchTerm) || p.Name.Contains(searchTerm) || p.Description.Contains(searchTerm)) &&
                    (!featuredOnly.HasValue || p.IsFeatured == featuredOnly.Value) &&
                    (!onSaleOnly.HasValue || p.IsOnSale),
                orderBy: query => sortBy switch
                {
                    "price-asc" => query.OrderBy(p => p.CurrentPrice),
                    "price-desc" => query.OrderByDescending(p => p.CurrentPrice),
                    "name-asc" => query.OrderBy(p => p.Name),
                    "name-desc" => query.OrderByDescending(p => p.Name),
                    "newest" => query.OrderByDescending(p => p.CreatedAt),
                    _ => query.OrderBy(p => p.DisplayOrder).ThenByDescending(p => p.CreatedAt)
                },
                includeProperties: p => p.ProductImages!
            );

            return result;
        }

        public async Task<IEnumerable<Product>> GetFeaturedProductsAsync(int storeId, int take = 10)
        {
            var cacheKey = $"{FeaturedProductsCachePrefix}{storeId}_{take}";
            TrackCacheKey(cacheKey);
            
            if (_cache.TryGetValue(cacheKey, out IEnumerable<Product>? cachedProducts))
            {
                return cachedProducts;
            }

            var products = await _unitOfWork.Products.GetPagedAsync(
                0,
                take,
                predicate: p => p.StoreId == storeId && p.IsActive && p.IsFeatured,
                orderBy: query => query.OrderBy(p => p.DisplayOrder).ThenByDescending(p => p.CreatedAt),
                includeProperties: p => p.ProductImages!
            );

            var productList = products.ToList();
            _cache.Set(cacheKey, productList, _cacheDuration);

            return productList;
        }

        public async Task<IEnumerable<Product>> GetNewProductsAsync(int storeId, int take = 10)
        {
            var cacheKey = $"{NewProductsCachePrefix}{storeId}_{take}";
            TrackCacheKey(cacheKey);
            
            if (_cache.TryGetValue(cacheKey, out IEnumerable<Product>? cachedProducts))
            {
                return cachedProducts;
            }

            var thirtyDaysAgo = DateTime.UtcNow.AddDays(-30);
            var products = await _unitOfWork.Products.GetPagedAsync(
                0,
                take,
                predicate: p => p.StoreId == storeId && p.IsActive && p.CreatedAt >= thirtyDaysAgo,
                orderBy: query => query.OrderByDescending(p => p.CreatedAt),
                includeProperties: p => p.ProductImages!
            );

            var productList = products.ToList();
            _cache.Set(cacheKey, productList, _cacheDuration);

            return productList;
        }

        public async Task<IEnumerable<Product>> GetBestSellingProductsAsync(int storeId, int take = 10)
        {
            var cacheKey = $"{BestSellingProductsCachePrefix}{storeId}_{take}";
            TrackCacheKey(cacheKey);
            
            if (_cache.TryGetValue(cacheKey, out IEnumerable<Product>? cachedProducts))
            {
                return cachedProducts;
            }

            var products = await _unitOfWork.Products.GetPagedAsync(
                0,
                take,
                predicate: p => p.StoreId == storeId && p.IsActive,
                orderBy: query => query.OrderByDescending(p => p.OrderItems.Count).ThenByDescending(p => p.CreatedAt),
                includeProperties: p => p.ProductImages!
            );

            var productList = products.ToList();
            _cache.Set(cacheKey, productList, _cacheDuration);

            return productList;
        }

        public async Task<IEnumerable<Product>> GetRelatedProductsAsync(int productId, int take = 5)
        {
            var product = await _unitOfWork.Products.GetByIdAsync(productId, p => p.ProductCategories!);
            if (product == null)
                return Enumerable.Empty<Product>();

            var categoryIds = product.ProductCategories.Select(pc => pc.CategoryId).ToList();

            var relatedProducts = await _unitOfWork.Products.GetPagedAsync(
                0,
                take,
                predicate: p => p.StoreId == product.StoreId &&
                                 p.IsActive &&
                                 p.Id != productId &&
                                 p.ProductCategories.Any(pc => categoryIds.Contains(pc.CategoryId)),
                orderBy: query => query.OrderBy(p => p.DisplayOrder).ThenByDescending(p => p.CreatedAt),
                includeProperties: p => p.ProductImages!
            );

            return relatedProducts;
        }

        public async Task<Product> CreateProductAsync(Product product)
        {
            if (product == null)
                throw new ArgumentNullException(nameof(product));

            product.CreatedAt = DateTime.UtcNow;
            product.UpdatedAt = DateTime.UtcNow;

            if (string.IsNullOrWhiteSpace(product.Slug))
            {
                product.Slug = GenerateSlug(product.Name);
            }

            var slugExists = await _unitOfWork.Products.AnyAsync(
                p => p.StoreId == product.StoreId && p.Slug == product.Slug
            );

            if (slugExists)
            {
                product.Slug = $"{product.Slug}-{DateTime.UtcNow.Ticks}";
            }

            await _unitOfWork.Products.AddAsync(product);
            await _unitOfWork.SaveChangesAsync();

            ClearProductCache(product.StoreId);

            return product;
        }

        public async Task<Product?> UpdateProductAsync(Product product)
        {
            if (product == null)
                throw new ArgumentNullException(nameof(product));

            var existingProduct = await _unitOfWork.Products.GetByIdAsync(product.Id);
            if (existingProduct == null)
                return null;

            existingProduct.Name = product.Name;
            existingProduct.Description = product.Description;
            existingProduct.FullDescription = product.FullDescription;
            existingProduct.Slug = product.Slug;
            existingProduct.Price = product.Price;
            existingProduct.OriginalPrice = product.OriginalPrice;
            existingProduct.SpecialPrice = product.SpecialPrice;
            existingProduct.SpecialPriceStart = product.SpecialPriceStart;
            existingProduct.SpecialPriceEnd = product.SpecialPriceEnd;
            existingProduct.Sku = product.Sku;
            existingProduct.StockQuantity = product.StockQuantity;
            existingProduct.ManageStock = product.ManageStock;
            existingProduct.IsActive = product.IsActive;
            existingProduct.IsFeatured = product.IsFeatured;
            existingProduct.DisplayOrder = product.DisplayOrder;
            existingProduct.ThumbnailUrl = product.ThumbnailUrl;
            existingProduct.ImageUrl = product.ImageUrl;
            existingProduct.BrandId = product.BrandId;
            existingProduct.UpdatedAt = DateTime.UtcNow;

            _unitOfWork.Products.Update(existingProduct);
            await _unitOfWork.SaveChangesAsync();

            ClearProductCache(existingProduct.StoreId);
            ClearProductCacheBySlug(existingProduct.StoreId, existingProduct.Slug);

            return existingProduct;
        }

        public async Task<bool> DeleteProductAsync(int productId)
        {
            var product = await _unitOfWork.Products.GetByIdAsync(productId);
            if (product == null)
                return false;

            var orderItemsCount = await _unitOfWork.OrderItems.CountAsync(oi => oi.ProductId == productId);
            if (orderItemsCount > 0)
            {
                product.IsActive = false;
                product.UpdatedAt = DateTime.UtcNow;
                _unitOfWork.Products.Update(product);
            }
            else
            {
                _unitOfWork.Products.Delete(product);
            }

            await _unitOfWork.SaveChangesAsync();

            ClearProductCache(product.StoreId);
            ClearProductCacheBySlug(product.StoreId, product.Slug);

            return true;
        }

        public async Task<bool> ProductExistsAsync(int productId)
        {
            return await _unitOfWork.Products.AnyAsync(p => p.Id == productId);
        }

        public async Task<decimal?> GetMinPriceAsync(int storeId)
        {
            var products = await _unitOfWork.Products.FindAsync(p => p.StoreId == storeId && p.IsActive);
            return products.Any() ? products.Min(p => p.CurrentPrice) : null;
        }

        public async Task<decimal?> GetMaxPriceAsync(int storeId)
        {
            var products = await _unitOfWork.Products.FindAsync(p => p.StoreId == storeId && p.IsActive);
            return products.Any() ? products.Max(p => p.CurrentPrice) : null;
        }

        public async Task<IEnumerable<Product>> GetProductsByTagAsync(int storeId, string tagSlug)
        {
            var tag = await _unitOfWork.Tags.FirstOrDefaultAsync(t => t.Slug == tagSlug);
            if (tag == null)
                return Enumerable.Empty<Product>();

            var productTagProducts = await _unitOfWork.ProductTags.FindAsync(
                pt => pt.TagId == tag.Id,
                pt => pt.Product!
            );

            return productTagProducts
                .Select(pt => pt.Product)
                .Where(p => p != null && p.StoreId == storeId && p.IsActive)
                .Cast<Product>();
        }

        public async Task<Product?> GetProductWithDetailsAsync(int productId)
        {
            return await _unitOfWork.Products.GetByIdAsync(
                productId,
                p => p.ProductImages!,
                p => p.ProductAttributes!,
                p => p.ProductCategories!,
                p => p.Brand!
            );
        }

        public async Task<Product?> GetProductWithDetailsAsync(int storeId, string slug)
        {
            return await _unitOfWork.Products.FirstOrDefaultAsync(
                p => p.StoreId == storeId && p.Slug == slug,
                p => p.ProductImages!,
                p => p.ProductAttributes!,
                p => p.ProductCategories!,
                p => p.Brand!
            );
        }

        public void ClearProductCache(int storeId)
        {
            var keysToRemove = new List<string>();
            
            lock (_cacheKeysLock)
            {
                var prefixes = new[]
                {
                    $"{AllProductsCachePrefix}{storeId}",
                    $"{AllActiveProductsCachePrefix}{storeId}",
                    $"{FeaturedProductsCachePrefix}{storeId}_",
                    $"{NewProductsCachePrefix}{storeId}_",
                    $"{BestSellingProductsCachePrefix}{storeId}_"
                };

                foreach (var key in _cacheKeys)
                {
                    if (prefixes.Any(p => key.StartsWith(p, StringComparison.Ordinal)))
                    {
                        keysToRemove.Add(key);
                    }
                }
            }

            foreach (var key in keysToRemove)
            {
                _cache.Remove(key);
                lock (_cacheKeysLock)
                {
                    _cacheKeys.Remove(key);
                }
            }
        }

        public void ClearProductCacheBySlug(int storeId, string slug)
        {
            var cacheKey = $"{ProductCachePrefix}{storeId}_{slug}";
            _cache.Remove(cacheKey);
            
            lock (_cacheKeysLock)
            {
                _cacheKeys.Remove(cacheKey);
            }
        }

        public bool IsStockAvailable(int productId, int quantity)
        {
            if (quantity <= 0)
                return false;

            var product = _unitOfWork.Products.GetByIdAsync(productId).GetAwaiter().GetResult();
            if (product == null)
                return false;

            if (!product.IsActive)
                return false;

            if (!product.ManageStock)
                return true;

            return product.StockQuantity >= quantity;
        }

        public async Task<bool> IsStockAvailableAsync(int productId, int quantity)
        {
            if (quantity <= 0)
                return false;

            var product = await _unitOfWork.Products.GetByIdAsync(productId);
            if (product == null)
                return false;

            if (!product.IsActive)
                return false;

            if (!product.ManageStock)
                return true;

            return product.StockQuantity >= quantity;
        }

        private void TrackCacheKey(string cacheKey)
        {
            lock (_cacheKeysLock)
            {
                _cacheKeys.Add(cacheKey);
            }
        }

        private static string GenerateSlug(string input)
        {
            if (string.IsNullOrWhiteSpace(input))
                return string.Empty;

            return input
                .ToLowerInvariant()
                .Replace(" ", "-")
                .Replace("--", "-")
                .Trim('-');
        }
    }
}
