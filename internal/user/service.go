package user

import (
	"errors"
	"time"
	"zeus-iam/internal/config"
	"zeus-iam/internal/database"

	"github.com/google/uuid"
	"golang.org/x/crypto/bcrypt"
	"gorm.io/gorm"
)

var (
	ErrUserNotFound      = errors.New("user not found")
	ErrUserAlreadyExists = errors.New("user already exists")
	ErrInvalidPassword   = errors.New("invalid password")
	ErrEmailNotVerified  = errors.New("email not verified")
	ErrUserInactive      = errors.New("user is inactive")
)

type Service struct {
	db     *gorm.DB
	config *config.Config
}

func NewService(db *gorm.DB, cfg *config.Config) *Service {
	return &Service{
		db:     db,
		config: cfg,
	}
}

type CreateUserRequest struct {
	TenantID       uuid.UUID
	OrganizationID *uuid.UUID
	Username       string
	Email          string
	Password       string
	FirstName      string
	LastName       string
	DisplayName    string
	Phone          string
	IsActive       bool
	IsStaff        bool
	IsSuperuser    bool
	Metadata       map[string]interface{}
}

func (s *Service) Create(req *CreateUserRequest) (*database.User, error) {
	var existing database.User
	if err := s.db.Where("username = ? OR email = ?", req.Username, req.Email).First(&existing).Error; err == nil {
		return nil, ErrUserAlreadyExists
	} else if !errors.Is(err, gorm.ErrRecordNotFound) {
		return nil, err
	}

	passwordHash, err := bcrypt.GenerateFromPassword([]byte(req.Password), bcrypt.DefaultCost)
	if err != nil {
		return nil, err
	}

	user := &database.User{
		TenantID:       req.TenantID,
		OrganizationID: req.OrganizationID,
		Username:       req.Username,
		Email:          req.Email,
		PasswordHash:   string(passwordHash),
		FirstName:      req.FirstName,
		LastName:       req.LastName,
		DisplayName:    req.DisplayName,
		Phone:          req.Phone,
		IsActive:       req.IsActive,
		IsStaff:        req.IsStaff,
		IsSuperuser:    req.IsSuperuser,
		Metadata:       req.Metadata,
	}

	if err := s.db.Create(user).Error; err != nil {
		return nil, err
	}

	return user, nil
}

type UpdateUserRequest struct {
	ID             uuid.UUID
	OrganizationID *uuid.UUID
	Email          *string
	Phone          *string
	FirstName      *string
	LastName       *string
	DisplayName    *string
	AvatarURL      *string
	Status         *string
	IsActive       *bool
	IsStaff        *bool
	IsSuperuser    *bool
	Metadata       map[string]interface{}
	Preferences    map[string]interface{}
}

func (s *Service) Update(req *UpdateUserRequest) (*database.User, error) {
	var user database.User
	if err := s.db.First(&user, "id = ?", req.ID).Error; err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return nil, ErrUserNotFound
		}
		return nil, err
	}

	updates := make(map[string]interface{})

	if req.OrganizationID != nil {
		updates["organization_id"] = *req.OrganizationID
	}
	if req.Email != nil {
		updates["email"] = *req.Email
	}
	if req.Phone != nil {
		updates["phone"] = *req.Phone
	}
	if req.FirstName != nil {
		updates["first_name"] = *req.FirstName
	}
	if req.LastName != nil {
		updates["last_name"] = *req.LastName
	}
	if req.DisplayName != nil {
		updates["display_name"] = *req.DisplayName
	}
	if req.AvatarURL != nil {
		updates["avatar_url"] = *req.AvatarURL
	}
	if req.Status != nil {
		updates["status"] = *req.Status
	}
	if req.IsActive != nil {
		updates["is_active"] = *req.IsActive
	}
	if req.IsStaff != nil {
		updates["is_staff"] = *req.IsStaff
	}
	if req.IsSuperuser != nil {
		updates["is_superuser"] = *req.IsSuperuser
	}
	if req.Metadata != nil {
		updates["metadata"] = req.Metadata
	}
	if req.Preferences != nil {
		updates["preferences"] = req.Preferences
	}

	if len(updates) > 0 {
		if err := s.db.Model(&user).Updates(updates).Error; err != nil {
			return nil, err
		}
	}

	return &user, nil
}

func (s *Service) GetByID(id uuid.UUID, tenantID uuid.UUID) (*database.User, error) {
	var user database.User
	if err := s.db.Preload("Roles").Preload("Organization").First(&user, "id = ? AND tenant_id = ?", id, tenantID).Error; err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return nil, ErrUserNotFound
		}
		return nil, err
	}
	return &user, nil
}

func (s *Service) GetByUsername(username string, tenantID uuid.UUID) (*database.User, error) {
	var user database.User
	if err := s.db.Preload("Roles").Preload("Organization").First(&user, "username = ? AND tenant_id = ?", username, tenantID).Error; err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return nil, ErrUserNotFound
		}
		return nil, err
	}
	return &user, nil
}

func (s *Service) GetByEmail(email string, tenantID uuid.UUID) (*database.User, error) {
	var user database.User
	if err := s.db.Preload("Roles").Preload("Organization").First(&user, "email = ? AND tenant_id = ?", email, tenantID).Error; err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return nil, ErrUserNotFound
		}
		return nil, err
	}
	return &user, nil
}

type ListUsersRequest struct {
	TenantID       uuid.UUID
	OrganizationID *uuid.UUID
	Status         *string
	IsActive       *bool
	Search         string
	Page           int
	PageSize       int
}

type ListUsersResponse struct {
	Users      []database.User
	Total      int64
	Page       int
	PageSize   int
	TotalPages int
}

func (s *Service) List(req *ListUsersRequest) (*ListUsersResponse, error) {
	query := s.db.Model(&database.User{}).Where("tenant_id = ?", req.TenantID)

	if req.OrganizationID != nil {
		query = query.Where("organization_id = ?", *req.OrganizationID)
	}
	if req.Status != nil {
		query = query.Where("status = ?", *req.Status)
	}
	if req.IsActive != nil {
		query = query.Where("is_active = ?", *req.IsActive)
	}
	if req.Search != "" {
		searchPattern := "%" + req.Search + "%"
		query = query.Where("username LIKE ? OR email LIKE ? OR first_name LIKE ? OR last_name LIKE ? OR display_name LIKE ?",
			searchPattern, searchPattern, searchPattern, searchPattern, searchPattern)
	}

	var total int64
	if err := query.Count(&total).Error; err != nil {
		return nil, err
	}

	page := req.Page
	if page < 1 {
		page = 1
	}
	pageSize := req.PageSize
	if pageSize < 1 {
		pageSize = 20
	}
	if pageSize > 100 {
		pageSize = 100
	}

	offset := (page - 1) * pageSize

	var users []database.User
	if err := query.Preload("Roles").Preload("Organization").
		Offset(offset).Limit(pageSize).
		Order("created_at DESC").
		Find(&users).Error; err != nil {
		return nil, err
	}

	totalPages := int(total) / pageSize
	if int(total)%pageSize != 0 {
		totalPages++
	}

	return &ListUsersResponse{
		Users:      users,
		Total:      total,
		Page:       page,
		PageSize:   pageSize,
		TotalPages: totalPages,
	}, nil
}

func (s *Service) Delete(id uuid.UUID, tenantID uuid.UUID) error {
	result := s.db.Where("id = ? AND tenant_id = ?", id, tenantID).Delete(&database.User{})
	if result.Error != nil {
		return result.Error
	}
	if result.RowsAffected == 0 {
		return ErrUserNotFound
	}
	return nil
}

func (s *Service) UpdatePassword(userID uuid.UUID, oldPassword, newPassword string) error {
	var user database.User
	if err := s.db.First(&user, "id = ?", userID).Error; err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return ErrUserNotFound
		}
		return err
	}

	if err := bcrypt.CompareHashAndPassword([]byte(user.PasswordHash), []byte(oldPassword)); err != nil {
		return ErrInvalidPassword
	}

	newPasswordHash, err := bcrypt.GenerateFromPassword([]byte(newPassword), bcrypt.DefaultCost)
	if err != nil {
		return err
	}

	return s.db.Model(&user).Update("password_hash", string(newPasswordHash)).Error
}

func (s *Service) ResetPassword(userID uuid.UUID, newPassword string) error {
	var user database.User
	if err := s.db.First(&user, "id = ?", userID).Error; err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return ErrUserNotFound
		}
		return err
	}

	newPasswordHash, err := bcrypt.GenerateFromPassword([]byte(newPassword), bcrypt.DefaultCost)
	if err != nil {
		return err
	}

	return s.db.Model(&user).Update("password_hash", string(newPasswordHash)).Error
}

func (s *Service) ValidateCredentials(username, password string, tenantID uuid.UUID) (*database.User, error) {
	var user database.User
	if err := s.db.Where("(username = ? OR email = ?) AND tenant_id = ?", username, username, tenantID).First(&user).Error; err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return nil, ErrUserNotFound
		}
		return nil, err
	}

	if !user.IsActive {
		return nil, ErrUserInactive
	}

	if err := bcrypt.CompareHashAndPassword([]byte(user.PasswordHash), []byte(password)); err != nil {
		return nil, ErrInvalidPassword
	}

	now := time.Now()
	user.LastLoginAt = &now
	s.db.Save(&user)

	return &user, nil
}

func (s *Service) UpdateLastActive(userID uuid.UUID) error {
	now := time.Now()
	return s.db.Model(&database.User{}).Where("id = ?", userID).Update("last_active_at", now).Error
}

func (s *Service) VerifyEmail(userID uuid.UUID) error {
	return s.db.Model(&database.User{}).Where("id = ?", userID).Updates(map[string]interface{}{
		"email_verified": true,
		"status":         "active",
	}).Error
}

func (s *Service) VerifyPhone(userID uuid.UUID) error {
	return s.db.Model(&database.User{}).Where("id = ?", userID).Update("phone_verified", true).Error
}
