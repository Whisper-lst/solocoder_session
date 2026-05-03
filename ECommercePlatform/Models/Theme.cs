using System.ComponentModel.DataAnnotations;

namespace ECommercePlatform.Models
{
    public class Theme
    {
        [Key]
        public int Id { get; set; }

        [Required]
        [MaxLength(100)]
        public string Name { get; set; } = string.Empty;

        [Required]
        [MaxLength(100)]
        public string SystemName { get; set; } = string.Empty;

        [MaxLength(500)]
        public string? Description { get; set; }

        [MaxLength(100)]
        public string? Version { get; set; }

        [MaxLength(100)]
        public string? Author { get; set; }

        [MaxLength(500)]
        public string? PreviewImageUrl { get; set; }

        [MaxLength(200)]
        public string? DefaultCssClass { get; set; }

        [MaxLength(500)]
        public string? PrimaryColor { get; set; } = "#007bff";

        [MaxLength(500)]
        public string? SecondaryColor { get; set; } = "#6c757d";

        [MaxLength(500)]
        public string? SuccessColor { get; set; } = "#28a745";

        [MaxLength(500)]
        public string? DangerColor { get; set; } = "#dc3545";

        [MaxLength(500)]
        public string? WarningColor { get; set; } = "#ffc107";

        [MaxLength(500)]
        public string? InfoColor { get; set; } = "#17a2b8";

        [MaxLength(500)]
        public string? LightColor { get; set; } = "#f8f9fa";

        [MaxLength(500)]
        public string? DarkColor { get; set; } = "#343a40";

        [MaxLength(500)]
        public string? BodyBgColor { get; set; } = "#ffffff";

        [MaxLength(500)]
        public string? BodyTextColor { get; set; } = "#212529";

        [MaxLength(500)]
        public string? LinkColor { get; set; } = "#007bff";

        [MaxLength(500)]
        public string? HeaderBgColor { get; set; } = "#ffffff";

        [MaxLength(500)]
        public string? FooterBgColor { get; set; } = "#343a40";

        [MaxLength(500)]
        public string? SidebarBgColor { get; set; } = "#f8f9fa";

        [MaxLength(4000)]
        public string? CustomCss { get; set; }

        [MaxLength(4000)]
        public string? CustomJavaScript { get; set; }

        [MaxLength(500)]
        public string? GoogleFontsUrl { get; set; }

        [MaxLength(100)]
        public string? FontFamily { get; set; }

        public int? HeaderFontSize { get; set; }

        public int? BodyFontSize { get; set; }

        public bool IsActive { get; set; } = true;

        public bool IsDefault { get; set; }

        public int DisplayOrder { get; set; }

        public DateTime CreatedAt { get; set; } = DateTime.UtcNow;

        public DateTime UpdatedAt { get; set; } = DateTime.UtcNow;

        public virtual ICollection<Store> Stores { get; set; } = new List<Store>();
    }
}
