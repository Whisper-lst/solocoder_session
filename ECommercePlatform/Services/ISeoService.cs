using ECommercePlatform.Models;

namespace ECommercePlatform.Services
{
    public interface ISeoService
    {
        Task<SeoMetadata?> GetSeoMetadataAsync(int? storeId = null, int? productId = null, int? categoryId = null, int? brandId = null);
        Task<SeoMetadata> CreateOrUpdateSeoMetadataAsync(SeoMetadata seoMetadata);
        Task<bool> DeleteSeoMetadataAsync(int seoMetadataId);
        Task<string> GenerateMetaTagsAsync(SeoMetadata? seoMetadata, string? defaultTitle = null, string? defaultDescription = null);
        Task<string> GenerateOpenGraphTagsAsync(SeoMetadata? seoMetadata, string? defaultTitle = null, string? defaultDescription = null);
        Task<string> GenerateTwitterCardsTagsAsync(SeoMetadata? seoMetadata, string? defaultTitle = null, string? defaultDescription = null);
        Task<string> GenerateStructuredDataAsync(SeoMetadata? seoMetadata, string pageType);
        Task<string> GenerateSitemapXmlAsync(int storeId);
        Task<string> GenerateRobotsTxtAsync(int storeId);
        Task<string> GenerateCanonicalUrlAsync(string currentUrl, SeoMetadata? seoMetadata);
        Task<IEnumerable<string>> GetBreadcrumbAsync(HttpContext httpContext);
    }
}
