package authorization

import (
	"errors"
	"fmt"
	"strings"
	"time"
	"zeus-iam/internal/database"

	"github.com/google/uuid"
	"gorm.io/gorm"
)

var (
	ErrRoleNotFound          = errors.New("role not found")
	ErrRoleAlreadyExists     = errors.New("role already exists")
	ErrPermissionNotFound    = errors.New("permission not found")
	ErrPermissionAlreadyExists = errors.New("permission already exists")
	ErrAccessDenied          = errors.New("access denied")
)

type Service struct {
	db *gorm.DB
}

func NewService(db *gorm.DB) *Service {
	return &Service{db: db}
}

type CreateRoleRequest struct {
	TenantID    uuid.UUID
	Name        string
	DisplayName string
	Description string
	IsSystem    bool
	Metadata    map[string]interface{}
}

func (s *Service) CreateRole(req *CreateRoleRequest) (*database.Role, error) {
	var existing database.Role
	if err := s.db.Where("tenant_id = ? AND name = ?", req.TenantID, req.Name).First(&existing).Error; err == nil {
		return nil, ErrRoleAlreadyExists
	} else if !errors.Is(err, gorm.ErrRecordNotFound) {
		return nil, err
	}

	role := &database.Role{
		TenantID:    req.TenantID,
		Name:        req.Name,
		DisplayName: req.DisplayName,
		Description: req.Description,
		IsSystem:    req.IsSystem,
		IsActive:    true,
		Metadata:    req.Metadata,
	}

	if err := s.db.Create(role).Error; err != nil {
		return nil, err
	}

	return role, nil
}

type UpdateRoleRequest struct {
	ID          uuid.UUID
	DisplayName *string
	Description *string
	Metadata    map[string]interface{}
}

func (s *Service) UpdateRole(req *UpdateRoleRequest) (*database.Role, error) {
	var role database.Role
	if err := s.db.First(&role, "id = ?", req.ID).Error; err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return nil, ErrRoleNotFound
		}
		return nil, err
	}

	updates := make(map[string]interface{})

	if req.DisplayName != nil {
		updates["display_name"] = *req.DisplayName
	}
	if req.Description != nil {
		updates["description"] = *req.Description
	}
	if req.Metadata != nil {
		updates["metadata"] = req.Metadata
	}

	if len(updates) > 0 {
		if err := s.db.Model(&role).Updates(updates).Error; err != nil {
			return nil, err
		}
	}

	return &role, nil
}

func (s *Service) GetRoleByID(id uuid.UUID, tenantID uuid.UUID) (*database.Role, error) {
	var role database.Role
	if err := s.db.Preload("Permissions").First(&role, "id = ? AND tenant_id = ?", id, tenantID).Error; err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return nil, ErrRoleNotFound
		}
		return nil, err
	}
	return &role, nil
}

func (s *Service) GetRoleByName(name string, tenantID uuid.UUID) (*database.Role, error) {
	var role database.Role
	if err := s.db.Preload("Permissions").First(&role, "name = ? AND tenant_id = ?", name, tenantID).Error; err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return nil, ErrRoleNotFound
		}
		return nil, err
	}
	return &role, nil
}

func (s *Service) ListRoles(tenantID uuid.UUID, includeUsers bool) ([]database.Role, error) {
	var roles []database.Role
	query := s.db.Where("tenant_id = ?", tenantID)

	if includeUsers {
		query = query.Preload("Users").Preload("Permissions")
	} else {
		query = query.Preload("Permissions")
	}

	if err := query.Order("created_at DESC").Find(&roles).Error; err != nil {
		return nil, err
	}

	return roles, nil
}

func (s *Service) DeleteRole(id uuid.UUID, tenantID uuid.UUID) error {
	var role database.Role
	if err := s.db.First(&role, "id = ? AND tenant_id = ?", id, tenantID).Error; err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return ErrRoleNotFound
		}
		return err
	}

	if role.IsSystem {
		return errors.New("cannot delete system role")
	}

	return s.db.Transaction(func(tx *gorm.DB) error {
		if err := tx.Model(&role).Association("Permissions").Clear(); err != nil {
			return err
		}
		if err := tx.Model(&role).Association("Users").Clear(); err != nil {
			return err
		}
		return tx.Delete(&role).Error
	})
}

type CreatePermissionRequest struct {
	TenantID    uuid.UUID
	Resource    string
	Action      string
	DisplayName string
	Description string
	IsSystem    bool
	Metadata    map[string]interface{}
}

func (s *Service) CreatePermission(req *CreatePermissionRequest) (*database.Permission, error) {
	var existing database.Permission
	if err := s.db.Where("tenant_id = ? AND resource = ? AND action = ?", req.TenantID, req.Resource, req.Action).First(&existing).Error; err == nil {
		return nil, ErrPermissionAlreadyExists
	} else if !errors.Is(err, gorm.ErrRecordNotFound) {
		return nil, err
	}

	permission := &database.Permission{
		TenantID:    req.TenantID,
		Resource:    req.Resource,
		Action:      req.Action,
		DisplayName: req.DisplayName,
		Description: req.Description,
		IsSystem:    req.IsSystem,
		Metadata:    req.Metadata,
	}

	if err := s.db.Create(permission).Error; err != nil {
		return nil, err
	}

	return permission, nil
}

func (s *Service) GetPermissionByID(id uuid.UUID, tenantID uuid.UUID) (*database.Permission, error) {
	var permission database.Permission
	if err := s.db.First(&permission, "id = ? AND tenant_id = ?", id, tenantID).Error; err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return nil, ErrPermissionNotFound
		}
		return nil, err
	}
	return &permission, nil
}

func (s *Service) ListPermissions(tenantID uuid.UUID) ([]database.Permission, error) {
	var permissions []database.Permission
	if err := s.db.Where("tenant_id = ?", tenantID).
		Order("resource ASC, action ASC").
		Find(&permissions).Error; err != nil {
		return nil, err
	}
	return permissions, nil
}

func (s *Service) AddPermissionToRole(roleID uuid.UUID, permissionID uuid.UUID, tenantID uuid.UUID) error {
	var role database.Role
	if err := s.db.First(&role, "id = ? AND tenant_id = ?", roleID, tenantID).Error; err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return ErrRoleNotFound
		}
		return err
	}

	var permission database.Permission
	if err := s.db.First(&permission, "id = ? AND tenant_id = ?", permissionID, tenantID).Error; err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return ErrPermissionNotFound
		}
		return err
	}

	return s.db.Model(&role).Association("Permissions").Append(&permission)
}

func (s *Service) RemovePermissionFromRole(roleID uuid.UUID, permissionID uuid.UUID, tenantID uuid.UUID) error {
	var role database.Role
	if err := s.db.First(&role, "id = ? AND tenant_id = ?", roleID, tenantID).Error; err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return ErrRoleNotFound
		}
		return err
	}

	var permission database.Permission
	if err := s.db.First(&permission, "id = ? AND tenant_id = ?", permissionID, tenantID).Error; err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return ErrPermissionNotFound
		}
		return err
	}

	return s.db.Model(&role).Association("Permissions").Delete(&permission)
}

func (s *Service) AssignRoleToUser(userID uuid.UUID, roleID uuid.UUID, tenantID uuid.UUID) error {
	var user database.User
	if err := s.db.First(&user, "id = ? AND tenant_id = ?", userID, tenantID).Error; err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return errors.New("user not found")
		}
		return err
	}

	var role database.Role
	if err := s.db.First(&role, "id = ? AND tenant_id = ?", roleID, tenantID).Error; err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return ErrRoleNotFound
		}
		return err
	}

	now := time.Now()
	userRole := database.UserRole{
		UserID:    userID,
		RoleID:    roleID,
		CreatedAt: now,
	}

	var existing database.UserRole
	if err := s.db.Where("user_id = ? AND role_id = ?", userID, roleID).First(&existing).Error; err == nil {
		return nil
	}

	return s.db.Create(&userRole).Error
}

func (s *Service) RemoveRoleFromUser(userID uuid.UUID, roleID uuid.UUID, tenantID uuid.UUID) error {
	result := s.db.Where("user_id = ? AND role_id = ?", userID, roleID).Delete(&database.UserRole{})
	return result.Error
}

func (s *Service) GetUserRoles(userID uuid.UUID, tenantID uuid.UUID) ([]database.Role, error) {
	var user database.User
	if err := s.db.Preload("Roles").Preload("Roles.Permissions").First(&user, "id = ? AND tenant_id = ?", userID, tenantID).Error; err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return nil, errors.New("user not found")
		}
		return nil, err
	}
	return user.Roles, nil
}

func (s *Service) GetUserPermissions(userID uuid.UUID, tenantID uuid.UUID) ([]database.Permission, error) {
	var permissions []database.Permission

	err := s.db.Raw(`
		SELECT DISTINCT p.*
		FROM permissions p
		JOIN role_permissions rp ON p.id = rp.permission_id
		JOIN user_roles ur ON rp.role_id = ur.role_id
		WHERE ur.user_id = ? AND p.tenant_id = ?
	`, userID, tenantID).Scan(&permissions).Error

	if err != nil {
		return nil, err
	}

	return permissions, nil
}

type CheckAccessRequest struct {
	UserID    uuid.UUID
	TenantID  uuid.UUID
	Resource  string
	Action    string
	Context   map[string]interface{}
}

func (s *Service) CheckAccess(req *CheckAccessRequest) (bool, error) {
	var user database.User
	if err := s.db.First(&user, "id = ? AND tenant_id = ?", req.UserID, req.TenantID).Error; err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return false, errors.New("user not found")
		}
		return false, err
	}

	if user.IsSuperuser {
		return true, nil
	}

	permissions, err := s.GetUserPermissions(req.UserID, req.TenantID)
	if err != nil {
		return false, err
	}

	for _, perm := range permissions {
		if s.matchPermission(perm, req.Resource, req.Action) {
			return true, nil
		}
	}

	return false, nil
}

func (s *Service) matchPermission(perm database.Permission, resource string, action string) bool {
	if !s.matchPattern(perm.Action, action) {
		return false
	}

	if !s.matchPattern(perm.Resource, resource) {
		return false
	}

	return true
}

func (s *Service) matchPattern(pattern string, value string) bool {
	if pattern == "*" {
		return true
	}

	if strings.HasSuffix(pattern, ":*") {
		prefix := strings.TrimSuffix(pattern, ":*")
		return strings.HasPrefix(value, prefix+":") || value == prefix
	}

	return pattern == value
}

func (s *Service) InitializeSystemRoles(tenantID uuid.UUID) error {
	systemRoles := []CreateRoleRequest{
		{
			TenantID:    tenantID,
			Name:        "admin",
			DisplayName: "Administrator",
			Description: "Full access to all resources",
			IsSystem:    true,
		},
		{
			TenantID:    tenantID,
			Name:        "editor",
			DisplayName: "Editor",
			Description: "Can read and write resources",
			IsSystem:    true,
		},
		{
			TenantID:    tenantID,
			Name:        "viewer",
			DisplayName: "Viewer",
			Description: "Read-only access",
			IsSystem:    true,
		},
	}

	for _, req := range systemRoles {
		_, err := s.CreateRole(&req)
		if err != nil && err != ErrRoleAlreadyExists {
			return err
		}
	}

	systemPerms := []CreatePermissionRequest{
		{
			TenantID:    tenantID,
			Resource:    "*",
			Action:      "*",
			DisplayName: "Full Access",
			Description: "Access to all resources and actions",
			IsSystem:    true,
		},
		{
			TenantID:    tenantID,
			Resource:    "user",
			Action:      "*",
			DisplayName: "User Management",
			Description: "Full access to user management",
			IsSystem:    true,
		},
		{
			TenantID:    tenantID,
			Resource:    "role",
			Action:      "*",
			DisplayName: "Role Management",
			Description: "Full access to role management",
			IsSystem:    true,
		},
	}

	for _, req := range systemPerms {
		_, err := s.CreatePermission(&req)
		if err != nil && err != ErrPermissionAlreadyExists {
			return err
		}
	}

	adminRole, err := s.GetRoleByName("admin", tenantID)
	if err != nil {
		return err
	}

	allPerm, err := s.GetPermissionByID(uuid.Nil, tenantID)
	if err != nil {
		var allPerms []database.Permission
		allPerms, err = s.ListPermissions(tenantID)
		if err != nil {
			return err
		}
		for _, p := range allPerms {
			if p.Resource == "*" && p.Action == "*" {
				allPerm = &p
				break
			}
		}
	}

	if allPerm != nil {
		err = s.AddPermissionToRole(adminRole.ID, allPerm.ID, tenantID)
		if err != nil {
			fmt.Printf("Warning: failed to add permission to admin role: %v\n", err)
		}
	}

	return nil
}
