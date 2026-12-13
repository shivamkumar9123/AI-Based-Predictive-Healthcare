from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.database import get_db
from backend.models.db_models import PatientProfile, User
from backend.schemas.auth_schemas import (
    ForgotPasswordRequest,
    PasswordChangeRequest,
    RegisterOTPResponse,
    ResendOTPRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserLogin,
    UserRegister,
    UserResponse,
    VerifyOTPRequest,
)
from backend.services.otp_service import issue_otp, verify_otp_code
from backend.utils.security import (
    create_access_token,
    get_current_token_payload,
    get_current_user,
    hash_password,
    record_audit_log,
    revoke_token_payload,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["Authentication & OTP"])
settings = get_settings()


@router.post("/register", response_model=RegisterOTPResponse, status_code=status.HTTP_201_CREATED)
def register_user(payload: UserRegister, request: Request, db: Session = Depends(get_db)):
    normalized_email = payload.email.strip().lower()
    try:
        existing = db.query(User).filter(User.email == normalized_email).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists",
            )

        user = User(
            email=normalized_email,
            full_name=payload.full_name.strip(),
            hashed_password=hash_password(payload.password),
            role=payload.role,
            is_verified=False,
            is_active=True,
        )
        db.add(user)
        db.flush()

        if user.role == "patient":
            db.add(PatientProfile(user_id=user.id))

        db.commit()
        db.refresh(user)
    except HTTPException:
        raise
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection error while creating account. Please try again shortly.",
        )

    _, dev_otp = issue_otp(db, user, purpose="email_verification", enforce_cooldown=False)

    record_audit_log(
        db,
        action="USER_REGISTERED",
        resource=f"user:{user.id}",
        details=f"Registered unverified account with role={user.role}; OTP issued",
        user=user,
        request=request,
    )

    return RegisterOTPResponse(
        requires_verification=True,
        email=user.email,
        message="Account created. Enter the 6-digit verification OTP sent to your email.",
        expires_in_minutes=settings.OTP_EXPIRE_MINUTES,
        dev_otp=dev_otp,
    )


@router.post("/verify-otp", response_model=TokenResponse)
def verify_email_otp(payload: VerifyOTPRequest, request: Request, db: Session = Depends(get_db)):
    user = verify_otp_code(db, payload.email, payload.otp, purpose="email_verification")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is deactivated")

    user.is_verified = True
    user.email_verified = True
    db.commit()
    db.refresh(user)

    record_audit_log(
        db,
        action="OTP_VERIFIED",
        resource=f"user:{user.id}",
        details="Email verified via 6-digit OTP",
        user=user,
        request=request,
    )

    token = create_access_token(user)
    return TokenResponse(
        access_token=token,
        expires_in_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
        user=UserResponse.model_validate(user),
    )


@router.post("/resend-otp")
def resend_otp(payload: ResendOTPRequest, request: Request, db: Session = Depends(get_db)):
    normalized_email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == normalized_email).first()
    if not user:
        return {
            "message": "If an account exists for this email, a new verification code has been sent.",
            "expires_in_minutes": settings.OTP_EXPIRE_MINUTES,
        }

    _, dev_otp = issue_otp(db, user, purpose=payload.purpose, enforce_cooldown=True)
    record_audit_log(
        db,
        action="OTP_RESENT",
        resource=f"user:{user.id}",
        details=f"purpose={payload.purpose}",
        user=user,
        request=request,
    )
    return {
        "message": "A new 6-digit verification code has been sent to your email.",
        "expires_in_minutes": settings.OTP_EXPIRE_MINUTES,
        "dev_otp": dev_otp,
    }


@router.post("/login", response_model=TokenResponse)
def login_user(payload: UserLogin, request: Request, db: Session = Depends(get_db)):
    normalized_email = payload.email.strip().lower()
    try:
        user = db.query(User).filter(User.email == normalized_email).first()
    except SQLAlchemyError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection error during sign in. Please try again shortly.",
        )

    if not user or not user.hashed_password or not verify_password(payload.password, user.hashed_password):
        record_audit_log(
            db,
            action="LOGIN_FAILED",
            resource=f"email:{normalized_email}",
            details="Invalid credentials",
            request=request,
        )
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is deactivated")

    if not user.is_verified:
        _, dev_otp = issue_otp(db, user, purpose="email_verification", enforce_cooldown=False)
        record_audit_log(
            db,
            action="LOGIN_BLOCKED_UNVERIFIED",
            resource=f"user:{user.id}",
            details="Unverified login blocked; OTP re-issued",
            user=user,
            request=request,
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "EMAIL_NOT_VERIFIED",
                "message": "Please verify your account with the 6-digit OTP sent to your email.",
                "email": user.email,
                "dev_otp": dev_otp,
            },
        )

    record_audit_log(
        db,
        action="USER_LOGIN",
        resource=f"user:{user.id}",
        details=f"Successful login as {user.role}",
        user=user,
        request=request,
    )

    token = create_access_token(user)
    return TokenResponse(
        access_token=token,
        expires_in_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
        user=UserResponse.model_validate(user),
    )


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, request: Request, db: Session = Depends(get_db)):
    normalized_email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == normalized_email).first()
    dev_otp = None
    if user and user.is_active:
        _, dev_otp = issue_otp(db, user, purpose="password_reset", enforce_cooldown=False)
        record_audit_log(
            db,
            action="PASSWORD_RESET_OTP_SENT",
            resource=f"user:{user.id}",
            details="Password reset OTP issued",
            user=user,
            request=request,
        )
    return {
        "message": "If an account exists for this email, a 6-digit password reset OTP has been sent.",
        "expires_in_minutes": settings.OTP_EXPIRE_MINUTES,
        "dev_otp": dev_otp,
    }


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, request: Request, db: Session = Depends(get_db)):
    user = verify_otp_code(db, payload.email, payload.otp, purpose="password_reset")
    user.hashed_password = hash_password(payload.new_password)
    user.is_verified = True
    user.email_verified = True
    db.commit()

    record_audit_log(
        db,
        action="PASSWORD_RESET_COMPLETED",
        resource=f"user:{user.id}",
        details="Password reset using verified 6-digit OTP",
        user=user,
        request=request,
    )
    return {"message": "Password has been reset successfully. You can now sign in."}


@router.post("/logout")
def logout_user(
    request: Request,
    user_and_payload: tuple = Depends(get_current_token_payload),
    db: Session = Depends(get_db),
):
    current_user, payload = user_and_payload
    revoke_token_payload(db, payload, user_id=current_user.id)
    record_audit_log(
        db,
        action="USER_LOGOUT",
        resource=f"user:{current_user.id}",
        details="JWT revoked on logout",
        user=current_user,
        request=request,
    )
    return {"message": "Signed out and session token revoked"}


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return UserResponse.model_validate(current_user)


@router.post("/change-password")
def change_password(
    payload: PasswordChangeRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not current_user.hashed_password or not verify_password(payload.current_password, current_user.hashed_password):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect")
    current_user.hashed_password = hash_password(payload.new_password)
    db.commit()
    record_audit_log(
        db,
        action="PASSWORD_CHANGED",
        resource=f"user:{current_user.id}",
        details="User updated account password",
        user=current_user,
        request=request,
    )
    return {"message": "Password updated successfully"}
