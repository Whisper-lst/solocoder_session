from typing import Any, Optional
import uuid
import json
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from datetime import datetime, timedelta

from app.core.database import get_db
from app.api.auth import get_current_active_user
from app.models.user import User
from app.models.keys import UserKey, Session
from app.models.schemas import (
    DeviceKeysUpload,
    IdentityKeyUpload,
    SignedPreKeyUpload,
    OneTimePreKeyUpload,
    KeyBundleResponse,
)


router = APIRouter()


@router.post("/upload")
async def upload_keys(
    keys_data: DeviceKeysUpload,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> dict[str, Any]:
    identity_key = UserKey(
        id=str(uuid.uuid4()),
        user_id=current_user.id,
        key_type="identity",
        key_id=f"identity:{current_user.id}",
        public_key=keys_data.identity_key.public_key,
        signature=keys_data.identity_key.signature,
        is_signed=True,
    )
    
    existing_identity = await db.execute(
        select(UserKey).where(
            and_(
                UserKey.user_id == current_user.id,
                UserKey.key_type == "identity"
            )
        )
    )
    existing = existing_identity.scalar_one_or_none()
    if existing:
        await db.delete(existing)
    
    db.add(identity_key)
    
    signed_pre_key = UserKey(
        id=str(uuid.uuid4()),
        user_id=current_user.id,
        key_type="signed_pre_key",
        key_id=keys_data.signed_pre_key.key_id,
        public_key=keys_data.signed_pre_key.public_key,
        signature=keys_data.signed_pre_key.signature,
        is_signed=True,
    )
    
    existing_signed = await db.execute(
        select(UserKey).where(
            and_(
                UserKey.user_id == current_user.id,
                UserKey.key_type == "signed_pre_key"
            )
        )
    )
    existing_s = existing_signed.scalar_one_or_none()
    if existing_s:
        await db.delete(existing_s)
    
    db.add(signed_pre_key)
    
    for otpk in keys_data.one_time_pre_keys:
        existing_otpk = await db.execute(
            select(UserKey).where(
                and_(
                    UserKey.user_id == current_user.id,
                    UserKey.key_type == "one_time_pre_key",
                    UserKey.key_id == otpk.key_id
                )
            )
        )
        if existing_otpk.scalar_one_or_none():
            continue
        
        new_otpk = UserKey(
            id=str(uuid.uuid4()),
            user_id=current_user.id,
            key_type="one_time_pre_key",
            key_id=otpk.key_id,
            public_key=otpk.public_key,
            is_used=False,
            expires_at=datetime.utcnow() + timedelta(days=30),
        )
        db.add(new_otpk)
    
    await db.commit()
    
    return {
        "message": "Keys uploaded successfully",
        "one_time_pre_keys_count": len(keys_data.one_time_pre_keys)
    }


@router.get("/count")
async def get_key_counts(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> dict[str, int]:
    identity_count = await db.execute(
        select(UserKey).where(
            and_(
                UserKey.user_id == current_user.id,
                UserKey.key_type == "identity"
            )
        )
    )
    
    signed_count = await db.execute(
        select(UserKey).where(
            and_(
                UserKey.user_id == current_user.id,
                UserKey.key_type == "signed_pre_key"
            )
        )
    )
    
    otpk_count = await db.execute(
        select(UserKey).where(
            and_(
                UserKey.user_id == current_user.id,
                UserKey.key_type == "one_time_pre_key",
                UserKey.is_used == False
            )
        )
    )
    
    return {
        "identity_keys": len(identity_count.scalars().all()),
        "signed_pre_keys": len(signed_count.scalars().all()),
        "one_time_pre_keys": len(otpk_count.scalars().all()),
    }


@router.get("/claim/{user_id}", response_model=KeyBundleResponse)
async def claim_key_bundle(
    user_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot claim your own key bundle"
        )
    
    target_user_result = await db.execute(
        select(User).where(User.id == user_id)
    )
    target_user = target_user_result.scalar_one_or_none()
    
    if not target_user or not target_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    identity_key_result = await db.execute(
        select(UserKey).where(
            and_(
                UserKey.user_id == user_id,
                UserKey.key_type == "identity"
            )
        )
    )
    identity_key = identity_key_result.scalar_one_or_none()
    
    if not identity_key:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User has not uploaded identity key"
        )
    
    signed_pre_key_result = await db.execute(
        select(UserKey).where(
            and_(
                UserKey.user_id == user_id,
                UserKey.key_type == "signed_pre_key"
            )
        )
    )
    signed_pre_key = signed_pre_key_result.scalar_one_or_none()
    
    if not signed_pre_key:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User has not uploaded signed pre-key"
        )
    
    one_time_pre_key_result = await db.execute(
        select(UserKey).where(
            and_(
                UserKey.user_id == user_id,
                UserKey.key_type == "one_time_pre_key",
                UserKey.is_used == False
            )
        ).limit(1)
    )
    one_time_pre_key = one_time_pre_key_result.scalar_one_or_none()
    
    if one_time_pre_key:
        one_time_pre_key.is_used = True
        one_time_pre_key.used_at = datetime.utcnow()
        await db.commit()
    
    return KeyBundleResponse(
        identity_key=identity_key.public_key,
        signed_pre_key={
            "key_id": signed_pre_key.key_id,
            "public_key": signed_pre_key.public_key,
            "signature": signed_pre_key.signature,
        },
        one_time_pre_key={
            "key_id": one_time_pre_key.key_id,
            "public_key": one_time_pre_key.public_key,
        } if one_time_pre_key else None,
        user_id=user_id,
    )


@router.post("/session/save")
async def save_session(
    session_id: str,
    recipient_id: str,
    session_data: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> dict[str, str]:
    existing_session_result = await db.execute(
        select(Session).where(
            and_(
                Session.session_id == session_id,
                Session.sender_id == current_user.id,
                Session.recipient_id == recipient_id
            )
        )
    )
    existing_session = existing_session_result.scalar_one_or_none()
    
    if existing_session:
        existing_session.session_data = session_data
        existing_session.is_active = True
    else:
        new_session = Session(
            id=str(uuid.uuid4()),
            session_id=session_id,
            sender_id=current_user.id,
            recipient_id=recipient_id,
            session_data=session_data,
        )
        db.add(new_session)
    
    await db.commit()
    
    return {"message": "Session saved successfully"}


@router.get("/session/{recipient_id}")
async def get_session(
    recipient_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> dict[str, Any]:
    session_result = await db.execute(
        select(Session).where(
            and_(
                Session.sender_id == current_user.id,
                Session.recipient_id == recipient_id,
                Session.is_active == True
            )
        ).order_by(Session.updated_at.desc())
    )
    sessions = session_result.scalars().all()
    
    return {
        "sessions": [
            {
                "session_id": s.session_id,
                "session_data": s.session_data,
                "version": s.version,
                "updated_at": s.updated_at.isoformat()
            }
            for s in sessions
        ]
    }
