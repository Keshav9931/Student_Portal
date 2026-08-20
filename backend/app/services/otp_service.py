"""
Generating, storing, rate-limiting, and verifying one-time passcodes.
OTPs are always stored hashed, never in plaintext.
"""
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import generate_otp, hash_otp, verify_otp_hash
from app.models.otp import OTPCode, OTPPurpose
from app.models.user import User
from app.services.email_service import send_otp_email


async def _latest_unused_otp(db: AsyncSession, user_id, purpose: OTPPurpose) -> OTPCode | None:
    result = await db.execute(
        select(OTPCode)
        .where(OTPCode.user_id == user_id, OTPCode.purpose == purpose, OTPCode.used.is_(False))
        .order_by(OTPCode.created_at.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()


async def issue_otp(db: AsyncSession, user: User, purpose: OTPPurpose, enforce_cooldown: bool = True) -> None:
    """Creates a new OTP, invalidates any prior unused one for the same purpose, and emails it."""
    now = datetime.now(timezone.utc)

    if enforce_cooldown:
        existing = await _latest_unused_otp(db, user.id, purpose)
        if existing:
            existing_created = existing.created_at
            if existing_created.tzinfo is None:
                existing_created = existing_created.replace(tzinfo=timezone.utc)
            seconds_since = (now - existing_created).total_seconds()
            if seconds_since < settings.OTP_RESEND_COOLDOWN_SECONDS:
                wait = int(settings.OTP_RESEND_COOLDOWN_SECONDS - seconds_since)
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=f"Please wait {wait}s before requesting another code.",
                )
            # Invalidate the old one so only the newest code is valid.
            existing.used = True

    otp_plain = generate_otp()
    otp_record = OTPCode(
        user_id=user.id,
        otp_hash=hash_otp(otp_plain),
        purpose=purpose,
        expires_at=now + timedelta(minutes=settings.OTP_EXPIRE_MINUTES),
    )
    db.add(otp_record)
    await db.commit()

    await send_otp_email(user.email, otp_plain, purpose, settings.OTP_EXPIRE_MINUTES)


async def verify_otp(db: AsyncSession, user: User, purpose: OTPPurpose, otp_plain: str) -> OTPCode:
    """Validates an OTP: exists, not expired, not used, attempts not exceeded. Raises HTTPException otherwise."""
    otp_record = await _latest_unused_otp(db, user.id, purpose)

    if otp_record is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired code.")

    now = datetime.now(timezone.utc)
    expires_at = otp_record.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if expires_at < now:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired code.")

    if otp_record.attempts >= settings.OTP_MAX_ATTEMPTS:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many incorrect attempts. Please request a new code.",
        )

    if not verify_otp_hash(otp_plain, otp_record.otp_hash):
        otp_record.attempts += 1
        await db.commit()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired code.")

    otp_record.used = True
    await db.commit()
    return otp_record
