using System.ComponentModel.DataAnnotations;
using System.ComponentModel.DataAnnotations.Schema;

namespace ECommercePlatform.Models
{
    public class CartItem
    {
        [Key]
        public int Id { get; set; }

        [Required]
        public int CartId { get; set; }

        [Required]
        public int ProductId { get; set; }

        [Required]
        public int Quantity { get; set; } = 1;

        [Column(TypeName = "decimal(18, 2)")]
        public decimal UnitPrice { get; set; }

        [MaxLength(500)]
        public string? AttributesJson { get; set; }

        [MaxLength(500)]
        public string? CustomText { get; set; }

        public DateTime CreatedAt { get; set; } = DateTime.UtcNow;

        public DateTime UpdatedAt { get; set; } = DateTime.UtcNow;

        [ForeignKey("CartId")]
        public virtual Cart? Cart { get; set; }

        [ForeignKey("ProductId")]
        public virtual Product? Product { get; set; }

        [NotMapped]
        public decimal Subtotal
        {
            get
            {
                return Quantity * UnitPrice;
            }
        }

        [NotMapped]
        public string? ProductName => Product?.Name;

        [NotMapped]
        public string? ProductImage => Product?.ThumbnailUrl ?? Product?.ImageUrl;
    }
}
