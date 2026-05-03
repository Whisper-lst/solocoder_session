using Microsoft.AspNetCore.Mvc;
using System.ComponentModel.DataAnnotations;
using ECommercePlatform.Models;
using ECommercePlatform.Models.ViewModels;
using ECommercePlatform.Services;
using ECommercePlatform.Data.Repositories;

namespace ECommercePlatform.Controllers;

public class CartController : Controller
{
    private readonly IStoreService _storeService;
    private readonly ICartService _cartService;
    private readonly IProductService _productService;
    private readonly IUnitOfWork _unitOfWork;

    public CartController(
        IStoreService storeService,
        ICartService cartService,
        IProductService productService,
        IUnitOfWork unitOfWork)
    {
        _storeService = storeService;
        _cartService = cartService;
        _productService = productService;
        _unitOfWork = unitOfWork;
    }

    public async Task<IActionResult> Index()
    {
        var store = await _storeService.GetCurrentStoreAsync(HttpContext);
        if (store == null)
        {
            return RedirectToAction("NoStore", "Home");
        }

        var storeId = store.Id;
        var cart = await _cartService.GetCartAsync(HttpContext, storeId);
        var cartItemCount = await _cartService.GetCartItemCountAsync(HttpContext, storeId);

        ViewData["Store"] = store;
        ViewData["CartItemCount"] = cartItemCount;

        var model = new CartViewModel
        {
            Cart = cart,
            CartItems = cart?.CartItems.ToList() ?? new List<CartItem>()
        };

        return View(model);
    }

    [HttpPost]
    [ValidateAntiForgeryToken]
    public async Task<IActionResult> AddToCart(int productId, int quantity = 1, string? returnUrl = null)
    {
        var store = await _storeService.GetCurrentStoreAsync(HttpContext);
        if (store == null)
        {
            return RedirectToAction("NoStore", "Home");
        }

        var storeId = store.Id;

        try
        {
            await _cartService.AddToCartAsync(HttpContext, storeId, productId, quantity);
            TempData["SuccessMessage"] = "Product added to cart successfully!";
        }
        catch (Exception ex)
        {
            TempData["ErrorMessage"] = ex.Message;
        }

        if (!string.IsNullOrEmpty(returnUrl) && Url.IsLocalUrl(returnUrl))
        {
            return Redirect(returnUrl);
        }

        return RedirectToAction(nameof(Index));
    }

    [HttpPost]
    [ValidateAntiForgeryToken]
    public async Task<IActionResult> UpdateQuantity(int cartItemId, int quantity)
    {
        var store = await _storeService.GetCurrentStoreAsync(HttpContext);
        if (store == null)
        {
            return RedirectToAction("NoStore", "Home");
        }

        try
        {
            await _cartService.UpdateCartItemAsync(HttpContext, cartItemId, quantity);
            if (quantity == 0)
            {
                TempData["SuccessMessage"] = "Item removed from cart.";
            }
            else
            {
                TempData["SuccessMessage"] = "Cart updated successfully!";
            }
        }
        catch (Exception ex)
        {
            TempData["ErrorMessage"] = ex.Message;
        }

        return RedirectToAction(nameof(Index));
    }

    [HttpPost]
    [ValidateAntiForgeryToken]
    public async Task<IActionResult> RemoveFromCart(int cartItemId)
    {
        var store = await _storeService.GetCurrentStoreAsync(HttpContext);
        if (store == null)
        {
            return RedirectToAction("NoStore", "Home");
        }

        try
        {
            var result = await _cartService.RemoveFromCartAsync(HttpContext, cartItemId);
            if (result)
            {
                TempData["SuccessMessage"] = "Item removed from cart successfully!";
            }
        }
        catch (Exception ex)
        {
            TempData["ErrorMessage"] = ex.Message;
        }

        return RedirectToAction(nameof(Index));
    }

    [HttpPost]
    [ValidateAntiForgeryToken]
    public async Task<IActionResult> ClearCart()
    {
        var store = await _storeService.GetCurrentStoreAsync(HttpContext);
        if (store == null)
        {
            return RedirectToAction("NoStore", "Home");
        }

        try
        {
            await _cartService.ClearCartAsync(HttpContext, store.Id);
            TempData["SuccessMessage"] = "Cart cleared successfully!";
        }
        catch (Exception ex)
        {
            TempData["ErrorMessage"] = ex.Message;
        }

        return RedirectToAction(nameof(Index));
    }

    [HttpPost]
    [ValidateAntiForgeryToken]
    public async Task<IActionResult> ApplyCoupon(string couponCode)
    {
        var store = await _storeService.GetCurrentStoreAsync(HttpContext);
        if (store == null)
        {
            return RedirectToAction("NoStore", "Home");
        }

        if (string.IsNullOrWhiteSpace(couponCode))
        {
            TempData["ErrorMessage"] = "Please enter a coupon code.";
            return RedirectToAction(nameof(Index));
        }

        try
        {
            await _cartService.ApplyCouponAsync(HttpContext, store.Id, couponCode.Trim());
            TempData["SuccessMessage"] = "Coupon applied successfully!";
        }
        catch (Exception ex)
        {
            TempData["ErrorMessage"] = ex.Message;
        }

        return RedirectToAction(nameof(Index));
    }

    [HttpPost]
    [ValidateAntiForgeryToken]
    public async Task<IActionResult> RemoveCoupon()
    {
        var store = await _storeService.GetCurrentStoreAsync(HttpContext);
        if (store == null)
        {
            return RedirectToAction("NoStore", "Home");
        }

        try
        {
            await _cartService.RemoveCouponAsync(HttpContext, store.Id);
            TempData["SuccessMessage"] = "Coupon removed successfully!";
        }
        catch (Exception ex)
        {
            TempData["ErrorMessage"] = ex.Message;
        }

        return RedirectToAction(nameof(Index));
    }

    public async Task<IActionResult> Checkout()
    {
        var store = await _storeService.GetCurrentStoreAsync(HttpContext);
        if (store == null)
        {
            return RedirectToAction("NoStore", "Home");
        }

        var storeId = store.Id;
        var cart = await _cartService.GetCartAsync(HttpContext, storeId);

        if (cart == null || !cart.CartItems.Any())
        {
            TempData["ErrorMessage"] = "Your cart is empty.";
            return RedirectToAction(nameof(Index));
        }

        var cartItemCount = await _cartService.GetCartItemCountAsync(HttpContext, storeId);

        ViewData["Store"] = store;
        ViewData["CartItemCount"] = cartItemCount;

        var model = new CheckoutViewModel
        {
            Cart = cart,
            CartItems = cart.CartItems.ToList()
        };

        return View(model);
    }

    [HttpPost]
    [ValidateAntiForgeryToken]
    public async Task<IActionResult> Checkout(CheckoutViewModel model)
    {
        var store = await _storeService.GetCurrentStoreAsync(HttpContext);
        if (store == null)
        {
            return RedirectToAction("NoStore", "Home");
        }

        var storeId = store.Id;
        var cart = await _cartService.GetCartAsync(HttpContext, storeId);

        if (cart == null || !cart.CartItems.Any())
        {
            TempData["ErrorMessage"] = "Your cart is empty.";
            return RedirectToAction(nameof(Index));
        }

        if (!ModelState.IsValid)
        {
            var cartItemCount = await _cartService.GetCartItemCountAsync(HttpContext, storeId);
            ViewData["Store"] = store;
            ViewData["CartItemCount"] = cartItemCount;
            model.Cart = cart;
            model.CartItems = cart.CartItems.ToList();
            return View(model);
        }

        var inventoryErrors = new List<string>();
        foreach (var cartItem in cart.CartItems)
        {
            var product = await _unitOfWork.Products.GetByIdAsync(cartItem.ProductId);
            if (product == null)
            {
                inventoryErrors.Add($"Product '{cartItem.Product?.Name ?? "Unknown"}' no longer exists.");
                continue;
            }

            if (product.ManageStock && product.StockQuantity < cartItem.Quantity)
            {
                if (product.StockQuantity == 0)
                {
                    inventoryErrors.Add($"'{product.Name}' is out of stock.");
                }
                else
                {
                    inventoryErrors.Add($"'{product.Name}' has only {product.StockQuantity} items in stock. You requested {cartItem.Quantity}.");
                }
            }
        }

        if (inventoryErrors.Any())
        {
            foreach (var error in inventoryErrors)
            {
                ModelState.AddModelError(string.Empty, error);
            }
            var cartItemCount = await _cartService.GetCartItemCountAsync(HttpContext, storeId);
            ViewData["Store"] = store;
            ViewData["CartItemCount"] = cartItemCount;
            model.Cart = cart;
            model.CartItems = cart.CartItems.ToList();
            return View(model);
        }

        var orderNumber = $"ORD-{DateTime.UtcNow:yyyyMMdd}-{Guid.NewGuid().ToString("N").Substring(0, 8).ToUpper()}";

        var order = new Order
        {
            StoreId = storeId,
            OrderNumber = orderNumber,
            CustomerName = model.CustomerName,
            CustomerEmail = model.CustomerEmail,
            CustomerPhone = model.CustomerPhone,
            ShippingAddressLine1 = model.ShippingAddressLine1,
            ShippingAddressLine2 = model.ShippingAddressLine2,
            ShippingCity = model.ShippingCity,
            ShippingState = model.ShippingState,
            ShippingPostalCode = model.ShippingPostalCode,
            ShippingCountry = model.ShippingCountry,
            BillingAddressLine1 = model.BillingSameAsShipping ? model.ShippingAddressLine1 : model.BillingAddressLine1,
            BillingAddressLine2 = model.BillingSameAsShipping ? model.ShippingAddressLine2 : model.BillingAddressLine2,
            BillingCity = model.BillingSameAsShipping ? model.ShippingCity : model.BillingCity,
            BillingState = model.BillingSameAsShipping ? model.ShippingState : model.BillingState,
            BillingPostalCode = model.BillingSameAsShipping ? model.ShippingPostalCode : model.BillingPostalCode,
            BillingCountry = model.BillingSameAsShipping ? model.ShippingCountry : model.BillingCountry,
            Subtotal = cart.Subtotal,
            ShippingCost = cart.ShippingCost ?? 0,
            TaxAmount = cart.TaxAmount ?? 0,
            DiscountAmount = cart.DiscountAmount ?? 0,
            Total = cart.Total,
            CouponCode = cart.CouponCode,
            Status = OrderStatus.Pending,
            PaymentStatus = PaymentStatus.Pending,
            CreatedAt = DateTime.UtcNow,
            UpdatedAt = DateTime.UtcNow
        };

        foreach (var cartItem in cart.CartItems)
        {
            order.OrderItems.Add(new OrderItem
            {
                ProductId = cartItem.ProductId,
                ProductName = cartItem.Product?.Name ?? "Unknown Product",
                ProductImageUrl = cartItem.Product?.ThumbnailUrl ?? cartItem.Product?.ImageUrl,
                Quantity = cartItem.Quantity,
                UnitPrice = cartItem.UnitPrice,
                Subtotal = cartItem.Subtotal,
                TaxAmount = 0,
                DiscountAmount = 0,
                Total = cartItem.Subtotal,
                AttributesJson = cartItem.AttributesJson,
                CustomText = cartItem.CustomText
            });
        }

        await _unitOfWork.BeginTransactionAsync();
        try
        {
            await _unitOfWork.Orders.AddAsync(order);
            await _unitOfWork.SaveChangesAsync();

            foreach (var cartItem in cart.CartItems)
            {
                var product = await _unitOfWork.Products.GetByIdAsync(cartItem.ProductId);
                if (product != null && product.ManageStock)
                {
                    product.StockQuantity -= cartItem.Quantity;
                    product.UpdatedAt = DateTime.UtcNow;
                    _unitOfWork.Products.Update(product);
                }
            }
            await _unitOfWork.SaveChangesAsync();

            if (!string.IsNullOrEmpty(cart.CouponCode))
            {
                var coupon = await _unitOfWork.Coupons.FirstOrDefaultAsync(
                    c => c.Code.Equals(cart.CouponCode, StringComparison.OrdinalIgnoreCase) &&
                         c.StoreId == storeId
                );

                if (coupon != null)
                {
                    var couponUsage = new CouponUsage
                    {
                        CouponId = coupon.Id,
                        OrderId = order.Id,
                        CustomerId = cart.CustomerId,
                        CreatedAt = DateTime.UtcNow,
                        DiscountAmount = cart.DiscountAmount ?? 0,
                        OrderSubtotal = cart.Subtotal
                    };
                    await _unitOfWork.CouponUsages.AddAsync(couponUsage);
                    await _unitOfWork.SaveChangesAsync();
                }
            }

            await _unitOfWork.CommitTransactionAsync();

            var productIds = cart.CartItems.Select(ci => ci.ProductId).Distinct().ToList();
            foreach (var productId in productIds)
            {
                _productService.ClearProductCache(storeId);
                break;
            }
        }
        catch
        {
            await _unitOfWork.RollbackTransactionAsync();
            throw;
        }

        TempData["OrderNumber"] = order.OrderNumber;
        TempData["OrderTotal"] = order.Total;

        await _cartService.ClearCartAsync(HttpContext, storeId);

        return RedirectToAction(nameof(OrderSuccess));
    }

    public IActionResult OrderSuccess()
    {
        var orderNumber = TempData["OrderNumber"] as string;
        var orderTotal = TempData["OrderTotal"];

        if (string.IsNullOrEmpty(orderNumber))
        {
            return RedirectToAction(nameof(Index));
        }

        ViewData["OrderNumber"] = orderNumber;
        ViewData["OrderTotal"] = orderTotal;

        return View();
    }
}
