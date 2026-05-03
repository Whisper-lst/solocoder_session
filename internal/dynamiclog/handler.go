package dynamiclog

import (
	"encoding/json"
	"net/http"
	"time"

	"github.com/gin-gonic/gin"
	"github.com/google/uuid"
)

type Handler struct {
	service *Service
}

func NewHandler(service *Service) *Handler {
	return &Handler{service: service}
}

type IngestLogRequest struct {
	Level     string                 `json:"level"`
	Message   string                 `json:"message"`
	Source    string                 `json:"source"`
	Service   string                 `json:"service"`
	Timestamp string                 `json:"timestamp"`
	Data      map[string]interface{} `json:"data,omitempty"`
}

func (h *Handler) Ingest(c *gin.Context) {
	tenantIDStr := c.GetString("tenant_id")
	tenantID, err := uuid.Parse(tenantIDStr)
	if err != nil {
		c.JSON(http.StatusBadRequest, gin.H{"error": "invalid tenant_id"})
		return
	}

	var userID *uuid.UUID
	if userIDStr := c.GetString("user_id"); userIDStr != "" {
		if uid, err := uuid.Parse(userIDStr); err == nil {
			userID = &uid
		}
	}

	var req IngestLogRequest
	var rawData map[string]interface{}

	body, err := c.GetRawData()
	if err != nil {
		c.JSON(http.StatusBadRequest, gin.H{"error": "failed to read request body"})
		return
	}

	if len(body) == 0 {
		c.JSON(http.StatusBadRequest, gin.H{"error": "empty request body"})
		return
	}

	if err := json.Unmarshal(body, &req); err != nil {
		if err := json.Unmarshal(body, &rawData); err != nil {
			rawString := string(body)
			req = IngestLogRequest{
				Message: rawString,
				Level:   "INFO",
			}
		} else {
			if level, ok := rawData["level"].(string); ok {
				req.Level = level
			}
			if msg, ok := rawData["message"].(string); ok {
				req.Message = msg
			} else if msg, ok := rawData["msg"].(string); ok {
				req.Message = msg
			}
			if source, ok := rawData["source"].(string); ok {
				req.Source = source
			}
			if service, ok := rawData["service"].(string); ok {
				req.Service = service
			}
			if ts, ok := rawData["timestamp"].(string); ok {
				req.Timestamp = ts
			}
			req.Data = rawData
		}
	}

	var timestamp time.Time
	if req.Timestamp != "" {
		if t, err := time.Parse(time.RFC3339, req.Timestamp); err == nil {
			timestamp = t
		}
	}

	logEntry, err := h.service.Ingest(&IngestLogRequest{
		TenantID:  tenantID,
		UserID:    userID,
		Level:     req.Level,
		Message:   req.Message,
		Source:    req.Source,
		Service:   req.Service,
		Timestamp: timestamp,
		Data:      req.Data,
	})
	if err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"error": err.Error()})
		return
	}

	c.JSON(http.StatusCreated, gin.H{
		"message": "log ingested successfully",
		"log":     logEntry,
	})
}

type IngestBatchRequest struct {
	Logs []map[string]interface{} `json:"logs" binding:"required"`
}

func (h *Handler) IngestBatch(c *gin.Context) {
	tenantIDStr := c.GetString("tenant_id")
	tenantID, err := uuid.Parse(tenantIDStr)
	if err != nil {
		c.JSON(http.StatusBadRequest, gin.H{"error": "invalid tenant_id"})
		return
	}

	var userID *uuid.UUID
	if userIDStr := c.GetString("user_id"); userIDStr != "" {
		if uid, err := uuid.Parse(userIDStr); err == nil {
			userID = &uid
		}
	}

	var req IngestBatchRequest
	if err := c.ShouldBindJSON(&req); err != nil {
		c.JSON(http.StatusBadRequest, gin.H{"error": err.Error()})
		return
	}

	logEntries, err := h.service.IngestBatch(tenantID, userID, req.Logs)
	if err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"error": err.Error()})
		return
	}

	c.JSON(http.StatusCreated, gin.H{
		"message": "logs ingested successfully",
		"count":   len(logEntries),
		"log_ids": extractIDs(logEntries),
	})
}

func (h *Handler) Search(c *gin.Context) {
	tenantIDStr := c.GetString("tenant_id")
	tenantID, err := uuid.Parse(tenantIDStr)
	if err != nil {
		c.JSON(http.StatusBadRequest, gin.H{"error": "invalid tenant_id"})
		return
	}

	req := SearchLogsRequest{
		TenantID: tenantID,
		Page:     1,
		PageSize: 20,
	}

	if query := c.Query("q"); query != "" {
		req.Query = query
	}
	if level := c.Query("level"); level != "" {
		req.Level = level
	}
	if source := c.Query("source"); source != "" {
		req.Source = source
	}
	if service := c.Query("service"); service != "" {
		req.Service = service
	}

	if startDateStr := c.Query("start_date"); startDateStr != "" {
		if t, err := time.Parse(time.RFC3339, startDateStr); err == nil {
			req.StartDate = &t
		}
	}
	if endDateStr := c.Query("end_date"); endDateStr != "" {
		if t, err := time.Parse(time.RFC3339, endDateStr); err == nil {
			req.EndDate = &t
		}
	}

	result, err := h.service.Search(&req)
	if err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"error": err.Error()})
		return
	}

	c.JSON(http.StatusOK, result)
}

func (h *Handler) GetByID(c *gin.Context) {
	tenantIDStr := c.GetString("tenant_id")
	tenantID, err := uuid.Parse(tenantIDStr)
	if err != nil {
		c.JSON(http.StatusBadRequest, gin.H{"error": "invalid tenant_id"})
		return
	}

	logIDStr := c.Param("id")
	logID, err := uuid.Parse(logIDStr)
	if err != nil {
		c.JSON(http.StatusBadRequest, gin.H{"error": "invalid log_id"})
		return
	}

	logEntry, err := h.service.GetByID(logID, tenantID)
	if err != nil {
		if err.Error() == "log not found" {
			c.JSON(http.StatusNotFound, gin.H{"error": "log not found"})
			return
		}
		c.JSON(http.StatusInternalServerError, gin.H{"error": err.Error()})
		return
	}

	c.JSON(http.StatusOK, logEntry)
}

func (h *Handler) Delete(c *gin.Context) {
	tenantIDStr := c.GetString("tenant_id")
	tenantID, err := uuid.Parse(tenantIDStr)
	if err != nil {
		c.JSON(http.StatusBadRequest, gin.H{"error": "invalid tenant_id"})
		return
	}

	logIDStr := c.Param("id")
	logID, err := uuid.Parse(logIDStr)
	if err != nil {
		c.JSON(http.StatusBadRequest, gin.H{"error": "invalid log_id"})
		return
	}

	if err := h.service.DeleteByID(logID, tenantID); err != nil {
		if err.Error() == "log not found" {
			c.JSON(http.StatusNotFound, gin.H{"error": "log not found"})
			return
		}
		c.JSON(http.StatusInternalServerError, gin.H{"error": err.Error()})
		return
	}

	c.JSON(http.StatusNoContent, nil)
}

func (h *Handler) GetStats(c *gin.Context) {
	tenantIDStr := c.GetString("tenant_id")
	tenantID, err := uuid.Parse(tenantIDStr)
	if err != nil {
		c.JSON(http.StatusBadRequest, gin.H{"error": "invalid tenant_id"})
		return
	}

	endDate := time.Now()
	startDate := endDate.AddDate(0, 0, -7)

	if startDateStr := c.Query("start_date"); startDateStr != "" {
		if t, err := time.Parse(time.RFC3339, startDateStr); err == nil {
			startDate = t
		}
	}
	if endDateStr := c.Query("end_date"); endDateStr != "" {
		if t, err := time.Parse(time.RFC3339, endDateStr); err == nil {
			endDate = t
		}
	}

	stats, err := h.service.GetStats(tenantID, startDate, endDate)
	if err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"error": err.Error()})
		return
	}

	c.JSON(http.StatusOK, stats)
}

func (h *Handler) RegisterRoutes(r *gin.RouterGroup, authMiddleware gin.HandlerFunc) {
	logs := r.Group("/logs", authMiddleware)
	{
		logs.POST("/ingest", h.Ingest)
		logs.POST("/ingest/batch", h.IngestBatch)
		logs.GET("/search", h.Search)
		logs.GET("/stats", h.GetStats)
		logs.GET("/:id", h.GetByID)
		logs.DELETE("/:id", h.Delete)
	}
}

func extractIDs(logs []*DynamicLog) []uuid.UUID {
	ids := make([]uuid.UUID, len(logs))
	for i, log := range logs {
		ids[i] = log.ID
	}
	return ids
}
