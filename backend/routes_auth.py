import os
import uuid
from io import BytesIO

from PIL import Image, UnidentifiedImageError
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from backend.database import get_db
from backend.models import User
from backend.schemas import (
    UserRegister,
    UserLogin,
    UserResponse,
    TokenResponse
)
from backend.auth import (
    hash_password,
    verify_password,
    create_access_token
)
from backend.dependencies import get_current_user

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserResponse)
def register_user(
    data: UserRegister,
    db: Session = Depends(get_db)
):
    email = str(data.email).strip().lower()

    existing_user = db.query(User).filter(
        User.email == email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists."
        )

    user = User(
        name=data.name.strip(),
        email=email,
        hashed_password=hash_password(data.password)
    )

    db.add(user)

    try:
        db.commit()
        db.refresh(user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists."
        )

    return user


@router.post("/login", response_model=TokenResponse)
def login_user(
    data: UserLogin,
    db: Session = Depends(get_db)
):
    email = str(data.email).strip().lower()

    user = db.query(User).filter(
        User.email == email
    ).first()

    if not user or not verify_password(
        data.password,
        user.hashed_password
    ):
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password."
        )

    token = create_access_token(user.id)

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": user
    }


@router.get("/me", response_model=UserResponse)
def get_my_profile(
    current_user: User = Depends(get_current_user)
):
    return current_user
# =============================================
# PROFILE PHOTO STORAGE (100 MB MAXIMUM)
# =============================================

PROFILE_UPLOAD_DIR = os.path.join(
    os.path.dirname(__file__), "profile_uploads"
)
MAX_PROFILE_PHOTO_BYTES = 100 * 1024 * 1024
ALLOWED_IMAGE_FORMATS = {
    "image/jpeg": ("JPEG", ".jpg"),
    "image/png": ("PNG", ".png"),
    "image/webp": ("WEBP", ".webp"),
}


@router.post("/profile-photo")
async def update_profile_photo(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if file.content_type not in ALLOWED_IMAGE_FORMATS:
        raise HTTPException(
            status_code=400,
            detail="Only JPG, PNG and WEBP images are allowed."
        )

    image_data = await file.read(MAX_PROFILE_PHOTO_BYTES + 1)
    if not image_data:
        raise HTTPException(status_code=400, detail="Please select an image.")
    if len(image_data) > MAX_PROFILE_PHOTO_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Profile photo must not exceed 100 MB."
        )

    expected_format, extension = ALLOWED_IMAGE_FORMATS[file.content_type]
    try:
        image = Image.open(BytesIO(image_data))
        image.verify()
        if image.format != expected_format:
            raise ValueError("Image format mismatch")
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="The uploaded file is not a valid JPG, PNG or WEBP image."
        )

    os.makedirs(PROFILE_UPLOAD_DIR, exist_ok=True)
    filename = f"user_{current_user.id}_{uuid.uuid4().hex}{extension}"
    destination = os.path.join(PROFILE_UPLOAD_DIR, filename)
    with open(destination, "wb") as output:
        output.write(image_data)

    old_photo = current_user.profile_photo
    current_user.profile_photo = f"/auth/profile-photo/{filename}"
    db.commit()
    db.refresh(current_user)

    if old_photo and old_photo.startswith("/auth/profile-photo/"):
        old_name = os.path.basename(old_photo)
        old_path = os.path.join(PROFILE_UPLOAD_DIR, old_name)
        if os.path.isfile(old_path):
            try:
                os.remove(old_path)
            except OSError:
                pass

    return {
        "message": "Profile photo updated successfully.",
        "profile_photo": current_user.profile_photo
    }


@router.get("/profile-photo/{filename}")
def get_profile_photo(filename: str):
    safe_name = os.path.basename(filename)
    path = os.path.join(PROFILE_UPLOAD_DIR, safe_name)
    if not os.path.isfile(path):
        raise HTTPException(status_code=404, detail="Profile photo not found.")
    return FileResponse(path)


@router.delete("/profile-photo")
def remove_profile_photo(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    old_photo = current_user.profile_photo
    current_user.profile_photo = None
    db.commit()

    if old_photo and old_photo.startswith("/auth/profile-photo/"):
        old_path = os.path.join(
            PROFILE_UPLOAD_DIR, os.path.basename(old_photo)
        )
        if os.path.isfile(old_path):
            try:
                os.remove(old_path)
            except OSError:
                pass

    return {"message": "Profile photo removed successfully."}


@router.patch("/profile")
def update_profile(
    data: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    name = str(data.get("name", "")).strip()
    if not name or len(name) > 100:
        raise HTTPException(
            status_code=400,
            detail="Name must contain 1 to 100 characters."
        )
    current_user.name = name
    district = str(data.get("district", current_user.district or "")).strip()
    state = str(data.get("state", current_user.state or "")).strip()
    if len(district) > 100 or len(state) > 100:
        raise HTTPException(status_code=400, detail="District and state must be 100 characters or fewer.")
    current_user.district = district or None
    current_user.state = state or None
    db.commit()
    db.refresh(current_user)
    return {"message": "Profile updated successfully.", "user": current_user}
