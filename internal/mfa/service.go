package mfa

import (
	"crypto/hmac"
	"crypto/sha1"
	"encoding/base32"
	"encoding/binary"
	"errors"
	"fmt"
	"math"
	"net/url"
	"time"
	"zeus-iam/internal/config"
	"zeus-iam/internal/database"

	"github.com/google/uuid"
	"gorm.io/gorm"
)

var (
	ErrDeviceNotFound       = errors.New("mfa device not found")
	ErrInvalidCode          = errors.New("invalid verification code")
	ErrDeviceAlreadyExists  = errors.New("mfa device already exists")
	ErrDeviceNotVerified    = errors.New("mfa device not verified")
)

type MFAType string

const (
	MFATypeTOTP MFAType = "totp"
	MFATypeSMS  MFAType = "sms"
	MFATypeEmail MFAType = "email"
	MFATypeWebAuthn MFAType = "webauthn"
)

type Service struct {
	db     *gorm.DB
	config *config.Config
}

func NewService(db *gorm.DB, cfg *config.Config) *Service {
	return &Service{
		db:     db,
		config: cfg,
	}
}

type GenerateTOTPRequest struct {
	UserID   uuid.UUID
	TenantID uuid.UUID
	Name     string
	Email    string
}

type GenerateTOTPResponse struct {
	Secret    string
	QRCodeURL string
	Issuer    string
	Account   string
}

func (s *Service) GenerateTOTP(req *GenerateTOTPRequest) (*GenerateTOTPResponse, error) {
	secretBytes := make([]byte, 20)
	randomUUID := uuid.New()
	copy(secretBytes, randomUUID[:])
	secondUUID := uuid.New()
	copy(secretBytes[16:], secondUUID[:4])

	secret := base32.StdEncoding.WithPadding(base32.NoPadding).EncodeToString(secretBytes)

	issuer := s.config.MFA.Issuer
	account := req.Email
	if account == "" {
		account = req.UserID.String()
	}

	otpURL := fmt.Sprintf(
		"otpauth://totp/%s:%s?secret=%s&issuer=%s&digits=%d&period=%d",
		url.QueryEscape(issuer),
		url.QueryEscape(account),
		secret,
		url.QueryEscape(issuer),
		s.config.MFA.OTPDigits,
		s.config.MFA.OTPPeriod,
	)

	existing := &database.MFADevice{}
	err := s.db.Where("user_id = ? AND type = ?", req.UserID, MFATypeTOTP).First(existing).Error
	if err == nil {
		return nil, ErrDeviceAlreadyExists
	} else if !errors.Is(err, gorm.ErrRecordNotFound) {
		return nil, err
	}

	device := &database.MFADevice{
		UserID:     req.UserID,
		Type:       string(MFATypeTOTP),
		Name:       req.Name,
		Secret:     secret,
		IsVerified: false,
		IsPrimary:  true,
	}

	if err := s.db.Create(device).Error; err != nil {
		return nil, err
	}

	return &GenerateTOTPResponse{
		Secret:    secret,
		QRCodeURL: otpURL,
		Issuer:    issuer,
		Account:   account,
	}, nil
}

func (s *Service) VerifyTOTP(userID uuid.UUID, code string) (bool, error) {
	var device database.MFADevice
	if err := s.db.Where("user_id = ? AND type = ?", userID, MFATypeTOTP).First(&device).Error; err != nil {
		if errors.Is(err, gorm.ErrRecordNotFound) {
			return false, ErrDeviceNotFound
		}
		return false, err
	}

	valid, err := s.validateTOTPCode(device.Secret, code, s.config.MFA.OTPDigits, s.config.MFA.OTPPeriod)
	if err != nil {
		return false, err
	}

	if !valid {
		return false, ErrInvalidCode
	}

	if !device.IsVerified {
		device.IsVerified = true
		now := time.Now()
		device.LastUsedAt = &now
		s.db.Save(&device)
	}

	return true, nil
}

func (s *Service) validateTOTPCode(secret string, code string, digits int, period int) (bool, error) {
	secretBytes, err := base32.StdEncoding.WithPadding(base32.NoPadding).DecodeString(secret)
	if err != nil {
		return false, err
	}

	counter := uint64(time.Now().Unix()) / uint64(period)

	for offset := -1; offset <= 1; offset++ {
		generatedCode := s.generateHOTP(secretBytes, counter+uint64(offset), digits)
		if generatedCode == code {
			return true, nil
		}
	}

	return false, nil
}

func (s *Service) generateHOTP(secret []byte, counter uint64, digits int) string {
	buf := make([]byte, 8)
	binary.BigEndian.PutUint64(buf, counter)

	hash := hmac.New(sha1.New, secret)
	hash.Write(buf)
	result := hash.Sum(nil)

	offset := result[len(result)-1] & 0xf
	truncated := (uint32(result[offset]&0x7f) << 24) |
		(uint32(result[offset+1]&0xff) << 16) |
		(uint32(result[offset+2]&0xff) << 8) |
		(uint32(result[offset+3] & 0xff))

	otp := truncated % uint32(math.Pow10(digits))
	format := fmt.Sprintf("%%0%dd", digits)
	return fmt.Sprintf(format, otp)
}

type EnableMFAForUserRequest struct {
	UserID   uuid.UUID
	TenantID uuid.UUID
	Type     MFAType
	Phone    string
	Email    string
	Name     string
}

func (s *Service) EnableMFA(req *EnableMFAForUserRequest) (*database.MFADevice, error) {
	var existing database.MFADevice
	if err := s.db.Where("user_id = ? AND type = ?", req.UserID, req.Type).First(&existing).Error; err == nil {
		return &existing, ErrDeviceAlreadyExists
	} else if !errors.Is(err, gorm.ErrRecordNotFound) {
		return nil, err
	}

	device := &database.MFADevice{
		UserID:     req.UserID,
		Type:       string(req.Type),
		Name:       req.Name,
		IsVerified: false,
		IsPrimary:  true,
		Metadata:   make(map[string]interface{}),
	}

	if req.Phone != "" {
		device.Metadata["phone"] = req.Phone
	}
	if req.Email != "" {
		device.Metadata["email"] = req.Email
	}

	if err := s.db.Create(device).Error; err != nil {
		return nil, err
	}

	return device, nil
}

func (s *Service) DisableMFA(userID uuid.UUID, mfaType MFAType) error {
	result := s.db.Where("user_id = ? AND type = ?", userID, mfaType).Delete(&database.MFADevice{})
	if result.Error != nil {
		return result.Error
	}
	if result.RowsAffected == 0 {
		return ErrDeviceNotFound
	}
	return nil
}

func (s *Service) GetUserDevices(userID uuid.UUID) ([]database.MFADevice, error) {
	var devices []database.MFADevice
	if err := s.db.Where("user_id = ?", userID).Find(&devices).Error; err != nil {
		return nil, err
	}
	return devices, nil
}

func (s *Service) HasActiveMFA(userID uuid.UUID) (bool, error) {
	var count int64
	if err := s.db.Model(&database.MFADevice{}).
		Where("user_id = ? AND is_verified = ?", userID, true).
		Count(&count).Error; err != nil {
		return false, err
	}
	return count > 0, nil
}

type GenerateRecoveryCodesRequest struct {
	UserID uuid.UUID
	Count  int
}

type GenerateRecoveryCodesResponse struct {
	Codes []string
}

func (s *Service) GenerateRecoveryCodes(req *GenerateRecoveryCodesRequest) (*GenerateRecoveryCodesResponse, error) {
	if req.Count <= 0 {
		req.Count = 10
	}

	codes := make([]string, req.Count)
	for i := 0; i < req.Count; i++ {
		codeUUID := uuid.New()
		code := fmt.Sprintf("%s-%s",
			codeUUID.String()[0:4],
			codeUUID.String()[9:13],
		)
		codes[i] = code
	}

	return &GenerateRecoveryCodesResponse{
		Codes: codes,
	}, nil
}

func (s *Service) MarkDevicePrimary(userID uuid.UUID, deviceID uuid.UUID) error {
	return s.db.Transaction(func(tx *gorm.DB) error {
		if err := tx.Model(&database.MFADevice{}).
			Where("user_id = ?", userID).
			Update("is_primary", false).Error; err != nil {
			return err
		}

		result := tx.Model(&database.MFADevice{}).
			Where("id = ? AND user_id = ?", deviceID, userID).
			Update("is_primary", true)

		if result.Error != nil {
			return result.Error
		}

		if result.RowsAffected == 0 {
			return ErrDeviceNotFound
		}

		return nil
	})
}
