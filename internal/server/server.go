package server

import (
	"context"
	"fmt"
	"log"
	"net/http"
	"os"
	"os/signal"
	"path/filepath"
	"syscall"
	"time"
	"zeus-iam/internal/auth"
	"zeus-iam/internal/authorization"
	"zeus-iam/internal/config"
	"zeus-iam/internal/database"
	"zeus-iam/internal/dynamiclog"
	"zeus-iam/internal/middleware"
	"zeus-iam/internal/user"

	"github.com/gin-contrib/cors"
	"github.com/gin-contrib/static"
	"github.com/gin-gonic/gin"
	"gorm.io/gorm"
)

type Server struct {
	config   *config.Config
	db       *gorm.DB
	router   *gin.Engine
	httpSrv  *http.Server

	userService          *user.Service
	authService          *auth.JWTService
	authorizationService *authorization.Service
	dynamicLogService    *dynamiclog.Service

	userHandler        *user.Handler
	authHandler        *auth.Handler
	authorizationHandler *authorization.Handler
	dynamicLogHandler   *dynamiclog.Handler
}

func New(cfg *config.Config) (*Server, error) {
	db, err := database.Connect(&cfg.Database)
	if err != nil {
		return nil, fmt.Errorf("failed to connect to database: %w", err)
	}

	if err := database.AutoMigrate(db); err != nil {
		return nil, fmt.Errorf("failed to migrate database: %w", err)
	}

	dynamicLogService := dynamiclog.NewService(db)
	if err := dynamicLogService.Migrate(); err != nil {
		return nil, fmt.Errorf("failed to migrate dynamic logs: %w", err)
	}

	if cfg.Server.Mode == "release" {
		gin.SetMode(gin.ReleaseMode)
	} else {
		gin.SetMode(gin.DebugMode)
	}

	router := gin.New()
	router.Use(gin.Logger())
	router.Use(gin.Recovery())

	corsConfig := cors.DefaultConfig()

	if len(cfg.Server.CORS.AllowedOrigins) > 0 {
		corsConfig.AllowOrigins = cfg.Server.CORS.AllowedOrigins
	}

	if len(cfg.Server.CORS.AllowedMethods) > 0 {
		corsConfig.AllowMethods = cfg.Server.CORS.AllowedMethods
	}

	if len(cfg.Server.CORS.AllowedHeaders) > 0 {
		corsConfig.AllowHeaders = cfg.Server.CORS.AllowedHeaders
	}

	if len(cfg.Server.CORS.ExposedHeaders) > 0 {
		corsConfig.ExposeHeaders = cfg.Server.CORS.ExposedHeaders
	}

	corsConfig.AllowCredentials = cfg.Server.CORS.AllowCredentials
	corsConfig.MaxAge = cfg.Server.CORS.MaxAge

	router.Use(cors.New(corsConfig))

	userService := user.NewService(db, cfg)
	authService := auth.NewJWTService(db, cfg)
	authorizationService := authorization.NewService(db)

	userHandler := user.NewHandler(userService)
	authHandler := auth.NewHandler(authService, userService, db, cfg)
	authorizationHandler := authorization.NewHandler(authorizationService)
	dynamicLogHandler := dynamiclog.NewHandler(dynamicLogService)

	srv := &Server{
		config:   cfg,
		db:       db,
		router:   router,
		userService:        userService,
		authService:        authService,
		authorizationService: authorizationService,
		dynamicLogService:    dynamicLogService,
		userHandler:        userHandler,
		authHandler:        authHandler,
		authorizationHandler: authorizationHandler,
		dynamicLogHandler:   dynamicLogHandler,
	}

	srv.setupRoutes()

	return srv, nil
}

func (s *Server) setupRoutes() {
	mwFactory := middleware.NewMiddlewareFactory(s.authService, s.authorizationService)
	authMiddleware := mwFactory.AuthMiddleware()
	optionalAuthMiddleware := mwFactory.OptionalAuthMiddleware()

	_ = mwFactory

	webPath := getWebStaticPath()
	if webPath != "" {
		s.router.Use(static.Serve("/static", static.LocalFile(webPath, false)))

		s.router.GET("/", func(c *gin.Context) {
			indexPath := filepath.Join(webPath, "index.html")
			if _, err := os.Stat(indexPath); err == nil {
				c.File(indexPath)
			} else {
				c.JSON(http.StatusOK, gin.H{
					"status":  "healthy",
					"version": "1.0.0",
					"service": "zeus-iam",
					"message": "Zeus IAM API Server",
				})
			}
		})

		s.router.NoRoute(func(c *gin.Context) {
			if c.Request.Method == "GET" {
				indexPath := filepath.Join(webPath, "index.html")
				if _, err := os.Stat(indexPath); err == nil {
					c.File(indexPath)
					return
				}
			}
			c.JSON(http.StatusNotFound, gin.H{"error": "not found"})
		})
	}

	api := s.router.Group("/api/v1")
	{
		api.GET("/health", s.healthCheck)

		auth := api.Group("/auth")
		{
			s.authHandler.RegisterRoutes(auth, authMiddleware)
		}

		users := api.Group("/users")
		{
			s.userHandler.RegisterRoutes(users, authMiddleware)
		}

		authz := api.Group("/authorization")
		{
			s.authorizationHandler.RegisterRoutes(authz, authMiddleware)
		}

		s.dynamicLogHandler.RegisterRoutes(api, authMiddleware)

		_ = optionalAuthMiddleware
	}
}

func getWebStaticPath() string {
	execPath, err := os.Executable()
	if err != nil {
		return ""
	}

	execDir := filepath.Dir(execPath)

	candidates := []string{
		filepath.Join(execDir, "web", "static"),
		filepath.Join(execDir, "..", "web", "static"),
		"./web/static",
		"./solocoder_session/web/static",
	}

	for _, candidate := range candidates {
		absPath, err := filepath.Abs(candidate)
		if err != nil {
			continue
		}
		if _, err := os.Stat(absPath); err == nil {
			return absPath
		}
	}

	return ""
}

func (s *Server) healthCheck(c *gin.Context) {
	sqlDB, err := s.db.DB()
	if err != nil {
		c.JSON(http.StatusServiceUnavailable, gin.H{
			"status":  "unhealthy",
			"message": "database connection error",
		})
		return
	}

	if err := sqlDB.Ping(); err != nil {
		c.JSON(http.StatusServiceUnavailable, gin.H{
			"status":  "unhealthy",
			"message": "database ping failed",
		})
		return
	}

	c.JSON(http.StatusOK, gin.H{
		"status":  "healthy",
		"version": "1.0.0",
		"service": "zeus-iam",
	})
}

func (s *Server) Run() error {
	addr := fmt.Sprintf(":%s", s.config.Server.Port)

	s.httpSrv = &http.Server{
		Addr:         addr,
		Handler:      s.router,
		ReadTimeout:  s.config.Server.ReadTimeout,
		WriteTimeout: s.config.Server.WriteTimeout,
	}

	go func() {
		log.Printf("Zeus IAM server starting on %s", addr)
		if err := s.httpSrv.ListenAndServe(); err != nil && err != http.ErrServerClosed {
			log.Fatalf("Failed to start server: %v", err)
		}
	}()

	quit := make(chan os.Signal, 1)
	signal.Notify(quit, syscall.SIGINT, syscall.SIGTERM)
	<-quit

	log.Println("Shutting down server...")

	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()

	if err := s.httpSrv.Shutdown(ctx); err != nil {
		log.Fatalf("Server forced to shutdown: %v", err)
	}

	log.Println("Server exited gracefully")
	return nil
}

func (s *Server) GetRouter() *gin.Engine {
	return s.router
}

func (s *Server) GetDB() *gorm.DB {
	return s.db
}
