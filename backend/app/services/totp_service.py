"""
TOTP (Time-based One-Time Password) two-factor authentication.

This is a separate, per-user opt-in 2FA method from the existing email-OTP
login 2FA (`ENABLE_LOGIN_2FA` / OTPPurpose.LOGIN_2FA). It uses a standard
authenticator app (Google Authenticator, Authy, 1Password, etc.) instead of
email.

Secrets are encrypted at rest with Fernet (symmetric encryption) using
TOTP_ENCRYPTION_KEY, a server-only environment variable. The plaintext
secret is only ever returned to the client once, from /2fa/totp/setup, so
the user can scan/enter it into their authenticator app -- it is never
included in any other API response, and never logged.
"""
import secrets
import time

import pyotp
from cryptography.fernet import Fernet, InvalidToken
from fastapi import HTTPException, status

from app.core.config import settings
from app.models.user import User

# Standard TOTP time-step. 30s is the near-universal default (Google
# Authenticator, Authy, etc. all assume it).
TOTP_INTERVAL_SECONDS = 30

# How many steps before/after "now" to accept, to tolerate normal clock
# drift between the user's phone and this server (+/- 30s here).
DEFAULT_VALID_WINDOW = 1


def _fernet() -> Fernet:
    return Fernet(settings.TOTP_ENCRYPTION_KEY.encode())


def generate_secret() -> str:
    """A fresh random base32 secret, suitable for pyotp/authenticator apps."""
    return pyotp.random_base32()


def encrypt_secret(secret: str) -> str:
    return _fernet().encrypt(secret.encode()).decode()


def decrypt_secret(encrypted_secret: str) -> str:
    try:
        return _fernet().decrypt(encrypted_secret.encode()).decode()
    except InvalidToken:
        # Should only happen if TOTP_ENCRYPTION_KEY changed after secrets
        # were stored -- surface as a server error, not a bad user code.
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not read your 2FA secret. Please contact support.",
        )


def provisioning_uri(secret: str, email: str) -> str:
    """The otpauth:// URI an authenticator app scans as a QR code (or the
    user can enter the secret manually -- see the account name/issuer)."""
    return pyotp.TOTP(secret, interval=TOTP_INTERVAL_SECONDS).provisioning_uri(
        name=email,
        issuer_name=settings.TOTP_ISSUER,
    )


def _matched_step(secret: str, code: str, valid_window: int) -> int | None:
    """Returns the time-step `code` matched, or None if it matched nothing
    in the window. Checking explicit steps (instead of pyotp's verify())
    lets the caller record exactly which step was used, so it can't be
    replayed again inside the same 30s window."""
    totp = pyotp.TOTP(secret, interval=TOTP_INTERVAL_SECONDS)
    current_step = int(time.time()) // TOTP_INTERVAL_SECONDS

    for offset in range(-valid_window, valid_window + 1):
        step = current_step + offset
        candidate = totp.at(step * TOTP_INTERVAL_SECONDS)
        if secrets.compare_digest(candidate, code):
            return step
    return None


def verify_code(user: User, code: str, valid_window: int = DEFAULT_VALID_WINDOW) -> bool:
    """
    Verifies `code` against the user's stored (encrypted) TOTP secret.

    On success, updates `user.totp_last_used_step` in-place (the caller is
    responsible for committing) so the same code can't be replayed. Returns
    False for a missing secret, a wrong code, or a code already used for
    this or an earlier step -- callers should not distinguish between these
    in the response, to avoid leaking account state.
    """
    if not user.totp_secret_encrypted:
        return False

    secret = decrypt_secret(user.totp_secret_encrypted)
    step = _matched_step(secret, code, valid_window)

    if step is None:
        return False

    if user.totp_last_used_step is not None and step <= user.totp_last_used_step:
        return False

    user.totp_last_used_step = step
    return True
