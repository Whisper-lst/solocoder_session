using System.ComponentModel.DataAnnotations;

namespace ECommercePlatform.Models
{
    public class Tag
    {
        [Key]
        public int Id { get; set; }

        [Required]
        [MaxLength(100)]
        public string Name { get; set; } = string.Empty;

        [Required]
        [MaxLength(200)]
        public string Slug { get; set; } = string.Empty;

        public DateTime CreatedAt { get; set; } = DateTime.UtcNow;

        public virtual ICollection<ProductTag> ProductTags { get; set; } = new List<ProductTag>();
    }
}
