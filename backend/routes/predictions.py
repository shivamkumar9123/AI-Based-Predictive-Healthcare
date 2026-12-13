from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.db_models import DoctorPatientAuthorization, PredictionRecord, User
from backend.schemas.prediction_schemas import FullHealthAssessmentInput, PredictionResponse
from backend.services.prediction_service import get_all_model_metrics, run_prediction
from backend.utils.security import get_current_user, record_audit_log, verify_patient_access

router = APIRouter(prefix="/predictions", tags=["Predictions & Analytics"])


def _to_response(record: PredictionRecord, patient_name: Optional[str]) -> PredictionResponse:
    return PredictionResponse(
        id=record.id,
        patient_user_id=record.patient_user_id,
        patient_name=patient_name,
        disease_type=record.disease_type,
        model_name=record.model_name,
        input_parameters=record.input_parameters,
        risk_probability=record.risk_probability,
        risk_percentage=round(record.risk_probability * 100.0, 2),
        risk_level=record.risk_level,
        prediction_label=record.prediction_label,
        disclaimer=(
            "Informational Risk Estimate Only: This AI-generated assessment is not a medical diagnosis. "
            "Consult a qualified healthcare professional for clinical evaluation."
        ),
        shap_explanation=record.shap_explanation,
        lime_explanation=record.lime_explanation,
        recommendations=record.recommendations,
        created_at=record.created_at,
    )


def _scoped_predictions_query(db: Session, current_user: User, patient_user_id: Optional[int] = None):
    query = db.query(PredictionRecord)
    if patient_user_id is not None:
        verify_patient_access(db, current_user, patient_user_id)
        return query.filter(PredictionRecord.patient_user_id == patient_user_id)

    if current_user.role == "patient":
        return query.filter(PredictionRecord.patient_user_id == current_user.id)
    if current_user.role == "doctor":
        auth_ids = [
            row.patient_user_id
            for row in db.query(DoctorPatientAuthorization)
            .filter(
                DoctorPatientAuthorization.doctor_id == current_user.id,
                DoctorPatientAuthorization.is_authorized.is_(True),
            )
            .all()
        ]
        if not auth_ids:
            return query.filter(PredictionRecord.id == -1)
        return query.filter(PredictionRecord.patient_user_id.in_(auth_ids))
    return query


@router.post("/comprehensive", response_model=List[PredictionResponse])
def run_comprehensive_assessment(
    payload: FullHealthAssessmentInput,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    target_patient_id = payload.patient_user_id if payload.patient_user_id is not None else current_user.id
    patient_user = verify_patient_access(db, current_user, target_patient_id)

    items = [
        ("diabetes", payload.diabetes.model_dump(exclude={"patient_user_id"})),
        ("heart_disease", payload.heart_disease.model_dump(exclude={"patient_user_id"})),
        ("kidney_disease", payload.kidney_disease.model_dump(exclude={"patient_user_id"})),
    ]
    responses: List[PredictionResponse] = []
    for disease_type, params in items:
        result = run_prediction(disease_type, params)
        record = PredictionRecord(
            patient_user_id=patient_user.id,
            created_by_user_id=current_user.id,
            disease_type=disease_type,
            model_name=result["model_name"],
            input_parameters=result["input_parameters"],
            risk_probability=result["risk_probability"],
            risk_level=result["risk_level"],
            prediction_label=result["prediction_label"],
            shap_explanation=result["shap_explanation"],
            lime_explanation=result["lime_explanation"],
            recommendations=result["recommendations"],
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        responses.append(_to_response(record, patient_user.full_name))

    record_audit_log(
        db,
        action="COMPREHENSIVE_ASSESSMENT_CREATED",
        resource=f"patient:{patient_user.id}",
        details=f"Created 3 multi-disease predictions for patient_id={patient_user.id}",
        user=current_user,
        request=request,
    )
    return responses


@router.get("/history", response_model=List[PredictionResponse])
def get_prediction_history(
    disease_type: Optional[str] = None,
    risk_level: Optional[str] = None,
    patient_user_id: Optional[int] = None,
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = _scoped_predictions_query(db, current_user, patient_user_id)
    if disease_type:
        query = query.filter(PredictionRecord.disease_type == disease_type)
    if risk_level:
        query = query.filter(PredictionRecord.risk_level == risk_level)

    records = query.order_by(PredictionRecord.created_at.desc()).limit(min(limit, 200)).all()
    user_cache = {}
    out = []
    for r in records:
        if r.patient_user_id not in user_cache:
            u = db.query(User).filter(User.id == r.patient_user_id).first()
            user_cache[r.patient_user_id] = u.full_name if u else "Patient"
        out.append(_to_response(r, user_cache[r.patient_user_id]))
    return out


@router.get("/dashboard/stats")
def get_dashboard_stats(
    patient_user_id: Optional[int] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    total_registered_patients = db.query(func.count(User.id)).filter(User.role == "patient").scalar() or 0
    total_platform_assessments = db.query(func.count(PredictionRecord.id)).scalar() or 0

    scoped_q = _scoped_predictions_query(db, current_user, patient_user_id)
    scoped_records = scoped_q.order_by(PredictionRecord.created_at.desc()).all()

    diabetes_count = sum(1 for r in scoped_records if r.disease_type == "diabetes")
    heart_count = sum(1 for r in scoped_records if r.disease_type == "heart_disease")
    kidney_count = sum(1 for r in scoped_records if r.disease_type == "kidney_disease")

    risk_distribution = {
        "Low": sum(1 for r in scoped_records if r.risk_level == "Low"),
        "Moderate": sum(1 for r in scoped_records if r.risk_level == "Moderate"),
        "High": sum(1 for r in scoped_records if r.risk_level == "High"),
    }

    # Chronological trend series for visualization
    trend_series = []
    for r in reversed(scoped_records[:20]):
        trend_series.append(
            {
                "id": r.id,
                "date": r.created_at.strftime("%b %d %H:%M") if r.created_at else "",
                "disease": r.disease_type.replace("_", " ").title(),
                "disease_type": r.disease_type,
                "risk_percentage": round(r.risk_probability * 100.0, 1),
                "risk_level": r.risk_level,
            }
        )

    # Parameter trends from recent records
    parameter_trends = []
    for r in reversed(scoped_records[:15]):
        params = r.input_parameters or {}
        parameter_trends.append(
            {
                "date": r.created_at.strftime("%m/%d") if r.created_at else "",
                "disease_type": r.disease_type,
                "glucose": params.get("glucose") or params.get("blood_glucose"),
                "blood_pressure": params.get("blood_pressure") or params.get("resting_bp"),
                "cholesterol": params.get("cholesterol"),
                "serum_creatinine": params.get("serum_creatinine"),
                "hemoglobin": params.get("hemoglobin"),
                "bmi": params.get("bmi"),
            }
        )

    recent_predictions = []
    user_cache = {}
    for r in scoped_records[:8]:
        if r.patient_user_id not in user_cache:
            u = db.query(User).filter(User.id == r.patient_user_id).first()
            user_cache[r.patient_user_id] = u.full_name if u else "Patient"
        recent_predictions.append(_to_response(r, user_cache[r.patient_user_id]).model_dump())

    metrics = get_all_model_metrics()
    model_summary = []
    for d_key in ("diabetes", "heart_disease", "kidney_disease"):
        d_info = metrics.get(d_key, {})
        champ_name = d_info.get("champion_model")
        champ_metrics = next(
            (m["test_metrics"] for m in d_info.get("models", []) if m["algorithm"] == champ_name),
            {},
        )
        model_summary.append(
            {
                "disease_type": d_key,
                "disease_label": d_key.replace("_", " ").title(),
                "champion_model": champ_name,
                "metrics": champ_metrics,
            }
        )

    return {
        "total_registered_patients": int(total_registered_patients),
        "total_platform_assessments": int(total_platform_assessments),
        "scoped_total_assessments": len(scoped_records),
        "disease_counts": {
            "diabetes": diabetes_count,
            "heart_disease": heart_count,
            "kidney_disease": kidney_count,
        },
        "risk_distribution": [
            {"name": k, "count": v} for k, v in risk_distribution.items()
        ],
        "recent_predictions": recent_predictions,
        "risk_trends": trend_series,
        "parameter_trends": parameter_trends,
        "model_summary": model_summary,
    }


@router.get("/models/performance")
def get_models_performance(current_user: User = Depends(get_current_user)):
    return get_all_model_metrics()


@router.get("/{prediction_id}", response_model=PredictionResponse)
def get_prediction_by_id(
    prediction_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    record = db.query(PredictionRecord).filter(PredictionRecord.id == prediction_id).first()
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prediction record not found")
    patient = verify_patient_access(db, current_user, record.patient_user_id)
    return _to_response(record, patient.full_name)
