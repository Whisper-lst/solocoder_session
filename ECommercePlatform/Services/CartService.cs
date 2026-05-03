using Microsoft.EntityFrameworkCore;
using Microsoft.AspNetCore.Http;
using System.Security.Claims;
using ECommercePlatform.Data.Repositories;
using ECommercePlatform.Models;

namespace ECommercePlatform.Services
{
    public class CartService : ICartService
    {
        private readonly IUnitOfWork _unitOfWork;
        private readonly IHttpContextAccessor _httpContextAccessor;
        private const string CartSessionIdCookieName = "CartSessionId";
        private readonly TimeSpan _cartExpiration = TimeSpan.FromDays(30);

        public CartService(IUnitOfWork unitOfWork, IHttpContextAccessor httpContextAccessor)
        {
            _unitOfWork = unitOfWork;
            _httpContextAccessor = httpContextAccessor;
        }

        public async Task<Cart> GetOrCreateCartAsync(HttpContext httpContext, int storeId)
        {
            var cart = await GetCartAsync(httpContext, storeId);
            if (cart != null)
            {
                return cart;
            }

            var sessionId = GetOrCreateCartSessionId(httpContext);
            var customerId = GetCustomerId(httpContext);

            cart = new Cart
            {
                StoreId = storeId,
                SessionId = sessionId,
                CustomerId = customerId,
                CreatedAt = DateTime.UtcNow,
                UpdatedAt = DateTime.UtcNow
            };

            await _unitOfWork.Carts.AddAsync(cart);
            await _unitOfWork.SaveChangesAsync();

            return cart;
        }

        public async Task<Cart?> GetCartAsync(HttpContext httpContext, int storeId)
        {
            var sessionId = GetCartSessionId(httpContext);
            var customerId = GetCustomerId(httpContext);

            Cart? cart = null;

            if (!string.IsNullOrEmpty(customerId))
            {
                cart = await _unitOfWork.Carts.FirstOrDefaultAsync(
                    c => c.StoreId == storeId && c.CustomerId == customerId,
                    c => c.CartItems.OrderBy(ci => ci.CreatedAt)!
                );

                if (cart == null && !string.IsNullOrEmpty(sessionId))
                {
                    var anonymousCart = await _unitOfWork.Carts.FirstOrDefaultAsync(
                        c => c.StoreId == storeId && c.SessionId == sessionId,
                        c => c.CartItems.OrderBy(ci => ci.CreatedAt)!
                    );

                    if (anonymousCart != null && anonymousCart.CartItems.Any())
                    {
                        anonymousCart.CustomerId = customerId;
                        _unitOfWork.Carts.Update(anonymousCart);
                        await _unitOfWork.SaveChangesAsync();
                        cart = anonymousCart;
                    }
                }
            }
            else if (!string.IsNullOrEmpty(sessionId))
            {
                cart = await _unitOfWork.Carts.FirstOrDefaultAsync(
                    c => c.StoreId == storeId && c.SessionId == sessionId,
                    c => c.CartItems.OrderBy(ci => ci.CreatedAt)!
                );
            }

            if (cart != null)
            {
                cart.UpdatedAt = DateTime.UtcNow;
                _unitOfWork.Carts.Update(cart);
                await _unitOfWork.SaveChangesAsync();
            }

            return cart;
        }

        public async Task<CartItem> AddToCartAsync(HttpContext httpContext, int storeId, int productId, int quantity = 1, string? attributesJson = null, string? customText = null)
        {
            if (quantity <= 0)
                throw new ArgumentException("Quantity must be greater than zero.", nameof(quantity));

            var product = await _unitOfWork.Products.GetByIdAsync(productId);
            if (product == null)
                throw new InvalidOperationException("Product not found.");

            if (!product.IsActive)
                throw new InvalidOperationException("Product is not available.");

            if (product.ManageStock && product.StockQuantity < quantity)
            {
                if (product.StockQuantity == 0)
                    throw new InvalidOperationException($"'{product.Name}' is out of stock.");
                else
                    throw new InvalidOperationException($"'{product.Name}' has only {product.StockQuantity} items in stock. You requested {quantity}.");
            }

            var cart = await GetOrCreateCartAsync(httpContext, storeId);

            var existingItem = cart.CartItems.FirstOrDefault(ci =>
                ci.ProductId == productId &&
                ci.AttributesJson == attributesJson &&
                ci.CustomText == customText);

            if (existingItem != null)
            {
                var newQuantity = existingItem.Quantity + quantity;
                if (product.ManageStock && product.StockQuantity < newQuantity)
                {
                    throw new InvalidOperationException($"'{product.Name}' has only {product.StockQuantity} items in stock. You requested {newQuantity} (including existing {existingItem.Quantity} in cart).");
                }

                existingItem.Quantity = newQuantity;
                existingItem.UpdatedAt = DateTime.UtcNow;
                _unitOfWork.CartItems.Update(existingItem);
                await _unitOfWork.SaveChangesAsync();
                return existingItem;
            }
            else
            {
                var cartItem = new CartItem
                {
                    CartId = cart.Id,
                    ProductId = productId,
                    Quantity = quantity,
                    UnitPrice = product.CurrentPrice,
                    AttributesJson = attributesJson,
                    CustomText = customText,
                    CreatedAt = DateTime.UtcNow,
                    UpdatedAt = DateTime.UtcNow
                };

                await _unitOfWork.CartItems.AddAsync(cartItem);
                await _unitOfWork.SaveChangesAsync();

                return cartItem;
            }
        }

        public async Task<CartItem?> UpdateCartItemAsync(HttpContext httpContext, int cartItemId, int quantity)
        {
            if (quantity < 0)
                throw new ArgumentException("Quantity cannot be negative.", nameof(quantity));

            var cartItem = await _unitOfWork.CartItems.GetByIdAsync(cartItemId, ci => ci.Product!);
            if (cartItem == null)
                return null;

            if (quantity == 0)
            {
                _unitOfWork.CartItems.Delete(cartItem);
                await _unitOfWork.SaveChangesAsync();
                return null;
            }

            if (cartItem.Product != null && cartItem.Product.ManageStock)
            {
                if (cartItem.Product.StockQuantity < quantity)
                {
                    if (cartItem.Product.StockQuantity == 0)
                        throw new InvalidOperationException($"'{cartItem.Product.Name}' is out of stock.");
                    else
                        throw new InvalidOperationException($"'{cartItem.Product.Name}' has only {cartItem.Product.StockQuantity} items in stock. You requested {quantity}.");
                }
            }

            cartItem.Quantity = quantity;
            cartItem.UpdatedAt = DateTime.UtcNow;
            _unitOfWork.CartItems.Update(cartItem);
            await _unitOfWork.SaveChangesAsync();

            return cartItem;
        }

        public async Task<bool> RemoveFromCartAsync(HttpContext httpContext, int cartItemId)
        {
            var cartItem = await _unitOfWork.CartItems.GetByIdAsync(cartItemId);
            if (cartItem == null)
                return false;

            _unitOfWork.CartItems.Delete(cartItem);
            await _unitOfWork.SaveChangesAsync();

            return true;
        }

        public async Task<bool> ClearCartAsync(HttpContext httpContext, int storeId)
        {
            var cart = await GetCartAsync(httpContext, storeId);
            if (cart == null)
                return false;

            foreach (var item in cart.CartItems)
            {
                _unitOfWork.CartItems.Delete(item);
            }

            cart.DiscountAmount = null;
            cart.CouponCode = null;
            cart.ShippingCost = null;
            cart.ShippingMethod = null;
            cart.ShippingAddress = null;
            cart.TaxAmount = null;

            _unitOfWork.Carts.Update(cart);
            await _unitOfWork.SaveChangesAsync();

            return true;
        }

        public async Task<int> GetCartItemCountAsync(HttpContext httpContext, int storeId)
        {
            var cart = await GetCartAsync(httpContext, storeId);
            return cart?.TotalItems ?? 0;
        }

        public async Task<decimal> GetCartTotalAsync(HttpContext httpContext, int storeId)
        {
            var cart = await GetCartAsync(httpContext, storeId);
            return cart?.Total ?? 0;
        }

        public async Task<Cart?> ApplyCouponAsync(HttpContext httpContext, int storeId, string couponCode)
        {
            if (string.IsNullOrWhiteSpace(couponCode))
                throw new ArgumentException("Coupon code cannot be empty.", nameof(couponCode));

            var coupon = await _unitOfWork.Coupons.FirstOrDefaultAsync(
                c => c.Code.Equals(couponCode.Trim(), StringComparison.OrdinalIgnoreCase) &&
                     c.StoreId == storeId
            );

            if (coupon == null)
                throw new InvalidOperationException("Invalid coupon code.");

            if (!coupon.IsValid())
                throw new InvalidOperationException("Coupon is not valid or has expired.");

            var cart = await GetOrCreateCartAsync(httpContext, storeId);

            if (cart.CartItems.Count == 0)
                throw new InvalidOperationException("Cannot apply coupon to empty cart.");

            var subtotal = cart.Subtotal;

            if (coupon.MinimumOrderAmount.HasValue && subtotal < coupon.MinimumOrderAmount.Value)
                throw new InvalidOperationException($"Minimum order amount of {coupon.MinimumOrderAmount.Value:C} required.");

            var discount = coupon.CalculateDiscount(subtotal, cart.TotalItems);

            cart.CouponCode = coupon.Code;
            cart.DiscountAmount = discount;
            cart.UpdatedAt = DateTime.UtcNow;

            _unitOfWork.Carts.Update(cart);
            await _unitOfWork.SaveChangesAsync();

            return cart;
        }

        public async Task<Cart?> RemoveCouponAsync(HttpContext httpContext, int storeId)
        {
            var cart = await GetCartAsync(httpContext, storeId);
            if (cart == null)
                return null;

            cart.CouponCode = null;
            cart.DiscountAmount = null;
            cart.UpdatedAt = DateTime.UtcNow;

            _unitOfWork.Carts.Update(cart);
            await _unitOfWork.SaveChangesAsync();

            return cart;
        }

        public async Task MigrateCartAsync(HttpContext httpContext, int storeId, string customerId)
        {
            if (string.IsNullOrEmpty(customerId))
                return;

            var sessionId = GetCartSessionId(httpContext);
            if (string.IsNullOrEmpty(sessionId))
                return;

            var anonymousCart = await _unitOfWork.Carts.FirstOrDefaultAsync(
                c => c.StoreId == storeId && c.SessionId == sessionId,
                c => c.CartItems!
            );

            if (anonymousCart == null || !anonymousCart.CartItems.Any())
                return;

            var userCart = await _unitOfWork.Carts.FirstOrDefaultAsync(
                c => c.StoreId == storeId && c.CustomerId == customerId,
                c => c.CartItems!
            );

            if (userCart == null)
            {
                anonymousCart.CustomerId = customerId;
                anonymousCart.UpdatedAt = DateTime.UtcNow;
                _unitOfWork.Carts.Update(anonymousCart);
            }
            else
            {
                foreach (var anonymousItem in anonymousCart.CartItems)
                {
                    var existingItem = userCart.CartItems.FirstOrDefault(ci =>
                        ci.ProductId == anonymousItem.ProductId &&
                        ci.AttributesJson == anonymousItem.AttributesJson &&
                        ci.CustomText == anonymousItem.CustomText);

                    if (existingItem != null)
                    {
                        existingItem.Quantity += anonymousItem.Quantity;
                        existingItem.UpdatedAt = DateTime.UtcNow;
                    }
                    else
                    {
                        var newItem = new CartItem
                        {
                            CartId = userCart.Id,
                            ProductId = anonymousItem.ProductId,
                            Quantity = anonymousItem.Quantity,
                            UnitPrice = anonymousItem.UnitPrice,
                            AttributesJson = anonymousItem.AttributesJson,
                            CustomText = anonymousItem.CustomText,
                            CreatedAt = DateTime.UtcNow,
                            UpdatedAt = DateTime.UtcNow
                        };
                        await _unitOfWork.CartItems.AddAsync(newItem);
                    }
                }

                _unitOfWork.Carts.Delete(anonymousCart);
                userCart.UpdatedAt = DateTime.UtcNow;
                _unitOfWork.Carts.Update(userCart);
            }

            await _unitOfWork.SaveChangesAsync();
        }

        public async Task<bool> CartExistsAsync(HttpContext httpContext, int storeId)
        {
            var cart = await GetCartAsync(httpContext, storeId);
            return cart != null;
        }

        public async Task<IEnumerable<CartItem>> GetCartItemsAsync(HttpContext httpContext, int storeId)
        {
            var cart = await GetCartAsync(httpContext, storeId);
            return cart?.CartItems ?? Enumerable.Empty<CartItem>();
        }

        public async Task<bool> IsProductInCartAsync(HttpContext httpContext, int storeId, int productId)
        {
            var cart = await GetCartAsync(httpContext, storeId);
            return cart?.CartItems.Any(ci => ci.ProductId == productId) ?? false;
        }

        public async Task<CartItem?> GetCartItemAsync(HttpContext httpContext, int cartItemId)
        {
            return await _unitOfWork.CartItems.GetByIdAsync(cartItemId, ci => ci.Product!);
        }

        private string GetOrCreateCartSessionId(HttpContext httpContext)
        {
            var sessionId = GetCartSessionId(httpContext);
            if (string.IsNullOrEmpty(sessionId))
            {
                sessionId = Guid.NewGuid().ToString("N");
                httpContext.Response.Cookies.Append(
                    CartSessionIdCookieName,
                    sessionId,
                    new CookieOptions
                    {
                        HttpOnly = true,
                        Expires = DateTime.UtcNow.Add(_cartExpiration),
                        Secure = httpContext.Request.IsHttps,
                        SameSite = SameSiteMode.Lax
                    }
                );
            }
            return sessionId;
        }

        private string? GetCartSessionId(HttpContext httpContext)
        {
            return httpContext.Request.Cookies.TryGetValue(CartSessionIdCookieName, out var sessionId) ? sessionId : null;
        }

        private string? GetCustomerId(HttpContext httpContext)
        {
            return httpContext.User.FindFirstValue(ClaimTypes.NameIdentifier);
        }
    }
}
