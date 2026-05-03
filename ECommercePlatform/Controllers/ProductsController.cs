using Microsoft.AspNetCore.Mvc;
using ECommercePlatform.Models;
using ECommercePlatform.Models.ViewModels;
using ECommercePlatform.Services;

namespace ECommercePlatform.Controllers;

public class ProductsController : Controller
{
    private readonly IStoreService _storeService;
    private readonly IProductService _productService;
    private readonly ISeoService _seoService;
    private readonly ICartService _cartService;

    public ProductsController(
        IStoreService storeService,
        IProductService productService,
        ISeoService seoService,
        ICartService cartService)
    {
        _storeService = storeService;
        _productService = productService;
        _seoService = seoService;
        _cartService = cartService;
    }

    public async Task<IActionResult> Index(
        int? categoryId = null,
        int? brandId = null,
        string? searchTerm = null,
        bool? featured = null,
        bool? onSale = null,
        string? sortBy = null,
        int page = 1,
        int pageSize = 12)
    {
        var store = await _storeService.GetCurrentStoreAsync(HttpContext);
        if (store == null)
        {
            return RedirectToAction("NoStore", "Home");
        }

        var storeId = store.Id;
        var pageIndex = page - 1;

        var (products, totalCount) = await _productService.GetPagedProductsAsync(
            storeId,
            pageIndex,
            pageSize,
            categoryId,
            brandId,
            searchTerm,
            featured,
            onSale,
            sortBy);

        var cartItemCount = await _cartService.GetCartItemCountAsync(HttpContext, storeId);

        ViewData["Store"] = store;
        ViewData["CartItemCount"] = cartItemCount;
        ViewData["CurrentCategoryId"] = categoryId;
        ViewData["CurrentBrandId"] = brandId;
        ViewData["CurrentSearchTerm"] = searchTerm;
        ViewData["CurrentFeatured"] = featured;
        ViewData["CurrentOnSale"] = onSale;
        ViewData["CurrentSortBy"] = sortBy;
        ViewData["CurrentPage"] = page;
        ViewData["PageSize"] = pageSize;
        ViewData["TotalCount"] = totalCount;
        ViewData["TotalPages"] = (int)Math.Ceiling((double)totalCount / pageSize);

        var minPrice = await _productService.GetMinPriceAsync(storeId);
        var maxPrice = await _productService.GetMaxPriceAsync(storeId);
        ViewData["MinPrice"] = minPrice;
        ViewData["MaxPrice"] = maxPrice;

        var seoMetadata = await _seoService.GetSeoMetadataAsync(storeId: storeId);
        if (seoMetadata != null)
        {
            ViewData["SeoTitle"] = seoMetadata.GetEffectiveTitle("Products - " + store.Name);
            ViewData["SeoDescription"] = seoMetadata.GetEffectiveDescription("Browse all products");
            ViewData["MetaTags"] = await _seoService.GenerateMetaTagsAsync(seoMetadata, "Products - " + store.Name, "Browse all products");
        }

        var model = new ProductsListViewModel
        {
            Products = products.ToList(),
            TotalCount = totalCount
        };

        return View(model);
    }

    public async Task<IActionResult> Details(string slug)
    {
        var store = await _storeService.GetCurrentStoreAsync(HttpContext);
        if (store == null)
        {
            return RedirectToAction("NoStore", "Home");
        }

        var storeId = store.Id;
        var product = await _productService.GetProductWithDetailsAsync(storeId, slug);
        if (product == null)
        {
            return NotFound();
        }

        if (!product.IsActive)
        {
            return NotFound();
        }

        var relatedProducts = await _productService.GetRelatedProductsAsync(product.Id, 4);
        var cartItemCount = await _cartService.GetCartItemCountAsync(HttpContext, storeId);

        ViewData["Store"] = store;
        ViewData["CartItemCount"] = cartItemCount;
        ViewData["RelatedProducts"] = relatedProducts.ToList();

        var seoMetadata = await _seoService.GetSeoMetadataAsync(productId: product.Id);
        if (seoMetadata != null)
        {
            ViewData["SeoTitle"] = seoMetadata.GetEffectiveTitle($"{product.Name} - {store.Name}");
            ViewData["SeoDescription"] = seoMetadata.GetEffectiveDescription(product.Description ?? string.Empty);
            ViewData["MetaTags"] = await _seoService.GenerateMetaTagsAsync(seoMetadata, $"{product.Name} - {store.Name}", product.Description);
            ViewData["OpenGraphTags"] = await _seoService.GenerateOpenGraphTagsAsync(seoMetadata, $"{product.Name} - {store.Name}", product.Description);
            ViewData["TwitterTags"] = await _seoService.GenerateTwitterCardsTagsAsync(seoMetadata, $"{product.Name} - {store.Name}", product.Description);
        }
        else
        {
            ViewData["SeoTitle"] = $"{product.Name} - {store.Name}";
            ViewData["SeoDescription"] = product.Description;
        }

        return View(product);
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

        return RedirectToAction(nameof(Details), new { productId });
    }
}
