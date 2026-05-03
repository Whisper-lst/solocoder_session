using System.ComponentModel.DataAnnotations;

namespace ECommercePlatform.Models.ViewModels
{
    public class CheckoutViewModel
    {
        public Cart? Cart { get; set; }
        public List<CartItem> CartItems { get; set; } = new();

        [Required]
        [MaxLength(100)]
        public string CustomerName { get; set; } = string.Empty;

        [Required]
        [EmailAddress]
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

        public bool BillingSameAsShipping { get; set; } = true;

        [MaxLength(200)]
        public string? BillingAddressLine1 { get; set; }

        [MaxLength(200)]
        public string? BillingAddressLine2 { get; set; }

        [MaxLength(100)]
        public string? BillingCity { get; set; }

        [MaxLength(100)]
        public string? BillingState { get; set; }

        [MaxLength(20)]
        public string? BillingPostalCode { get; set; }

        [MaxLength(100)]
        public string? BillingCountry { get; set; }
    }
}
