import base64
import binascii

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi import APIRouter, Depends, HTTPException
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
# UPLOAD / UPDATE PROFILE PHOTO
# =============================================

@router.post("/profile-photo")
async def update_profile_photo(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    allowed_types = {
        "image/jpeg": "jpeg",
        "image/png": "png",
        "image/webp": "webp"
    }

    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail="Only JPG, PNG and WEBP images are allowed."
        )

    image_data = await file.read()

    if not image_data:
        raise HTTPException(
            status_code=400,
            detail="Please select an image."
        )

    if len(image_data) > 5 * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail="Image must be smaller than 5 MB."
        )

    # Verify actual image content rather than trusting MIME type.
    try:
        from PIL import Image
        from io import BytesIO

        image = Image.open(BytesIO(image_data))
        image.verify()

        image_format = image.format

        if image_format not in {"JPEG", "PNG", "WEBP"}:
            raise ValueError("Unsupported image format.")

    except Exception:
        raise HTTPException(
            status_code=400,
            detail="The uploaded file is not a valid JPG, PNG or WEBP image."
        )

    extension = allowed_types[file.content_type]

    if (
        (extension == "jpeg" and image_format != "JPEG")
        or (extension == "png" and image_format != "PNG")
        or (extension == "webp" and image_format != "WEBP")
    ):
        raise HTTPException(
            status_code=400,
            detail="Image format does not match its file type."
        )

    encoded = base64.b64encode(image_data).decode("utf-8")

    current_user.profile_photo = (
        f"data:{file.content_type};base64,{encoded}"
    )

    db.commit()
    db.refresh(current_user)

    return {
        "message": "Profile photo updated successfully.",
        "profile_photo": current_user.profile_photo
    }


# =============================================
# REMOVE PROFILE PHOTO
# =============================================

@router.delete("/profile-photo")
def remove_profile_photo(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    current_user.profile_photo = None

    db.commit()

    return {
        "message": "Profile photo removed successfully."
    }