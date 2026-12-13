from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.db_models import PredictionRecord, User
from backend.services.report_service import generate_prediction_pdf
from backend.utils.security import get_current_user, record_audit_log, verify_patient_access

router = APIRouter(prefix="/reports", tags=["Health Reports"])


@router.get("/{prediction_id}/pdf")
def download_prediction_pdf(
    prediction_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    record = db.query(PredictionRecord).filter(PredictionRecord.id == prediction_id).first()
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prediction record not found")

    patient = verify_patient_access(db, current_user, record.patient_user_id)
    pdf_bytes = generate_prediction_pdf(record, patient)

    record_audit_log(
        db,
        action="PDF_REPORT_DOWNLOADED",
        resource=f"prediction:{record.id}",
        details=f"Downloaded PDF report for patient_id={patient.id}",
        user=current_user,
        request=request,
    )

    filename = f"medipredict_{record.disease_type}_report_{record.id}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
