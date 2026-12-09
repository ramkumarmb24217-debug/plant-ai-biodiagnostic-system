
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc
from datetime import datetime, timezone

from backend.database import get_db
from backend.models import User, TrackedPlant, PlantProgress, DiagnosisHistory
from backend.dependencies import get_current_user

router = APIRouter(
    prefix="/tracker",
    tags=["Plant Tracker"]
)


@router.post("/start/{diagnosis_id}")
def start_tracking(
    diagnosis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Find the diagnosis belonging to the logged-in user
    diagnosis = db.query(DiagnosisHistory).filter(
        DiagnosisHistory.id == diagnosis_id,
        DiagnosisHistory.user_id == current_user.id
    ).first()

    if diagnosis is None:
        raise HTTPException(
            status_code=404,
            detail="Diagnosis record not found."
        )

    # Prevent duplicate tracking of the same diagnosis
    existing = db.query(TrackedPlant).filter(
    TrackedPlant.user_id == current_user.id,
    TrackedPlant.diagnosis_id == diagnosis.id
    ).first()

    if not existing:
        existing = db.query(PlantProgress).join(TrackedPlant).filter(
            TrackedPlant.user_id == current_user.id,
            PlantProgress.diagnosis_id == diagnosis.id
        ).first()

    if existing:
        raise HTTPException(
            status_code=400,
            detail="This diagnosis is already being tracked."
        )

    try:
        plant = TrackedPlant(
            user_id=current_user.id,
            diagnosis_id=diagnosis.id,  # Important: link diagnosis to plant
            plant_name=diagnosis.plant_name or "Unknown Plant",
            plant_type=diagnosis.plant_name or "Unknown",
            status="active",
            notes="Plant tracking started."
        )

        db.add(plant)
        db.flush()

        baseline = PlantProgress(
            plant_id=plant.id,
            diagnosis_id=diagnosis.id,
            disease_name=diagnosis.disease_name,
            severity_score=None,
            progress_status="baseline",
            observations="Initial plant diagnosis."
        )

        db.add(baseline)
        db.commit()
        db.refresh(plant)

        return {
            "message": "Plant tracking started successfully.",
            "plant_id": plant.id,
            "plant_name": plant.plant_name,
            "disease_name": diagnosis.disease_name,
            "tracking_start_date": (
                plant.tracking_start_date.isoformat()
            )
        }

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to start plant tracking."
        )

@router.get("/plants")
def get_tracked_plants(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    plants = (
        db.query(TrackedPlant)
        .filter(TrackedPlant.user_id == current_user.id)
        .order_by(desc(TrackedPlant.tracking_start_date))
        .all()
    )

    result = []

    for plant in plants:
        progress_records = (
            db.query(PlantProgress)
            .filter(PlantProgress.plant_id == plant.id)
            .order_by(desc(PlantProgress.recorded_at))
            .all()
        )

        latest = progress_records[0] if progress_records else None

        baseline = next(
            (r for r in reversed(progress_records)
             if r.progress_status == "baseline"),
            None
        )

        result.append({
            "plant_id": plant.id,
            "plant_name": plant.plant_name,
            "plant_type": plant.plant_type,
            "status": plant.status,
            "initial_disease": (
                baseline.disease_name if baseline else None
            ),
            "latest_disease": (
                latest.disease_name if latest else None
            ),
            "latest_progress_status": (
                latest.progress_status if latest else None
            ),
            "latest_severity_score": (
                latest.severity_score if latest else None
            ),
            "total_scans": len(progress_records),
            "tracking_start_date": (
                plant.tracking_start_date.isoformat()
            ),
            "latest_update": (
                latest.recorded_at.isoformat() if latest else None
            )
        })

    return {
        "total_plants": len(result),
        "plants": result
    }

@router.get("/plants/{plant_id}/progress")
def get_plant_progress(
    plant_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    plant = db.query(TrackedPlant).filter(
        TrackedPlant.id == plant_id,
        TrackedPlant.user_id == current_user.id
    ).first()

    if plant is None:
        raise HTTPException(
            status_code=404,
            detail="Tracked plant not found."
        )

    records = (
        db.query(PlantProgress)
        .filter(PlantProgress.plant_id == plant.id)
        .order_by(PlantProgress.recorded_at.asc())
        .all()
    )

    return {
        "plant_id": plant.id,
        "plant_name": plant.plant_name,
        "status": plant.status,
        "total_records": len(records),
        "timeline": [
            {
                "id": record.id,
                "diagnosis_id": record.diagnosis_id,
                "image_path": record.image_path,
                "disease_name": record.disease_name,
                "severity_score": record.severity_score,
                "progress_status": record.progress_status,
                "treatment_applied": record.treatment_applied,
                "observations": record.observations,
                "recorded_at": record.recorded_at.isoformat()
            }
            for record in records
        ]
    }

@router.post("/update/{plant_id}")
def update_plant_progress(
    plant_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    image_path: str = None,
    disease_name: str = None,
    severity_score: float = None,
    progress_status: str = "monitoring",
    treatment_applied: str = None,
    observations: str = None
):
    """Update plant progress with new scan data"""
    # Verify plant ownership
    plant = db.query(TrackedPlant).filter(
        TrackedPlant.id == plant_id,
        TrackedPlant.user_id == current_user.id
    ).first()

    if not plant:
        raise HTTPException(
            status_code=404,
            detail="Tracked plant not found."
        )

    # Create new progress record
    progress_record = PlantProgress(
        plant_id=plant.id,
        diagnosis_id=plant.diagnosis_id,
        image_path=image_path,
        disease_name=disease_name,
        severity_score=severity_score,
        progress_status=progress_status,
        treatment_applied=treatment_applied,
        observations=observations,
        recorded_at=datetime.now(timezone.utc)
    )

    db.add(progress_record)
    db.commit()
    db.refresh(progress_record)

    return {
        "message": "Progress updated successfully",
        "record_id": progress_record.id,
        "recorded_at": progress_record.recorded_at.isoformat()
    }
