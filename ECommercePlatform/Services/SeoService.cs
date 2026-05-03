using System.Text;
using System.Xml.Linq;
using ECommercePlatform.Data.Repositories;
using ECommercePlatform.Models;

namespace ECommercePlatform.Services
{
    public class SeoService : ISeoService
    {
        private readonly IUnitOfWork _unitOfWork;
        private readonly IStoreService _storeService;
        private readonly IHttpContextAccessor _httpContextAccessor;

        public SeoService(IUnitOfWork unitOfWork, IStoreService storeService, IHttpContextAccessor httpContextAccessor)
        {
            _unitOfWork = unitOfWork;
            _storeService = storeService;
            _httpContextAccessor = httpContextAccessor;
        }

        public async Task<SeoMetadata?> GetSeoMetadataAsync(int? storeId = null, int? productId = null, int? categoryId = null, int? brandId = null)
        {
            SeoMetadata? seoMetadata = null;

            if (productId.HasValue)
            {
                seoMetadata = await _unitOfWork.SeoMetadatas.FirstOrDefaultAsync(sm => sm.ProductId == productId.Value);
            }
            else if (categoryId.HasValue)
            {
                seoMetadata = await _unitOfWork.SeoMetadatas.FirstOrDefaultAsync(sm => sm.CategoryId == categoryId.Value);
            }
            else if (brandId.HasValue)
            {
                seoMetadata = await _unitOfWork.SeoMetadatas.FirstOrDefaultAsync(sm => sm.BrandId == brandId.Value);
            }
            else if (storeId.HasValue)
            {
                seoMetadata = await _unitOfWork.SeoMetadatas.FirstOrDefaultAsync(sm => sm.StoreId == storeId.Value);
            }

            return seoMetadata;
        }

        public async Task<SeoMetadata> CreateOrUpdateSeoMetadataAsync(SeoMetadata seoMetadata)
        {
            if (seoMetadata == null)
                throw new ArgumentNullException(nameof(seoMetadata));

            var existing = await _unitOfWork.SeoMetadatas.FirstOrDefaultAsync(
                sm => (sm.StoreId == seoMetadata.StoreId && seoMetadata.StoreId.HasValue) ||
                      (sm.ProductId == seoMetadata.ProductId && seoMetadata.ProductId.HasValue) ||
                      (sm.CategoryId == seoMetadata.CategoryId && seoMetadata.CategoryId.HasValue) ||
                      (sm.BrandId == seoMetadata.BrandId && seoMetadata.BrandId.HasValue)
            );

            if (existing != null)
            {
                existing.SeoTitle = seoMetadata.SeoTitle;
                existing.SeoDescription = seoMetadata.SeoDescription;
                existing.SeoKeywords = seoMetadata.SeoKeywords;
                existing.CanonicalUrl = seoMetadata.CanonicalUrl;
                existing.NoIndex = seoMetadata.NoIndex;
                existing.NoFollow = seoMetadata.NoFollow;
                existing.OgTitle = seoMetadata.OgTitle;
                existing.OgDescription = seoMetadata.OgDescription;
                existing.OgImage = seoMetadata.OgImage;
                existing.OgType = seoMetadata.OgType;
                existing.TwitterTitle = seoMetadata.TwitterTitle;
                existing.TwitterDescription = seoMetadata.TwitterDescription;
                existing.TwitterImage = seoMetadata.TwitterImage;
                existing.TwitterCardType = seoMetadata.TwitterCardType;
                existing.StructuredDataJson = seoMetadata.StructuredDataJson;
                existing.RobotsMetaTag = seoMetadata.RobotsMetaTag;
                existing.UpdatedAt = DateTime.UtcNow;

                _unitOfWork.SeoMetadatas.Update(existing);
                await _unitOfWork.SaveChangesAsync();

                return existing;
            }
            else
            {
                seoMetadata.CreatedAt = DateTime.UtcNow;
                seoMetadata.UpdatedAt = DateTime.UtcNow;

                await _unitOfWork.SeoMetadatas.AddAsync(seoMetadata);
                await _unitOfWork.SaveChangesAsync();

                return seoMetadata;
            }
        }

        public async Task<bool> DeleteSeoMetadataAsync(int seoMetadataId)
        {
            var seoMetadata = await _unitOfWork.SeoMetadatas.GetByIdAsync(seoMetadataId);
            if (seoMetadata == null)
                return false;

            _unitOfWork.SeoMetadatas.Delete(seoMetadata);
            await _unitOfWork.SaveChangesAsync();

            return true;
        }

        public async Task<string> GenerateMetaTagsAsync(SeoMetadata? seoMetadata, string? defaultTitle = null, string? defaultDescription = null)
        {
            var sb = new StringBuilder();

            var title = seoMetadata?.GetEffectiveTitle(defaultTitle ?? string.Empty);
            if (!string.IsNullOrEmpty(title))
            {
                sb.AppendLine($"    <title>{HtmlEncode(title)}</title>");
                sb.AppendLine($"    <meta name=\"title\" content=\"{HtmlEncode(title)}\" />");
            }

            var description = seoMetadata?.GetEffectiveDescription(defaultDescription ?? string.Empty);
            if (!string.IsNullOrEmpty(description))
            {
                sb.AppendLine($"    <meta name=\"description\" content=\"{HtmlEncode(description)}\" />");
            }

            if (!string.IsNullOrEmpty(seoMetadata?.SeoKeywords))
            {
                sb.AppendLine($"    <meta name=\"keywords\" content=\"{HtmlEncode(seoMetadata.SeoKeywords)}\" />");
            }

            var robotsTag = seoMetadata?.GenerateRobotsMetaTag();
            if (!string.IsNullOrEmpty(robotsTag))
            {
                sb.AppendLine($"    <meta name=\"robots\" content=\"{robotsTag}\" />");
            }

            return await Task.FromResult(sb.ToString());
        }

        public async Task<string> GenerateOpenGraphTagsAsync(SeoMetadata? seoMetadata, string? defaultTitle = null, string? defaultDescription = null)
        {
            var sb = new StringBuilder();
            var httpContext = _httpContextAccessor.HttpContext;
            var currentUrl = httpContext != null
                ? $"{httpContext.Request.Scheme}://{httpContext.Request.Host}{httpContext.Request.Path}"
                : string.Empty;

            var title = seoMetadata?.OgTitle ?? seoMetadata?.GetEffectiveTitle(defaultTitle ?? string.Empty);
            if (!string.IsNullOrEmpty(title))
            {
                sb.AppendLine($"    <meta property=\"og:title\" content=\"{HtmlEncode(title)}\" />");
            }

            var description = seoMetadata?.OgDescription ?? seoMetadata?.GetEffectiveDescription(defaultDescription ?? string.Empty);
            if (!string.IsNullOrEmpty(description))
            {
                sb.AppendLine($"    <meta property=\"og:description\" content=\"{HtmlEncode(description)}\" />");
            }

            if (!string.IsNullOrEmpty(seoMetadata?.OgImage))
            {
                sb.AppendLine($"    <meta property=\"og:image\" content=\"{HtmlEncode(seoMetadata.OgImage)}\" />");
            }

            var ogType = seoMetadata?.OgType ?? "website";
            sb.AppendLine($"    <meta property=\"og:type\" content=\"{ogType}\" />");

            if (!string.IsNullOrEmpty(currentUrl))
            {
                sb.AppendLine($"    <meta property=\"og:url\" content=\"{currentUrl}\" />");
            }

            var store = httpContext != null ? await _storeService.GetCurrentStoreAsync(httpContext) : null;
            if (store != null && !string.IsNullOrEmpty(store.Name))
            {
                sb.AppendLine($"    <meta property=\"og:site_name\" content=\"{HtmlEncode(store.Name)}\" />");
            }

            return await Task.FromResult(sb.ToString());
        }

        public async Task<string> GenerateTwitterCardsTagsAsync(SeoMetadata? seoMetadata, string? defaultTitle = null, string? defaultDescription = null)
        {
            var sb = new StringBuilder();

            var cardType = seoMetadata?.TwitterCardType ?? "summary_large_image";
            sb.AppendLine($"    <meta name=\"twitter:card\" content=\"{cardType}\" />");

            var title = seoMetadata?.TwitterTitle ?? seoMetadata?.GetEffectiveTitle(defaultTitle ?? string.Empty);
            if (!string.IsNullOrEmpty(title))
            {
                sb.AppendLine($"    <meta name=\"twitter:title\" content=\"{HtmlEncode(title)}\" />");
            }

            var description = seoMetadata?.TwitterDescription ?? seoMetadata?.GetEffectiveDescription(defaultDescription ?? string.Empty);
            if (!string.IsNullOrEmpty(description))
            {
                sb.AppendLine($"    <meta name=\"twitter:description\" content=\"{HtmlEncode(description)}\" />");
            }

            if (!string.IsNullOrEmpty(seoMetadata?.TwitterImage))
            {
                sb.AppendLine($"    <meta name=\"twitter:image\" content=\"{HtmlEncode(seoMetadata.TwitterImage)}\" />");
            }

            return await Task.FromResult(sb.ToString());
        }

        public async Task<string> GenerateStructuredDataAsync(SeoMetadata? seoMetadata, string pageType)
        {
            if (!string.IsNullOrEmpty(seoMetadata?.StructuredDataJson))
            {
                var sb = new StringBuilder();
                sb.AppendLine("    <script type=\"application/ld+json\">");
                sb.AppendLine($"        {seoMetadata.StructuredDataJson}");
                sb.AppendLine("    </script>");
                return await Task.FromResult(sb.ToString());
            }

            return await Task.FromResult(string.Empty);
        }

        public async Task<string> GenerateSitemapXmlAsync(int storeId)
        {
            var httpContext = _httpContextAccessor.HttpContext;
            var baseUrl = httpContext != null
                ? $"{httpContext.Request.Scheme}://{httpContext.Request.Host}"
                : "https://localhost";

            var sitemap = new XElement("urlset",
                new XAttribute("xmlns", "http://www.sitemaps.org/schemas/sitemap/0.9"));

            sitemap.Add(new XElement("url",
                new XElement("loc", $"{baseUrl}/"),
                new XElement("lastmod", DateTime.UtcNow.ToString("yyyy-MM-dd")),
                new XElement("changefreq", "daily"),
                new XElement("priority", "1.0")
            ));

            var products = await _unitOfWork.Products.FindAsync(p => p.StoreId == storeId && p.IsActive);
            foreach (var product in products)
            {
                sitemap.Add(new XElement("url",
                    new XElement("loc", $"{baseUrl}/products/{product.Slug}"),
                    new XElement("lastmod", product.UpdatedAt.ToString("yyyy-MM-dd")),
                    new XElement("changefreq", "weekly"),
                    new XElement("priority", "0.8")
                ));
            }

            var categories = await _unitOfWork.Categories.FindAsync(c => c.StoreId == storeId && c.IsActive);
            foreach (var category in categories)
            {
                sitemap.Add(new XElement("url",
                    new XElement("loc", $"{baseUrl}/categories/{category.Slug}"),
                    new XElement("lastmod", category.UpdatedAt.ToString("yyyy-MM-dd")),
                    new XElement("changefreq", "weekly"),
                    new XElement("priority", "0.7")
                ));
            }

            var brands = await _unitOfWork.Brands.FindAsync(b => b.StoreId == storeId && b.IsActive);
            foreach (var brand in brands)
            {
                sitemap.Add(new XElement("url",
                    new XElement("loc", $"{baseUrl}/brands/{brand.Slug}"),
                    new XElement("lastmod", brand.UpdatedAt.ToString("yyyy-MM-dd")),
                    new XElement("changefreq", "monthly"),
                    new XElement("priority", "0.6")
                ));
            }

            var document = new XDocument(new XDeclaration("1.0", "utf-8", null), sitemap);
            return await Task.FromResult(document.ToString());
        }

        public async Task<string> GenerateRobotsTxtAsync(int storeId)
        {
            var httpContext = _httpContextAccessor.HttpContext;
            var baseUrl = httpContext != null
                ? $"{httpContext.Request.Scheme}://{httpContext.Request.Host}"
                : "https://localhost";

            var sb = new StringBuilder();

            sb.AppendLine("User-agent: *");
            sb.AppendLine("Disallow: /admin/");
            sb.AppendLine("Disallow: /account/");
            sb.AppendLine("Disallow: /checkout/");
            sb.AppendLine("Disallow: /cart/");
            sb.AppendLine("Disallow: /*?*");
            sb.AppendLine();
            sb.AppendLine($"Sitemap: {baseUrl}/sitemap.xml");

            return await Task.FromResult(sb.ToString());
        }

        public async Task<string> GenerateCanonicalUrlAsync(string currentUrl, SeoMetadata? seoMetadata)
        {
            if (!string.IsNullOrEmpty(seoMetadata?.CanonicalUrl))
            {
                return await Task.FromResult(seoMetadata.CanonicalUrl);
            }

            var uri = new Uri(currentUrl);
            var canonicalUrl = $"{uri.Scheme}://{uri.Host}{uri.AbsolutePath}";

            return await Task.FromResult(canonicalUrl);
        }

        public async Task<IEnumerable<string>> GetBreadcrumbAsync(HttpContext httpContext)
        {
            var breadcrumbs = new List<string> { "Home" };

            var path = httpContext.Request.Path.ToString().ToLowerInvariant();

            if (path.StartsWith("/products"))
            {
                breadcrumbs.Add("Products");
            }
            else if (path.StartsWith("/categories"))
            {
                breadcrumbs.Add("Categories");
            }
            else if (path.StartsWith("/brands"))
            {
                breadcrumbs.Add("Brands");
            }
            else if (path.StartsWith("/cart"))
            {
                breadcrumbs.Add("Shopping Cart");
            }
            else if (path.StartsWith("/checkout"))
            {
                breadcrumbs.Add("Checkout");
            }
            else if (path.StartsWith("/account"))
            {
                breadcrumbs.Add("My Account");
            }

            return await Task.FromResult(breadcrumbs);
        }

        private static string HtmlEncode(string input)
        {
            if (string.IsNullOrEmpty(input))
                return string.Empty;

            return input
                .Replace("&", "&amp;")
                .Replace("<", "&lt;")
                .Replace(">", "&gt;")
                .Replace("\"", "&quot;")
                .Replace("'", "&#39;");
        }
    }
}
