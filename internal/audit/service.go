package audit

import (
	"time"
	"zeus-iam/internal/database"

	"github.com/google/uuid"
	"gorm.io/gorm"
)

type AuditResult string

const (
	AuditResultSuccess AuditResult = "success"
	AuditResultFailure AuditResult = "failure"
	AuditResultDenied  AuditResult = "denied"
)

type Service struct {
	db *gorm.DB
}

func NewService(db *gorm.DB) *Service {
	return &Service{db: db}
}

type LogEntry struct {
	TenantID   uuid.UUID
	UserID     *uuid.UUID
	Action     string
	Resource   string
	ResourceID string
	Result     AuditResult
	Message    string
	IPAddress  string
	UserAgent  string
	RequestID  string
	Metadata   map[string]interface{}
}

func (s *Service) Log(entry LogEntry) error {
	auditLog := &database.AuditLog{
		TenantID:   entry.TenantID,
		UserID:     entry.UserID,
		Action:     entry.Action,
		Resource:   entry.Resource,
		ResourceID: entry.ResourceID,
		Result:     string(entry.Result),
		Message:    entry.Message,
		IPAddress:  entry.IPAddress,
		UserAgent:  entry.UserAgent,
		RequestID:  entry.RequestID,
		Metadata:   entry.Metadata,
	}

	return s.db.Create(auditLog).Error
}

func (s *Service) LogSuccess(entry LogEntry) error {
	entry.Result = AuditResultSuccess
	return s.Log(entry)
}

func (s *Service) LogFailure(entry LogEntry) error {
	entry.Result = AuditResultFailure
	return s.Log(entry)
}

func (s *Service) LogDenied(entry LogEntry) error {
	entry.Result = AuditResultDenied
	return s.Log(entry)
}

type QueryLogsRequest struct {
	TenantID   uuid.UUID
	UserID     *uuid.UUID
	Action     *string
	Resource   *string
	Result     *AuditResult
	StartDate  *time.Time
	EndDate    *time.Time
	RequestID  *string
	Page       int
	PageSize   int
}

type QueryLogsResponse struct {
	Logs       []database.AuditLog
	Total      int64
	Page       int
	PageSize   int
	TotalPages int
}

func (s *Service) Query(req *QueryLogsRequest) (*QueryLogsResponse, error) {
	query := s.db.Model(&database.AuditLog{}).Where("tenant_id = ?", req.TenantID)

	if req.UserID != nil {
		query = query.Where("user_id = ?", *req.UserID)
	}
	if req.Action != nil {
		query = query.Where("action = ?", *req.Action)
	}
	if req.Resource != nil {
		query = query.Where("resource = ?", *req.Resource)
	}
	if req.Result != nil {
		query = query.Where("result = ?", *req.Result)
	}
	if req.RequestID != nil {
		query = query.Where("request_id = ?", *req.RequestID)
	}
	if req.StartDate != nil {
		query = query.Where("created_at >= ?", *req.StartDate)
	}
	if req.EndDate != nil {
		query = query.Where("created_at <= ?", *req.EndDate)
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

	var logs []database.AuditLog
	if err := query.Preload("User").
		Offset(offset).Limit(pageSize).
		Order("created_at DESC").
		Find(&logs).Error; err != nil {
		return nil, err
	}

	totalPages := int(total) / pageSize
	if int(total)%pageSize != 0 {
		totalPages++
	}

	return &QueryLogsResponse{
		Logs:       logs,
		Total:      total,
		Page:       page,
		PageSize:   pageSize,
		TotalPages: totalPages,
	}, nil
}

func (s *Service) GetByRequestID(tenantID uuid.UUID, requestID string) ([]database.AuditLog, error) {
	var logs []database.AuditLog
	if err := s.db.Where("tenant_id = ? AND request_id = ?", tenantID, requestID).
		Order("created_at ASC").
		Find(&logs).Error; err != nil {
		return nil, err
	}
	return logs, nil
}

func (s *Service) GetUserActivity(tenantID uuid.UUID, userID uuid.UUID, limit int) ([]database.AuditLog, error) {
	if limit <= 0 || limit > 100 {
		limit = 50
	}

	var logs []database.AuditLog
	if err := s.db.Where("tenant_id = ? AND user_id = ?", tenantID, userID).
		Order("created_at DESC").
		Limit(limit).
		Find(&logs).Error; err != nil {
		return nil, err
	}
	return logs, nil
}

type GetStatisticsResponse struct {
	TotalLogs      int64
	SuccessCount   int64
	FailureCount   int64
	DeniedCount    int64
	TopActions     []ActionCount
	TopResources   []ResourceCount
}

type ActionCount struct {
	Action string `json:"action"`
	Count  int64  `json:"count"`
}

type ResourceCount struct {
	Resource string `json:"resource"`
	Count    int64  `json:"count"`
}

func (s *Service) GetStatistics(tenantID uuid.UUID, startDate, endDate time.Time) (*GetStatisticsResponse, error) {
	query := s.db.Model(&database.AuditLog{}).
		Where("tenant_id = ? AND created_at >= ? AND created_at <= ?", tenantID, startDate, endDate)

	var total, successCount, failureCount, deniedCount int64

	query.Count(&total)
	query.Where("result = ?", AuditResultSuccess).Count(&successCount)
	query.Where("result = ?", AuditResultFailure).Count(&failureCount)
	query.Where("result = ?", AuditResultDenied).Count(&deniedCount)

	var topActions []ActionCount
	s.db.Model(&database.AuditLog{}).
		Select("action, COUNT(*) as count").
		Where("tenant_id = ? AND created_at >= ? AND created_at <= ?", tenantID, startDate, endDate).
		Group("action").
		Order("count DESC").
		Limit(10).
		Scan(&topActions)

	var topResources []ResourceCount
	s.db.Model(&database.AuditLog{}).
		Select("resource, COUNT(*) as count").
		Where("tenant_id = ? AND created_at >= ? AND created_at <= ?", tenantID, startDate, endDate).
		Group("resource").
		Order("count DESC").
		Limit(10).
		Scan(&topResources)

	return &GetStatisticsResponse{
		TotalLogs:    total,
		SuccessCount: successCount,
		FailureCount: failureCount,
		DeniedCount:  deniedCount,
		TopActions:   topActions,
		TopResources: topResources,
	}, nil
}

func (s *Service) CleanupOldLogs(tenantID uuid.UUID, olderThan time.Time) (int64, error) {
	result := s.db.Where("tenant_id = ? AND created_at < ?", tenantID, olderThan).Delete(&database.AuditLog{})
	return result.RowsAffected, result.Error
}
