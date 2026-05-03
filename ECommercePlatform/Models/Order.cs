using System.ComponentModel.DataAnnotations;
using System.ComponentModel.DataAnnotations.Schema;

namespace ECommercePlatform.Models
{
    public enum OrderStatus
    {
        Pending,
        Processing,
        Shipped,
        Delivered,
        Cancelled,
        Refunded
    }

    public enum PaymentStatus
    {
        Pending,
        Paid,
        Failed,
        Refunded
    }

    public class Order
    {
        [Key]
        public int Id { get; set; }

        [Required]
        public int StoreId { get; set; }

        [Required]
        [MaxLength(50)]
        public string OrderNumber { get; set; } = string.Empty;

        [MaxLength(450)]
        public string? CustomerId { get; set; }

        [Required]
        [MaxLength(100)]
        public string CustomerName { get; set; } = string.Empty;

        [Required]
        [MaxLength(100)]
        public string CustomerEmail { get; set; } = string.Empty;

        [MaxLength(20)]
        public string? CustomerPhone { get; set; }

        [Required]
        [MaxLength(200)]
        public string ShippingAddressLine1 { get; set; } = string.Empty;

        [MaxLength(200)]
        public string? ShippingAddressLine2 { get; set; }

        [Required]
        [MaxLength(100)]
        public string ShippingCity { get; set; } = string.Empty;

        [MaxLength(100)]
        public string? ShippingState { get; set; }

        [MaxLength(20)]
        public string? ShippingPostalCode { get; set; }

        [Required]
        [MaxLength(100)]
        public string ShippingCountry { get; set; } = string.Empty;

        [Required]
        [MaxLength(200)]
        public string BillingAddressLine1 { get; set; } = string.Empty;

        [MaxLength(200)]
        public string? BillingAddressLine2 { get; set; }

        [Required]
        [MaxLength(100)]
        public string BillingCity { get; set; } = string.Empty;

        [MaxLength(100)]
        public string? BillingState { get; set; }

        [MaxLength(20)]
        public string? BillingPostalCode { get; set; }

        [Required]
        [MaxLength(100)]
        public string BillingCountry { get; set; } = string.Empty;

        [Column(TypeName = "decimal(18, 2)")]
        public decimal Subtotal { get; set; }

        [Column(TypeName = "decimal(18, 2)")]
        public decimal ShippingCost { get; set; }

        [Column(TypeName = "decimal(18, 2)")]
        public decimal TaxAmount { get; set; }

        [Column(TypeName = "decimal(18, 2)")]
        public decimal DiscountAmount { get; set; }

        [Column(TypeName = "decimal(18, 2)")]
        public decimal Total { get; set; }

        [MaxLength(50)]
        public string? CouponCode { get; set; }

        [MaxLength(100)]
        public string? ShippingMethod { get; set; }

        [MaxLength(100)]
        public string? PaymentMethod { get; set; }

        [MaxLength(450)]
        public string? PaymentTransactionId { get; set; }

        public OrderStatus Status { get; set; } = OrderStatus.Pending;

        public PaymentStatus PaymentStatus { get; set; } = PaymentStatus.Pending;

        [MaxLength(1000)]
        public string? CustomerNotes { get; set; }

        [MaxLength(1000)]
        public string? AdminNotes { get; set; }

        public DateTime? PaidAt { get; set; }

        public DateTime? ShippedAt { get; set; }

        public DateTime? DeliveredAt { get; set; }

        public DateTime? CancelledAt { get; set; }

        public DateTime CreatedAt { get; set; } = DateTime.UtcNow;

        public DateTime UpdatedAt { get; set; } = DateTime.UtcNow;

        [ForeignKey("StoreId")]
        public virtual Store? Store { get; set; }

        public virtual ICollection<OrderItem> OrderItems { get; set; } = new List<OrderItem>();

        public virtual ICollection<OrderNote> OrderNotes { get; set; } = new List<OrderNote>();
    }
}
