from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.db_models import PredictionRecord, User
from backend.schemas.prediction_schemas import KidneyDiseaseInput, PredictionResponse
from backend.services.prediction_service import get_all_model_metrics, run_prediction
from backend.utils.security import get_current_user, record_audit_log, verify_patient_access

router = APIRouter(prefix="/kidney-disease", tags=["Chronic Kidney Disease Prediction"])


@router.post("/predict", response_model=PredictionResponse)
def predict_kidney_disease(
    payload: KidneyDiseaseInput,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    target_patient_id = payload.patient_user_id if payload.patient_user_id is not None else current_user.id
    patient_user = verify_patient_access(db, current_user, target_patient_id)

    params = payload.model_dump(exclude={"patient_user_id"})
    result = run_prediction("kidney_disease", params)

    record = PredictionRecord(
        patient_user_id=patient_user.id,
        created_by_user_id=current_user.id,
        disease_type="kidney_disease",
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

    record_audit_log(
        db,
        action="KIDNEY_PREDICTION_CREATED",
        resource=f"prediction:{record.id}",
        details=f"patient_id={patient_user.id}, risk={result['risk_level']}",
        user=current_user,
        request=request,
    )

    return PredictionResponse(
        id=record.id,
        patient_user_id=patient_user.id,
        patient_name=patient_user.full_name,
        created_at=record.created_at,
        **result,
    )


@router.get("/metrics")
def kidney_model_metrics(current_user: User = Depends(get_current_user)):
    metrics = get_all_model_metrics()
    return metrics.get("kidney_disease", {})
