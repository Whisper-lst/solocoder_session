using ECommercePlatform.Models;

namespace ECommercePlatform.Services
{
    public interface IStoreService
    {
        Task<Store?> GetCurrentStoreAsync(HttpContext httpContext);
        Task<Store?> GetStoreByIdAsync(int storeId);
        Task<Store?> GetStoreBySlugAsync(string slug);
        Task<IEnumerable<Store>> GetAllActiveStoresAsync();
        Task<Store> CreateStoreAsync(Store store);
        Task<Store?> UpdateStoreAsync(Store store);
        Task<bool> DeleteStoreAsync(int storeId);
        Task<bool> StoreExistsAsync(int storeId);
        Task<int> GetCurrentStoreIdAsync(HttpContext httpContext);
        Task<Theme?> GetCurrentStoreThemeAsync(HttpContext httpContext);
        Task<SeoMetadata?> GetCurrentStoreSeoMetadataAsync(HttpContext httpContext);
    }
}
