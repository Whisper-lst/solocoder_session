using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Caching.Memory;
using ECommercePlatform.Data.Repositories;
using ECommercePlatform.Models;

namespace ECommercePlatform.Services
{
    public class StoreService : IStoreService
    {
        private readonly IUnitOfWork _unitOfWork;
        private readonly IMemoryCache _cache;
        private const string CurrentStoreCookieName = "CurrentStoreId";
        private const string DefaultStoreSlug = "default";
        private readonly TimeSpan _cacheDuration = TimeSpan.FromMinutes(30);

        public StoreService(IUnitOfWork unitOfWork, IMemoryCache cache)
        {
            _unitOfWork = unitOfWork;
            _cache = cache;
        }

        public async Task<Store?> GetCurrentStoreAsync(HttpContext httpContext)
        {
            var storeId = await GetCurrentStoreIdAsync(httpContext);
            if (storeId > 0)
            {
                return await GetStoreByIdAsync(storeId);
            }

            var defaultStore = await GetStoreBySlugAsync(DefaultStoreSlug);
            if (defaultStore != null)
            {
                return defaultStore;
            }

            var activeStores = await GetAllActiveStoresAsync();
            return activeStores.FirstOrDefault();
        }

        public async Task<int> GetCurrentStoreIdAsync(HttpContext httpContext)
        {
            if (httpContext == null)
                return 0;

            if (httpContext.Request.Cookies.TryGetValue(CurrentStoreCookieName, out var cookieValue))
            {
                if (int.TryParse(cookieValue, out var storeId))
                {
                    return storeId;
                }
            }

            var host = httpContext.Request.Host.Host.ToLowerInvariant();
            var store = await GetStoreBySlugAsync(host);
            if (store != null)
            {
                return store.Id;
            }

            var defaultStore = await GetStoreBySlugAsync(DefaultStoreSlug);
            if (defaultStore != null)
            {
                return defaultStore.Id;
            }

            var activeStores = await GetAllActiveStoresAsync();
            var firstStore = activeStores.FirstOrDefault();
            return firstStore?.Id ?? 0;
        }

        public async Task<Store?> GetStoreByIdAsync(int storeId)
        {
            var cacheKey = $"Store_{storeId}";
            if (_cache.TryGetValue(cacheKey, out Store? cachedStore))
            {
                return cachedStore;
            }

            var store = await _unitOfWork.Stores.FirstOrDefaultAsync(
                s => s.Id == storeId,
                s => s.Theme!
            );

            if (store != null)
            {
                _cache.Set(cacheKey, store, _cacheDuration);
            }

            return store;
        }

        public async Task<Store?> GetStoreBySlugAsync(string slug)
        {
            var cacheKey = $"Store_Slug_{slug}";
            if (_cache.TryGetValue(cacheKey, out Store? cachedStore))
            {
                return cachedStore;
            }

            var store = await _unitOfWork.Stores.FirstOrDefaultAsync(
                s => s.Slug.Equals(slug, StringComparison.OrdinalIgnoreCase) && s.IsActive,
                s => s.Theme!
            );

            if (store != null)
            {
                _cache.Set(cacheKey, store, _cacheDuration);
            }

            return store;
        }

        public async Task<IEnumerable<Store>> GetAllActiveStoresAsync()
        {
            var cacheKey = "AllActiveStores";
            if (_cache.TryGetValue(cacheKey, out IEnumerable<Store>? cachedStores))
            {
                return cachedStores;
            }

            var stores = await _unitOfWork.Stores.FindAsync(
                s => s.IsActive,
                s => s.Theme!
            );

            var sortedStores = stores.OrderBy(s => s.DisplayOrder).ThenBy(s => s.Name).ToList();
            _cache.Set(cacheKey, sortedStores, _cacheDuration);

            return sortedStores;
        }

        public async Task<Store> CreateStoreAsync(Store store)
        {
            if (store == null)
                throw new ArgumentNullException(nameof(store));

            store.CreatedAt = DateTime.UtcNow;
            store.UpdatedAt = DateTime.UtcNow;

            if (string.IsNullOrWhiteSpace(store.Slug))
            {
                store.Slug = GenerateSlug(store.Name);
            }

            var slugExists = await _unitOfWork.Stores.AnyAsync(s => s.Slug == store.Slug);
            if (slugExists)
            {
                store.Slug = $"{store.Slug}-{DateTime.UtcNow.Ticks}";
            }

            await _unitOfWork.Stores.AddAsync(store);
            await _unitOfWork.SaveChangesAsync();

            ClearStoreCache();

            return store;
        }

        public async Task<Store?> UpdateStoreAsync(Store store)
        {
            if (store == null)
                throw new ArgumentNullException(nameof(store));

            var existingStore = await _unitOfWork.Stores.GetByIdAsync(store.Id);
            if (existingStore == null)
                return null;

            existingStore.Name = store.Name;
            existingStore.Description = store.Description;
            existingStore.Slug = store.Slug;
            existingStore.LogoUrl = store.LogoUrl;
            existingStore.Address = store.Address;
            existingStore.Phone = store.Phone;
            existingStore.Email = store.Email;
            existingStore.Website = store.Website;
            existingStore.Currency = store.Currency;
            existingStore.CurrencySymbol = store.CurrencySymbol;
            existingStore.ThemeId = store.ThemeId;
            existingStore.IsActive = store.IsActive;
            existingStore.UpdatedAt = DateTime.UtcNow;

            _unitOfWork.Stores.Update(existingStore);
            await _unitOfWork.SaveChangesAsync();

            ClearStoreCache();

            return existingStore;
        }

        public async Task<bool> DeleteStoreAsync(int storeId)
        {
            var store = await _unitOfWork.Stores.GetByIdAsync(storeId);
            if (store == null)
                return false;

            _unitOfWork.Stores.Delete(store);
            await _unitOfWork.SaveChangesAsync();

            ClearStoreCache();

            return true;
        }

        public async Task<bool> StoreExistsAsync(int storeId)
        {
            return await _unitOfWork.Stores.AnyAsync(s => s.Id == storeId);
        }

        public async Task<Theme?> GetCurrentStoreThemeAsync(HttpContext httpContext)
        {
            var store = await GetCurrentStoreAsync(httpContext);
            if (store?.ThemeId.HasValue == true)
            {
                return await _unitOfWork.Themes.GetByIdAsync(store.ThemeId.Value);
            }

            var defaultTheme = await _unitOfWork.Themes.FirstOrDefaultAsync(t => t.IsDefault && t.IsActive);
            return defaultTheme ?? await _unitOfWork.Themes.FirstOrDefaultAsync(t => t.IsActive);
        }

        public async Task<SeoMetadata?> GetCurrentStoreSeoMetadataAsync(HttpContext httpContext)
        {
            var storeId = await GetCurrentStoreIdAsync(httpContext);
            if (storeId == 0)
                return null;

            return await _unitOfWork.SeoMetadatas.FirstOrDefaultAsync(sm => sm.StoreId == storeId);
        }

        private void ClearStoreCache()
        {
            _cache.Remove("AllActiveStores");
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
