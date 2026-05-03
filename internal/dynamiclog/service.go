package dynamiclog

import (
	"encoding/json"
	"errors"
	"fmt"
	"strings"
	"time"

	"github.com/google/uuid"
	"gorm.io/gorm"
)

var (
	ErrInvalidLogFormat = errors.New("invalid log format")
)

type DynamicLog struct {
	ID          uuid.UUID              `gorm:"type:uuid;primary_key;default:gen_random_uuid()" json:"id"`
	TenantID    uuid.UUID              `gorm:"type:uuid;not null;index" json:"tenant_id"`
	UserID      *uuid.UUID             `gorm:"type:uuid;index" json:"user_id,omitempty"`
	Level       string                 `gorm:"type:varchar(20);index" json:"level"`
	Message     string                 `gorm:"type:text" json:"message"`
	Timestamp   time.Time              `gorm:"not null;index" json:"timestamp"`
	Source      string                 `gorm:"type:varchar(255);index" json:"source,omitempty"`
	Service     string                 `gorm:"type:varchar(255);index" json:"service,omitempty"`
	RawData     map[string]interface{} `gorm:"type:jsonb" json:"data,omitempty"`
	SearchText  string                 `gorm:"type:text" json:"-"`
	CreatedAt   time.Time              `json:"created_at"`
}

func (DynamicLog) TableName() string {
	return "dynamic_logs"
}

type Service struct {
	db *gorm.DB
}

func NewService(db *gorm.DB) *Service {
	return &Service{db: db}
}

func (s *Service) Migrate() error {
	return s.db.AutoMigrate(&DynamicLog{})
}

type IngestLogRequest struct {
	TenantID  uuid.UUID
	UserID    *uuid.UUID
	Level     string
	Message   string
	Source    string
	Service   string
	Timestamp time.Time
	Data      map[string]interface{}
	Raw       string
}

func (s *Service) Ingest(req *IngestLogRequest) (*DynamicLog, error) {
	if req.Timestamp.IsZero() {
		req.Timestamp = time.Now()
	}

	level := strings.ToUpper(req.Level)
	if level == "" {
		level = "INFO"
	}

	validLevels := map[string]bool{
		"DEBUG": true, "INFO": true, "WARN": true,
		"WARNING": true, "ERROR": true, "FATAL": true,
	}

	if !validLevels[level] {
		level = "INFO"
	}

	var data map[string]interface{}
	if req.Data != nil {
		data = req.Data
	} else if req.Raw != "" {
		var parsed map[string]interface{}
		if err := json.Unmarshal([]byte(req.Raw), &parsed); err == nil {
			data = parsed
		} else {
			data = map[string]interface{}{
				"raw": req.Raw,
			}
		}
	}

	searchText := buildSearchText(req.Message, data)

	logEntry := &DynamicLog{
		TenantID:   req.TenantID,
		UserID:     req.UserID,
		Level:      level,
		Message:    req.Message,
		Timestamp:  req.Timestamp,
		Source:     req.Source,
		Service:    req.Service,
		RawData:    data,
		SearchText: searchText,
		CreatedAt:  time.Now(),
	}

	if logEntry.Message == "" && data != nil {
		if msg, ok := data["message"].(string); ok {
			logEntry.Message = msg
		} else if msg, ok := data["msg"].(string); ok {
			logEntry.Message = msg
		}
	}

	if err := s.db.Create(logEntry).Error; err != nil {
		return nil, err
	}

	return logEntry, nil
}

func (s *Service) IngestBatch(tenantID uuid.UUID, userID *uuid.UUID, logs []map[string]interface{}) ([]*DynamicLog, error) {
	var results []*DynamicLog

	for _, logData := range logs {
		req := &IngestLogRequest{
			TenantID: tenantID,
			UserID:   userID,
		}

		if level, ok := logData["level"].(string); ok {
			req.Level = level
		}
		if message, ok := logData["message"].(string); ok {
			req.Message = message
		} else if msg, ok := logData["msg"].(string); ok {
			req.Message = msg
		}
		if source, ok := logData["source"].(string); ok {
			req.Source = source
		}
		if service, ok := logData["service"].(string); ok {
			req.Service = service
		}
		if ts, ok := logData["timestamp"].(string); ok {
			if t, err := time.Parse(time.RFC3339, ts); err == nil {
				req.Timestamp = t
			}
		}

		req.Data = logData

		entry, err := s.Ingest(req)
		if err != nil {
			return nil, err
		}
		results = append(results, entry)
	}

	return results, nil
}

type SearchLogsRequest struct {
	TenantID  uuid.UUID
	Query     string
	Level     string
	Source    string
	Service   string
	StartDate *time.Time
	EndDate   *time.Time
	Page      int
	PageSize  int
}

type SearchLogsResponse struct {
	Logs       []*DynamicLog
	Total      int64
	Page       int
	PageSize   int
	TotalPages int
}

func (s *Service) Search(req *SearchLogsRequest) (*SearchLogsResponse, error) {
	query := s.db.Model(&DynamicLog{}).Where("tenant_id = ?", req.TenantID)

	if req.Query != "" {
		query = query.Where("message LIKE ? OR search_text LIKE ?",
			"%"+req.Query+"%", "%"+req.Query+"%")
	}

	if req.Level != "" {
		query = query.Where("level = ?", strings.ToUpper(req.Level))
	}
	if req.Source != "" {
		query = query.Where("source = ?", req.Source)
	}
	if req.Service != "" {
		query = query.Where("service = ?", req.Service)
	}
	if req.StartDate != nil {
		query = query.Where("timestamp >= ?", *req.StartDate)
	}
	if req.EndDate != nil {
		query = query.Where("timestamp <= ?", *req.EndDate)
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

	var logs []*DynamicLog
	if err := query.
		Offset(offset).Limit(pageSize).
		Order("timestamp DESC").
		Find(&logs).Error; err != nil {
		return nil, err
	}

	totalPages := int(total) / pageSize
	if int(total)%pageSize != 0 {
		totalPages++
	}

	return &SearchLogsResponse{
		Logs:       logs,
		Total:      total,
		Page:       page,
		PageSize:   pageSize,
		TotalPages: totalPages,
	}, nil
}

func (s *Service) GetByID(id uuid.UUID, tenantID uuid.UUID) (*DynamicLog, error) {
	var log DynamicLog
	if err := s.db.First(&log, "id = ? AND tenant_id = ?", id, tenantID).Error; err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return nil, errors.New("log not found")
		}
		return nil, err
	}
	return &log, nil
}

func (s *Service) DeleteByID(id uuid.UUID, tenantID uuid.UUID) error {
	result := s.db.Where("id = ? AND tenant_id = ?", id, tenantID).Delete(&DynamicLog{})
	if result.Error != nil {
		return result.Error
	}
	if result.RowsAffected == 0 {
		return errors.New("log not found")
	}
	return nil
}

func (s *Service) CleanupOldLogs(tenantID uuid.UUID, olderThan time.Time) (int64, error) {
	result := s.db.Where("tenant_id = ? AND timestamp < ?", tenantID, olderThan).Delete(&DynamicLog{})
	return result.RowsAffected, result.Error
}

type LogStats struct {
	TotalCount   int64            `json:"total_count"`
	ByLevel      map[string]int64 `json:"by_level"`
	ByService    map[string]int64 `json:"by_service"`
	BySource     map[string]int64 `json:"by_source"`
	LastLogTime  *time.Time       `json:"last_log_time,omitempty"`
	FirstLogTime *time.Time       `json:"first_log_time,omitempty"`
}

func (s *Service) GetStats(tenantID uuid.UUID, startDate, endDate time.Time) (*LogStats, error) {
	query := s.db.Model(&DynamicLog{}).Where("tenant_id = ? AND timestamp >= ? AND timestamp <= ?", tenantID, startDate, endDate)

	var total int64
	if err := query.Count(&total).Error; err != nil {
		return nil, err
	}

	var byLevelRows []struct {
		Level string
		Count int64
	}
	s.db.Model(&DynamicLog{}).
		Select("level, COUNT(*) as count").
		Where("tenant_id = ? AND timestamp >= ? AND timestamp <= ?", tenantID, startDate, endDate).
		Group("level").
		Scan(&byLevelRows)

	byLevel := make(map[string]int64)
	for _, row := range byLevelRows {
		byLevel[row.Level] = row.Count
	}

	var byServiceRows []struct {
		Service string
		Count   int64
	}
	s.db.Model(&DynamicLog{}).
		Select("service, COUNT(*) as count").
		Where("tenant_id = ? AND timestamp >= ? AND timestamp <= ? AND service IS NOT NULL AND service != ''", tenantID, startDate, endDate).
		Group("service").
		Scan(&byServiceRows)

	byService := make(map[string]int64)
	for _, row := range byServiceRows {
		byService[row.Service] = row.Count
	}

	var firstLog, lastLog DynamicLog
	s.db.Where("tenant_id = ? AND timestamp >= ? AND timestamp <= ?", tenantID, startDate, endDate).
		Order("timestamp ASC").First(&firstLog)
	s.db.Where("tenant_id = ? AND timestamp >= ? AND timestamp <= ?", tenantID, startDate, endDate).
		Order("timestamp DESC").First(&lastLog)

	stats := &LogStats{
		TotalCount: total,
		ByLevel:    byLevel,
		ByService:  byService,
		BySource:   make(map[string]int64),
	}

	if !firstLog.Timestamp.IsZero() {
		stats.FirstLogTime = &firstLog.Timestamp
	}
	if !lastLog.Timestamp.IsZero() {
		stats.LastLogTime = &lastLog.Timestamp
	}

	return stats, nil
}

func buildSearchText(message string, data map[string]interface{}) string {
	parts := []string{message}

	if data != nil {
		for k, v := range data {
			switch val := v.(type) {
			case string:
				parts = append(parts, k+":"+val)
			case int, int64, float64, bool:
				parts = append(parts, fmt.Sprintf("%s:%v", k, val))
			case []interface{}:
				for _, item := range val {
					parts = append(parts, fmt.Sprintf("%s:%v", k, item))
				}
			case map[string]interface{}:
				for subK, subV := range val {
					parts = append(parts, fmt.Sprintf("%s.%s:%v", k, subK, subV))
				}
			}
		}
	}

	return strings.Join(parts, " ")
}
