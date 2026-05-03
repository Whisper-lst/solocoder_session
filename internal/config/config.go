package config

import (
	"fmt"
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

	return &cfg, nil
}

func setDefaults() {
	viper.SetDefault("server.port", "8080")
	viper.SetDefault("server.mode", "debug")
	viper.SetDefault("server.readTimeout", 10*time.Second)
	viper.SetDefault("server.writeTimeout", 10*time.Second)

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
