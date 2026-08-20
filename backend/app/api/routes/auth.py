"""
Authentication endpoints. Business logic lives in app.services.auth_service
-- routes just validate, call the service, and shape the response.
"""
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_active_user
from app.db.database import get_db
from app.models.user import User
from app.schemas.auth import (
    ForgotPasswordRequest,
    GoogleLoginRequest,
    LoginRequest,
    LoginResponse,
    LogoutRequest,
    MessageResponse,
    RefreshRequest,
    RegisterRequest,
    RegisterResponse,
    ResendOTPRequest,
    ResetPasswordRequest,
    TOTPCodeRequest,
    TOTPSetupResponse,
    TokenResponse,
    VerifyEmailRequest,
    VerifyLoginOTPRequest,
    VerifyLoginTOTPRequest,
    VerifyResetOTPRequest,
    VerifyResetOTPResponse,
)
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest, db: AsyncSession = Depends(get_db)):
    user = await auth_service.register_user(db, payload)
    return RegisterResponse(
        message="Account created. Please check your email for a verification code.",
        email=user.email,
    )


@router.post("/verify-email", response_model=MessageResponse)
async def verify_email(payload: VerifyEmailRequest, db: AsyncSession = Depends(get_db)):
    await auth_service.verify_email(db, payload.email, payload.otp)
    return MessageResponse(message="Email verified successfully. You can now log in.")


@router.post("/resend-otp", response_model=MessageResponse)
async def resend_otp(payload: ResendOTPRequest, db: AsyncSession = Depends(get_db)):
    await auth_service.resend_otp(db, payload.email, payload.purpose)
    return MessageResponse(message="If an account exists, a new code has been sent.")


@router.post("/login", response_model=LoginResponse)
async def login(payload: LoginRequest, db: AsyncSession = Depends(get_db)):
    result = await auth_service.login(db, payload.email, payload.password)
    return LoginResponse(**result)


@router.post("/verify-login-otp", response_model=LoginResponse)
async def verify_login_otp(payload: VerifyLoginOTPRequest, db: AsyncSession = Depends(get_db)):
    result = await auth_service.verify_login_otp(db, payload.email, payload.otp)
    return LoginResponse(**result)


@router.post("/verify-login-totp", response_model=LoginResponse)
async def verify_login_totp(payload: VerifyLoginTOTPRequest, db: AsyncSession = Depends(get_db)):
    """Completes a login that returned totp_required=True, using an
    authenticator-app code instead of an emailed OTP."""
    result = await auth_service.verify_login_totp(db, payload.email, payload.code)
    return LoginResponse(**result)


@router.post("/google", response_model=LoginResponse)
async def google_login(payload: GoogleLoginRequest, db: AsyncSession = Depends(get_db)):
    """Sign in (or silently register) with a Google-issued ID token.
    Mirrors /login's response shape so the client can reuse the same
    'store tokens and go to dashboard' handling."""
    result = await auth_service.google_login(db, payload.id_token)
    return LoginResponse(**result)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(payload: RefreshRequest, db: AsyncSession = Depends(get_db)):
    access_token, refresh_token = await auth_service.refresh_access_token(db, payload.refresh_token)
    return TokenResponse(access_token=access_token, refresh_token=refresh_token)


@router.post("/logout", response_model=MessageResponse)
async def logout(payload: LogoutRequest, db: AsyncSession = Depends(get_db)):
    await auth_service.logout(db, payload.refresh_token)
    return MessageResponse(message="Logged out successfully.")


@router.post("/forgot-password", response_model=MessageResponse)
async def forgot_password(payload: ForgotPasswordRequest, db: AsyncSession = Depends(get_db)):
    await auth_service.forgot_password(db, payload.email)
    return MessageResponse(message=auth_service.GENERIC_FORGOT_PASSWORD_MESSAGE)


@router.post("/verify-reset-otp", response_model=VerifyResetOTPResponse)
async def verify_reset_otp(payload: VerifyResetOTPRequest, db: AsyncSession = Depends(get_db)):
    reset_token = await auth_service.verify_reset_otp(db, payload.email, payload.otp)
    return VerifyResetOTPResponse(reset_token=reset_token, message="Code verified. You may now reset your password.")


@router.post("/reset-password", response_model=MessageResponse)
async def reset_password(payload: ResetPasswordRequest, db: AsyncSession = Depends(get_db)):
    await auth_service.reset_password(db, payload)
    return MessageResponse(message="Password reset successfully. Please log in with your new password.")


# ---------------------------------------------------------------------------
# TOTP (authenticator-app) 2FA -- all require an authenticated user, since
# these manage the CURRENT user's own 2FA settings.
# ---------------------------------------------------------------------------

@router.post("/2fa/totp/setup", response_model=TOTPSetupResponse)
async def totp_setup(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Generates a new (pending, not-yet-enabled) TOTP secret for the
    current user. Call /2fa/totp/enable with a code from the authenticator
    app to actually turn 2FA on."""
    secret, otpauth_url = await auth_service.start_totp_setup(db, current_user)
    return TOTPSetupResponse(secret=secret, otpauth_url=otpauth_url)


@router.post("/2fa/totp/enable", response_model=MessageResponse)
async def totp_enable(
    payload: TOTPCodeRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await auth_service.confirm_totp_enable(db, current_user, payload.code)
    return MessageResponse(message="Two-factor authentication has been enabled.")


@router.post("/2fa/totp/disable", response_model=MessageResponse)
async def totp_disable(
    payload: TOTPCodeRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    await auth_service.disable_totp(db, current_user, payload.code)
    return MessageResponse(message="Two-factor authentication has been disabled.")
