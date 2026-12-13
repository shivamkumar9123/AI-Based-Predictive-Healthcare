from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.db_models import PredictionRecord, User
from backend.schemas.prediction_schemas import AssistantMessageRequest, AssistantMessageResponse
from backend.services.assistant_service import generate_assistant_reply
from backend.utils.security import get_current_user, record_audit_log, verify_patient_access

router = APIRouter(prefix="/assistant", tags=["AI Healthcare Assistant"])


@router.post("/chat", response_model=AssistantMessageResponse)
def chat_with_assistant(
    payload: AssistantMessageRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    record = None
    if payload.prediction_id is not None:
        record = db.query(PredictionRecord).filter(PredictionRecord.id == payload.prediction_id).first()
        if not record:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Referenced prediction not found")
        verify_patient_access(db, current_user, record.patient_user_id)
    elif current_user.role == "patient":
        record = (
            db.query(PredictionRecord)
            .filter(PredictionRecord.patient_user_id == current_user.id)
            .order_by(PredictionRecord.created_at.desc())
            .first()
        )

    response = generate_assistant_reply(payload.message, prediction_record=record)
    record_audit_log(
        db,
        action="ASSISTANT_QUERY",
        resource=f"prediction:{record.id}" if record else "general_education",
        details="User consulted AI Healthcare Assistant",
        user=current_user,
        request=request,
    )
    return AssistantMessageResponse(**response)
