from datetime import datetime
from sqlalchemy import String, DateTime, Boolean, Text, ForeignKey, LargeBinary, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
import enum
from app.core.database import Base


class MessageType(str, enum.Enum):
    TEXT = "text"
    IMAGE = "image"
    FILE = "file"
    VOICE = "voice"
    VIDEO = "video"
    LOCATION = "location"
    STICKER = "sticker"
    ENCRYPTED = "encrypted"
    ROOM_EVENT = "room_event"


class MessageStatus(str, enum.Enum):
    SENDING = "sending"
    SENT = "sent"
    DELIVERED = "delivered"
    READ = "read"
    FAILED = "failed"


class Message(Base):
    __tablename__ = "messages"
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True, index=True)
    event_id: Mapped[str | None] = mapped_column(String(100), unique=True, index=True)
    
    room_id: Mapped[str] = mapped_column(String(36), ForeignKey("rooms.id"), nullable=False, index=True)
    sender_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    
    message_type: Mapped[MessageType] = mapped_column(SQLEnum(MessageType), default=MessageType.TEXT)
    status: Mapped[MessageStatus] = mapped_column(SQLEnum(MessageStatus), default=MessageStatus.SENT)
    
    content: Mapped[str | None] = mapped_column(Text)
    
    encrypted_content: Mapped[str | None] = mapped_column(Text)
    encryption_info: Mapped[str | None] = mapped_column(Text)
    
    is_encrypted: Mapped[bool] = mapped_column(Boolean, default=False)
    is_edited: Mapped[bool] = mapped_column(Boolean, default=False)
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False)
    is_ephemeral: Mapped[bool] = mapped_column(Boolean, default=False)
    
    expires_at: Mapped[datetime | None] = mapped_column(DateTime)
    
    reply_to_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("messages.id"))
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    room = relationship("Room", back_populates="messages")
    sender = relationship("User", back_populates="sent_messages", foreign_keys=[sender_id])
    voice_message = relationship("VoiceMessage", back_populates="message", uselist=False, cascade="all, delete-orphan")
    
    def __repr__(self) -> str:
        return f"<Message {self.id} type:{self.message_type}>"


class VoiceMessage(Base):
    __tablename__ = "voice_messages"
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True, index=True)
    message_id: Mapped[str] = mapped_column(String(36), ForeignKey("messages.id"), nullable=False, unique=True, index=True)
    
    duration_ms: Mapped[int] = mapped_column(default=0)
    mime_type: Mapped[str] = mapped_column(String(50), default="audio/ogg")
    file_size: Mapped[int] = mapped_column(default=0)
    
    file_url: Mapped[str | None] = mapped_column(Text)
    file_hash: Mapped[str | None] = mapped_column(String(128))
    
    is_encrypted: Mapped[bool] = mapped_column(Boolean, default=True)
    encryption_key: Mapped[str | None] = mapped_column(Text)
    encryption_iv: Mapped[str | None] = mapped_column(String(100))
    
    waveform_data: Mapped[str | None] = mapped_column(Text)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    
    message = relationship("Message", back_populates="voice_message")
    
    def __repr__(self) -> str:
        return f"<VoiceMessage {self.id} duration:{self.duration_ms}ms>"
