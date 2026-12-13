from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.db_models import AuditLog, DoctorPatientAuthorization, PatientProfile, User
from backend.schemas.auth_schemas import RoleUpdateRequest
from backend.schemas.patient_schemas import (
    AuthorizationCreate,
    AuthorizationResponse,
    PatientProfileResponse,
    PatientProfileUpdate,
)
from backend.utils.security import (
    get_current_user,
    record_audit_log,
    require_roles,
    verify_patient_access,
)

router = APIRouter(prefix="/patients", tags=["Patients & Authorization"])


def _get_or_create_profile(db: Session, user: User) -> PatientProfile:
    profile = db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
    if not profile:
        profile = PatientProfile(user_id=user.id)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile


@router.get("/profile", response_model=PatientProfileResponse)
def get_own_profile(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = _get_or_create_profile(db, current_user)
    return PatientProfileResponse(
        id=profile.id,
        user_id=current_user.id,
        full_name=current_user.full_name,
        email=current_user.email,
        age=profile.age,
        gender=profile.gender,
        phone=profile.phone,
        blood_group=profile.blood_group,
        height_cm=profile.height_cm,
        weight_kg=profile.weight_kg,
        allergies=profile.allergies,
        medical_history_notes=profile.medical_history_notes,
        updated_at=profile.updated_at,
    )


@router.put("/profile", response_model=PatientProfileResponse)
def update_own_profile(
    payload: PatientProfileUpdate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = _get_or_create_profile(db, current_user)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(profile, field, value)
    db.commit()
    db.refresh(profile)
    record_audit_log(
        db,
        action="PROFILE_UPDATED",
        resource=f"patient_profile:{current_user.id}",
        details="Updated patient health profile",
        user=current_user,
        request=request,
    )
    return PatientProfileResponse(
        id=profile.id,
        user_id=current_user.id,
        full_name=current_user.full_name,
        email=current_user.email,
        age=profile.age,
        gender=profile.gender,
        phone=profile.phone,
        blood_group=profile.blood_group,
        height_cm=profile.height_cm,
        weight_kg=profile.weight_kg,
        allergies=profile.allergies,
        medical_history_notes=profile.medical_history_notes,
        updated_at=profile.updated_at,
    )


@router.get("/{patient_id}/profile", response_model=PatientProfileResponse)
def get_patient_profile_by_id(
    patient_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    target_user = verify_patient_access(db, current_user, patient_id)
    profile = _get_or_create_profile(db, target_user)
    return PatientProfileResponse(
        id=profile.id,
        user_id=target_user.id,
        full_name=target_user.full_name,
        email=target_user.email,
        age=profile.age,
        gender=profile.gender,
        phone=profile.phone,
        blood_group=profile.blood_group,
        height_cm=profile.height_cm,
        weight_kg=profile.weight_kg,
        allergies=profile.allergies,
        medical_history_notes=profile.medical_history_notes,
        updated_at=profile.updated_at,
    )


@router.get("/doctors")
def list_available_doctors(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    doctors = db.query(User).filter(User.role == "doctor", User.is_active.is_(True)).all()
    return [{"id": d.id, "full_name": d.full_name, "email": d.email} for d in doctors]


@router.get("/authorizations", response_model=List[AuthorizationResponse])
def list_authorizations(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    query = db.query(DoctorPatientAuthorization)
    if current_user.role == "patient":
        query = query.filter(DoctorPatientAuthorization.patient_user_id == current_user.id)
    elif current_user.role == "doctor":
        query = query.filter(DoctorPatientAuthorization.doctor_id == current_user.id)
    rows = query.order_by(DoctorPatientAuthorization.created_at.desc()).all()

    results = []
    for r in rows:
        doc = db.query(User).filter(User.id == r.doctor_id).first()
        pat = db.query(User).filter(User.id == r.patient_user_id).first()
        if not doc or not pat:
            continue
        results.append(
            AuthorizationResponse(
                id=r.id,
                doctor_id=doc.id,
                doctor_name=doc.full_name,
                doctor_email=doc.email,
                patient_user_id=pat.id,
                patient_name=pat.full_name,
                patient_email=pat.email,
                is_authorized=r.is_authorized,
                notes=r.notes,
                created_at=r.created_at,
            )
        )
    return results


@router.post("/authorizations", response_model=AuthorizationResponse)
def upsert_authorization(
    payload: AuthorizationCreate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doctor = db.query(User).filter(User.id == payload.doctor_id, User.role == "doctor").first()
    if not doctor:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Doctor account not found")

    if current_user.role == "patient":
        patient_id = current_user.id
    elif current_user.role == "admin":
        if not payload.patient_user_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="patient_user_id is required")
        patient_id = payload.patient_user_id
    else:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only patients or admins can grant authorization")

    patient = db.query(User).filter(User.id == patient_id, User.role == "patient").first()
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient account not found")

    auth = (
        db.query(DoctorPatientAuthorization)
        .filter(
            DoctorPatientAuthorization.doctor_id == doctor.id,
            DoctorPatientAuthorization.patient_user_id == patient.id,
        )
        .first()
    )
    if auth:
        auth.is_authorized = payload.is_authorized
        auth.notes = payload.notes
        auth.granted_by_user_id = current_user.id
    else:
        auth = DoctorPatientAuthorization(
            doctor_id=doctor.id,
            patient_user_id=patient.id,
            is_authorized=payload.is_authorized,
            granted_by_user_id=current_user.id,
            notes=payload.notes,
        )
        db.add(auth)

    db.commit()
    db.refresh(auth)

    record_audit_log(
        db,
        action="DOCTOR_AUTHORIZATION_UPDATED",
        resource=f"doctor:{doctor.id}:patient:{patient.id}",
        details=f"is_authorized={payload.is_authorized}",
        user=current_user,
        request=request,
    )

    return AuthorizationResponse(
        id=auth.id,
        doctor_id=doctor.id,
        doctor_name=doctor.full_name,
        doctor_email=doctor.email,
        patient_user_id=patient.id,
        patient_name=patient.full_name,
        patient_email=patient.email,
        is_authorized=auth.is_authorized,
        notes=auth.notes,
        created_at=auth.created_at,
    )


@router.get("/authorized-patients")
def get_authorized_patients(
    current_user: User = Depends(require_roles("doctor", "admin")),
    db: Session = Depends(get_db),
):
    if current_user.role == "admin":
        patients = db.query(User).filter(User.role == "patient").all()
    else:
        auths = (
            db.query(DoctorPatientAuthorization)
            .filter(
                DoctorPatientAuthorization.doctor_id == current_user.id,
                DoctorPatientAuthorization.is_authorized.is_(True),
            )
            .all()
        )
        patient_ids = [a.patient_user_id for a in auths]
        patients = db.query(User).filter(User.id.in_(patient_ids)).all() if patient_ids else []

    out = []
    for p in patients:
        prof = db.query(PatientProfile).filter(PatientProfile.user_id == p.id).first()
        out.append(
            {
                "id": p.id,
                "full_name": p.full_name,
                "email": p.email,
                "age": prof.age if prof else None,
                "gender": prof.gender if prof else None,
                "blood_group": prof.blood_group if prof else None,
                "created_at": p.created_at,
            }
        )
    return out


@router.get("/admin/users")
def admin_list_users(
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    users = db.query(User).order_by(User.created_at.desc()).all()
    return [
        {
            "id": u.id,
            "full_name": u.full_name,
            "email": u.email,
            "role": u.role,
            "is_verified": u.is_verified,
            "is_active": u.is_active,
            "created_at": u.created_at,
        }
        for u in users
    ]


@router.patch("/admin/users/{user_id}/role")
def admin_update_user_role(
    user_id: int,
    payload: RoleUpdateRequest,
    request: Request,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if target.id == current_user.id and payload.role != "admin":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot demote your own admin account")
    target.role = payload.role
    db.commit()
    record_audit_log(
        db,
        action="USER_ROLE_CHANGED",
        resource=f"user:{target.id}",
        details=f"role={payload.role}",
        user=current_user,
        request=request,
    )
    return {"id": target.id, "role": target.role}


@router.patch("/admin/users/{user_id}/status")
def admin_toggle_user_status(
    user_id: int,
    is_active: bool,
    request: Request,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if target.id == current_user.id and not is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot deactivate your own admin account")
    target.is_active = is_active
    db.commit()
    record_audit_log(
        db,
        action="USER_STATUS_CHANGED",
        resource=f"user:{target.id}",
        details=f"is_active={is_active}",
        user=current_user,
        request=request,
    )
    return {"id": target.id, "is_active": target.is_active}


@router.get("/admin/audit-logs")
def admin_get_audit_logs(
    limit: int = 100,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(min(limit, 300)).all()
    return [
        {
            "id": log.id,
            "user_id": log.user_id,
            "user_email": log.user_email,
            "user_role": log.user_role,
            "action": log.action,
            "resource": log.resource,
            "details": log.details,
            "ip_address": log.ip_address,
            "created_at": log.created_at,
        }
        for log in logs
    ]
