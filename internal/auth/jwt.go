package auth

import (
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"time"
	"zeus-iam/internal/config"
	"zeus-iam/internal/database"

	"github.com/golang-jwt/jwt/v5"
	"github.com/google/uuid"
	"gorm.io/gorm"
)

var (
	ErrInvalidToken       = errors.New("invalid token")
	ErrTokenExpired       = errors.New("token expired")
	ErrTokenRevoked       = errors.New("token revoked")
	ErrRefreshTokenNeeded = errors.New("refresh token needed")
)

type Claims struct {
	UserID       uuid.UUID `json:"user_id"`
	TenantID     uuid.UUID `json:"tenant_id"`
	Username     string    `json:"username"`
	Email        string    `json:"email"`
	IsStaff      bool      `json:"is_staff"`
	IsSuperuser  bool      `json:"is_superuser"`
	Roles        []string  `json:"roles"`
	TokenType    string    `json:"token_type"`
	jwt.RegisteredClaims
}

type JWTService struct {
	db     *gorm.DB
	config *config.Config
}

func NewJWTService(db *gorm.DB, cfg *config.Config) *JWTService {
	return &JWTService{
		db:     db,
		config: cfg,
	}
}

type TokenPair struct {
	AccessToken  string    `json:"access_token"`
	RefreshToken string    `json:"refresh_token"`
	ExpiresAt    time.Time `json:"expires_at"`
	TokenType    string    `json:"token_type"`
}

func (s *JWTService) GenerateTokenPair(user *database.User) (*TokenPair, error) {
	accessToken, accessExpiry, err := s.generateAccessToken(user)
	if err != nil {
		return nil, err
	}

	refreshToken, refreshTokenHash, err := s.generateRefreshToken(user)
	if err != nil {
		return nil, err
	}

	now := time.Now()
	refreshTokenRecord := &database.RefreshToken{
		UserID:    user.ID,
		TokenHash: refreshTokenHash,
		ClientID:  "default",
		Scope:     "openid profile email",
		ExpiresAt: now.Add(s.config.JWT.RefreshTokenExp),
		IsRevoked: false,
	}

	if err := s.db.Create(refreshTokenRecord).Error; err != nil {
		return nil, err
	}

	return &TokenPair{
		AccessToken:  accessToken,
		RefreshToken: refreshToken,
		ExpiresAt:    accessExpiry,
		TokenType:    "Bearer",
	}, nil
}

func (s *JWTService) generateAccessToken(user *database.User) (string, time.Time, error) {
	now := time.Now()
	expiry := now.Add(s.config.JWT.AccessTokenExp)

	roles := make([]string, len(user.Roles))
	for i, role := range user.Roles {
		roles[i] = role.Name
	}

	claims := Claims{
		UserID:      user.ID,
		TenantID:    user.TenantID,
		Username:    user.Username,
		Email:       user.Email,
		IsStaff:     user.IsStaff,
		IsSuperuser: user.IsSuperuser,
		Roles:       roles,
		TokenType:   "access",
		RegisteredClaims: jwt.RegisteredClaims{
			Issuer:    s.config.JWT.Issuer,
			Subject:   user.ID.String(),
			Audience:  []string{"zeus-iam"},
			ExpiresAt: jwt.NewNumericDate(expiry),
			NotBefore: jwt.NewNumericDate(now),
			IssuedAt:  jwt.NewNumericDate(now),
			ID:        uuid.New().String(),
		},
	}

	token := jwt.NewWithClaims(jwt.SigningMethodHS256, claims)
	signedToken, err := token.SignedString([]byte(s.config.JWT.Secret))
	if err != nil {
		return "", time.Time{}, err
	}

	return signedToken, expiry, nil
}

func (s *JWTService) generateRefreshToken(user *database.User) (string, string, error) {
	tokenBytes := make([]byte, 32)
	tokenUUID := uuid.New()
	copy(tokenBytes, tokenUUID[:])

	randomPart := uuid.New()
	copy(tokenBytes[16:], randomPart[:])

	token := hex.EncodeToString(tokenBytes)
	hash := sha256.Sum256([]byte(token))
	hashStr := hex.EncodeToString(hash[:])

	return token, hashStr, nil
}

func (s *JWTService) ValidateAccessToken(tokenString string) (*Claims, error) {
	token, err := jwt.ParseWithClaims(tokenString, &Claims{}, func(token *jwt.Token) (interface{}, error) {
		if _, ok := token.Method.(*jwt.SigningMethodHMAC); !ok {
			return nil, ErrInvalidToken
		}
		return []byte(s.config.JWT.Secret), nil
	})

	if err != nil {
		if errors.Is(err, jwt.ErrTokenExpired) {
			return nil, ErrTokenExpired
		}
		return nil, ErrInvalidToken
	}

	claims, ok := token.Claims.(*Claims)
	if !ok || !token.Valid {
		return nil, ErrInvalidToken
	}

	if claims.TokenType != "access" {
		return nil, ErrInvalidToken
	}

	return claims, nil
}

func (s *JWTService) RefreshAccessToken(refreshToken string) (*TokenPair, error) {
	hash := sha256.Sum256([]byte(refreshToken))
	hashStr := hex.EncodeToString(hash[:])

	var tokenRecord database.RefreshToken
	if err := s.db.Preload("User").Preload("User.Roles").Where(
		"token_hash = ? AND is_revoked = ? AND expires_at > ?",
		hashStr, false, time.Now(),
	).First(&tokenRecord).Error; err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return nil, ErrTokenRevoked
		}
		return nil, err
	}

	newAccess, accessExpiry, err := s.generateAccessToken(&tokenRecord.User)
	if err != nil {
		return nil, err
	}

	newRefresh, newRefreshHash, err := s.generateRefreshToken(&tokenRecord.User)
	if err != nil {
		return nil, err
	}

	tokenRecord.IsRevoked = true
	if err := s.db.Save(&tokenRecord).Error; err != nil {
		return nil, err
	}

	newTokenRecord := &database.RefreshToken{
		UserID:    tokenRecord.UserID,
		TokenHash: newRefreshHash,
		ClientID:  tokenRecord.ClientID,
		Scope:     tokenRecord.Scope,
		ExpiresAt: time.Now().Add(s.config.JWT.RefreshTokenExp),
		IsRevoked: false,
	}

	if err := s.db.Create(newTokenRecord).Error; err != nil {
		return nil, err
	}

	return &TokenPair{
		AccessToken:  newAccess,
		RefreshToken: newRefresh,
		ExpiresAt:    accessExpiry,
		TokenType:    "Bearer",
	}, nil
}

func (s *JWTService) RevokeRefreshToken(refreshToken string) error {
	hash := sha256.Sum256([]byte(refreshToken))
	hashStr := hex.EncodeToString(hash[:])

	result := s.db.Model(&database.RefreshToken{}).
		Where("token_hash = ?", hashStr).
		Update("is_revoked", true)

	if result.Error != nil {
		return result.Error
	}

	return nil
}

func (s *JWTService) RevokeAllUserTokens(userID uuid.UUID) error {
	return s.db.Model(&database.RefreshToken{}).
		Where("user_id = ? AND is_revoked = ?", userID, false).
		Update("is_revoked", true).Error
}
