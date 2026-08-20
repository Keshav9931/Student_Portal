"""
Business logic for registration, login, token refresh, logout, and the
forgot/reset password flow.

Authentication supports two login methods for the same account:
1. Email + password
2. Google Sign-In

Google Sign-In is an optional login method. It does NOT replace the
user's existing password.

Google Sign-In doubles as Google Sign-Up: if no account exists yet with
the verified Google email, one is created automatically (pre-verified,
since Google already confirmed the email; no local password set). If an
email/password account already exists with that email, Google is linked
to it instead -- the existing password is left untouched.
"""

import uuid
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token
from jose import JWTError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import (
    TokenType,
    create_access_token,
    create_refresh_token,
    create_reset_token,
    decode_token_of_type,
    hash_password,
    hash_token,
    verify_password,
)
from app.models.otp import OTPPurpose
from app.models.refresh_token import RefreshToken
from app.models.user import User
from app.schemas.auth import RegisterRequest, ResetPasswordRequest
from app.services import totp_service
from app.services.otp_service import issue_otp, verify_otp


# Generic message used for forgot-password so the API does not reveal
# whether an email exists in the database.
GENERIC_FORGOT_PASSWORD_MESSAGE = (
    "If an account with that email exists, a password reset code has been sent."
)


# ---------------------------------------------------------------------------
# User lookup helpers
# ---------------------------------------------------------------------------

async def get_user_by_email(db: AsyncSession, email: str) -> User | None:
    result = await db.execute(
        select(User).where(User.email == email.lower())
    )
    return result.scalar_one_or_none()


async def get_user_by_id(db: AsyncSession, user_id: str) -> User | None:
    try:
        uid = uuid.UUID(user_id)
    except ValueError:
        return None

    result = await db.execute(
        select(User).where(User.id == uid)
    )
    return result.scalar_one_or_none()


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------

async def register_user(
    db: AsyncSession,
    payload: RegisterRequest,
) -> User:
    existing = await get_user_by_email(db, payload.email)

    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        full_name=payload.full_name,
        email=payload.email.lower(),
        password_hash=hash_password(payload.password),
        is_verified=False,
        is_active=True,
    )

    db.add(user)
    await db.commit()
    await db.refresh(user)

    # Normal registration requires email verification.
    await issue_otp(
        db,
        user,
        OTPPurpose.EMAIL_VERIFICATION,
        enforce_cooldown=False,
    )

    return user


# ---------------------------------------------------------------------------
# Email verification
# ---------------------------------------------------------------------------

async def verify_email(
    db: AsyncSession,
    email: str,
    otp: str,
) -> User:
    user = await get_user_by_email(db, email)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired code.",
        )

    if user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email is already verified.",
        )

    await verify_otp(
        db,
        user,
        OTPPurpose.EMAIL_VERIFICATION,
        otp,
    )

    user.is_verified = True

    await db.commit()
    await db.refresh(user)

    return user


async def resend_otp(
    db: AsyncSession,
    email: str,
    purpose: OTPPurpose,
) -> None:
    user = await get_user_by_email(db, email)

    if user is None:
        # Don't reveal whether the account exists.
        return

    if purpose == OTPPurpose.EMAIL_VERIFICATION and user.is_verified:
        return

    await issue_otp(db, user, purpose)


# ---------------------------------------------------------------------------
# Refresh token storage helpers
# ---------------------------------------------------------------------------

async def _store_refresh_token(
    db: AsyncSession,
    user: User,
    token: str,
) -> None:
    record = RefreshToken(
        user_id=user.id,
        token_hash=hash_token(token),
        expires_at=(
            datetime.now(timezone.utc)
            + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        ),
    )

    db.add(record)
    await db.commit()


async def _issue_token_pair(
    db: AsyncSession,
    user: User,
) -> tuple[str, str]:
    access_token = create_access_token(str(user.id))
    refresh_token = create_refresh_token(str(user.id))

    await _store_refresh_token(
        db,
        user,
        refresh_token,
    )

    return access_token, refresh_token


# ---------------------------------------------------------------------------
# Password Login
# ---------------------------------------------------------------------------

async def authenticate_user(
    db: AsyncSession,
    email: str,
    password: str,
) -> User:
    user = await get_user_by_email(db, email)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
        )

    # A password login is only possible when the account has a password.
    #
    # This can still happen for old Google-only accounts created by an
    # earlier version of the application. They should use the password
    # reset flow to create a local password.
    if user.password_hash is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
        )

    if not verify_password(password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated.",
        )

    if not user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Please verify your email before logging in.",
        )

    return user


async def login(
    db: AsyncSession,
    email: str,
    password: str,
) -> dict:
    user = await authenticate_user(
        db,
        email,
        password,
    )

    # Authenticator-app 2FA (per-user opt-in) takes priority over the
    # blanket email-OTP 2FA flag below -- a user who has explicitly set up
    # TOTP expects to be asked for their authenticator code, not an email.
    if user.totp_enabled:
        return {
            "otp_required": False,
            "totp_required": True,
            "message": "Enter the 6-digit code from your authenticator app.",
            "email": user.email,
        }

    if settings.ENABLE_LOGIN_2FA:
        await issue_otp(
            db,
            user,
            OTPPurpose.LOGIN_2FA,
            enforce_cooldown=False,
        )

        return {
            "otp_required": True,
            "message": "A login code has been sent to your email.",
            "email": user.email,
        }

    access_token, refresh_token = await _issue_token_pair(
        db,
        user,
    )

    return {
        "otp_required": False,
        "message": "Login successful.",
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }


async def verify_login_otp(
    db: AsyncSession,
    email: str,
    otp: str,
) -> dict:
    user = await get_user_by_email(db, email)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired code.",
        )

    await verify_otp(
        db,
        user,
        OTPPurpose.LOGIN_2FA,
        otp,
    )

    access_token, refresh_token = await _issue_token_pair(
        db,
        user,
    )

    return {
        "otp_required": False,
        "message": "Login successful.",
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }


# ---------------------------------------------------------------------------
# Google Sign-In
# ---------------------------------------------------------------------------

def _verify_google_id_token(token: str) -> dict:
    """
    Verify a Google-issued ID token.

    The token signature, expiry, issuer and audience are checked before
    trusting the token contents.
    """
    if not settings.google_client_ids:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Google Sign-In is not configured on the server.",
        )

    try:
        payload = google_id_token.verify_oauth2_token(
            token,
            google_requests.Request(),
        )
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Google sign-in token.",
        )

    if payload.get("aud") not in settings.google_client_ids:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Google sign-in token.",
        )

    if payload.get("iss") not in (
        "accounts.google.com",
        "https://accounts.google.com",
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Google sign-in token.",
        )

    if not payload.get("email_verified", False):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Your Google account's email is not verified.",
        )

    return payload


async def google_login(
    db: AsyncSession,
    google_id_token_str: str,
) -> dict:
    """
    Login (or sign up) using Google.

    IMPORTANT:
    Google is treated as an additional authentication method, not a
    replacement for the user's password.

    Behavior:

    1. If google_id is already linked -> log in.
    2. Otherwise find an existing account by email.
    3. If an existing account is found -> link Google to it while KEEPING
       the existing password.
    4. If no account exists -> create a brand-new account from the
       Google profile (pre-verified, no local password). This is the
       Google Sign-Up path for entirely new users.
    """

    payload = _verify_google_id_token(
        google_id_token_str
    )

    google_sub = payload["sub"]
    email = payload["email"].lower()

    full_name = (
        payload.get("name")
        or email.split("@")[0]
    )

    avatar_url = payload.get("picture")
    given_name = payload.get("given_name")
    family_name = payload.get("family_name")

    # ------------------------------------------------------------------
    # 1. Google account already linked
    # ------------------------------------------------------------------

    result = await db.execute(
        select(User).where(User.google_id == google_sub)
    )

    user = result.scalar_one_or_none()

    if user is not None:
        # Returning Google user.
        # Keep profile information synchronized with Google.
        user.full_name = full_name
        user.avatar_url = avatar_url
        user.given_name = given_name
        user.family_name = family_name

        await db.commit()
        await db.refresh(user)

    else:
        # ------------------------------------------------------------------
        # 2. Google account is not linked yet.
        # Find an existing Student Portal account using the verified
        # Google email.
        # ------------------------------------------------------------------

        user = await get_user_by_email(
            db,
            email,
        )

        if user is None:
            # ------------------------------------------------------------
            # 3a. Google Sign-Up: no account exists yet with this email.
            #
            # Create one automatically from the verified Google profile.
            # No local password is set (password_hash stays NULL) -- the
            # user can add one later via the existing forgot-password flow
            # if they ever want to log in without Google.
            # ------------------------------------------------------------
            user = User(
                full_name=full_name,
                email=email,
                password_hash=None,
                google_id=google_sub,
                avatar_url=avatar_url,
                given_name=given_name,
                family_name=family_name,
                # Google already verified this email address.
                is_verified=True,
                is_active=True,
            )

            db.add(user)
            await db.commit()
            await db.refresh(user)

        else:
            # ------------------------------------------------------------
            # 3b. Existing email/password account found.
            #
            # Link Google to this SAME account.
            # IMPORTANT: password_hash is intentionally NOT changed.
            # ------------------------------------------------------------

            # Safety check: prevent linking the same Google identity to
            # another account.
            if user.google_id is not None and user.google_id != google_sub:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        "This account is already linked to a different "
                        "Google account."
                    ),
                )

            user.google_id = google_sub

            # Google has already verified this email.
            if not user.is_verified:
                user.is_verified = True

            # Store Google profile information.
            user.avatar_url = avatar_url
            user.given_name = given_name
            user.family_name = family_name

            # IMPORTANT:
            # Do NOT set:
            #     user.password_hash = None
            #
            # The existing password remains valid.

            await db.commit()
            await db.refresh(user)

    # ------------------------------------------------------------------
    # 4. Account status
    # ------------------------------------------------------------------

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated.",
        )

    # ------------------------------------------------------------------
    # 5. Optional login 2FA
    # ------------------------------------------------------------------

    # Authenticator-app 2FA (per-user opt-in) takes priority over the
    # blanket email-OTP 2FA flag, same as the password login path above.
    if user.totp_enabled:
        return {
            "otp_required": False,
            "totp_required": True,
            "message": "Enter the 6-digit code from your authenticator app.",
            "email": user.email,
        }

    if settings.ENABLE_LOGIN_2FA:
        await issue_otp(
            db,
            user,
            OTPPurpose.LOGIN_2FA,
            enforce_cooldown=False,
        )

        return {
            "otp_required": True,
            "message": "A login code has been sent to your email.",
            "email": user.email,
        }

    # ------------------------------------------------------------------
    # 6. Issue normal access + refresh tokens
    # ------------------------------------------------------------------

    access_token, refresh_token = await _issue_token_pair(
        db,
        user,
    )

    return {
        "otp_required": False,
        "message": "Login successful.",
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }


# ---------------------------------------------------------------------------
# Refresh / logout
# ---------------------------------------------------------------------------

async def refresh_access_token(
    db: AsyncSession,
    refresh_token: str,
) -> tuple[str, str]:
    try:
        payload = decode_token_of_type(
            refresh_token,
            TokenType.REFRESH,
        )
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token.",
        )

    token_hash = hash_token(refresh_token)

    result = await db.execute(
        select(RefreshToken).where(
            RefreshToken.token_hash == token_hash
        )
    )

    stored = result.scalar_one_or_none()

    now = datetime.now(timezone.utc)

    expires_at = (
        stored.expires_at.replace(tzinfo=timezone.utc)
        if stored and stored.expires_at.tzinfo is None
        else (stored.expires_at if stored else None)
    )

    if (
        stored is None
        or stored.revoked
        or expires_at < now
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token.",
        )

    user = await get_user_by_id(
        db,
        payload["sub"],
    )

    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token.",
        )

    # Rotate refresh token.
    stored.revoked = True

    new_access_token, new_refresh_token = await _issue_token_pair(
        db,
        user,
    )

    await db.commit()

    return (
        new_access_token,
        new_refresh_token,
    )


async def logout(
    db: AsyncSession,
    refresh_token: str,
) -> None:
    token_hash = hash_token(refresh_token)

    result = await db.execute(
        select(RefreshToken).where(
            RefreshToken.token_hash == token_hash
        )
    )

    stored = result.scalar_one_or_none()

    if stored and not stored.revoked:
        stored.revoked = True
        await db.commit()

    # Access tokens are short-lived JWTs and expire naturally.


async def _revoke_all_refresh_tokens(
    db: AsyncSession,
    user: User,
) -> None:
    result = await db.execute(
        select(RefreshToken).where(
            RefreshToken.user_id == user.id,
            RefreshToken.revoked.is_(False),
        )
    )

    for token in result.scalars().all():
        token.revoked = True

    await db.commit()


# ---------------------------------------------------------------------------
# Forgot / reset password
# ---------------------------------------------------------------------------

async def forgot_password(
    db: AsyncSession,
    email: str,
) -> None:
    user = await get_user_by_email(
        db,
        email,
    )

    if user is None:
        return

    await issue_otp(
        db,
        user,
        OTPPurpose.PASSWORD_RESET,
    )


async def verify_reset_otp(
    db: AsyncSession,
    email: str,
    otp: str,
) -> str:
    user = await get_user_by_email(
        db,
        email,
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired code.",
        )

    await verify_otp(
        db,
        user,
        OTPPurpose.PASSWORD_RESET,
        otp,
    )

    return create_reset_token(
        str(user.id)
    )


async def reset_password(
    db: AsyncSession,
    payload: ResetPasswordRequest,
) -> None:
    try:
        token_payload = decode_token_of_type(
            payload.reset_token,
            TokenType.RESET,
        )
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token.",
        )

    user = await get_user_by_id(
        db,
        token_payload["sub"],
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token.",
        )

    # This also allows old Google-only accounts to create a local
    # password through the existing forgot-password flow.
    user.password_hash = hash_password(
        payload.new_password
    )

    await db.commit()

    # Revoke existing sessions after password change.
    await _revoke_all_refresh_tokens(
        db,
        user,
    )


# ---------------------------------------------------------------------------
# TOTP (authenticator-app) 2FA
# ---------------------------------------------------------------------------

async def start_totp_setup(
    db: AsyncSession,
    user: User,
) -> tuple[str, str]:
    """
    Begins TOTP setup: generates a new secret and stores it (encrypted),
    but does NOT enable 2FA yet -- that only happens once the user proves
    they've correctly added it to an authenticator app, via
    `confirm_totp_enable`. Calling this again before confirming simply
    replaces the pending secret.

    Returns (plaintext_secret, otpauth_provisioning_uri). The plaintext
    secret is returned to the caller ONLY here, so the API layer can show
    it to the user once; it is never stored or logged in plaintext.
    """
    secret = totp_service.generate_secret()

    user.totp_secret_encrypted = totp_service.encrypt_secret(secret)
    user.totp_last_used_step = None

    await db.commit()

    return secret, totp_service.provisioning_uri(secret, user.email)


async def confirm_totp_enable(
    db: AsyncSession,
    user: User,
    code: str,
) -> None:
    """Confirms the pending secret from start_totp_setup by requiring one
    valid code, then flips totp_enabled on."""
    if not user.totp_secret_encrypted:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Start 2FA setup first.",
        )

    if user.totp_enabled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Two-factor authentication is already enabled.",
        )

    if not totp_service.verify_code(user, code):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired code.",
        )

    user.totp_enabled = True
    await db.commit()


async def disable_totp(
    db: AsyncSession,
    user: User,
    code: str,
) -> None:
    """Disables TOTP 2FA. Requires a valid current code so an attacker
    holding a stolen access token alone cannot turn off 2FA."""
    if not user.totp_enabled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Two-factor authentication is not enabled.",
        )

    if not totp_service.verify_code(user, code):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired code.",
        )

    user.totp_enabled = False
    user.totp_secret_encrypted = None
    user.totp_last_used_step = None

    await db.commit()


async def verify_login_totp(
    db: AsyncSession,
    email: str,
    code: str,
) -> dict:
    """Completes a login that returned totp_required=True."""
    user = await get_user_by_email(db, email)

    # Same generic message whether the account doesn't exist, has TOTP
    # disabled, or the code is simply wrong -- avoids leaking account state.
    if user is None or not user.totp_enabled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired code.",
        )

    if not totp_service.verify_code(user, code):
        await db.commit()  # nothing changed, but keep the session clean
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired code.",
        )

    await db.commit()  # persists totp_last_used_step set by verify_code

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated.",
        )

    access_token, refresh_token = await _issue_token_pair(db, user)

    return {
        "otp_required": False,
        "totp_required": False,
        "message": "Login successful.",
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }
