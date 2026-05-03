using Microsoft.AspNetCore.Identity;
using System.ComponentModel.DataAnnotations;

namespace ECommercePlatform.Models
{
    public class ApplicationUser : IdentityUser
    {
        [MaxLength(50)]
        public string? FirstName { get; set; }

        [MaxLength(50)]
        public string? LastName { get; set; }

        [MaxLength(200)]
        public string? AddressLine1 { get; set; }

        [MaxLength(200)]
        public string? AddressLine2 { get; set; }

        [MaxLength(100)]
        public string? City { get; set; }

        [MaxLength(100)]
        public string? State { get; set; }

        [MaxLength(20)]
        public string? PostalCode { get; set; }

        [MaxLength(100)]
        public string? Country { get; set; }

        public DateTime CreatedAt { get; set; } = DateTime.UtcNow;

        public DateTime UpdatedAt { get; set; } = DateTime.UtcNow;

        [MaxLength(100)]
        public string? DisplayName
        {
            get
            {
                if (!string.IsNullOrEmpty(FirstName) && !string.IsNullOrEmpty(LastName))
                    return $"{FirstName} {LastName}";

                if (!string.IsNullOrEmpty(FirstName))
                    return FirstName;

                if (!string.IsNullOrEmpty(LastName))
                    return LastName;

                return UserName;
            }
        }

        [MaxLength(200)]
        public string? FullAddress
        {
            get
            {
                var parts = new List<string>();

                if (!string.IsNullOrEmpty(AddressLine1))
                    parts.Add(AddressLine1);

                if (!string.IsNullOrEmpty(AddressLine2))
                    parts.Add(AddressLine2);

                var cityPart = new List<string>();
                if (!string.IsNullOrEmpty(City))
                    cityPart.Add(City);
                if (!string.IsNullOrEmpty(State))
                    cityPart.Add(State);
                if (!string.IsNullOrEmpty(PostalCode))
                    cityPart.Add(PostalCode);

                if (cityPart.Any())
                    parts.Add(string.Join(", ", cityPart));

                if (!string.IsNullOrEmpty(Country))
                    parts.Add(Country);

                return parts.Any() ? string.Join(", ", parts) : null;
            }
        }
    }
}
