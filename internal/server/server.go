package server

import (
	"context"
	"fmt"
	"log"
	"net/http"
	"os"
	"os/signal"
	"syscall"
	"time"
	"zeus-iam/internal/auth"
	"zeus-iam/internal/authorization"
	"zeus-iam/internal/config"
	"zeus-iam/internal/database"
	"zeus-iam/internal/middleware"
	"zeus-iam/internal/user"

	"github.com/gin-contrib/cors"
	"github.com/gin-gonic/gin"
	"gorm.io/gorm"
)

type Server struct {
	config   *config.Config
	db       *gorm.DB
	router   *gin.Engine
	httpSrv  *http.Server

	userService        *user.Service
	authService        *auth.JWTService
	authorizationService *authorization.Service

	userHandler        *user.Handler
	authHandler        *auth.Handler
	authorizationHandler *authorization.Handler
}

func New(cfg *config.Config) (*Server, error) {
	db, err := database.Connect(&cfg.Database)
	if err != nil {
		return nil, fmt.Errorf("failed to connect to database: %w", err)
	}

	if err := database.AutoMigrate(db); err != nil {
		return nil, fmt.Errorf("failed to migrate database: %w", err)
	}

	if cfg.Server.Mode == "release" {
		gin.SetMode(gin.ReleaseMode)
	} else {
		gin.SetMode(gin.DebugMode)
	}

	router := gin.New()
	router.Use(gin.Logger())
	router.Use(gin.Recovery())

	router.Use(cors.New(cors.Config{
		AllowOrigins:     []string{"*"},
		AllowMethods:     []string{"GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"},
		AllowHeaders:     []string{"Origin", "Content-Type", "Accept", "Authorization", "X-Tenant-ID"},
		ExposeHeaders:    []string{"Content-Length", "Content-Type"},
		AllowCredentials: true,
		MaxAge:           12 * time.Hour,
	}))

	userService := user.NewService(db, cfg)
	authService := auth.NewJWTService(db, cfg)
	authorizationService := authorization.NewService(db)

	userHandler := user.NewHandler(userService)
	authHandler := auth.NewHandler(authService, userService, db, cfg)
	authorizationHandler := authorization.NewHandler(authorizationService)

	srv := &Server{
		config:   cfg,
		db:       db,
		router:   router,
		userService:        userService,
		authService:        authService,
		authorizationService: authorizationService,
		userHandler:        userHandler,
		authHandler:        authHandler,
		authorizationHandler: authorizationHandler,
	}

	srv.setupRoutes()

	return srv, nil
}

func (s *Server) setupRoutes() {
	authMiddleware := middleware.AuthMiddleware(s.authService)
	optionalAuthMiddleware := middleware.OptionalAuthMiddleware(s.authService)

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

		_ = optionalAuthMiddleware
	}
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
