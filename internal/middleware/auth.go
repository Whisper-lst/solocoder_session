package middleware

import (
	"net/http"
	"strings"
	"zeus-iam/internal/auth"
	"zeus-iam/internal/authorization"

	"github.com/gin-gonic/gin"
	"github.com/google/uuid"
)

func AuthMiddleware(jwtService *auth.JWTService) gin.HandlerFunc {
	return func(c *gin.Context) {
		authHeader := c.GetHeader("Authorization")
		if authHeader == "" {
			c.JSON(http.StatusUnauthorized, gin.H{"error": "authorization header required"})
			c.Abort()
			return
		}

		parts := strings.Split(authHeader, " ")
		if len(parts) != 2 || strings.ToLower(parts[0]) != "bearer" {
			c.JSON(http.StatusUnauthorized, gin.H{"error": "invalid authorization format"})
			c.Abort()
			return
		}

		tokenString := parts[1]

		claims, err := jwtService.ValidateAccessToken(tokenString)
		if err != nil {
			if err == auth.ErrTokenExpired {
				c.JSON(http.StatusUnauthorized, gin.H{
					"error": "token expired",
					"code":  "token_expired",
				})
			} else {
				c.JSON(http.StatusUnauthorized, gin.H{"error": "invalid token"})
			}
			c.Abort()
			return
		}

		c.Set("user_id", claims.UserID.String())
		c.Set("tenant_id", claims.TenantID.String())
		c.Set("username", claims.Username)
		c.Set("email", claims.Email)
		c.Set("roles", claims.Roles)
		c.Set("is_staff", claims.IsStaff)
		c.Set("is_superuser", claims.IsSuperuser)

		c.Next()
	}
}

func OptionalAuthMiddleware(jwtService *auth.JWTService) gin.HandlerFunc {
	return func(c *gin.Context) {
		authHeader := c.GetHeader("Authorization")
		if authHeader == "" {
			c.Next()
			return
		}

		parts := strings.Split(authHeader, " ")
		if len(parts) != 2 || strings.ToLower(parts[0]) != "bearer" {
			c.Next()
			return
		}

		tokenString := parts[1]

		claims, err := jwtService.ValidateAccessToken(tokenString)
		if err != nil {
			c.Next()
			return
		}

		c.Set("user_id", claims.UserID.String())
		c.Set("tenant_id", claims.TenantID.String())
		c.Set("username", claims.Username)
		c.Set("email", claims.Email)
		c.Set("roles", claims.Roles)
		c.Set("is_staff", claims.IsStaff)
		c.Set("is_superuser", claims.IsSuperuser)

		c.Next()
	}
}

func TenantRequiredMiddleware() gin.HandlerFunc {
	return func(c *gin.Context) {
		tenantID := c.GetString("tenant_id")
		if tenantID == "" {
			tenantHeader := c.GetHeader("X-Tenant-ID")
			if tenantHeader == "" {
				c.JSON(http.StatusBadRequest, gin.H{"error": "tenant_id required"})
				c.Abort()
				return
			}
			c.Set("tenant_id", tenantHeader)
		}
		c.Next()
	}
}

func RequireRole(roles ...string) gin.HandlerFunc {
	return func(c *gin.Context) {
		userRoles, exists := c.Get("roles")
		if !exists {
			c.JSON(http.StatusForbidden, gin.H{"error": "access denied"})
			c.Abort()
			return
		}

		userRolesSlice, ok := userRoles.([]string)
		if !ok {
			c.JSON(http.StatusForbidden, gin.H{"error": "access denied"})
			c.Abort()
			return
		}

		for _, requiredRole := range roles {
			for _, userRole := range userRolesSlice {
				if userRole == requiredRole {
					c.Next()
					return
				}
			}
		}

		c.JSON(http.StatusForbidden, gin.H{"error": "insufficient permissions"})
		c.Abort()
	}
}

type MiddlewareFactory struct {
	authService *auth.JWTService
	authzService *authorization.Service
}

func NewMiddlewareFactory(authService *auth.JWTService, authzService *authorization.Service) *MiddlewareFactory {
	return &MiddlewareFactory{
		authService:  authService,
		authzService: authzService,
	}
}

func (mf *MiddlewareFactory) AuthMiddleware() gin.HandlerFunc {
	return AuthMiddleware(mf.authService)
}

func (mf *MiddlewareFactory) OptionalAuthMiddleware() gin.HandlerFunc {
	return OptionalAuthMiddleware(mf.authService)
}

func (mf *MiddlewareFactory) RequirePermission(resource string, action string) gin.HandlerFunc {
	return func(c *gin.Context) {
		isSuperuser, exists := c.Get("is_superuser")
		if exists {
			if superuser, ok := isSuperuser.(bool); ok && superuser {
				c.Next()
				return
			}
		}

		if mf.authzService == nil {
			c.JSON(http.StatusForbidden, gin.H{"error": "authorization service not available"})
			c.Abort()
			return
		}

		userIDStr := c.GetString("user_id")
		tenantIDStr := c.GetString("tenant_id")

		userID, err := uuid.Parse(userIDStr)
		if err != nil {
			c.JSON(http.StatusForbidden, gin.H{"error": "invalid user context"})
			c.Abort()
			return
		}

		tenantID, err := uuid.Parse(tenantIDStr)
		if err != nil {
			c.JSON(http.StatusForbidden, gin.H{"error": "invalid tenant context"})
			c.Abort()
			return
		}

		allowed, err := mf.authzService.CheckAccess(&authorization.CheckAccessRequest{
			UserID:   userID,
			TenantID: tenantID,
			Resource: resource,
			Action:   action,
		})

		if err != nil {
			c.JSON(http.StatusInternalServerError, gin.H{"error": "permission check failed"})
			c.Abort()
			return
		}

		if !allowed {
			c.JSON(http.StatusForbidden, gin.H{"error": "insufficient permissions"})
			c.Abort()
			return
		}

		c.Next()
	}
}

func RequirePermission(resource string, action string) gin.HandlerFunc {
	return func(c *gin.Context) {
		isSuperuser, exists := c.Get("is_superuser")
		if exists {
			if superuser, ok := isSuperuser.(bool); ok && superuser {
				c.Next()
				return
			}
		}

		c.JSON(http.StatusForbidden, gin.H{
			"error": "insufficient permissions - use MiddlewareFactory.RequirePermission for full permission checking",
		})
		c.Abort()
	}
}

func SuperuserOnly() gin.HandlerFunc {
	return func(c *gin.Context) {
		isSuperuser, exists := c.Get("is_superuser")
		if !exists {
			c.JSON(http.StatusForbidden, gin.H{"error": "superuser access required"})
			c.Abort()
			return
		}

		if superuser, ok := isSuperuser.(bool); !ok || !superuser {
			c.JSON(http.StatusForbidden, gin.H{"error": "superuser access required"})
			c.Abort()
			return
		}

		c.Next()
	}
}

func StaffOnly() gin.HandlerFunc {
	return func(c *gin.Context) {
		isStaff, exists := c.Get("is_staff")
		if !exists {
			c.JSON(http.StatusForbidden, gin.H{"error": "staff access required"})
			c.Abort()
			return
		}

		if staff, ok := isStaff.(bool); !ok || !staff {
			c.JSON(http.StatusForbidden, gin.H{"error": "staff access required"})
			c.Abort()
			return
		}

		c.Next()
	}
}
