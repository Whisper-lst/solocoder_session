package database

import (
	"time"

	"github.com/google/uuid"
	"gorm.io/gorm"
)

type BaseModel struct {
	ID        uuid.UUID      `gorm:"type:uuid;primary_key;default:gen_random_uuid()" json:"id"`
	CreatedAt time.Time      `json:"created_at"`
	UpdatedAt time.Time      `json:"updated_at"`
	DeletedAt gorm.DeletedAt `gorm:"index" json:"deleted_at,omitempty"`
}

type Tenant struct {
	BaseModel
	Name          string    `gorm:"uniqueIndex;not null" json:"name"`
	DisplayName   string    `json:"display_name"`
	Description   string    `json:"description"`
	IsActive      bool      `gorm:"default:true" json:"is_active"`
	Plan          string    `gorm:"default:free" json:"plan"`
	UsageLimit    int64     `gorm:"default:1000" json:"usage_limit"`
	Organizations []Organization `gorm:"foreignKey:TenantID" json:"organizations,omitempty"`
	Users         []User         `gorm:"foreignKey:TenantID" json:"users,omitempty"`
}

type Organization struct {
	BaseModel
	TenantID     uuid.UUID `gorm:"type:uuid;not null;index" json:"tenant_id"`
	Name         string    `gorm:"not null" json:"name"`
	DisplayName  string    `json:"display_name"`
	Description  string    `json:"description"`
	ParentID     *uuid.UUID `gorm:"type:uuid" json:"parent_id,omitempty"`
	IsActive     bool      `gorm:"default:true" json:"is_active"`
	Metadata     map[string]interface{} `gorm:"type:jsonb" json:"metadata,omitempty"`
	Tenant       Tenant    `gorm:"foreignKey:TenantID" json:"tenant,omitempty"`
	Parent       *Organization `gorm:"foreignKey:ParentID" json:"parent,omitempty"`
	Children     []Organization `gorm:"foreignKey:ParentID" json:"children,omitempty"`
	Users        []User         `gorm:"foreignKey:OrganizationID" json:"users,omitempty"`
}

type User struct {
	BaseModel
	TenantID         uuid.UUID  `gorm:"type:uuid;not null;index" json:"tenant_id"`
	OrganizationID   *uuid.UUID `gorm:"type:uuid;index" json:"organization_id,omitempty"`
	Username         string     `gorm:"uniqueIndex;not null" json:"username"`
	Email            string     `gorm:"uniqueIndex;not null" json:"email"`
	EmailVerified    bool       `gorm:"default:false" json:"email_verified"`
	Phone            string     `json:"phone"`
	PhoneVerified    bool       `gorm:"default:false" json:"phone_verified"`
	PasswordHash     string     `json:"-"`
	FirstName        string     `json:"first_name"`
	LastName         string     `json:"last_name"`
	DisplayName      string     `json:"display_name"`
	AvatarURL        string     `json:"avatar_url"`
	Status           string     `gorm:"default:active" json:"status"`
	LastLoginAt      *time.Time `json:"last_login_at,omitempty"`
	LastActiveAt     *time.Time `json:"last_active_at,omitempty"`
	IsActive         bool       `gorm:"default:true" json:"is_active"`
	IsStaff          bool       `gorm:"default:false" json:"is_staff"`
	IsSuperuser      bool       `gorm:"default:false" json:"is_superuser"`
	Metadata         map[string]interface{} `gorm:"type:jsonb" json:"metadata,omitempty"`
	Preferences      map[string]interface{} `gorm:"type:jsonb" json:"preferences,omitempty"`
	Tenant           Tenant           `gorm:"foreignKey:TenantID" json:"tenant,omitempty"`
	Organization     *Organization    `gorm:"foreignKey:OrganizationID" json:"organization,omitempty"`
	Roles            []Role           `gorm:"many2many:user_roles" json:"roles,omitempty"`
	MFADevices       []MFADevice      `gorm:"foreignKey:UserID" json:"mfa_devices,omitempty"`
	RefreshTokens    []RefreshToken   `gorm:"foreignKey:UserID" json:"refresh_tokens,omitempty"`
	AuditLogs        []AuditLog       `gorm:"foreignKey:UserID" json:"audit_logs,omitempty"`
}

type Role struct {
	BaseModel
	TenantID       uuid.UUID `gorm:"type:uuid;not null;index" json:"tenant_id"`
	Name           string    `gorm:"not null" json:"name"`
	DisplayName    string    `json:"display_name"`
	Description    string    `json:"description"`
	IsSystem       bool      `gorm:"default:false" json:"is_system"`
	IsActive       bool      `gorm:"default:true" json:"is_active"`
	Metadata       map[string]interface{} `gorm:"type:jsonb" json:"metadata,omitempty"`
	Tenant         Tenant     `gorm:"foreignKey:TenantID" json:"tenant,omitempty"`
	Users          []User     `gorm:"many2many:user_roles" json:"users,omitempty"`
	Permissions    []Permission `gorm:"many2many:role_permissions" json:"permissions,omitempty"`
}

type Permission struct {
	BaseModel
	TenantID      uuid.UUID `gorm:"type:uuid;not null;index" json:"tenant_id"`
	Resource      string    `gorm:"not null" json:"resource"`
	Action        string    `gorm:"not null" json:"action"`
	DisplayName   string    `json:"display_name"`
	Description   string    `json:"description"`
	IsSystem      bool      `gorm:"default:false" json:"is_system"`
	Metadata      map[string]interface{} `gorm:"type:jsonb" json:"metadata,omitempty"`
	Tenant        Tenant     `gorm:"foreignKey:TenantID" json:"tenant,omitempty"`
	Roles         []Role     `gorm:"many2many:role_permissions" json:"roles,omitempty"`
}

type UserRole struct {
	UserID    uuid.UUID `gorm:"type:uuid;primaryKey" json:"user_id"`
	RoleID    uuid.UUID `gorm:"type:uuid;primaryKey" json:"role_id"`
	CreatedAt time.Time `json:"created_at"`
}

type RolePermission struct {
	RoleID       uuid.UUID `gorm:"type:uuid;primaryKey" json:"role_id"`
	PermissionID uuid.UUID `gorm:"type:uuid;primaryKey" json:"permission_id"`
	CreatedAt    time.Time `json:"created_at"`
}

type MFADevice struct {
	BaseModel
	UserID        uuid.UUID `gorm:"type:uuid;not null;index" json:"user_id"`
	Type          string    `gorm:"not null" json:"type"`
	Name          string    `json:"name"`
	Secret        string    `json:"-"`
	LastUsedAt    *time.Time `json:"last_used_at,omitempty"`
	IsVerified    bool      `gorm:"default:false" json:"is_verified"`
	IsPrimary     bool      `gorm:"default:false" json:"is_primary"`
	Metadata      map[string]interface{} `gorm:"type:jsonb" json:"metadata,omitempty"`
	User          User      `gorm:"foreignKey:UserID" json:"user,omitempty"`
}

type RefreshToken struct {
	BaseModel
	UserID       uuid.UUID `gorm:"type:uuid;not null;index" json:"user_id"`
	TokenHash    string    `gorm:"uniqueIndex;not null" json:"-"`
	ClientID     string    `json:"client_id"`
	Scope        string    `json:"scope"`
	ExpiresAt    time.Time `gorm:"not null" json:"expires_at"`
	LastUsedAt   *time.Time `json:"last_used_at,omitempty"`
	IsRevoked    bool      `gorm:"default:false;index" json:"is_revoked"`
	IPAddress    string    `json:"ip_address"`
	UserAgent    string    `json:"user_agent"`
	User         User      `gorm:"foreignKey:UserID" json:"user,omitempty"`
}

type AuditLog struct {
	BaseModel
	TenantID     uuid.UUID `gorm:"type:uuid;not null;index" json:"tenant_id"`
	UserID       *uuid.UUID `gorm:"type:uuid;index" json:"user_id,omitempty"`
	Action       string    `gorm:"not null;index" json:"action"`
	Resource     string    `gorm:"not null" json:"resource"`
	ResourceID   string    `json:"resource_id"`
	Result       string    `gorm:"not null" json:"result"`
	Message      string    `json:"message"`
	IPAddress    string    `json:"ip_address"`
	UserAgent    string    `json:"user_agent"`
	RequestID    string    `gorm:"index" json:"request_id"`
	Metadata     map[string]interface{} `gorm:"type:jsonb" json:"metadata,omitempty"`
	Tenant       Tenant    `gorm:"foreignKey:TenantID" json:"tenant,omitempty"`
	User         *User     `gorm:"foreignKey:UserID" json:"user,omitempty"`
}

type UsageRecord struct {
	BaseModel
	TenantID    uuid.UUID `gorm:"type:uuid;not null;index" json:"tenant_id"`
	UserID      *uuid.UUID `gorm:"type:uuid;index" json:"user_id,omitempty"`
	Action      string    `gorm:"not null;index" json:"action"`
	Resource    string    `gorm:"not null" json:"resource"`
	Count       int64     `gorm:"default:1" json:"count"`
	RecordedAt  time.Time `gorm:"not null;index" json:"recorded_at"`
	Metadata    map[string]interface{} `gorm:"type:jsonb" json:"metadata,omitempty"`
}
