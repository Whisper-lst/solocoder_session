package usage

import (
	"errors"
	"time"
	"zeus-iam/internal/database"

	"github.com/google/uuid"
	"gorm.io/gorm"
)

var (
	ErrUsageLimitExceeded = errors.New("usage limit exceeded")
)

type Service struct {
	db *gorm.DB
}

func NewService(db *gorm.DB) *Service {
	return &Service{db: db}
}

type RecordUsageRequest struct {
	TenantID uuid.UUID
	UserID   *uuid.UUID
	Action   string
	Resource string
	Count    int64
	Metadata map[string]interface{}
}

func (s *Service) Record(req *RecordUsageRequest) error {
	if req.Count <= 0 {
		req.Count = 1
	}

	record := &database.UsageRecord{
		TenantID:   req.TenantID,
		UserID:     req.UserID,
		Action:     req.Action,
		Resource:   req.Resource,
		Count:      req.Count,
		RecordedAt: time.Now(),
		Metadata:   req.Metadata,
	}

	return s.db.Create(record).Error
}

func (s *Service) RecordWithLimitCheck(req *RecordUsageRequest, tenant database.Tenant) error {
	if tenant.UsageLimit <= 0 {
		return s.Record(req)
	}

	currentUsage, err := s.GetTenantUsage(tenant.ID, time.Now().AddDate(0, 0, -30), time.Now())
	if err != nil {
		return err
	}

	if currentUsage+req.Count > tenant.UsageLimit {
		return ErrUsageLimitExceeded
	}

	return s.Record(req)
}

func (s *Service) GetTenantUsage(tenantID uuid.UUID, startDate, endDate time.Time) (int64, error) {
	var total int64

	err := s.db.Model(&database.UsageRecord{}).
		Select("COALESCE(SUM(count), 0)").
		Where("tenant_id = ? AND recorded_at >= ? AND recorded_at <= ?", tenantID, startDate, endDate).
		Scan(&total).Error

	return total, err
}

func (s *Service) GetUserUsage(tenantID uuid.UUID, userID uuid.UUID, startDate, endDate time.Time) (int64, error) {
	var total int64

	err := s.db.Model(&database.UsageRecord{}).
		Select("COALESCE(SUM(count), 0)").
		Where("tenant_id = ? AND user_id = ? AND recorded_at >= ? AND recorded_at <= ?", tenantID, userID, startDate, endDate).
		Scan(&total).Error

	return total, err
}

type ResourceUsage struct {
	Resource string `json:"resource"`
	Count    int64  `json:"count"`
}

func (s *Service) GetUsageByResource(tenantID uuid.UUID, startDate, endDate time.Time) ([]ResourceUsage, error) {
	var usage []ResourceUsage

	err := s.db.Model(&database.UsageRecord{}).
		Select("resource, SUM(count) as count").
		Where("tenant_id = ? AND recorded_at >= ? AND recorded_at <= ?", tenantID, startDate, endDate).
		Group("resource").
		Order("count DESC").
		Scan(&usage).Error

	return usage, err
}

type ActionUsage struct {
	Action string `json:"action"`
	Count  int64  `json:"count"`
}

func (s *Service) GetUsageByAction(tenantID uuid.UUID, startDate, endDate time.Time) ([]ActionUsage, error) {
	var usage []ActionUsage

	err := s.db.Model(&database.UsageRecord{}).
		Select("action, SUM(count) as count").
		Where("tenant_id = ? AND recorded_at >= ? AND recorded_at <= ?", tenantID, startDate, endDate).
		Group("action").
		Order("count DESC").
		Scan(&usage).Error

	return usage, err
}

type DailyUsage struct {
	Date  string `json:"date"`
	Count int64  `json:"count"`
}

func (s *Service) GetDailyUsage(tenantID uuid.UUID, startDate, endDate time.Time) ([]DailyUsage, error) {
	var usage []DailyUsage

	err := s.db.Model(&database.UsageRecord{}).
		Select("DATE(recorded_at) as date, SUM(count) as count").
		Where("tenant_id = ? AND recorded_at >= ? AND recorded_at <= ?", tenantID, startDate, endDate).
		Group("DATE(recorded_at)").
		Order("date ASC").
		Scan(&usage).Error

	return usage, err
}

type UsageReport struct {
	TenantID        uuid.UUID
	PeriodStart     time.Time
	PeriodEnd       time.Time
	TotalUsage      int64
	Limit           int64
	PercentageUsed  float64
	ByResource      []ResourceUsage
	ByAction        []ActionUsage
	DailyBreakdown  []DailyUsage
}

func (s *Service) GenerateReport(tenantID uuid.UUID, tenantUsageLimit int64, startDate, endDate time.Time) (*UsageReport, error) {
	totalUsage, err := s.GetTenantUsage(tenantID, startDate, endDate)
	if err != nil {
		return nil, err
	}

	byResource, err := s.GetUsageByResource(tenantID, startDate, endDate)
	if err != nil {
		return nil, err
	}

	byAction, err := s.GetUsageByAction(tenantID, startDate, endDate)
	if err != nil {
		return nil, err
	}

	daily, err := s.GetDailyUsage(tenantID, startDate, endDate)
	if err != nil {
		return nil, err
	}

	percentageUsed := 0.0
	if tenantUsageLimit > 0 {
		percentageUsed = (float64(totalUsage) / float64(tenantUsageLimit)) * 100
	}

	return &UsageReport{
		TenantID:       tenantID,
		PeriodStart:    startDate,
		PeriodEnd:      endDate,
		TotalUsage:     totalUsage,
		Limit:          tenantUsageLimit,
		PercentageUsed: percentageUsed,
		ByResource:     byResource,
		ByAction:       byAction,
		DailyBreakdown: daily,
	}, nil
}

func (s *Service) CleanupOldRecords(tenantID uuid.UUID, olderThan time.Time) (int64, error) {
	result := s.db.Where("tenant_id = ? AND recorded_at < ?", tenantID, olderThan).Delete(&database.UsageRecord{})
	return result.RowsAffected, result.Error
}

func (s *Service) CheckLimit(tenantID uuid.UUID, tenantUsageLimit int64) (bool, int64, error) {
	if tenantUsageLimit <= 0 {
		return true, 0, nil
	}

	thirtyDaysAgo := time.Now().AddDate(0, 0, -30)
	currentUsage, err := s.GetTenantUsage(tenantID, thirtyDaysAgo, time.Now())
	if err != nil {
		return false, 0, err
	}

	remaining := tenantUsageLimit - currentUsage
	return remaining > 0, currentUsage, nil
}
