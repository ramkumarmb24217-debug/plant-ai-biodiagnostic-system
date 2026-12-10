import json
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    File,
    UploadFile,
    Request,
    Form
)

from pathlib import Path
from io import BytesIO
from uuid import uuid4
from PIL import Image
from fastapi.responses import FileResponse
import mimetypes
from sqlalchemy.orm import Session
from sqlalchemy import desc
from datetime import datetime, timezone

from backend.database import get_db
from backend.models import User, TrackedPlant, PlantProgress, DiagnosisHistory,PlantCareLog,PlantCareReminder
from backend.dependencies import get_current_user
from backend.pathology_db import get_pathology_details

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

    image_path: str = Form(None),
    disease_name: str = Form(None),
    severity_score: float = Form(None),
    progress_status: str = Form("monitoring"),
    treatment_applied: str = Form(None),
    observations: str = Form(None)
):
    """Update plant progress with new scan data"""

    plant = db.query(TrackedPlant).filter(
        TrackedPlant.id == plant_id,
        TrackedPlant.user_id == current_user.id
    ).first()

    if not plant:
        raise HTTPException(
            status_code=404,
            detail="Tracked plant not found."
        )

    try:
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

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Unable to update plant progress: {str(e)}"
        )

@router.post("/scan/{plant_id}")
async def scan_tracked_plant(
    plant_id: int,
    request: Request,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # 1. Verify plant ownership
    plant = db.query(TrackedPlant).filter(
        TrackedPlant.id == plant_id,
        TrackedPlant.user_id == current_user.id
    ).first()

    if not plant:
        raise HTTPException(
            status_code=404,
            detail="Tracked plant not found."
        )

    # 2. Get the already-loaded AI model
    classifier = getattr(request.app.state, "classifier", None)

    if classifier is None:
        raise HTTPException(
            status_code=503,
            detail="PlantAI model is not loaded."
        )

    # 3. Validate and read uploaded image
    if not (file.content_type or "").startswith("image/"):
        raise HTTPException(
            status_code=400,
            detail="Please upload an image."
        )

    contents = await file.read()

    if not contents or len(contents) > 10 * 1024 * 1024:
        raise HTTPException(
            status_code=400,
            detail="Image must be smaller than 10 MB."
        )

    try:
        image = Image.open(BytesIO(contents)).convert("RGB")
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Invalid image file."
        )

    # 4. Run AI prediction
    try:
        result = classifier.predict(
            image,
            filename=file.filename or "plant_scan.jpg"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"AI analysis failed: {str(e)}"
        )

    if result.get("status_code") == "UNKNOWN_IMAGE":
        raise HTTPException(
            status_code=400,
            detail="No valid plant leaf detected."
        )

    # 5. Save uploaded image
    upload_dir = Path(__file__).resolve().parent / "tracker_uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)

    filename = f"{uuid4().hex}.jpg"
    saved_file = upload_dir / filename

    image.save(saved_file, format="JPEG", quality=90)

    image_path = f"tracker_uploads/{filename}"

    # 6. Determine monitoring status
    if not result.get("is_confident", False):
        progress_status = "needs_review"
    elif "healthy" in result.get("raw_class", "").lower():
        progress_status = "possible_recovery"
    else:
        progress_status = "monitoring"

    # 7. Save AI result to progress timeline
    progress_record = PlantProgress(
        plant_id=plant.id,
        diagnosis_id=plant.diagnosis_id,
        image_path=image_path,
        disease_name=result.get("disease_name", "Unknown"),
        severity_score=result.get("health_score"),
        progress_status=progress_status,
        observations=(
            f"Automatic AI scan. "
            f"Confidence: {result.get('confidence_score', 0)}%. "
            f"Prediction: {result.get('raw_class', 'Unknown')}."
        ),
        recorded_at=datetime.now(timezone.utc)
    )

    try:
        db.add(progress_record)
        db.commit()
        db.refresh(progress_record)
    except Exception:
        db.rollback()
        saved_file.unlink(missing_ok=True)
        raise HTTPException(
            status_code=500,
            detail="Unable to save plant progress."
        )

    return {
        "message": "Plant scan completed successfully.",
        "plant_id": plant.id,
        "record_id": progress_record.id,
        "disease_name": progress_record.disease_name,
        "confidence_score": result.get("confidence_score", 0),
        "progress_status": progress_status,
        "image_path": image_path,
        "recorded_at": progress_record.recorded_at.isoformat()
    }

@router.get("/progress/{record_id}/image")
def get_tracker_progress_image(
    record_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Find the image record belonging to this user
    record = (
        db.query(PlantProgress)
        .join(TrackedPlant)
        .filter(
            PlantProgress.id == record_id,
            TrackedPlant.user_id == current_user.id
        )
        .first()
    )

    if not record or not record.image_path:
        raise HTTPException(
            status_code=404,
            detail="Plant scan image not found."
        )

    # Resolve image path safely
    backend_dir = Path(__file__).resolve().parent
    upload_dir = (backend_dir / "tracker_uploads").resolve()
    image_file = (backend_dir / record.image_path).resolve()

    if upload_dir not in image_file.parents:
        raise HTTPException(
            status_code=403,
            detail="Invalid image path."
        )

    if not image_file.is_file():
        raise HTTPException(
            status_code=404,
            detail="Image file does not exist."
        )

    media_type = (
        mimetypes.guess_type(str(image_file))[0]
        or "application/octet-stream"
    )

    return FileResponse(
        path=str(image_file),
        media_type=media_type
    )

from pydantic import BaseModel, Field
from typing import Optional


class PlantCareCreate(BaseModel):
    care_type: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    quantity: Optional[str] = None
    notes: Optional[str] = None

class PlantCareReminderCreate(BaseModel):
    care_type: str = Field(..., min_length=1, max_length=100)
    reminder_at: datetime
    notes: Optional[str] = None



@router.post("/care/{plant_id}")
def add_plant_care(
    plant_id: int,
    care: PlantCareCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    plant = db.query(TrackedPlant).filter(
        TrackedPlant.id == plant_id,
        TrackedPlant.user_id == current_user.id
    ).first()

    if not plant:
        raise HTTPException(
            status_code=404,
            detail="Tracked plant not found."
        )

    care_type = care.care_type.strip()

    allowed_types = {
        "watering",
        "fertilizer",
        "sunlight",
        "treatment",
        "other"
    }

    if care_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail="Invalid care activity type."
        )

    record = PlantCareLog(
        plant_id=plant.id,
        care_type=care_type,
        description=care.description,
        quantity=care.quantity,
        notes=care.notes
    )

    try:
        db.add(record)
        db.commit()
        db.refresh(record)

        return {
            "message": "Plant care activity saved.",
            "id": record.id,
            "plant_id": record.plant_id,
            "care_type": record.care_type,
            "description": record.description,
            "quantity": record.quantity,
            "notes": record.notes,
            "recorded_at": record.recorded_at.isoformat()
        }

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to save plant care activity."
        )


@router.get("/care/{plant_id}")
def get_plant_care(
    plant_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    plant = db.query(TrackedPlant).filter(
        TrackedPlant.id == plant_id,
        TrackedPlant.user_id == current_user.id
    ).first()

    if not plant:
        raise HTTPException(
            status_code=404,
            detail="Tracked plant not found."
        )

    records = (
        db.query(PlantCareLog)
        .filter(PlantCareLog.plant_id == plant.id)
        .order_by(PlantCareLog.recorded_at.desc())
        .all()
    )

    return {
        "plant_id": plant.id,
        "total_records": len(records),
        "care_history": [
            {
                "id": record.id,
                "care_type": record.care_type,
                "description": record.description,
                "quantity": record.quantity,
                "notes": record.notes,
                "recorded_at": record.recorded_at.isoformat()
            }
            for record in records
        ]
    }
# =====================================================
# PLANT CARE SUMMARY API
# =====================================================

# =====================================================
# DELETE PLANT CARE ACTIVITY API
# =====================================================

@router.delete("/care/{plant_id}/{record_id}")
def delete_plant_care(
    plant_id: int,
    record_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    record = (
        db.query(PlantCareLog)
        .join(TrackedPlant, PlantCareLog.plant_id == TrackedPlant.id)
        .filter(
            PlantCareLog.id == record_id,
            PlantCareLog.plant_id == plant_id,
            TrackedPlant.user_id == current_user.id
        )
        .first()
    )

    if not record:
        raise HTTPException(
            status_code=404,
            detail="Care activity not found."
        )

    db.delete(record)
    db.commit()

    return {
        "message": "Care activity deleted successfully.",
        "record_id": record_id
    }

@router.get("/care/{plant_id}/summary")
def get_plant_care_summary(
    plant_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    plant = db.query(TrackedPlant).filter(
        TrackedPlant.id == plant_id,
        TrackedPlant.user_id == current_user.id
    ).first()

    if not plant:
        raise HTTPException(
            status_code=404,
            detail="Tracked plant not found."
        )

    records = db.query(PlantCareLog).filter(
        PlantCareLog.plant_id == plant.id
    ).all()

    summary = {
        "watering": 0,
        "fertilizer": 0,
        "sunlight": 0,
        "treatment": 0,
        "other": 0
    }

    for record in records:
        if record.care_type in summary:
            summary[record.care_type] += 1

    return {
        "plant_id": plant.id,
        "total_activities": len(records),
        "activity_summary": summary,
        "last_care_date": (
            max(record.recorded_at for record in records).isoformat()
            if records else None
        )
    }

# =====================================================
# PLANT CARE REMINDER APIs
# =====================================================

@router.post("/reminders/{plant_id}")
def create_plant_care_reminder(
    plant_id: int,
    reminder: PlantCareReminderCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    plant = db.query(TrackedPlant).filter(
        TrackedPlant.id == plant_id,
        TrackedPlant.user_id == current_user.id
    ).first()

    if not plant:
        raise HTTPException(
            status_code=404,
            detail="Tracked plant not found."
        )

    allowed_types = {
        "watering", "fertilizer", "sunlight",
        "treatment", "other"
    }

    if reminder.care_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail="Invalid care type."
        )

    new_reminder = PlantCareReminder(
        plant_id=plant.id,
        care_type=reminder.care_type,
        reminder_at=reminder.reminder_at,
        notes=reminder.notes
    )

    db.add(new_reminder)
    db.commit()
    db.refresh(new_reminder)

    return {
        "message": "Plant care reminder created successfully.",
        "id": new_reminder.id,
        "plant_id": new_reminder.plant_id,
        "care_type": new_reminder.care_type,
        "reminder_at": new_reminder.reminder_at.isoformat(),
        "notes": new_reminder.notes,
        "is_completed": new_reminder.is_completed
    }


@router.get("/reminders/{plant_id}")
def get_plant_care_reminders(
    plant_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    plant = db.query(TrackedPlant).filter(
        TrackedPlant.id == plant_id,
        TrackedPlant.user_id == current_user.id
    ).first()

    if not plant:
        raise HTTPException(
            status_code=404,
            detail="Tracked plant not found."
        )

    reminders = (
        db.query(PlantCareReminder)
        .filter(PlantCareReminder.plant_id == plant.id)
        .order_by(PlantCareReminder.reminder_at.asc())
        .all()
    )

    return {
        "plant_id": plant.id,
        "total_reminders": len(reminders),
        "reminders": [
            {
                "id": item.id,
                "care_type": item.care_type,
                "reminder_at": item.reminder_at.isoformat(),
                "notes": item.notes,
                "is_completed": item.is_completed
            }
            for item in reminders
        ]
    }

# =====================================================
# MARK PLANT CARE REMINDER AS COMPLETED
# =====================================================

@router.patch("/reminders/{plant_id}/{reminder_id}/complete")
def complete_plant_care_reminder(
    plant_id: int,
    reminder_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    reminder = (
        db.query(PlantCareReminder)
        .join(TrackedPlant, PlantCareReminder.plant_id == TrackedPlant.id)
        .filter(
            PlantCareReminder.id == reminder_id,
            PlantCareReminder.plant_id == plant_id,
            TrackedPlant.user_id == current_user.id
        )
        .first()
    )

    if not reminder:
        raise HTTPException(
            status_code=404,
            detail="Reminder not found."
        )

    reminder.is_completed = True
    db.commit()
    db.refresh(reminder)

    return {
        "message": "Reminder marked as completed.",
        "id": reminder.id,
        "is_completed": reminder.is_completed
    }

# =====================================================
# DELETE PLANT CARE REMINDER
# =====================================================

@router.delete("/reminders/{plant_id}/{reminder_id}")
def delete_plant_care_reminder(
    plant_id: int,
    reminder_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    reminder = (
        db.query(PlantCareReminder)
        .join(TrackedPlant, PlantCareReminder.plant_id == TrackedPlant.id)
        .filter(
            PlantCareReminder.id == reminder_id,
            PlantCareReminder.plant_id == plant_id,
            TrackedPlant.user_id == current_user.id
        )
        .first()
    )

    if not reminder:
        raise HTTPException(
            status_code=404,
            detail="Reminder not found."
        )

    db.delete(reminder)
    db.commit()

    return {
        "message": "Reminder deleted successfully.",
        "reminder_id": reminder_id
    }

@router.get("/suggestions/{plant_id}")
def get_smart_plant_care_suggestions(
    plant_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # 1. Verify plant ownership
    plant = db.query(TrackedPlant).filter(
        TrackedPlant.id == plant_id,
        TrackedPlant.user_id == current_user.id
    ).first()

    if not plant:
        raise HTTPException(
            status_code=404,
            detail="Tracked plant not found."
        )

    # 2. Get linked diagnosis
    if not plant.diagnosis_id:
        return {
            "plant_id": plant.id,
            "plant_name": plant.plant_name,
            "message": "No diagnosis is linked to this plant yet.",
            "suggestions": [],
            "care_history": []
        }

    diagnosis = db.query(DiagnosisHistory).filter(
        DiagnosisHistory.id == plant.diagnosis_id,
        DiagnosisHistory.user_id == current_user.id
    ).first()

    if not diagnosis:
        raise HTTPException(
            status_code=404,
            detail="Linked diagnosis not found."
        )

    # 3. Read top predictions
    try:
        predictions = (
            json.loads(diagnosis.top3_predictions)
            if diagnosis.top3_predictions else []
        )
    except (json.JSONDecodeError, TypeError):
        predictions = []

    # 4. Get recent care history
    care_records = db.query(PlantCareLog).filter(
        PlantCareLog.plant_id == plant.id
    ).order_by(
        PlantCareLog.recorded_at.desc()
    ).limit(10).all()

    care_history = [
        {
            "care_type": record.care_type,
            "description": record.description,
            "quantity": record.quantity,
            "recorded_at": (
                record.recorded_at.isoformat()
                if record.recorded_at else None
            )
        }
        for record in care_records
    ]

    # 5. Avoid disease-specific suggestions for uncertain results
    if not diagnosis.is_confident:
        return {
            "plant_id": plant.id,
            "plant_name": plant.plant_name,
            "diagnosis": diagnosis.disease_name,
            "confidence_score": diagnosis.confidence_score,
            "message": (
                "The diagnosis confidence is low. "
                "Upload a clearer plant image for another assessment."
            ),
            "suggestions": [
                "Take a clear photo of the affected leaf.",
                "Check both sides of the leaf for visible symptoms.",
                "Avoid applying chemical treatments based only on this prediction."
            ],
            "care_history": care_history
        }

    # 6. Find exact model class from saved top prediction
    raw_class = (
        predictions[0].get("raw_class")
        if predictions and isinstance(predictions[0], dict)
        else None
    )

    if not raw_class:
        return {
            "plant_id": plant.id,
            "plant_name": plant.plant_name,
            "diagnosis": diagnosis.disease_name,
            "message": "Exact disease class is unavailable.",
            "suggestions": [
                "Review the diagnosis before selecting a treatment."
            ],
            "care_history": care_history
        }

    # 7. Retrieve pathology information
    details = get_pathology_details(raw_class)

    if not details:
        raise HTTPException(
            status_code=404,
            detail="Pathology guidance not found."
        )

    # 8. Prepare suggestions from your pathology database
    suggestions = {
        "causes": details.get("causes", []),
        "symptoms": details.get("symptoms", []),
        "organic_treatment": details.get("organic_treatment", []),
        "fertilizers": details.get("fertilizers", []),
        "prevention": details.get("prevention", []),
        "guidance_note": details.get("guidance_note", "")
    }

    return {
        "plant_id": plant.id,
        "plant_name": plant.plant_name,
        "diagnosis": diagnosis.disease_name,
        "model_class": raw_class,
        "confidence_score": diagnosis.confidence_score,
        "suggestions": suggestions,
        "care_history": care_history,
        "message": (
            "Suggestions are based on the model prediction and "
            "the available plant pathology guidance. "
            "Verify the diagnosis before treatment."
        )
    }


