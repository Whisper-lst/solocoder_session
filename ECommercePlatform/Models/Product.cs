using System.ComponentModel.DataAnnotations;
using System.ComponentModel.DataAnnotations.Schema;

namespace ECommercePlatform.Models
{
    public class Product
    {
        [Key]
        public int Id { get; set; }

        [Required]
        public int StoreId { get; set; }

        [Required]
        [MaxLength(200)]
        public string Name { get; set; } = string.Empty;

        [MaxLength(1000)]
        public string? Description { get; set; }

        [MaxLength(5000)]
        public string? FullDescription { get; set; }

        [Required]
        [MaxLength(200)]
        public string Slug { get; set; } = string.Empty;

        [Column(TypeName = "decimal(18, 2)")]
        public decimal Price { get; set; }

        [Column(TypeName = "decimal(18, 2)")]
        public decimal? OriginalPrice { get; set; }

        [Column(TypeName = "decimal(18, 2)")]
        public decimal? SpecialPrice { get; set; }

        public DateTime? SpecialPriceStart { get; set; }

        public DateTime? SpecialPriceEnd { get; set; }

        public string? Sku { get; set; }

        public int StockQuantity { get; set; }

        public bool ManageStock { get; set; } = true;

        public bool IsActive { get; set; } = true;

        public bool IsFeatured { get; set; }

        public int DisplayOrder { get; set; }

        [MaxLength(500)]
        public string? ThumbnailUrl { get; set; }

        [MaxLength(500)]
        public string? ImageUrl { get; set; }

        public int? BrandId { get; set; }

        public DateTime CreatedAt { get; set; } = DateTime.UtcNow;

        public DateTime UpdatedAt { get; set; } = DateTime.UtcNow;

        [ForeignKey("StoreId")]
        public virtual Store? Store { get; set; }

        [ForeignKey("BrandId")]
        public virtual Brand? Brand { get; set; }

        public virtual ICollection<ProductCategory> ProductCategories { get; set; } = new List<ProductCategory>();

        public virtual ICollection<ProductImage> ProductImages { get; set; } = new List<ProductImage>();

        public virtual ICollection<ProductAttribute> ProductAttributes { get; set; } = new List<ProductAttribute>();

        public virtual ICollection<ProductTag> ProductTags { get; set; } = new List<ProductTag>();

        public virtual ICollection<CartItem> CartItems { get; set; } = new List<CartItem>();

        public virtual ICollection<OrderItem> OrderItems { get; set; } = new List<OrderItem>();

        public virtual SeoMetadata? SeoMetadata { get; set; }

        [NotMapped]
        public decimal CurrentPrice
        {
            get
            {
                if (SpecialPrice.HasValue && SpecialPriceStart <= DateTime.UtcNow && SpecialPriceEnd >= DateTime.UtcNow)
                {
                    return SpecialPrice.Value;
                }
                return Price;
            }
        }

        [NotMapped]
        public bool IsOnSale
        {
            get
            {
                return SpecialPrice.HasValue && SpecialPriceStart <= DateTime.UtcNow && SpecialPriceEnd >= DateTime.UtcNow;
            }
        }

        [NotMapped]
        public bool InStock
        {
            get
            {
                return !ManageStock || StockQuantity > 0;
            }
        }
    }
}
