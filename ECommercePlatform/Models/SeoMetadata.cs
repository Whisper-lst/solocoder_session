using System.ComponentModel.DataAnnotations;
using System.ComponentModel.DataAnnotations.Schema;

namespace ECommercePlatform.Models
{
    public class SeoMetadata
    {
        [Key]
        public int Id { get; set; }

        public int? StoreId { get; set; }

        public int? ProductId { get; set; }

        public int? CategoryId { get; set; }

        public int? BrandId { get; set; }

        [MaxLength(200)]
        public string? SeoTitle { get; set; }

        [MaxLength(500)]
        public string? SeoDescription { get; set; }

        [MaxLength(500)]
        public string? SeoKeywords { get; set; }

        [MaxLength(200)]
        public string? CanonicalUrl { get; set; }

        public bool NoIndex { get; set; }

        public bool NoFollow { get; set; }

        [MaxLength(100)]
        public string? OgTitle { get; set; }

        [MaxLength(500)]
        public string? OgDescription { get; set; }

        [MaxLength(500)]
        public string? OgImage { get; set; }

        [MaxLength(20)]
        public string? OgType { get; set; }

        [MaxLength(100)]
        public string? TwitterTitle { get; set; }

        [MaxLength(500)]
        public string? TwitterDescription { get; set; }

        [MaxLength(500)]
        public string? TwitterImage { get; set; }

        [MaxLength(20)]
        public string? TwitterCardType { get; set; } = "summary_large_image";

        [MaxLength(4000)]
        public string? StructuredDataJson { get; set; }

        [MaxLength(200)]
        public string? RobotsMetaTag { get; set; }

        public DateTime CreatedAt { get; set; } = DateTime.UtcNow;

        public DateTime UpdatedAt { get; set; } = DateTime.UtcNow;

        [ForeignKey("StoreId")]
        public virtual Store? Store { get; set; }

        [ForeignKey("ProductId")]
        public virtual Product? Product { get; set; }

        [ForeignKey("CategoryId")]
        public virtual Category? Category { get; set; }

        [ForeignKey("BrandId")]
        public virtual Brand? Brand { get; set; }

        public string GenerateRobotsMetaTag()
        {
            var parts = new List<string>();

            if (NoIndex)
                parts.Add("noindex");
            else
                parts.Add("index");

            if (NoFollow)
                parts.Add("nofollow");
            else
                parts.Add("follow");

            if (!string.IsNullOrEmpty(RobotsMetaTag))
                return RobotsMetaTag;

            return string.Join(", ", parts);
        }

        public string? GetEffectiveTitle(string fallbackTitle)
        {
            if (!string.IsNullOrEmpty(SeoTitle))
                return SeoTitle;

            if (!string.IsNullOrEmpty(OgTitle))
                return OgTitle;

            return fallbackTitle;
        }

        public string? GetEffectiveDescription(string fallbackDescription)
        {
            if (!string.IsNullOrEmpty(SeoDescription))
                return SeoDescription;

            if (!string.IsNullOrEmpty(OgDescription))
                return OgDescription;

            return fallbackDescription;
        }
    }
}
