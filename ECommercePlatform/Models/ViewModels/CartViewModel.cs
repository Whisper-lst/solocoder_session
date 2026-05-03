namespace ECommercePlatform.Models.ViewModels
{
    public class CartViewModel
    {
        public Cart? Cart { get; set; }
        public List<CartItem> CartItems { get; set; } = new();
    }
}
