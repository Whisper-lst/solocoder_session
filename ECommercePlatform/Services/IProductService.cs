using ECommercePlatform.Models;

namespace ECommercePlatform.Services
{
    public interface IProductService
    {
        Task<Product?> GetProductByIdAsync(int productId);
        Task<Product?> GetProductBySlugAsync(int storeId, string slug);
        Task<IEnumerable<Product>> GetAllProductsAsync(int storeId, bool includeInactive = false);
        Task<(IEnumerable<Product> Items, int TotalCount)> GetPagedProductsAsync(
            int storeId,
            int pageIndex,
            int pageSize,
            int? categoryId = null,
            int? brandId = null,
            string? searchTerm = null,
            bool? featuredOnly = null,
            bool? onSaleOnly = null,
            string? sortBy = null);
        Task<IEnumerable<Product>> GetFeaturedProductsAsync(int storeId, int take = 10);
        Task<IEnumerable<Product>> GetNewProductsAsync(int storeId, int take = 10);
        Task<IEnumerable<Product>> GetBestSellingProductsAsync(int storeId, int take = 10);
        Task<IEnumerable<Product>> GetRelatedProductsAsync(int productId, int take = 5);
        Task<Product> CreateProductAsync(Product product);
        Task<Product?> UpdateProductAsync(Product product);
        Task<bool> DeleteProductAsync(int productId);
        Task<bool> ProductExistsAsync(int productId);
        Task<decimal?> GetMinPriceAsync(int storeId);
        Task<decimal?> GetMaxPriceAsync(int storeId);
        Task<IEnumerable<Product>> GetProductsByTagAsync(int storeId, string tagSlug);
        Task<Product?> GetProductWithDetailsAsync(int productId);
        Task<Product?> GetProductWithDetailsAsync(int storeId, string slug);
        void ClearProductCache(int storeId);
        void ClearProductCacheBySlug(int storeId, string slug);
        bool IsStockAvailable(int productId, int quantity);
        Task<bool> IsStockAvailableAsync(int productId, int quantity);
    }
}
