from datetime import datetime
from sqlalchemy import String, DateTime, Boolean, Text, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
import enum
from app.core.database import Base


class RoomType(str, enum.Enum):
    DIRECT = "direct"
    GROUP = "group"
    PUBLIC = "public"


class RoomMemberRole(str, enum.Enum):
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"


class Room(Base):
    __tablename__ = "rooms"
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True, index=True)
    room_type: Mapped[RoomType] = mapped_column(SQLEnum(RoomType), default=RoomType.DIRECT)
    
    name: Mapped[str | None] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(Text)
    avatar_url: Mapped[str | None] = mapped_column(Text)
    
    is_encrypted: Mapped[bool] = mapped_column(Boolean, default=True)
    encryption_algorithm: Mapped[str] = mapped_column(String(50), default="megolm.v1")
    
    creator_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    
    is_public: Mapped[bool] = mapped_column(Boolean, default=False)
    join_rule: Mapped[str] = mapped_column(String(20), default="invite")
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    members = relationship("RoomMember", back_populates="room", cascade="all, delete-orphan")
    messages = relationship("Message", back_populates="room", cascade="all, delete-orphan")
    
    def __repr__(self) -> str:
        return f"<Room {self.id}:{self.room_type}>"


class RoomMember(Base):
    __tablename__ = "room_members"
    
    id: Mapped[str] = mapped_column(String(36), primary_key=True, index=True)
    room_id: Mapped[str] = mapped_column(String(36), ForeignKey("rooms.id"), nullable=False, index=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    
    role: Mapped[RoomMemberRole] = mapped_column(SQLEnum(RoomMemberRole), default=RoomMemberRole.MEMBER)
    
    display_name: Mapped[str | None] = mapped_column(String(100))
    avatar_url: Mapped[str | None] = mapped_column(Text)
    
    membership: Mapped[str] = mapped_column(String(20), default="join")
    
    invited_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"))
    invited_at: Mapped[datetime | None] = mapped_column(DateTime)
    
    joined_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    left_at: Mapped[datetime | None] = mapped_column(DateTime)
    
    room = relationship("Room", back_populates="members")
    user = relationship("User", back_populates="rooms")
    
    def __repr__(self) -> str:
        return f"<RoomMember {self.user_id} in {self.room_id}>"
