package tenant

import (
	"errors"
	"time"
	"zeus-iam/internal/authorization"
	"zeus-iam/internal/database"

	"github.com/google/uuid"
	"gorm.io/gorm"
)

var (
	ErrTenantNotFound      = errors.New("tenant not found")
	ErrTenantAlreadyExists = errors.New("tenant already exists")
	ErrOrganizationNotFound = errors.New("organization not found")
)

type Service struct {
	db                  *gorm.DB
	authorizationService *authorization.Service
}

func NewService(db *gorm.DB, authzService *authorization.Service) *Service {
	return &Service{
		db:                  db,
		authorizationService: authzService,
	}
}

type CreateTenantRequest struct {
	Name        string
	DisplayName string
	Description string
	Plan        string
	UsageLimit  int64
	AdminUser   CreateAdminUserRequest
}

type CreateAdminUserRequest struct {
	Username  string
	Email     string
	Password  string
	FirstName string
	LastName  string
}

func (s *Service) CreateTenant(req *CreateTenantRequest) (*database.Tenant, error) {
	var existing database.Tenant
	if err := s.db.Where("name = ?", req.Name).First(&existing).Error; err == nil {
		return nil, ErrTenantAlreadyExists
	} else if !errors.Is(err, gorm.ErrRecordNotFound) {
		return nil, err
	}

	plan := req.Plan
	if plan == "" {
		plan = "free"
	}

	usageLimit := req.UsageLimit
	if usageLimit <= 0 {
		switch plan {
		case "enterprise":
			usageLimit = -1
		case "pro":
			usageLimit = 10000
		default:
			usageLimit = 1000
		}
	}

	tenant := &database.Tenant{
		Name:        req.Name,
		DisplayName: req.DisplayName,
		Description: req.Description,
		IsActive:    true,
		Plan:        plan,
		UsageLimit:  usageLimit,
	}

	err := s.db.Transaction(func(tx *gorm.DB) error {
		if err := tx.Create(tenant).Error; err != nil {
			return err
		}

		if s.authorizationService != nil {
			if err := s.authorizationService.InitializeSystemRoles(tenant.ID); err != nil {
				return err
			}
		}

		defaultOrg := &database.Organization{
			TenantID:    tenant.ID,
			Name:        "Default",
			DisplayName: "Default Organization",
			IsActive:    true,
		}
		if err := tx.Create(defaultOrg).Error; err != nil {
			return err
		}

		return nil
	})

	if err != nil {
		return nil, err
	}

	return tenant, nil
}

type UpdateTenantRequest struct {
	ID          uuid.UUID
	DisplayName *string
	Description *string
	IsActive    *bool
	Plan        *string
	UsageLimit  *int64
}

func (s *Service) UpdateTenant(req *UpdateTenantRequest) (*database.Tenant, error) {
	var tenant database.Tenant
	if err := s.db.First(&tenant, "id = ?", req.ID).Error; err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return nil, ErrTenantNotFound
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
	if req.IsActive != nil {
		updates["is_active"] = *req.IsActive
	}
	if req.Plan != nil {
		updates["plan"] = *req.Plan
	}
	if req.UsageLimit != nil {
		updates["usage_limit"] = *req.UsageLimit
	}

	if len(updates) > 0 {
		if err := s.db.Model(&tenant).Updates(updates).Error; err != nil {
			return nil, err
		}
	}

	return &tenant, nil
}

func (s *Service) GetTenantByID(id uuid.UUID) (*database.Tenant, error) {
	var tenant database.Tenant
	if err := s.db.Preload("Organizations").Preload("Users").First(&tenant, "id = ?", id).Error; err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return nil, ErrTenantNotFound
		}
		return nil, err
	}
	return &tenant, nil
}

func (s *Service) GetTenantByName(name string) (*database.Tenant, error) {
	var tenant database.Tenant
	if err := s.db.Preload("Organizations").First(&tenant, "name = ?", name).Error; err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return nil, ErrTenantNotFound
		}
		return nil, err
	}
	return &tenant, nil
}

func (s *Service) ListTenants() ([]database.Tenant, error) {
	var tenants []database.Tenant
	if err := s.db.Order("created_at DESC").Find(&tenants).Error; err != nil {
		return nil, err
	}
	return tenants, nil
}

func (s *Service) DeleteTenant(id uuid.UUID) error {
	result := s.db.Where("id = ?", id).Delete(&database.Tenant{})
	if result.Error != nil {
		return result.Error
	}
	if result.RowsAffected == 0 {
		return ErrTenantNotFound
	}
	return nil
}

type CreateOrganizationRequest struct {
	TenantID    uuid.UUID
	Name        string
	DisplayName string
	Description string
	ParentID    *uuid.UUID
	Metadata    map[string]interface{}
}

func (s *Service) CreateOrganization(req *CreateOrganizationRequest) (*database.Organization, error) {
	var tenant database.Tenant
	if err := s.db.First(&tenant, "id = ?", req.TenantID).Error; err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return nil, ErrTenantNotFound
		}
		return nil, err
	}

	org := &database.Organization{
		TenantID:    req.TenantID,
		Name:        req.Name,
		DisplayName: req.DisplayName,
		Description: req.Description,
		ParentID:    req.ParentID,
		IsActive:    true,
		Metadata:    req.Metadata,
	}

	if err := s.db.Create(org).Error; err != nil {
		return nil, err
	}

	return org, nil
}

type UpdateOrganizationRequest struct {
	ID          uuid.UUID
	TenantID    uuid.UUID
	Name        *string
	DisplayName *string
	Description *string
	ParentID    *uuid.UUID
	IsActive    *bool
	Metadata    map[string]interface{}
}

func (s *Service) UpdateOrganization(req *UpdateOrganizationRequest) (*database.Organization, error) {
	var org database.Organization
	if err := s.db.First(&org, "id = ? AND tenant_id = ?", req.ID, req.TenantID).Error; err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return nil, ErrOrganizationNotFound
		}
		return nil, err
	}

	updates := make(map[string]interface{})

	if req.Name != nil {
		updates["name"] = *req.Name
	}
	if req.DisplayName != nil {
		updates["display_name"] = *req.DisplayName
	}
	if req.Description != nil {
		updates["description"] = *req.Description
	}
	if req.ParentID != nil {
		updates["parent_id"] = *req.ParentID
	}
	if req.IsActive != nil {
		updates["is_active"] = *req.IsActive
	}
	if req.Metadata != nil {
		updates["metadata"] = req.Metadata
	}

	if len(updates) > 0 {
		if err := s.db.Model(&org).Updates(updates).Error; err != nil {
			return nil, err
		}
	}

	return &org, nil
}

func (s *Service) GetOrganizationByID(id uuid.UUID, tenantID uuid.UUID) (*database.Organization, error) {
	var org database.Organization
	if err := s.db.Preload("Parent").Preload("Children").Preload("Users").
		First(&org, "id = ? AND tenant_id = ?", id, tenantID).Error; err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return nil, ErrOrganizationNotFound
		}
		return nil, err
	}
	return &org, nil
}

func (s *Service) ListOrganizations(tenantID uuid.UUID) ([]database.Organization, error) {
	var orgs []database.Organization
	if err := s.db.Where("tenant_id = ?", tenantID).
		Preload("Parent").Preload("Children").
		Order("created_at DESC").
		Find(&orgs).Error; err != nil {
		return nil, err
	}
	return orgs, nil
}

func (s *Service) DeleteOrganization(id uuid.UUID, tenantID uuid.UUID) error {
	result := s.db.Where("id = ? AND tenant_id = ?", id, tenantID).Delete(&database.Organization{})
	if result.Error != nil {
		return result.Error
	}
	if result.RowsAffected == 0 {
		return ErrOrganizationNotFound
	}
	return nil
}

func (s *Service) GetOrganizationHierarchy(tenantID uuid.UUID) ([]database.Organization, error) {
	var orgs []database.Organization
	if err := s.db.Where("tenant_id = ?", tenantID).
		Preload("Children").
		Order("parent_id NULLS FIRST, created_at ASC").
		Find(&orgs).Error; err != nil {
		return nil, err
	}
	return orgs, nil
}

type GetTenantStatsResponse struct {
	TenantID      uuid.UUID
	UserCount     int64
	OrgCount      int64
	RoleCount     int64
	CreatedAt     time.Time
	Plan          string
	IsActive      bool
}

func (s *Service) GetTenantStats(tenantID uuid.UUID) (*GetTenantStatsResponse, error) {
	var tenant database.Tenant
	if err := s.db.First(&tenant, "id = ?", tenantID).Error; err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return nil, ErrTenantNotFound
		}
		return nil, err
	}

	var userCount, orgCount, roleCount int64

	s.db.Model(&database.User{}).Where("tenant_id = ?", tenantID).Count(&userCount)
	s.db.Model(&database.Organization{}).Where("tenant_id = ?", tenantID).Count(&orgCount)
	s.db.Model(&database.Role{}).Where("tenant_id = ?", tenantID).Count(&roleCount)

	return &GetTenantStatsResponse{
		TenantID:  tenant.ID,
		UserCount: userCount,
		OrgCount:  orgCount,
		RoleCount: roleCount,
		CreatedAt: tenant.CreatedAt,
		Plan:      tenant.Plan,
		IsActive:  tenant.IsActive,
	}, nil
}
