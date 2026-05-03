using System.ComponentModel.DataAnnotations;
using System.ComponentModel.DataAnnotations.Schema;

namespace ECommercePlatform.Models
{
    public enum CouponType
    {
        Percentage,
        FixedAmount,
        FreeShipping
    }

    public enum DiscountApplication
    {
        OrderTotal,
        SpecificProducts,
        SpecificCategories
    }

    public class Coupon
    {
        [Key]
        public int Id { get; set; }

        [Required]
        public int StoreId { get; set; }

        [Required]
        [MaxLength(50)]
        public string Code { get; set; } = string.Empty;

        [Required]
        [MaxLength(200)]
        public string Name { get; set; } = string.Empty;

        [MaxLength(500)]
        public string? Description { get; set; }

        [Required]
        public CouponType Type { get; set; }

        [Column(TypeName = "decimal(18, 2)")]
        public decimal? DiscountAmount { get; set; }

        [Column(TypeName = "decimal(5, 2)")]
        public decimal? DiscountPercentage { get; set; }

        [Column(TypeName = "decimal(18, 2)")]
        public decimal? MaximumDiscountAmount { get; set; }

        [Required]
        public DiscountApplication AppliesTo { get; set; }

        [MaxLength(4000)]
        public string? ApplicableProductIdsJson { get; set; }

        [MaxLength(4000)]
        public string? ApplicableCategoryIdsJson { get; set; }

        [Column(TypeName = "decimal(18, 2)")]
        public decimal? MinimumOrderAmount { get; set; }

        public int? UsageLimit { get; set; }

        public int UsageCount { get; set; }

        public int? UsageLimitPerCustomer { get; set; }

        public bool IsActive { get; set; } = true;

        public bool AllowWithOtherCoupons { get; set; }

        public DateTime? StartDate { get; set; }

        public DateTime? EndDate { get; set; }

        public DateTime CreatedAt { get; set; } = DateTime.UtcNow;

        public DateTime UpdatedAt { get; set; } = DateTime.UtcNow;

        [ForeignKey("StoreId")]
        public virtual Store? Store { get; set; }

        public bool IsValid()
        {
            if (!IsActive)
                return false;

            if (StartDate.HasValue && StartDate.Value > DateTime.UtcNow)
                return false;

            if (EndDate.HasValue && EndDate.Value < DateTime.UtcNow)
                return false;

            if (UsageLimit.HasValue && UsageCount >= UsageLimit.Value)
                return false;

            return true;
        }

        public decimal CalculateDiscount(decimal subtotal, int totalItems)
        {
            if (!IsValid())
                return 0;

            decimal discount = 0;

            switch (Type)
            {
                case CouponType.Percentage:
                    if (DiscountPercentage.HasValue)
                    {
                        discount = subtotal * (DiscountPercentage.Value / 100);
                        if (MaximumDiscountAmount.HasValue && discount > MaximumDiscountAmount.Value)
                        {
                            discount = MaximumDiscountAmount.Value;
                        }
                    }
                    break;

                case CouponType.FixedAmount:
                    if (DiscountAmount.HasValue)
                    {
                        discount = DiscountAmount.Value;
                        if (discount > subtotal)
                        {
                            discount = subtotal;
                        }
                    }
                    break;

                case CouponType.FreeShipping:
                    break;
            }

            return discount;
        }
    }
}
