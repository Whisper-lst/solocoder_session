using ECommercePlatform.Models;

namespace ECommercePlatform.Services
{
    public interface ICartService
    {
        Task<Cart> GetOrCreateCartAsync(HttpContext httpContext, int storeId);
        Task<Cart?> GetCartAsync(HttpContext httpContext, int storeId);
        Task<CartItem> AddToCartAsync(HttpContext httpContext, int storeId, int productId, int quantity = 1, string? attributesJson = null, string? customText = null);
        Task<CartItem?> UpdateCartItemAsync(HttpContext httpContext, int cartItemId, int quantity);
        Task<bool> RemoveFromCartAsync(HttpContext httpContext, int cartItemId);
        Task<bool> ClearCartAsync(HttpContext httpContext, int storeId);
        Task<int> GetCartItemCountAsync(HttpContext httpContext, int storeId);
        Task<decimal> GetCartTotalAsync(HttpContext httpContext, int storeId);
        Task<Cart?> ApplyCouponAsync(HttpContext httpContext, int storeId, string couponCode);
        Task<Cart?> RemoveCouponAsync(HttpContext httpContext, int storeId);
        Task MigrateCartAsync(HttpContext httpContext, int storeId, string customerId);
        Task<bool> CartExistsAsync(HttpContext httpContext, int storeId);
        Task<IEnumerable<CartItem>> GetCartItemsAsync(HttpContext httpContext, int storeId);
        Task<bool> IsProductInCartAsync(HttpContext httpContext, int storeId, int productId);
        Task<CartItem?> GetCartItemAsync(HttpContext httpContext, int cartItemId);
    }
}
