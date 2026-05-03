from typing import Any, Optional
import uuid
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from datetime import datetime

from app.core.database import get_db
from app.api.auth import get_current_active_user
from app.models.user import User
from app.models.room import Room, RoomMember
from app.models.message import Message, VoiceMessage, MessageType, MessageStatus
from app.models.schemas import (
    MessageCreate,
    MessageResponse,
    VoiceMessageCreate,
    VoiceMessageResponse,
)


router = APIRouter()


async def verify_room_membership(
    user_id: str,
    room_id: str,
    db: AsyncSession
) -> bool:
    query = (
        select(RoomMember)
        .where(RoomMember.room_id == room_id)
        .where(RoomMember.user_id == user_id)
        .where(RoomMember.membership == "join")
    )
    result = await db.execute(query)
    return result.scalar_one_or_none() is not None


@router.post("", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
async def send_message(
    message_data: MessageCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    is_member = await verify_room_membership(
        current_user.id,
        message_data.room_id,
        db
    )
    
    if not is_member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this room"
        )
    
    if message_data.is_ephemeral and message_data.expires_at is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ephemeral messages require an expiration time"
        )
    
    new_message = Message(
        id=str(uuid.uuid4()),
        event_id=f"${uuid.uuid4()}:local",
        room_id=message_data.room_id,
        sender_id=current_user.id,
        message_type=message_data.message_type,
        status=MessageStatus.SENT,
        content=message_data.content,
        encrypted_content=message_data.encrypted_content,
        encryption_info=message_data.encryption_info,
        is_encrypted=message_data.is_encrypted,
        is_ephemeral=message_data.is_ephemeral,
        expires_at=message_data.expires_at,
        reply_to_id=message_data.reply_to_id,
    )
    
    db.add(new_message)
    
    room_result = await db.execute(
        select(Room).where(Room.id == message_data.room_id)
    )
    room = room_result.scalar_one_or_none()
    if room:
        room.updated_at = datetime.utcnow()
    
    await db.commit()
    await db.refresh(new_message)
    
    return MessageResponse.model_validate(new_message)


@router.get("/room/{room_id}", response_model=list[MessageResponse])
async def get_room_messages(
    room_id: str,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    from_time: Optional[datetime] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    is_member = await verify_room_membership(
        current_user.id,
        room_id,
        db
    )
    
    if not is_member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this room"
        )
    
    query = (
        select(Message)
        .where(Message.room_id == room_id)
        .where(Message.is_deleted == False)
    )
    
    if from_time:
        query = query.where(Message.created_at > from_time)
    
    query = query.order_by(Message.created_at.desc()).offset(offset).limit(limit)
    
    result = await db.execute(query)
    messages = result.scalars().all()
    
    return [MessageResponse.model_validate(msg) for msg in reversed(messages)]


@router.get("/{message_id}", response_model=MessageResponse)
async def get_message(
    message_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    result = await db.execute(
        select(Message).where(Message.id == message_id)
    )
    message = result.scalar_one_or_none()
    
    if not message:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Message not found"
        )
    
    is_member = await verify_room_membership(
        current_user.id,
        message.room_id,
        db
    )
    
    if not is_member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this room"
        )
    
    return MessageResponse.model_validate(message)


@router.put("/{message_id}", response_model=MessageResponse)
async def edit_message(
    message_id: str,
    new_content: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    result = await db.execute(
        select(Message).where(Message.id == message_id)
    )
    message = result.scalar_one_or_none()
    
    if not message:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Message not found"
        )
    
    if message.sender_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only edit your own messages"
        )
    
    message.content = new_content
    message.is_edited = True
    
    await db.commit()
    await db.refresh(message)
    
    return MessageResponse.model_validate(message)


@router.delete("/{message_id}")
async def delete_message(
    message_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> dict[str, str]:
    result = await db.execute(
        select(Message).where(Message.id == message_id)
    )
    message = result.scalar_one_or_none()
    
    if not message:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Message not found"
        )
    
    if message.sender_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only delete your own messages"
        )
    
    message.is_deleted = True
    message.content = None
    message.encrypted_content = None
    
    await db.commit()
    
    return {"message": "Message deleted successfully"}


@router.post("/voice", response_model=VoiceMessageResponse, status_code=status.HTTP_201_CREATED)
async def create_voice_message(
    voice_data: VoiceMessageCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    message_result = await db.execute(
        select(Message).where(Message.id == voice_data.message_id)
    )
    message = message_result.scalar_one_or_none()
    
    if not message:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Message not found"
        )
    
    if message.sender_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only attach voice messages to your own messages"
        )
    
    existing_voice = await db.execute(
        select(VoiceMessage).where(VoiceMessage.message_id == voice_data.message_id)
    )
    if existing_voice.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Voice message already exists for this message"
        )
    
    new_voice = VoiceMessage(
        id=str(uuid.uuid4()),
        message_id=voice_data.message_id,
        duration_ms=voice_data.duration_ms,
        mime_type=voice_data.mime_type,
        file_size=voice_data.file_size,
        file_url=voice_data.file_url,
        file_hash=voice_data.file_hash,
        is_encrypted=voice_data.is_encrypted,
        encryption_key=voice_data.encryption_key,
        encryption_iv=voice_data.encryption_iv,
        waveform_data=voice_data.waveform_data,
    )
    
    db.add(new_voice)
    await db.commit()
    await db.refresh(new_voice)
    
    return VoiceMessageResponse.model_validate(new_voice)


@router.get("/voice/{message_id}", response_model=VoiceMessageResponse)
async def get_voice_message(
    message_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    message_result = await db.execute(
        select(Message).where(Message.id == message_id)
    )
    message = message_result.scalar_one_or_none()
    
    if not message:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Message not found"
        )
    
    is_member = await verify_room_membership(
        current_user.id,
        message.room_id,
        db
    )
    
    if not is_member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this room"
        )
    
    voice_result = await db.execute(
        select(VoiceMessage).where(VoiceMessage.message_id == message_id)
    )
    voice_message = voice_result.scalar_one_or_none()
    
    if not voice_message:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Voice message not found"
        )
    
    return VoiceMessageResponse.model_validate(voice_message)


@router.post("/{message_id}/read")
async def mark_message_read(
    message_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> dict[str, str]:
    result = await db.execute(
        select(Message).where(Message.id == message_id)
    )
    message = result.scalar_one_or_none()
    
    if not message:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Message not found"
        )
    
    if message.status == MessageStatus.SENT:
        message.status = MessageStatus.DELIVERED
        await db.commit()
    
    return {"message": "Message marked as delivered"}
