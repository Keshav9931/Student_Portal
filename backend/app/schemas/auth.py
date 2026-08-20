import re
import uuid

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

from app.models.otp import OTPPurpose

PASSWORD_REGEX = re.compile(r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[^\w\s]).{8,}$")


def _validate_strong_password(value: str) -> str:
    if not PASSWORD_REGEX.match(value):
        raise ValueError(
            "Password must be at least 8 characters and include an uppercase letter, "
            "a lowercase letter, a number, and a special character."
        )
    return value


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------
class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    password: str
    confirm_password: str

    @field_validator("full_name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        if not re.match(r"^[A-Za-z\s.'-]+$", v):
            raise ValueError("Full name may only contain letters, spaces, and . ' -")
        return v.strip()

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        return _validate_strong_password(v)

    @model_validator(mode="after")
    def passwords_match(self) -> "RegisterRequest":
        if self.password != self.confirm_password:
            raise ValueError("Password and confirm_password do not match")
        return self


class RegisterResponse(BaseModel):
    message: str
    email: EmailStr


# ---------------------------------------------------------------------------
# Email verification / OTP
# ---------------------------------------------------------------------------
class VerifyEmailRequest(BaseModel):
    email: EmailStr
    otp: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")


class ResendOTPRequest(BaseModel):
    email: EmailStr
    purpose: OTPPurpose = OTPPurpose.EMAIL_VERIFICATION


class MessageResponse(BaseModel):
    message: str


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------
class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class LoginResponse(BaseModel):
    """
    If neither 2FA method is enabled: tokens are returned immediately.
    If login 2FA is enabled: otp_required=True and no tokens yet -- the
    client must call /verify-login-otp next.
    If the user has TOTP (authenticator-app) 2FA enabled: totp_required=True
    and no tokens yet -- the client must call /verify-login-totp next.
    otp_required and totp_required are never both True.
    """
    otp_required: bool
    message: str
    access_token: str | None = None
    refresh_token: str | None = None
    token_type: str | None = None
    # Only populated when otp_required=True, so the client knows which
    # address to verify against -- needed for Google login since the user
    # never typed an email themselves.
    email: EmailStr | None = None
    totp_required: bool = False


class VerifyLoginOTPRequest(BaseModel):
    email: EmailStr
    otp: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")


# ---------------------------------------------------------------------------
# Google Sign-In
# ---------------------------------------------------------------------------
class GoogleLoginRequest(BaseModel):
    # The ID token (a JWT) returned to the client by Google after the user
    # signs in. The backend verifies its signature/audience/issuer before
    # trusting anything inside it -- never trust a client-supplied email.
    id_token: str


# ---------------------------------------------------------------------------
# TOTP (authenticator-app) 2FA
# ---------------------------------------------------------------------------
class VerifyLoginTOTPRequest(BaseModel):
    email: EmailStr
    code: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")


class TOTPSetupResponse(BaseModel):
    """
    Returned once, from /2fa/totp/setup. `secret` is shown to the user so
    they can type it into their authenticator app manually; `otpauth_url`
    is the same information as a URI, so a client can render it as a QR
    code. Neither value is ever returned again -- once enabled, only
    /users/me's `totp_enabled` flag reflects 2FA status.
    """
    secret: str
    otpauth_url: str


class TOTPCodeRequest(BaseModel):
    code: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")


# ---------------------------------------------------------------------------
# Token refresh / logout
# ---------------------------------------------------------------------------
class RefreshRequest(BaseModel):
    refresh_token: str


class LogoutRequest(BaseModel):
    refresh_token: str


# ---------------------------------------------------------------------------
# Forgot / reset password
# ---------------------------------------------------------------------------
class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class VerifyResetOTPRequest(BaseModel):
    email: EmailStr
    otp: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")


class VerifyResetOTPResponse(BaseModel):
    reset_token: str
    message: str


class ResetPasswordRequest(BaseModel):
    reset_token: str
    new_password: str
    confirm_password: str

    @field_validator("new_password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        return _validate_strong_password(v)

    @model_validator(mode="after")
    def passwords_match(self) -> "ResetPasswordRequest":
        if self.new_password != self.confirm_password:
            raise ValueError("new_password and confirm_password do not match")
        return self
