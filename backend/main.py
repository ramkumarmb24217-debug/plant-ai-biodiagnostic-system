
import os
import json
import time
import tempfile

from datetime import datetime, timezone
from io import BytesIO

import numpy as np
import cv2

from PIL import Image

from fastapi import (
    FastAPI,
    File,
    UploadFile,
    HTTPException,
    Depends
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from sqlalchemy.orm import Session

from backend.model import PlantDiseaseClassifier
from backend.database import get_db, init_db
from backend.models import (
    User,
    DiagnosisHistory,
    TrackedPlant,
    PlantProgress,
    PlantCareLog,
    PlantCareReminder
)
from backend.dependencies import get_current_user

from backend.routes_auth import router as auth_router
from backend.routes_history import router as history_router
from backend.routes_reports import router as reports_router
from backend.routes_chatbot import router as chatbot_router
from backend.routes_tracker import router as tracker_router
from backend.routes_community import router as community_router
from backend.llama_fallback import classify_with_llama


app = FastAPI(
    title="PlantAI BioDiagnostic Inference API",
    description="Real-world Deep Learning Plant Disease Detection API with Grad-CAM Explainability",
    version="3.0.0"
)

# --------------------------------------------------
# CORS CONFIGURATION
# --------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------
# FRONTEND CONFIGURATION
# --------------------------------------------------

FRONTEND_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..")
)


@app.get("/")
def serve_index():
    return FileResponse(
        os.path.join(FRONTEND_DIR, "index.html")
    )


@app.get("/index.html")
def serve_index_alt():
    return FileResponse(
        os.path.join(FRONTEND_DIR, "index.html")
    )


@app.get("/style.css")
def serve_css():
    return FileResponse(
        os.path.join(FRONTEND_DIR, "style.css"),
        media_type="text/css"
    )


@app.get("/auth-fix.css")
def serve_auth_fix_css():
    return FileResponse(
        os.path.join(FRONTEND_DIR, "auth-fix.css"),
        media_type="text/css"
    )


@app.get("/app.js")
def serve_js():
    return FileResponse(
        os.path.join(FRONTEND_DIR, "app.js"),
        media_type="application/javascript"
    )
# Serve multilingual language support
@app.get("/language.js")
def serve_language_js():
    return FileResponse(
        os.path.join(FRONTEND_DIR, "language.js"),
        media_type="application/javascript"
    )

# --------------------------------------------------
# REGISTER API ROUTERS
# --------------------------------------------------

app.include_router(auth_router)
app.include_router(history_router)
app.include_router(reports_router)
app.include_router(chatbot_router)
app.include_router(tracker_router)
app.include_router(community_router)


# --------------------------------------------------
# GLOBAL MODEL INSTANCE
# --------------------------------------------------

classifier = None


# --------------------------------------------------
# EXISTING TELEMETRY LOG CONFIGURATION
# --------------------------------------------------

LOGS_DIR = os.path.join(
    tempfile.gettempdir(),
    "plantai_logs"
)

LOGS_FILE = os.path.join(
    LOGS_DIR,
    "predictions.json"
)

os.makedirs(LOGS_DIR, exist_ok=True)

if not os.path.exists(LOGS_FILE):
    with open(LOGS_FILE, "w") as f:
        json.dump([], f)


# --------------------------------------------------
# STARTUP: DATABASE + AI MODEL
# --------------------------------------------------

@app.on_event("startup")
def startup_application():
    global classifier

    print("[*] Booting PlantAI BioDiagnostic Backend...")

    # Initialize SQLite tables
    init_db()

    print("[+] PlantAI SQLite Database Ready!")

    # Load existing Keras classifier
    classifier = PlantDiseaseClassifier(
        architecture="keras_cnn"
    )
    app.state.classifier = classifier

    print("[+] PlantAI Keras CNN Ready!")
    print(
        f"[+] Total trained classes: "
        f"{len(classifier.class_names)}"
    )


# --------------------------------------------------
# GOOGLE MAPS PUBLIC BROWSER CONFIGURATION
# --------------------------------------------------

@app.get("/api/config/maps")
def get_maps_configuration():
    # Maps JavaScript API keys are browser-visible by design. Restrict this
    # key by HTTP referrer and API in Google Cloud Console.
    return {"google_maps_api_key": os.getenv("GOOGLE_MAPS_API_KEY", "").strip()}


# --------------------------------------------------
# HEALTH CHECK
# --------------------------------------------------

@app.get("/health")
def health_check():

    return {
        "status": "online",
        "system": "PlantAI BioDiagnostic Keras Engine",
        "model_loaded": classifier is not None,
        "database": "SQLite",
        "authentication": "JWT",
        "classes_count": (
            len(classifier.class_names)
            if classifier is not None else 0
        ),
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat()
    }


# --------------------------------------------------
# GET TRAINED CLASSES
# --------------------------------------------------

@app.get("/classes")
def get_classes():

    if classifier is None:
        raise HTTPException(
            status_code=500,
            detail="AI Model not loaded."
        )

    return {
        "total_classes": len(classifier.class_names),
        "classes": classifier.class_names
    }


# --------------------------------------------------
# SAVE DIAGNOSIS TO SQLITE
# --------------------------------------------------

def save_diagnosis(
    result: dict,
    filename: str,
    current_user: User,
    db: Session
):
    try:
        confidence = float(
            result.get("confidence_score", 0.0) or 0.0
        )

        inference_time = float(
            result.get("inference_time_ms", 0.0) or 0.0
        )

        top3 = result.get("top3_predictions", [])

        record = DiagnosisHistory(
            user_id=current_user.id,
            filename=filename,
            image_path=None,
            disease_name=result.get(
                "disease_name",
                "Unknown"
            ),
            plant_name=result.get(
                "plant_name",
                "Unknown"
            ),
            confidence_score=confidence,
            inference_time_ms=inference_time,
            status_code=result.get(
                "status_code",
                "UNKNOWN"
            ),
            is_confident=int(
                bool(result.get("is_confident", False))
            ),
            top3_predictions=json.dumps(top3)
        )

        db.add(record)
        db.commit()
        db.refresh(record)

        print(
            f"[DATABASE] Diagnosis {record.id} "
            f"saved for user {current_user.id}"
        )

        return record

    except Exception as e:
        db.rollback()

        print(
            f"[DATABASE ERROR] Failed to save diagnosis: {e}"
        )

        raise HTTPException(
            status_code=500,
            detail="Diagnosis completed, but saving the history failed."
        )


# --------------------------------------------------
# PREDICT PLANT DISEASE
# --------------------------------------------------

@app.post("/predict")
async def predict_plant_disease(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    # Validate uploaded file type
    if not (file.content_type or "").startswith("image/"):
        raise HTTPException(
            status_code=400,
            detail="Uploaded file must be a valid image (JPEG/PNG/WebP)."
        )

    # Read and decode image
    try:
        contents = await file.read()

        image = Image.open(
            BytesIO(contents)
        ).convert("RGB")

    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Failed to decode image file: {str(e)}"
        )

    if classifier is None:
        raise HTTPException(
            status_code=500,
            detail="AI Model not loaded."
        )

    # --------------------------------------------------
    # EXISTING LEAF IMAGE VALIDATION
    # --------------------------------------------------

    image_array = np.array(
        image.convert("RGB")
    )

    hsv = cv2.cvtColor(
        image_array,
        cv2.COLOR_RGB2HSV
    )

    vegetation_mask = cv2.inRange(
        hsv,
        np.array([20, 25, 25]),
        np.array([100, 255, 255])
    )

    vegetation_ratio = (
        np.count_nonzero(vegetation_mask)
        / vegetation_mask.size
    )

    print(
        f"[IMAGE VALIDATION] "
        f"Vegetation ratio: {vegetation_ratio:.3f}"
    )

    # Invalid image result
    if vegetation_ratio < 0.08:

        result = {
            "is_confident": False,
            "is_leaf_detected": False,
            "status_code": "INVALID_IMAGE",
            "disease_name": "Invalid Image",
            "plant_name": "Unknown",
            "confidence_score": 0.0,
            "message": (
                "No sufficient leaf-like vegetation detected. "
                "Please upload a clear plant leaf image."
            ),
            "top3_predictions": [],
            "gradcam_heatmap": None
        }

        # Save invalid image scan to the user's history
        save_diagnosis(
            result,
            file.filename or "unknown_image",
            current_user,
            db
        )

        return result

    # --------------------------------------------------
    # EXISTING KERAS MODEL INFERENCE
    # --------------------------------------------------

    result = classifier.predict(
        image,
        filename=file.filename or ""
    )

    # --------------------------------------------------
    # OPTIONAL LLAMA VISION FALLBACK FOR UNCERTAIN CNN SCANS
    # The trained CNN remains untouched for confident predictions.
    # Invalid/non-leaf images are never sent to the vision provider.
    # --------------------------------------------------
    cnn_label_text = " ".join([
        str(result.get("raw_class", "")),
        str(result.get("disease_name", "")),
        str(result.get("status", "")),
    ]).lower()

    # A catch-all/unknown class must trigger Llama even when its softmax
    # score is high. Confidence in an "unknown" bucket is not a disease ID.
    is_unclassified_prediction = any(
        marker in cnn_label_text
        for marker in (
            "unclassified",
            "unknown disease",
            "unknown leaf",
            "unclassified leaf",
            "unclassified condition",
        )
    )

    should_use_llama = (
        result.get("status_code") in {"LOW_CONFIDENCE", "UNKNOWN_IMAGE"}
        or is_unclassified_prediction
    )

    if (
        should_use_llama
        and result.get("is_leaf_detected") is not False
    ):
        fallback = classify_with_llama(
            contents,
            mime_type=file.content_type or "image/jpeg",
            cnn_candidates=result.get("top3_predictions", [])
        )
        result["llama_fallback"] = fallback

        if fallback.get("status") == "identified" and fallback.get("is_leaf"):
            result["cnn_prediction"] = {
                "raw_class": result.get("raw_class"),
                "disease_name": result.get("disease_name"),
                "plant_name": result.get("plant_name"),
                "confidence_score": result.get("confidence_score"),
                "top3_predictions": result.get("top3_predictions", [])
            }
            result["fallback_used"] = True
            result["diagnosis_source"] = "llama_vision_fallback"
            result["disease_name"] = fallback.get("disease_name", "Possible condition")
            result["plant_name"] = fallback.get("plant_name", "Unknown")
            result["status"] = "AI-assisted suggestion — needs confirmation"
            result["status_code"] = "LLAMA_FALLBACK"
            result["message"] = (
                "The CNN returned an uncertain or catch-all class. Llama Vision suggests "
                "a possible condition. This is not a confirmed diagnosis; verify symptoms "
                "in the field."
            )
            # Keep is_confident false so this AI suggestion is never counted
            # as a confirmed/high-confidence CNN diagnosis.
            result["is_confident"] = False
        else:
            result["fallback_used"] = True
            result["diagnosis_source"] = "cnn_plus_llama_review"

    # --------------------------------------------------
    # SAVE DIAGNOSIS TO USER HISTORY
    # --------------------------------------------------

    save_diagnosis(
        result,
        file.filename or "unknown_image",
        current_user,
        db
    )

    # --------------------------------------------------
    # EXISTING JSON TELEMETRY LOGGING
    # --------------------------------------------------

    log_entry = {
        "id": f"log_{int(time.time() * 1000)}",
        "filename": file.filename,
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "is_confident": result.get(
            "is_confident",
            False
        ),
        "confidence_score": result.get(
            "confidence_score",
            0.0
        ),
        "disease_name": result.get(
            "disease_name",
            "Low Confidence"
        ),
        "plant_name": result.get(
            "plant_name",
            "Unknown"
        ),
        "inference_time_ms": result.get(
            "inference_time_ms",
            0.0
        ),
        "top3_predictions": result.get(
            "top3_predictions",
            []
        )
    }

    _write_telemetry_log(log_entry)

    return result


# --------------------------------------------------
# EXISTING TELEMETRY LOG ENDPOINT
# --------------------------------------------------

@app.get("/logs")
def get_inference_logs(limit: int = 50):

    try:
        limit = max(1, min(limit, 200))

        with open(LOGS_FILE, "r") as f:
            logs = json.load(f)

        return {
            "total_logs": len(logs),
            "logs": logs[-limit:]
        }

    except Exception as e:

        return {
            "total_logs": 0,
            "logs": [],
            "error": str(e)
        }


# --------------------------------------------------
# EXISTING TELEMETRY LOG WRITER
# --------------------------------------------------

def _write_telemetry_log(log_entry: dict):

    try:
        logs = []

        if os.path.exists(LOGS_FILE):
            with open(LOGS_FILE, "r") as f:
                logs = json.load(f)

        logs.append(log_entry)

        with open(LOGS_FILE, "w") as f:
            json.dump(
                logs[-200:],
                f,
                indent=2
            )

    except Exception as e:

        print(
            f"[!] Warning: Failed to write log: {e}"
        )


# --------------------------------------------------
# RUN APPLICATION
# --------------------------------------------------

if __name__ == "__main__":

    import uvicorn

    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=8000,
        reload=False
    )
