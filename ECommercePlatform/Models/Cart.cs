using System.ComponentModel.DataAnnotations;
using System.ComponentModel.DataAnnotations.Schema;

namespace ECommercePlatform.Models
{
    public class Cart
    {
        [Key]
        public int Id { get; set; }

        [Required]
        public int StoreId { get; set; }

        [MaxLength(450)]
        public string? CustomerId { get; set; }

        [Required]
        [MaxLength(100)]
        public string SessionId { get; set; } = string.Empty;

        [MaxLength(50)]
        public string? CouponCode { get; set; }

        [Column(TypeName = "decimal(18, 2)")]
        public decimal? DiscountAmount { get; set; }

        [MaxLength(500)]
        public string? ShippingAddress { get; set; }

        [MaxLength(100)]
        public string? ShippingMethod { get; set; }

        [Column(TypeName = "decimal(18, 2)")]
        public decimal? ShippingCost { get; set; }

        [Column(TypeName = "decimal(18, 2)")]
        public decimal? TaxAmount { get; set; }

        public DateTime CreatedAt { get; set; } = DateTime.UtcNow;

        public DateTime UpdatedAt { get; set; } = DateTime.UtcNow;

        [ForeignKey("StoreId")]
        public virtual Store? Store { get; set; }

        public virtual ICollection<CartItem> CartItems { get; set; } = new List<CartItem>();

        [NotMapped]
        public decimal Subtotal
        {
            get
            {
                return CartItems.Sum(item => item.Quantity * item.UnitPrice);
            }
        }

        [NotMapped]
        public decimal Total
        {
            get
            {
                var total = Subtotal;
                if (DiscountAmount.HasValue)
                    total -= DiscountAmount.Value;
                if (ShippingCost.HasValue)
                    total += ShippingCost.Value;
                if (TaxAmount.HasValue)
                    total += TaxAmount.Value;
                return total;
            }
        }

        [NotMapped]
        public int TotalItems
        {
            get
            {
                return CartItems.Sum(item => item.Quantity);
            }
        }
    }
}
