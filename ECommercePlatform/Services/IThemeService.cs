using ECommercePlatform.Models;

namespace ECommercePlatform.Services
{
    public interface IThemeService
    {
        Task<Theme?> GetThemeByIdAsync(int themeId);
        Task<Theme?> GetThemeBySystemNameAsync(string systemName);
        Task<IEnumerable<Theme>> GetAllThemesAsync(bool includeInactive = false);
        Task<Theme?> GetDefaultThemeAsync();
        Task<Theme> CreateThemeAsync(Theme theme);
        Task<Theme?> UpdateThemeAsync(Theme theme);
        Task<bool> DeleteThemeAsync(int themeId);
        Task<bool> SetAsDefaultAsync(int themeId);
        Task<bool> ThemeExistsAsync(int themeId);
        Task<Theme?> GetCurrentThemeAsync(HttpContext httpContext);
        Task<string> GenerateDynamicCssAsync(Theme theme);
        Task<Theme?> CloneThemeAsync(int themeId, string newName, string newSystemName);
    }
}
