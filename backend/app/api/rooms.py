from typing import Any, Optional
import uuid
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from sqlalchemy.orm import selectinload
from datetime import datetime

from app.core.database import get_db
from app.api.auth import get_current_active_user
from app.models.user import User
from app.models.room import Room, RoomMember, RoomType, RoomMemberRole
from app.models.message import Message
from app.models.schemas import (
    RoomCreate,
    RoomResponse,
    RoomMemberResponse,
)


router = APIRouter()


@router.post("", response_model=RoomResponse, status_code=status.HTTP_201_CREATED)
async def create_room(
    room_data: RoomCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    if room_data.room_type == RoomType.DIRECT and len(room_data.invited_users) != 1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Direct chat must have exactly one other participant"
        )
    
    if room_data.room_type == RoomType.DIRECT:
        other_user_id = room_data.invited_users[0]
        existing_dm_query = (
            select(Room)
            .where(Room.room_type == RoomType.DIRECT)
            .join(RoomMember)
            .where(
                or_(
                    RoomMember.user_id == current_user.id,
                    RoomMember.user_id == other_user_id
                )
            )
            .group_by(Room.id)
            .having(func.count(RoomMember.id) == 2)
        )
        from sqlalchemy import func
        existing_dm_query = (
            select(Room)
            .where(Room.room_type == RoomType.DIRECT)
            .join(RoomMember)
            .where(RoomMember.user_id.in_([current_user.id, other_user_id]))
            .group_by(Room.id)
            .having(func.count(RoomMember.id) == 2)
        )
        result = await db.execute(existing_dm_query)
        existing_dm = result.scalar_one_or_none()
        
        if existing_dm:
            return RoomResponse(
                id=existing_dm.id,
                room_type=existing_dm.room_type,
                name=existing_dm.name,
                description=existing_dm.description,
                avatar_url=existing_dm.avatar_url,
                is_encrypted=existing_dm.is_encrypted,
                creator_id=existing_dm.creator_id,
                is_public=existing_dm.is_public,
                created_at=existing_dm.created_at,
                updated_at=existing_dm.updated_at,
                member_count=2,
            )
    
    new_room = Room(
        id=str(uuid.uuid4()),
        room_type=room_data.room_type,
        name=room_data.name,
        description=room_data.description,
        is_encrypted=room_data.is_encrypted,
        creator_id=current_user.id,
        is_public=room_data.is_public,
    )
    
    db.add(new_room)
    
    owner_member = RoomMember(
        id=str(uuid.uuid4()),
        room_id=new_room.id,
        user_id=current_user.id,
        role=RoomMemberRole.OWNER,
        membership="join",
    )
    db.add(owner_member)
    
    for invited_user_id in room_data.invited_users:
        user_result = await db.execute(
            select(User).where(User.id == invited_user_id)
        )
        user = user_result.scalar_one_or_none()
        
        if user and user.is_active:
            invited_member = RoomMember(
                id=str(uuid.uuid4()),
                room_id=new_room.id,
                user_id=invited_user_id,
                role=RoomMemberRole.MEMBER,
                membership="invite",
                invited_by=current_user.id,
                invited_at=datetime.utcnow(),
            )
            db.add(invited_member)
    
    await db.commit()
    await db.refresh(new_room)
    
    return RoomResponse(
        id=new_room.id,
        room_type=new_room.room_type,
        name=new_room.name,
        description=new_room.description,
        avatar_url=new_room.avatar_url,
        is_encrypted=new_room.is_encrypted,
        creator_id=new_room.creator_id,
        is_public=new_room.is_public,
        created_at=new_room.created_at,
        updated_at=new_room.updated_at,
        member_count=1 + len(room_data.invited_users),
    )


@router.get("", response_model=list[RoomResponse])
async def get_my_rooms(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    query = (
        select(Room)
        .join(RoomMember)
        .where(RoomMember.user_id == current_user.id)
        .where(RoomMember.membership == "join")
        .order_by(Room.updated_at.desc())
    )
    
    result = await db.execute(query)
    rooms = result.scalars().all()
    
    room_responses = []
    for room in rooms:
        member_count_query = (
            select(RoomMember)
            .where(RoomMember.room_id == room.id)
            .where(RoomMember.membership == "join")
        )
        member_count_result = await db.execute(member_count_query)
        member_count = len(member_count_result.scalars().all())
        
        room_responses.append(RoomResponse(
            id=room.id,
            room_type=room.room_type,
            name=room.name,
            description=room.description,
            avatar_url=room.avatar_url,
            is_encrypted=room.is_encrypted,
            creator_id=room.creator_id,
            is_public=room.is_public,
            created_at=room.created_at,
            updated_at=room.updated_at,
            member_count=member_count,
        ))
    
    return room_responses


@router.get("/{room_id}", response_model=RoomResponse)
async def get_room(
    room_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    membership_query = (
        select(RoomMember)
        .where(RoomMember.room_id == room_id)
        .where(RoomMember.user_id == current_user.id)
    )
    membership_result = await db.execute(membership_query)
    membership = membership_result.scalar_one_or_none()
    
    if not membership or membership.membership != "join":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this room"
        )
    
    result = await db.execute(select(Room).where(Room.id == room_id))
    room = result.scalar_one_or_none()
    
    if not room:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Room not found"
        )
    
    member_count_query = (
        select(RoomMember)
        .where(RoomMember.room_id == room.id)
        .where(RoomMember.membership == "join")
    )
    member_count_result = await db.execute(member_count_query)
    member_count = len(member_count_result.scalars().all())
    
    return RoomResponse(
        id=room.id,
        room_type=room.room_type,
        name=room.name,
        description=room.description,
        avatar_url=room.avatar_url,
        is_encrypted=room.is_encrypted,
        creator_id=room.creator_id,
        is_public=room.is_public,
        created_at=room.created_at,
        updated_at=room.updated_at,
        member_count=member_count,
    )


@router.get("/{room_id}/members", response_model=list[RoomMemberResponse])
async def get_room_members(
    room_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    membership_query = (
        select(RoomMember)
        .where(RoomMember.room_id == room_id)
        .where(RoomMember.user_id == current_user.id)
    )
    membership_result = await db.execute(membership_query)
    membership = membership_result.scalar_one_or_none()
    
    if not membership or membership.membership != "join":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this room"
        )
    
    query = (
        select(RoomMember, User)
        .join(User, RoomMember.user_id == User.id)
        .where(RoomMember.room_id == room_id)
        .where(RoomMember.membership == "join")
    )
    
    result = await db.execute(query)
    rows = result.all()
    
    member_responses = []
    for member, user in rows:
        member_responses.append(RoomMemberResponse(
            id=member.id,
            user_id=member.user_id,
            room_id=member.room_id,
            role=member.role,
            membership=member.membership,
            display_name=member.display_name or user.display_name,
            avatar_url=member.avatar_url or user.avatar_url,
            joined_at=member.joined_at,
        ))
    
    return member_responses


@router.post("/{room_id}/join")
async def join_room(
    room_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> dict[str, str]:
    result = await db.execute(select(Room).where(Room.id == room_id))
    room = result.scalar_one_or_none()
    
    if not room:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Room not found"
        )
    
    existing_member_query = (
        select(RoomMember)
        .where(RoomMember.room_id == room_id)
        .where(RoomMember.user_id == current_user.id)
    )
    existing_member_result = await db.execute(existing_member_query)
    existing_member = existing_member_result.scalar_one_or_none()
    
    if existing_member:
        if existing_member.membership == "join":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Already a member of this room"
            )
        elif existing_member.membership == "invite":
            existing_member.membership = "join"
            existing_member.joined_at = datetime.utcnow()
            await db.commit()
            return {"message": "Joined room successfully"}
    
    if not room.is_public and room.join_rule != "public":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This room is not public. You need an invitation to join."
        )
    
    new_member = RoomMember(
        id=str(uuid.uuid4()),
        room_id=room_id,
        user_id=current_user.id,
        role=RoomMemberRole.MEMBER,
        membership="join",
    )
    
    db.add(new_member)
    await db.commit()
    
    return {"message": "Joined room successfully"}


@router.post("/{room_id}/leave")
async def leave_room(
    room_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> dict[str, str]:
    existing_member_query = (
        select(RoomMember)
        .where(RoomMember.room_id == room_id)
        .where(RoomMember.user_id == current_user.id)
    )
    existing_member_result = await db.execute(existing_member_query)
    existing_member = existing_member_result.scalar_one_or_none()
    
    if not existing_member or existing_member.membership != "join":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You are not a member of this room"
        )
    
    existing_member.membership = "leave"
    existing_member.left_at = datetime.utcnow()
    
    await db.commit()
    
    return {"message": "Left room successfully"}


@router.post("/{room_id}/invite/{user_id}")
async def invite_user(
    room_id: str,
    user_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> dict[str, str]:
    result = await db.execute(select(Room).where(Room.id == room_id))
    room = result.scalar_one_or_none()
    
    if not room:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Room not found"
        )
    
    inviter_query = (
        select(RoomMember)
        .where(RoomMember.room_id == room_id)
        .where(RoomMember.user_id == current_user.id)
        .where(RoomMember.membership == "join")
    )
    inviter_result = await db.execute(inviter_query)
    inviter = inviter_result.scalar_one_or_none()
    
    if not inviter:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this room"
        )
    
    user_result = await db.execute(select(User).where(User.id == user_id))
    user = user_result.scalar_one_or_none()
    
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    existing_member_query = (
        select(RoomMember)
        .where(RoomMember.room_id == room_id)
        .where(RoomMember.user_id == user_id)
    )
    existing_member_result = await db.execute(existing_member_query)
    existing_member = existing_member_result.scalar_one_or_none()
    
    if existing_member:
        if existing_member.membership == "join":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User is already a member of this room"
            )
        elif existing_member.membership == "invite":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User is already invited to this room"
            )
    
    new_invitation = RoomMember(
        id=str(uuid.uuid4()),
        room_id=room_id,
        user_id=user_id,
        role=RoomMemberRole.MEMBER,
        membership="invite",
        invited_by=current_user.id,
        invited_at=datetime.utcnow(),
    )
    
    db.add(new_invitation)
    await db.commit()
    
    return {"message": "Invitation sent successfully"}
