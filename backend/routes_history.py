
import json

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc, func

from backend.database import get_db
from backend.models import User, DiagnosisHistory
from backend.dependencies import get_current_user

router = APIRouter(prefix="/history", tags=["Diagnosis History"])


@router.get("/")
def get_history(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    records = (
        db.query(DiagnosisHistory)
        .filter(DiagnosisHistory.user_id == current_user.id)
        .order_by(desc(DiagnosisHistory.created_at))
        .offset(offset)
        .limit(limit)
        .all()
    )

    total = db.query(DiagnosisHistory).filter(
        DiagnosisHistory.user_id == current_user.id
    ).count()

    return {
        "total": total,
        "history": [
            {
                "id": record.id,
                "filename": record.filename,
                "disease_name": record.disease_name,
                "plant_name": record.plant_name,
                "confidence_score": record.confidence_score,
                "inference_time_ms": record.inference_time_ms,
                "status_code": record.status_code,
                "is_confident": bool(record.is_confident),
                "created_at": record.created_at.isoformat(),
                "top3_predictions": json.loads(record.top3_predictions)
                if record.top3_predictions else []
            }
            for record in records
        ]
    }


@router.get("/recent")
def get_recent_history(
    limit: int = Query(5, ge=1, le=20),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    records = (
        db.query(DiagnosisHistory)
        .filter(DiagnosisHistory.user_id == current_user.id)
        .order_by(desc(DiagnosisHistory.created_at))
        .limit(limit)
        .all()
    )

    return {
        "recent": [
            {
                "id": r.id,
                "disease_name": r.disease_name,
                "plant_name": r.plant_name,
                "confidence_score": r.confidence_score,
                "created_at": r.created_at.isoformat()
            }
            for r in records
        ]
    }


@router.get("/analytics")
def get_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(DiagnosisHistory).filter(
        DiagnosisHistory.user_id == current_user.id
    )

    total = query.count()

    confident = query.filter(
        DiagnosisHistory.is_confident == 1
    ).count()

    average_confidence = db.query(
        func.avg(DiagnosisHistory.confidence_score)
    ).filter(
        DiagnosisHistory.user_id == current_user.id
    ).scalar()

    disease_counts = (
        db.query(
            DiagnosisHistory.disease_name,
            func.count(DiagnosisHistory.id).label("count")
        )
        .filter(DiagnosisHistory.user_id == current_user.id)
        .group_by(DiagnosisHistory.disease_name)
        .order_by(desc("count"))
        .limit(10)
        .all()
    )

    return {
        "total_diagnoses": total,
        "confident_diagnoses": confident,
        "inconclusive_diagnoses": total - confident,
        "average_confidence": round(average_confidence or 0, 4),
        "disease_distribution": [
            {"disease_name": name, "count": count}
            for name, count in disease_counts
        ]
    }


@router.delete("/{record_id}")
def delete_history_record(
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

    db.delete(record)
    db.commit()

    return {"message": "Diagnosis record deleted successfully."}
