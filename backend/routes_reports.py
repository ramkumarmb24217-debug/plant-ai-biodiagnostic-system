
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import User, DiagnosisHistory
from backend.dependencies import get_current_user
from backend.reports import generate_diagnosis_pdf

router = APIRouter(prefix="/reports", tags=["PDF Reports"])


@router.get("/{record_id}/pdf")
def export_diagnosis_pdf(
    record_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    record = db.query(DiagnosisHistory).filter(
        DiagnosisHistory.id == record_id,
        DiagnosisHistory.user_id == current_user.id
    ).first()

    if record is None:
        raise HTTPException(
            status_code=404,
            detail="Diagnosis record not found."
        )

    pdf_buffer = generate_diagnosis_pdf(record)

    return StreamingResponse(
        pdf_buffer,
        media_type="application/pdf",
        headers={
            "Content-Disposition":
                f'attachment; filename="PlantAI_Report_{record.id}.pdf"'
        }
    )
