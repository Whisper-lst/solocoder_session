using System.Diagnostics;
using Microsoft.AspNetCore.Mvc;
using ECommercePlatform.Models;
using ECommercePlatform.Models.ViewModels;
using ECommercePlatform.Services;

namespace ECommercePlatform.Controllers;

public class HomeController : Controller
{
    private readonly ILogger<HomeController> _logger;
    private readonly IStoreService _storeService;
    private readonly IProductService _productService;
    private readonly IThemeService _themeService;
    private readonly ISeoService _seoService;
    private readonly ICartService _cartService;

    public HomeController(
        ILogger<HomeController> logger,
        IStoreService storeService,
        IProductService productService,
        IThemeService themeService,
        ISeoService seoService,
        ICartService cartService)
    {
        _logger = logger;
        _storeService = storeService;
        _productService = productService;
        _themeService = themeService;
        _seoService = seoService;
        _cartService = cartService;
    }

    public async Task<IActionResult> Index()
    {
        var store = await _storeService.GetCurrentStoreAsync(HttpContext);
        if (store == null)
        {
            return RedirectToAction("NoStore");
        }

        var storeId = store.Id;

        var featuredProducts = await _productService.GetFeaturedProductsAsync(storeId, 8);
        var newProducts = await _productService.GetNewProductsAsync(storeId, 8);
        var bestSellingProducts = await _productService.GetBestSellingProductsAsync(storeId, 8);
        var cartItemCount = await _cartService.GetCartItemCountAsync(HttpContext, storeId);

        var seoMetadata = await _seoService.GetSeoMetadataAsync(storeId: storeId);
        if (seoMetadata != null)
        {
            ViewData["SeoTitle"] = seoMetadata.GetEffectiveTitle(store.Name);
            ViewData["SeoDescription"] = seoMetadata.GetEffectiveDescription(store.Description ?? string.Empty);
            ViewData["SeoKeywords"] = seoMetadata.SeoKeywords;
            ViewData["MetaTags"] = await _seoService.GenerateMetaTagsAsync(seoMetadata, store.Name, store.Description);
            ViewData["OpenGraphTags"] = await _seoService.GenerateOpenGraphTagsAsync(seoMetadata, store.Name, store.Description);
            ViewData["TwitterTags"] = await _seoService.GenerateTwitterCardsTagsAsync(seoMetadata, store.Name, store.Description);
        }
        else
        {
            ViewData["SeoTitle"] = store.Name;
            ViewData["SeoDescription"] = store.Description;
        }

        ViewData["Store"] = store;
        ViewData["CartItemCount"] = cartItemCount;

        var model = new HomeViewModel
        {
            FeaturedProducts = featuredProducts.ToList(),
            NewProducts = newProducts.ToList(),
            BestSellingProducts = bestSellingProducts.ToList()
        };

        return View(model);
    }

    public async Task<IActionResult> Privacy()
    {
        var store = await _storeService.GetCurrentStoreAsync(HttpContext);
        if (store != null)
        {
            ViewData["Store"] = store;
            var cartItemCount = await _cartService.GetCartItemCountAsync(HttpContext, store.Id);
            ViewData["CartItemCount"] = cartItemCount;
        }
        return View();
    }

    public IActionResult NoStore()
    {
        return View();
    }

    [ResponseCache(Duration = 0, Location = ResponseCacheLocation.None, NoStore = true)]
    public IActionResult Error()
    {
        return View(new ErrorViewModel { RequestId = Activity.Current?.Id ?? HttpContext.TraceIdentifier });
    }
}
