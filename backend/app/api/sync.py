from typing import Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from datetime import datetime

from app.core.database import get_db
from app.api.auth import get_current_active_user
from app.models.user import User
from app.models.room import Room, RoomMember
from app.models.message import Message
from app.models.schemas import (
    SyncRequest,
    SyncResponse,
    MessageResponse,
    RoomResponse,
)


router = APIRouter()


@router.post("", response_model=SyncResponse)
async def sync(
    sync_data: SyncRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    rooms_query = (
        select(Room)
        .join(RoomMember)
        .where(RoomMember.user_id == current_user.id)
        .where(RoomMember.membership == "join")
    )
    
    if sync_data.since:
        try:
            since_time = datetime.fromisoformat(sync_data.since)
            rooms_query = rooms_query.where(Room.updated_at > since_time)
        except ValueError:
            pass
    
    rooms_result = await db.execute(rooms_query)
    rooms = rooms_result.scalars().all()
    
    joined_rooms = {}
    for room in rooms:
        messages_query = (
            select(Message)
            .where(Message.room_id == room.id)
            .where(Message.is_deleted == False)
            .order_by(Message.created_at.desc())
            .limit(50)
        )
        
        if sync_data.since:
            try:
                since_time = datetime.fromisoformat(sync_data.since)
                messages_query = messages_query.where(Message.created_at > since_time)
            except ValueError:
                pass
        
        messages_result = await db.execute(messages_query)
        messages = messages_result.scalars().all()
        
        member_count_query = (
            select(RoomMember)
            .where(RoomMember.room_id == room.id)
            .where(RoomMember.membership == "join")
        )
        member_count_result = await db.execute(member_count_query)
        member_count = len(member_count_result.scalars().all())
        
        joined_rooms[room.id] = {
            "summary": {
                "room_id": room.id,
                "name": room.name,
                "room_type": room.room_type.value,
                "is_encrypted": room.is_encrypted,
                "member_count": member_count,
            },
            "state": [],
            "timeline": {
                "events": [
                    {
                        "event_id": msg.event_id or msg.id,
                        "type": "m.room.message",
                        "sender": msg.sender_id,
                        "origin_server_ts": int(msg.created_at.timestamp() * 1000),
                        "content": {
                            "msgtype": msg.message_type.value,
                            "body": msg.content or "",
                            "encrypted": msg.is_encrypted,
                            "encrypted_content": msg.encrypted_content,
                        } if not msg.is_encrypted else {
                            "algorithm": "megolm.v1.aes-sha2",
                            "sender_key": "",
                            "ciphertext": msg.encrypted_content or "",
                            "device_id": "",
                            "session_id": "",
                        },
                        "unsigned": {
                            "age": int((datetime.utcnow() - msg.created_at).total_seconds() * 1000)
                        }
                    }
                    for msg in reversed(messages)
                ],
                "limited": len(messages) >= 50,
                "prev_batch": None,
            },
            "ephemeral": [],
            "account_data": [],
            "unread_notifications": {
                "notification_count": 0,
                "highlight_count": 0,
            }
        }
    
    invites_query = (
        select(Room, RoomMember)
        .join(RoomMember)
        .where(RoomMember.user_id == current_user.id)
        .where(RoomMember.membership == "invite")
    )
    invites_result = await db.execute(invites_query)
    invites = invites_result.all()
    
    invited_rooms = {}
    for room, member in invites:
        invited_rooms[room.id] = {
            "invite_state": {
                "events": [
                    {
                        "type": "m.room.member",
                        "sender": member.invited_by or "",
                        "state_key": current_user.id,
                        "content": {
                            "membership": "invite",
                            "displayname": current_user.display_name or current_user.username,
                        }
                    }
                ]
            }
        }
    
    next_batch = datetime.utcnow().isoformat()
    
    return SyncResponse(
        next_batch=next_batch,
        rooms={
            "join": joined_rooms,
            "invite": invited_rooms,
            "leave": {},
        },
        presence={},
        account_data={},
        to_device={},
        device_lists={},
    )


@router.get("/initial")
async def initial_sync(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> dict[str, Any]:
    rooms_query = (
        select(Room)
        .join(RoomMember)
        .where(RoomMember.user_id == current_user.id)
        .where(RoomMember.membership == "join")
        .order_by(Room.updated_at.desc())
    )
    
    rooms_result = await db.execute(rooms_query)
    rooms = rooms_result.scalars().all()
    
    rooms_data = []
    for room in rooms:
        member_count_query = (
            select(RoomMember)
            .where(RoomMember.room_id == room.id)
            .where(RoomMember.membership == "join")
        )
        member_count_result = await db.execute(member_count_query)
        member_count = len(member_count_result.scalars().all())
        
        messages_query = (
            select(Message)
            .where(Message.room_id == room.id)
            .where(Message.is_deleted == False)
            .order_by(Message.created_at.desc())
            .limit(20)
        )
        messages_result = await db.execute(messages_query)
        messages = messages_result.scalars().all()
        
        latest_message = None
        if messages:
            latest = messages[0]
            latest_message = {
                "id": latest.id,
                "sender_id": latest.sender_id,
                "content": latest.content if not latest.is_encrypted else "[Encrypted]",
                "message_type": latest.message_type.value,
                "is_encrypted": latest.is_encrypted,
                "created_at": latest.created_at.isoformat(),
            }
        
        rooms_data.append({
            "id": room.id,
            "room_type": room.room_type.value,
            "name": room.name,
            "description": room.description,
            "avatar_url": room.avatar_url,
            "is_encrypted": room.is_encrypted,
            "member_count": member_count,
            "latest_message": latest_message,
            "created_at": room.created_at.isoformat(),
            "updated_at": room.updated_at.isoformat(),
        })
    
    return {
        "next_batch": datetime.utcnow().isoformat(),
        "rooms": rooms_data,
        "user": {
            "id": current_user.id,
            "username": current_user.username,
            "display_name": current_user.display_name,
            "avatar_url": current_user.avatar_url,
            "status_message": current_user.status_message,
        }
    }
