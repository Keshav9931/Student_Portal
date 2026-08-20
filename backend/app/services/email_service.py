"""
Sends transactional emails over SMTP using aiosmtplib (async, non-blocking).
Never log the OTP value or email body content that contains secrets.
"""
import logging
from email.message import EmailMessage

import aiosmtplib

from app.core.config import settings
from app.models.otp import OTPPurpose

logger = logging.getLogger("app.email")

_SUBJECTS = {
    OTPPurpose.EMAIL_VERIFICATION: "Verify your Student Portal email",
    OTPPurpose.LOGIN_2FA: "Your Student Portal login code",
    OTPPurpose.PASSWORD_RESET: "Reset your Student Portal password",
}

_INTROS = {
    OTPPurpose.EMAIL_VERIFICATION: "Use the code below to verify your email address.",
    OTPPurpose.LOGIN_2FA: "Use the code below to finish signing in.",
    OTPPurpose.PASSWORD_RESET: "Use the code below to reset your password.",
}


async def send_email(to: str, subject: str, body_text: str) -> None:
    message = EmailMessage()
    message["From"] = f"{settings.EMAIL_FROM_NAME} <{settings.EMAIL_FROM}>"
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body_text)

    try:
        await aiosmtplib.send(
            message,
            hostname=settings.SMTP_HOST,
            port=settings.SMTP_PORT,
            username=settings.SMTP_USERNAME,
            password=settings.SMTP_PASSWORD,
            start_tls=settings.SMTP_TLS,
        )
    except Exception:
        # Never leak SMTP credentials/errors to the caller; log server-side only.
        logger.exception("Failed to send email to %s", to)
        raise


async def send_otp_email(to: str, otp: str, purpose: OTPPurpose, expire_minutes: int) -> None:
    subject = _SUBJECTS[purpose]
    intro = _INTROS[purpose]
    body = (
        f"Hi,\n\n{intro}\n\n"
        f"    {otp}\n\n"
        f"This code expires in {expire_minutes} minutes. "
        f"If you did not request this, you can safely ignore this email.\n\n"
        f"-- Student Portal"
    )
    await send_email(to, subject, body)
