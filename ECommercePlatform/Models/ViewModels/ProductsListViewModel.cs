namespace ECommercePlatform.Models.ViewModels
{
    public class ProductsListViewModel
    {
        public List<Product> Products { get; set; } = new();
        public int TotalCount { get; set; }
    }
}
