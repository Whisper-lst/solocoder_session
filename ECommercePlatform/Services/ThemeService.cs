using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Caching.Memory;
using ECommercePlatform.Data.Repositories;
using ECommercePlatform.Models;
using System.Text;

namespace ECommercePlatform.Services
{
    public class ThemeService : IThemeService
    {
        private readonly IUnitOfWork _unitOfWork;
        private readonly IStoreService _storeService;
        private readonly IMemoryCache _cache;
        private readonly TimeSpan _cacheDuration = TimeSpan.FromMinutes(60);

        public ThemeService(IUnitOfWork unitOfWork, IStoreService storeService, IMemoryCache cache)
        {
            _unitOfWork = unitOfWork;
            _storeService = storeService;
            _cache = cache;
        }

        public async Task<Theme?> GetThemeByIdAsync(int themeId)
        {
            var cacheKey = $"Theme_{themeId}";
            if (_cache.TryGetValue(cacheKey, out Theme? cachedTheme))
            {
                return cachedTheme;
            }

            var theme = await _unitOfWork.Themes.GetByIdAsync(themeId);
            if (theme != null)
            {
                _cache.Set(cacheKey, theme, _cacheDuration);
            }

            return theme;
        }

        public async Task<Theme?> GetThemeBySystemNameAsync(string systemName)
        {
            var cacheKey = $"Theme_System_{systemName}";
            if (_cache.TryGetValue(cacheKey, out Theme? cachedTheme))
            {
                return cachedTheme;
            }

            var theme = await _unitOfWork.Themes.FirstOrDefaultAsync(t => t.SystemName == systemName);
            if (theme != null)
            {
                _cache.Set(cacheKey, theme, _cacheDuration);
            }

            return theme;
        }

        public async Task<IEnumerable<Theme>> GetAllThemesAsync(bool includeInactive = false)
        {
            var cacheKey = includeInactive ? "AllThemes" : "AllActiveThemes";
            if (_cache.TryGetValue(cacheKey, out IEnumerable<Theme>? cachedThemes))
            {
                return cachedThemes;
            }

            var themes = includeInactive
                ? await _unitOfWork.Themes.GetAllAsync()
                : await _unitOfWork.Themes.FindAsync(t => t.IsActive);

            var sortedThemes = themes.OrderBy(t => t.DisplayOrder).ThenBy(t => t.Name).ToList();
            _cache.Set(cacheKey, sortedThemes, _cacheDuration);

            return sortedThemes;
        }

        public async Task<Theme?> GetDefaultThemeAsync()
        {
            var cacheKey = "DefaultTheme";
            if (_cache.TryGetValue(cacheKey, out Theme? cachedTheme))
            {
                return cachedTheme;
            }

            var theme = await _unitOfWork.Themes.FirstOrDefaultAsync(t => t.IsDefault && t.IsActive);
            if (theme == null)
            {
                theme = await _unitOfWork.Themes.FirstOrDefaultAsync(t => t.IsActive);
            }

            if (theme != null)
            {
                _cache.Set(cacheKey, theme, _cacheDuration);
            }

            return theme;
        }

        public async Task<Theme> CreateThemeAsync(Theme theme)
        {
            if (theme == null)
                throw new ArgumentNullException(nameof(theme));

            theme.CreatedAt = DateTime.UtcNow;
            theme.UpdatedAt = DateTime.UtcNow;

            if (string.IsNullOrWhiteSpace(theme.SystemName))
            {
                theme.SystemName = GenerateSystemName(theme.Name);
            }

            var systemNameExists = await _unitOfWork.Themes.AnyAsync(t => t.SystemName == theme.SystemName);
            if (systemNameExists)
            {
                theme.SystemName = $"{theme.SystemName}_{DateTime.UtcNow.Ticks}";
            }

            await _unitOfWork.Themes.AddAsync(theme);
            await _unitOfWork.SaveChangesAsync();

            ClearThemeCache();

            return theme;
        }

        public async Task<Theme?> UpdateThemeAsync(Theme theme)
        {
            if (theme == null)
                throw new ArgumentNullException(nameof(theme));

            var existingTheme = await _unitOfWork.Themes.GetByIdAsync(theme.Id);
            if (existingTheme == null)
                return null;

            existingTheme.Name = theme.Name;
            existingTheme.Description = theme.Description;
            existingTheme.PreviewImageUrl = theme.PreviewImageUrl;
            existingTheme.DefaultCssClass = theme.DefaultCssClass;
            existingTheme.PrimaryColor = theme.PrimaryColor;
            existingTheme.SecondaryColor = theme.SecondaryColor;
            existingTheme.SuccessColor = theme.SuccessColor;
            existingTheme.DangerColor = theme.DangerColor;
            existingTheme.WarningColor = theme.WarningColor;
            existingTheme.InfoColor = theme.InfoColor;
            existingTheme.LightColor = theme.LightColor;
            existingTheme.DarkColor = theme.DarkColor;
            existingTheme.BodyBgColor = theme.BodyBgColor;
            existingTheme.BodyTextColor = theme.BodyTextColor;
            existingTheme.LinkColor = theme.LinkColor;
            existingTheme.HeaderBgColor = theme.HeaderBgColor;
            existingTheme.FooterBgColor = theme.FooterBgColor;
            existingTheme.SidebarBgColor = theme.SidebarBgColor;
            existingTheme.CustomCss = theme.CustomCss;
            existingTheme.CustomJavaScript = theme.CustomJavaScript;
            existingTheme.GoogleFontsUrl = theme.GoogleFontsUrl;
            existingTheme.FontFamily = theme.FontFamily;
            existingTheme.HeaderFontSize = theme.HeaderFontSize;
            existingTheme.BodyFontSize = theme.BodyFontSize;
            existingTheme.IsActive = theme.IsActive;
            existingTheme.DisplayOrder = theme.DisplayOrder;
            existingTheme.UpdatedAt = DateTime.UtcNow;

            _unitOfWork.Themes.Update(existingTheme);
            await _unitOfWork.SaveChangesAsync();

            ClearThemeCache();

            return existingTheme;
        }

        public async Task<bool> DeleteThemeAsync(int themeId)
        {
            var theme = await _unitOfWork.Themes.GetByIdAsync(themeId);
            if (theme == null)
                return false;

            if (theme.IsDefault)
                throw new InvalidOperationException("Cannot delete the default theme.");

            var storesUsingTheme = await _unitOfWork.Stores.AnyAsync(s => s.ThemeId == themeId);
            if (storesUsingTheme)
                throw new InvalidOperationException("Cannot delete theme that is being used by stores.");

            _unitOfWork.Themes.Delete(theme);
            await _unitOfWork.SaveChangesAsync();

            ClearThemeCache();

            return true;
        }

        public async Task<bool> SetAsDefaultAsync(int themeId)
        {
            var theme = await _unitOfWork.Themes.GetByIdAsync(themeId);
            if (theme == null || !theme.IsActive)
                return false;

            var currentDefault = await _unitOfWork.Themes.FirstOrDefaultAsync(t => t.IsDefault);
            if (currentDefault != null && currentDefault.Id != themeId)
            {
                currentDefault.IsDefault = false;
                currentDefault.UpdatedAt = DateTime.UtcNow;
                _unitOfWork.Themes.Update(currentDefault);
            }

            theme.IsDefault = true;
            theme.UpdatedAt = DateTime.UtcNow;
            _unitOfWork.Themes.Update(theme);

            await _unitOfWork.SaveChangesAsync();

            ClearThemeCache();

            return true;
        }

        public async Task<bool> ThemeExistsAsync(int themeId)
        {
            return await _unitOfWork.Themes.AnyAsync(t => t.Id == themeId);
        }

        public async Task<Theme?> GetCurrentThemeAsync(HttpContext httpContext)
        {
            var store = await _storeService.GetCurrentStoreAsync(httpContext);
            if (store?.ThemeId.HasValue == true)
            {
                var storeTheme = await GetThemeByIdAsync(store.ThemeId.Value);
                if (storeTheme != null && storeTheme.IsActive)
                {
                    return storeTheme;
                }
            }

            return await GetDefaultThemeAsync();
        }

        public async Task<string> GenerateDynamicCssAsync(Theme theme)
        {
            if (theme == null)
                return string.Empty;

            var sb = new StringBuilder();

            sb.AppendLine(":root {");
            sb.AppendLine($"    --primary: {theme.PrimaryColor ?? "#007bff"};");
            sb.AppendLine($"    --secondary: {theme.SecondaryColor ?? "#6c757d"};");
            sb.AppendLine($"    --success: {theme.SuccessColor ?? "#28a745"};");
            sb.AppendLine($"    --danger: {theme.DangerColor ?? "#dc3545"};");
            sb.AppendLine($"    --warning: {theme.WarningColor ?? "#ffc107"};");
            sb.AppendLine($"    --info: {theme.InfoColor ?? "#17a2b8"};");
            sb.AppendLine($"    --light: {theme.LightColor ?? "#f8f9fa"};");
            sb.AppendLine($"    --dark: {theme.DarkColor ?? "#343a40"};");
            sb.AppendLine($"    --body-bg: {theme.BodyBgColor ?? "#ffffff"};");
            sb.AppendLine($"    --body-color: {theme.BodyTextColor ?? "#212529"};");
            sb.AppendLine($"    --link-color: {theme.LinkColor ?? "#007bff"};");
            sb.AppendLine($"    --header-bg: {theme.HeaderBgColor ?? "#ffffff"};");
            sb.AppendLine($"    --footer-bg: {theme.FooterBgColor ?? "#343a40"};");
            sb.AppendLine($"    --sidebar-bg: {theme.SidebarBgColor ?? "#f8f9fa"};");

            if (theme.HeaderFontSize.HasValue)
                sb.AppendLine($"    --header-font-size: {theme.HeaderFontSize.Value}px;");
            if (theme.BodyFontSize.HasValue)
                sb.AppendLine($"    --body-font-size: {theme.BodyFontSize.Value}px;");
            if (!string.IsNullOrEmpty(theme.FontFamily))
                sb.AppendLine($"    --font-family: {theme.FontFamily};");

            sb.AppendLine("}");
            sb.AppendLine();

            if (!string.IsNullOrEmpty(theme.CustomCss))
            {
                sb.AppendLine("/* Custom CSS */");
                sb.AppendLine(theme.CustomCss);
            }

            return await Task.FromResult(sb.ToString());
        }

        public async Task<Theme?> CloneThemeAsync(int themeId, string newName, string newSystemName)
        {
            var sourceTheme = await _unitOfWork.Themes.GetByIdAsync(themeId);
            if (sourceTheme == null)
                return null;

            var newTheme = new Theme
            {
                Name = newName,
                SystemName = newSystemName,
                Description = sourceTheme.Description,
                Version = sourceTheme.Version,
                Author = sourceTheme.Author,
                PreviewImageUrl = sourceTheme.PreviewImageUrl,
                DefaultCssClass = sourceTheme.DefaultCssClass,
                PrimaryColor = sourceTheme.PrimaryColor,
                SecondaryColor = sourceTheme.SecondaryColor,
                SuccessColor = sourceTheme.SuccessColor,
                DangerColor = sourceTheme.DangerColor,
                WarningColor = sourceTheme.WarningColor,
                InfoColor = sourceTheme.InfoColor,
                LightColor = sourceTheme.LightColor,
                DarkColor = sourceTheme.DarkColor,
                BodyBgColor = sourceTheme.BodyBgColor,
                BodyTextColor = sourceTheme.BodyTextColor,
                LinkColor = sourceTheme.LinkColor,
                HeaderBgColor = sourceTheme.HeaderBgColor,
                FooterBgColor = sourceTheme.FooterBgColor,
                SidebarBgColor = sourceTheme.SidebarBgColor,
                CustomCss = sourceTheme.CustomCss,
                CustomJavaScript = sourceTheme.CustomJavaScript,
                GoogleFontsUrl = sourceTheme.GoogleFontsUrl,
                FontFamily = sourceTheme.FontFamily,
                HeaderFontSize = sourceTheme.HeaderFontSize,
                BodyFontSize = sourceTheme.BodyFontSize,
                IsActive = false,
                IsDefault = false,
                DisplayOrder = sourceTheme.DisplayOrder,
                CreatedAt = DateTime.UtcNow,
                UpdatedAt = DateTime.UtcNow
            };

            await _unitOfWork.Themes.AddAsync(newTheme);
            await _unitOfWork.SaveChangesAsync();

            ClearThemeCache();

            return newTheme;
        }

        private void ClearThemeCache()
        {
            _cache.Remove("AllThemes");
            _cache.Remove("AllActiveThemes");
            _cache.Remove("DefaultTheme");
        }

        private static string GenerateSystemName(string input)
        {
            if (string.IsNullOrWhiteSpace(input))
                return string.Empty;

            return input
                .ToLowerInvariant()
                .Replace(" ", "_")
                .Replace("-", "_")
                .Replace("__", "_")
                .Trim('_');
        }
    }
}
