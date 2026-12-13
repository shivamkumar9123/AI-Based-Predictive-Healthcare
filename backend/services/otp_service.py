"""
OTP Generation, Cryptographic Hashing, Brute-Force Rate Limiting, and Email Delivery Service.
"""

import hashlib
import hmac
import secrets
import smtplib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from typing import Optional, Tuple

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.models.db_models import OTPVerification, User

settings = get_settings()


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _ensure_aware(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def _hash_otp(email: str, purpose: str, otp_code: str) -> str:
    secret = settings.JWT_SECRET_KEY.encode("utf-8")
    msg = f"{email.lower()}:{purpose}:{otp_code}".encode("utf-8")
    return hmac.new(secret, msg, hashlib.sha256).hexdigest()


def _send_email_smtp(recipient: str, subject: str, body: str) -> bool:
    if not settings.SMTP_HOST or not settings.SMTP_USER:
        return False
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = settings.SMTP_FROM_EMAIL or settings.SMTP_USER
    msg["To"] = recipient
    msg.set_content(body)

    if settings.SMTP_USE_TLS:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as server:
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)
    else:
        with smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as server:
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)
    return True


def issue_otp(
    db: Session,
    user: User,
    purpose: str = "email_verification",
    enforce_cooldown: bool = False,
) -> Tuple[OTPVerification, Optional[str]]:
    """
    Issues a 6-digit OTP, stores only its HMAC-SHA256 hash, invalidates prior unused OTPs,
    and sends via SMTP if configured (returning a dev preview only in development mode).
    """
    now = _utc_now()
    if enforce_cooldown:
        recent = (
            db.query(OTPVerification)
            .filter(
                OTPVerification.user_id == user.id,
                OTPVerification.purpose == purpose,
                OTPVerification.is_used.is_(False),
            )
            .order_by(OTPVerification.created_at.desc())
            .first()
        )
        if recent:
            elapsed = (now - _ensure_aware(recent.created_at)).total_seconds()
            if elapsed < settings.OTP_RESEND_COOLDOWN_SECONDS:
                wait_sec = int(settings.OTP_RESEND_COOLDOWN_SECONDS - elapsed) + 1
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=f"Please wait {wait_sec}s before requesting another verification code.",
                )

    # Invalidate prior active OTPs for this user & purpose
    (
        db.query(OTPVerification)
        .filter(
            OTPVerification.user_id == user.id,
            OTPVerification.purpose == purpose,
            OTPVerification.is_used.is_(False),
        )
        .update({"is_used": True})
    )

    otp_code = f"{secrets.randbelow(900000) + 100000}"
    otp_record = OTPVerification(
        user_id=user.id,
        email=user.email,
        purpose=purpose,
        otp_hash=_hash_otp(user.email, purpose, otp_code),
        attempts=0,
        max_attempts=settings.OTP_MAX_ATTEMPTS,
        is_used=False,
        expires_at=now + timedelta(minutes=settings.OTP_EXPIRE_MINUTES),
    )
    db.add(otp_record)
    db.commit()
    db.refresh(otp_record)

    subject = (
        "MediPredict AI — Email Verification Code"
        if purpose == "email_verification"
        else "MediPredict AI — Password Reset Code"
    )
    body = (
        f"Hello {user.full_name},\n\n"
        f"Your 6-digit MediPredict AI verification code is: {otp_code}\n\n"
        f"This code expires in {settings.OTP_EXPIRE_MINUTES} minutes. "
        "If you did not request this, please ignore this email."
    )
    sent_via_smtp = False
    try:
        sent_via_smtp = _send_email_smtp(user.email, subject, body)
    except Exception:
        sent_via_smtp = False

    dev_preview = None
    if not sent_via_smtp and settings.APP_ENV == "development" and settings.OTP_DEV_EXPOSE_IN_RESPONSE:
        dev_preview = otp_code

    return otp_record, dev_preview


def verify_otp_code(
    db: Session,
    email: str,
    otp_code: str,
    purpose: str = "email_verification",
) -> User:
    normalized_email = email.strip().lower()
    user = db.query(User).filter(User.email == normalized_email).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid email or verification code")

    record = (
        db.query(OTPVerification)
        .filter(
            OTPVerification.user_id == user.id,
            OTPVerification.purpose == purpose,
            OTPVerification.is_used.is_(False),
        )
        .order_by(OTPVerification.created_at.desc())
        .first()
    )
    if not record:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No active OTP found. Please request a new verification code.",
        )

    now = _utc_now()
    if _ensure_aware(record.expires_at) < now:
        record.is_used = True
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Verification code has expired. Please request a new code.",
        )

    if record.attempts >= record.max_attempts:
        record.is_used = True
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Maximum OTP attempts exceeded. Please request a new verification code.",
        )

    expected_hash = _hash_otp(normalized_email, purpose, otp_code.strip())
    if not hmac.compare_digest(record.otp_hash, expected_hash):
        record.attempts += 1
        remaining = max(0, record.max_attempts - record.attempts)
        if remaining == 0:
            record.is_used = True
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid OTP code. {remaining} attempt(s) remaining.",
        )

    record.is_used = True
    db.commit()
    return user
