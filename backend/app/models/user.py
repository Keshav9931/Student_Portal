import uuid
from datetime import datetime
from typing import Optional
from app.db.base_class import Base

from sqlalchemy import Boolean, DateTime, Integer, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

class User(Base):
    """
    A single unified account. Anyone (student, provider, agent, etc.) uses
    the same login. There is no separate role-gated table right now -- the
    optional `roles` field just tags what the person is for later features,
    it does not restrict anything in this auth-only slice.
    """

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)

    # Nullable because Google-only accounts never set a local password.
    password_hash: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # Google's stable per-user identifier (the JWT `sub` claim). Set only for
    # accounts that have signed in with Google at least once; null for
    # accounts created via normal email/password registration.
    google_id: Mapped[Optional[str]] = mapped_column(String(255), unique=True, index=True, nullable=True)

    # Profile fields sourced from Google (kept in sync on every Google
    # login). Null for accounts that have never signed in with Google.
    avatar_url: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    given_name: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    family_name: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)

    # Free-form, comma-separated tags such as "student,provider". Not enforced here.
    roles: Mapped[str] = mapped_column(String(255), default="user", server_default="user")

    # TOTP (authenticator-app) 2FA. The secret is never stored in plaintext --
    # it is Fernet-encrypted (see app.services.totp_service) using
    # TOTP_ENCRYPTION_KEY, a server-only env var never exposed to the client.
    # Null until the user starts setup; `totp_enabled` only flips to True
    # once they've proven possession of the secret with a valid code.
    totp_secret_encrypted: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    totp_enabled: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    # The last time-step whose code was accepted, so the exact same
    # authenticator code can't be replayed twice inside its 30s window.
    totp_last_used_step: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    refresh_tokens = relationship("RefreshToken", back_populates="user", cascade="all, delete-orphan")
    otp_codes = relationship("OTPCode", back_populates="user", cascade="all, delete-orphan")
