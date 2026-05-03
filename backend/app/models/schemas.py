from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel, Field, EmailStr, validator
from enum import Enum


class RoomType(str, Enum):
    DIRECT = "direct"
    GROUP = "group"
    PUBLIC = "public"


class RoomMemberRole(str, Enum):
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"


class MessageType(str, Enum):
    TEXT = "text"
    IMAGE = "image"
    FILE = "file"
    VOICE = "voice"
    VIDEO = "video"
    LOCATION = "location"
    STICKER = "sticker"
    ENCRYPTED = "encrypted"
    ROOM_EVENT = "room_event"


class MessageStatus(str, Enum):
    SENDING = "sending"
    SENT = "sent"
    DELIVERED = "delivered"
    READ = "read"
    FAILED = "failed"


class UserBase(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: Optional[EmailStr] = None
    display_name: Optional[str] = Field(None, max_length=100)


class UserCreate(UserBase):
    password: str = Field(..., min_length=8, max_length=128)


class UserLogin(BaseModel):
    username: str
    password: str


class UserUpdate(BaseModel):
    display_name: Optional[str] = Field(None, max_length=100)
    avatar_url: Optional[str] = None
    status_message: Optional[str] = Field(None, max_length=200)


class UserResponse(UserBase):
    id: str
    avatar_url: Optional[str] = None
    status_message: Optional[str] = None
    is_active: bool
    is_verified: bool
    last_seen: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse


class TokenPayload(BaseModel):
    sub: Optional[str] = None
    exp: Optional[int] = None


class IdentityKeyUpload(BaseModel):
    public_key: str
    signature: Optional[str] = None


class SignedPreKeyUpload(BaseModel):
    key_id: str
    public_key: str
    signature: str


class OneTimePreKeyUpload(BaseModel):
    key_id: str
    public_key: str


class DeviceKeysUpload(BaseModel):
    identity_key: IdentityKeyUpload
    signed_pre_key: SignedPreKeyUpload
    one_time_pre_keys: list[OneTimePreKeyUpload]


class KeyBundleResponse(BaseModel):
    identity_key: str
    signed_pre_key: dict[str, Any]
    one_time_pre_key: Optional[dict[str, Any]] = None
    user_id: str
    device_id: Optional[str] = None


class RoomCreate(BaseModel):
    room_type: RoomType = RoomType.DIRECT
    name: Optional[str] = None
    description: Optional[str] = None
    invited_users: list[str] = Field(default_factory=list)
    is_encrypted: bool = True
    is_public: bool = False


class RoomResponse(BaseModel):
    id: str
    room_type: RoomType
    name: Optional[str]
    description: Optional[str]
    avatar_url: Optional[str]
    is_encrypted: bool
    creator_id: str
    is_public: bool
    created_at: datetime
    updated_at: datetime
    member_count: int = 0

    class Config:
        from_attributes = True


class RoomMemberResponse(BaseModel):
    id: str
    user_id: str
    room_id: str
    role: RoomMemberRole
    membership: str
    display_name: Optional[str]
    avatar_url: Optional[str]
    joined_at: datetime

    class Config:
        from_attributes = True


class MessageCreate(BaseModel):
    room_id: str
    message_type: MessageType = MessageType.TEXT
    content: Optional[str] = None
    encrypted_content: Optional[str] = None
    encryption_info: Optional[str] = None
    is_encrypted: bool = False
    is_ephemeral: bool = False
    expires_at: Optional[datetime] = None
    reply_to_id: Optional[str] = None


class MessageResponse(BaseModel):
    id: str
    event_id: Optional[str]
    room_id: str
    sender_id: str
    message_type: MessageType
    status: MessageStatus
    content: Optional[str]
    encrypted_content: Optional[str]
    is_encrypted: bool
    is_edited: bool
    is_deleted: bool
    is_ephemeral: bool
    expires_at: Optional[datetime]
    reply_to_id: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class VoiceMessageCreate(BaseModel):
    message_id: str
    duration_ms: int
    mime_type: str = "audio/ogg"
    file_size: int
    file_url: str
    file_hash: str
    is_encrypted: bool = True
    encryption_key: Optional[str] = None
    encryption_iv: Optional[str] = None
    waveform_data: Optional[str] = None


class VoiceMessageResponse(BaseModel):
    id: str
    message_id: str
    duration_ms: int
    mime_type: str
    file_size: int
    file_url: str
    is_encrypted: bool
    waveform_data: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class EncryptedMessage(BaseModel):
    algorithm: str
    ciphertext: str
    sender_key: str
    device_id: Optional[str] = None
    session_id: Optional[str] = None


class SyncRequest(BaseModel):
    since: Optional[str] = None
    timeout: int = 30000
    filter: Optional[dict[str, Any]] = None


class SyncResponse(BaseModel):
    next_batch: str
    rooms: dict[str, Any]
    presence: dict[str, Any]
    account_data: dict[str, Any]
    to_device: dict[str, Any]
    device_lists: dict[str, Any]
