package config

import (
	"fmt"
	"log"
	"strings"
	"time"

	"github.com/spf13/viper"
)

type Config struct {
	Server   ServerConfig
	Database DatabaseConfig
	JWT      JWTConfig
	OAuth2   OAuth2Config
	MFA      MFAConfig
	Usage    UsageConfig
	Tenant   TenantConfig
	Logging  LoggingConfig
}

type ServerConfig struct {
	Port         string
	Mode         string
	ReadTimeout  time.Duration
	WriteTimeout time.Duration
	CORS         CORSConfig
}

type CORSConfig struct {
	AllowedOrigins   []string
	AllowedMethods   []string
	AllowedHeaders   []string
	ExposedHeaders   []string
	AllowCredentials bool
	MaxAge           time.Duration
}

type DatabaseConfig struct {
	Driver   string
	Host     string
	Port     string
	User     string
	Password string
	DBName   string
	SSLMode  string
	MaxPool  int
}

type JWTConfig struct {
	Secret           string
	AccessTokenExp   time.Duration
	RefreshTokenExp  time.Duration
	Issuer           string
}

type OAuth2Config struct {
	Enabled        bool
	Providers      []OAuth2Provider
	RedirectURL    string
}

type OAuth2Provider struct {
	Name         string
	ClientID     string
	ClientSecret string
	AuthURL      string
	TokenURL     string
	UserInfoURL  string
	Scopes       []string
}

type MFAConfig struct {
	Enabled    bool
	Issuer     string
	OTPDigits  int
	OTPPeriod  int
}

type UsageConfig struct {
	BillingEnabled  bool
	UsageLimit      int64
	RateLimit       int
}

type TenantConfig struct {
	MultiTenantEnabled bool
	IsolationMode      string
}

type LoggingConfig struct {
	Level  string
	Format string
	Output string
}

func Load() (*Config, error) {
	viper.SetConfigName("config")
	viper.SetConfigType("yaml")
	viper.AddConfigPath(".")
	viper.AddConfigPath("./config")
	viper.AddConfigPath("/etc/zeus-iam")

	viper.AutomaticEnv()
	viper.SetEnvPrefix("ZEUS")

	setDefaults()

	if err := viper.ReadInConfig(); err != nil {
		if _, ok := err.(viper.ConfigFileNotFoundError); !ok {
			return nil, fmt.Errorf("failed to read config file: %w", err)
		}
	}

	var cfg Config
	if err := viper.Unmarshal(&cfg); err != nil {
		return nil, fmt.Errorf("failed to unmarshal config: %w", err)
	}

	if err := validateConfig(&cfg); err != nil {
		return nil, err
	}

	return &cfg, nil
}

func validateConfig(cfg *Config) error {
	defaultSecret := "default-secret-change-in-production"
	if cfg.JWT.Secret == defaultSecret {
		if strings.EqualFold(cfg.Server.Mode, "release") ||
			strings.EqualFold(cfg.Server.Mode, "production") {
			return fmt.Errorf("security violation: JWT secret must be changed from default value in production mode")
		}
		log.Printf("WARNING: Using default JWT secret. This is insecure and should be changed in production.")
	}

	if len(cfg.JWT.Secret) < 32 {
		log.Printf("WARNING: JWT secret is too short (%d characters). Recommended minimum is 32 characters for security.", len(cfg.JWT.Secret))
	}

	if strings.EqualFold(cfg.Server.Mode, "release") || strings.EqualFold(cfg.Server.Mode, "production") {
		if !isCORSConfigSecure(&cfg.Server.CORS) {
			log.Printf("WARNING: CORS configuration may be insecure for production. Review allowed origins.")
		}
	}

	return nil
}

func isCORSConfigSecure(cfg *CORSConfig) bool {
	for _, origin := range cfg.AllowedOrigins {
		if origin == "*" {
			return false
		}
	}
	return true
}

func setDefaults() {
	viper.SetDefault("server.port", "8080")
	viper.SetDefault("server.mode", "debug")
	viper.SetDefault("server.readTimeout", 10*time.Second)
	viper.SetDefault("server.writeTimeout", 10*time.Second)
	viper.SetDefault("server.cors.allowedOrigins", []string{"http://localhost:8080", "http://127.0.0.1:8080"})
	viper.SetDefault("server.cors.allowedMethods", []string{"GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"})
	viper.SetDefault("server.cors.allowedHeaders", []string{"Origin", "Content-Type", "Accept", "Authorization", "X-Tenant-ID"})
	viper.SetDefault("server.cors.exposedHeaders", []string{"Content-Length", "Content-Type"})
	viper.SetDefault("server.cors.allowCredentials", true)
	viper.SetDefault("server.cors.maxAge", 12*time.Hour)

	viper.SetDefault("database.driver", "sqlite")
	viper.SetDefault("database.dbname", "zeus-iam.db")
	viper.SetDefault("database.maxPool", 10)

	viper.SetDefault("jwt.secret", "default-secret-change-in-production")
	viper.SetDefault("jwt.accessTokenExp", 15*time.Minute)
	viper.SetDefault("jwt.refreshTokenExp", 24*time.Hour)
	viper.SetDefault("jwt.issuer", "zeus-iam")

	viper.SetDefault("oauth2.enabled", false)

	viper.SetDefault("mfa.enabled", true)
	viper.SetDefault("mfa.issuer", "ZeusIAM")
	viper.SetDefault("mfa.otpDigits", 6)
	viper.SetDefault("mfa.otpPeriod", 30)

	viper.SetDefault("usage.billingEnabled", false)
	viper.SetDefault("usage.rateLimit", 100)

	viper.SetDefault("tenant.multiTenantEnabled", false)
	viper.SetDefault("tenant.isolationMode", "schema")

	viper.SetDefault("logging.level", "info")
	viper.SetDefault("logging.format", "json")
	viper.SetDefault("logging.output", "stdout")
}
