import uuid
from pathlib import Path
from fastapi.responses import FileResponse, StreamingResponse
import json
from datetime import datetime, timezone
from io import BytesIO
from PIL import Image, ImageOps
import pillow_heif
import pillow_avif
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    UploadFile,
    File,
    Form
)
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import desc

from backend.database import get_db
from backend.dependencies import get_current_user
from backend.models import (
    User,
    ChatConversation,
    ChatMessage
)
from backend.chatbot import (
    generate_agriculture_response,
    generate_agriculture_response_stream,
    analyze_leaf_image
)
# Directory for storing uploaded chatbot images
CHAT_IMAGE_DIR = Path(__file__).resolve().parent / "uploads" / "chat_images"

router = APIRouter(
    prefix="/chat",
    tags=["PlantAI Agricultural Chatbot"]
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=5000)
    language: str = "en"
    conversation_id: int | None = None



@router.post("/message")
def send_chat_message(
    request: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    message = request.message.strip()

    if not message:
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty."
        )

    language = request.language

    if language not in ("en", "kn", "hi"):
        language = "en"

    if request.conversation_id is not None:
        conversation = db.query(ChatConversation).filter(
            ChatConversation.id == request.conversation_id,
            ChatConversation.user_id == current_user.id
        ).first()

        if conversation is None:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found."
            )
    else:
        conversation = ChatConversation(
            user_id=current_user.id,
            title=message[:60],
            language=language
        )

        db.add(conversation)
        db.commit()
        db.refresh(conversation)

    conversation_id = conversation.id
    user_id = current_user.id

    previous_messages = db.query(ChatMessage).filter(
        ChatMessage.conversation_id == conversation_id,
        ChatMessage.user_id == user_id
    ).order_by(
        desc(ChatMessage.created_at),
        desc(ChatMessage.id)
    ).limit(10).all()

    previous_messages.reverse()

    conversation_history = [
        {
            "role": item.role,
            "content": item.content
        }
        for item in previous_messages
        if item.role in ("user", "assistant")
    ]

    user_message = ChatMessage(
        conversation_id=conversation_id,
        user_id=user_id,
        role="user",
        content=message
    )

    db.add(user_message)
    conversation.language = language
    conversation.updated_at = datetime.now(timezone.utc)

    db.commit()

    def stream_response():
        full_response = ""

        yield json.dumps({
            "type": "meta",
            "conversation_id": conversation_id
        }, ensure_ascii=False) + "\n"

        try:
            for chunk in generate_agriculture_response_stream(
                message=message,
                language=language,
                conversation_history=conversation_history
            ):
                full_response += chunk

                yield json.dumps({
                    "type": "token",
                    "content": chunk
                }, ensure_ascii=False) + "\n"

            assistant_message = ChatMessage(
                conversation_id=conversation_id,
                user_id=user_id,
                role="assistant",
                content=full_response
            )

            db.add(assistant_message)

            conversation.updated_at = datetime.now(timezone.utc)

            db.commit()

            yield json.dumps({
                "type": "done",
                "created_at": (
                    assistant_message.created_at.isoformat()
                    if assistant_message.created_at else None
                )
            }, ensure_ascii=False) + "\n"

        except Exception as error:
            db.rollback()

            yield json.dumps({
                "type": "error",
                "message": str(error)
            }, ensure_ascii=False) + "\n"

    return StreamingResponse(
        stream_response(),
        media_type="application/x-ndjson",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"
        }
    )


@router.get("/conversations")
def get_user_conversations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    conversations = db.query(ChatConversation).filter(
        ChatConversation.user_id == current_user.id
    ).order_by(
        desc(ChatConversation.updated_at),
        desc(ChatConversation.id)
    ).all()

    return [
        {
            "id": conversation.id,
            "title": conversation.title,
            "language": conversation.language,
            "updated_at": conversation.updated_at
        }
        for conversation in conversations
    ]


@router.get("/conversations/{conversation_id}")
def get_conversation_messages(
    conversation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    conversation = db.query(ChatConversation).filter(
        ChatConversation.id == conversation_id,
        ChatConversation.user_id == current_user.id
    ).first()

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        )

    messages = db.query(ChatMessage).filter(
        ChatMessage.conversation_id == conversation.id,
        ChatMessage.user_id == current_user.id
    ).order_by(
        ChatMessage.created_at.asc(),
        ChatMessage.id.asc()
    ).all()

    return {
        "conversation_id": conversation.id,
        "title": conversation.title,
        "language": conversation.language,
        "messages": [

            {
                "id": item.id,
                "role": item.role,
                "content": item.content,
                "image_url": (
                    f"/chat/images/{item.id}"
                    if item.image_path else None
                ),
                "created_at": item.created_at
            }

            for item in messages
        ]
    }


@router.delete("/conversations/{conversation_id}")
def delete_conversation(
    conversation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    conversation = db.query(ChatConversation).filter(
        ChatConversation.id == conversation_id,
        ChatConversation.user_id == current_user.id
    ).first()

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        )

    db.query(ChatMessage).filter(
        ChatMessage.conversation_id == conversation.id,
        ChatMessage.user_id == current_user.id
    ).delete(synchronize_session=False)

    db.delete(conversation)
    db.commit()

    return {
        "message": "Conversation deleted successfully."
    }


@router.post("/analyze-image")
async def analyze_plant_image(
    image: UploadFile = File(...),
    crop: str = Form("Unknown"),
    symptoms: str = Form("Not specified"),
    language: str = Form("en"),
    conversation_id: int | None = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    allowed_types = (
        "image/jpeg",
        "image/png",
        "image/webp"
    )

    
    # Read uploaded image
    image_bytes = await image.read(8 * 1024 * 1024 + 1)

    if not image_bytes:
        raise HTTPException(
            status_code=400,
            detail="The uploaded image is empty."
        )

    if len(image_bytes) > 8 * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail="Image size must not exceed 8 MB."
        )

    # Convert supported image formats into JPEG
    try:
        pillow_heif.register_heif_opener()

        with Image.open(BytesIO(image_bytes)) as original_image:
            converted_image = ImageOps.exif_transpose(
                original_image
            ).convert("RGB")

            # Resize large images to reduce vision-model token usage
            converted_image.thumbnail((1024, 1024))

        output = BytesIO()

        converted_image.save(
            output,
            format="JPEG",
            quality=90
        )

        image_bytes = output.getvalue()

    except Exception:
        raise HTTPException(
            status_code=400,
            detail=(
                "Unable to process this image. "
                "Please upload a valid JPG, PNG, WEBP, "
                "AVIF or HEIC photograph."
            )
        )


    if language not in ("en", "kn", "hi"):
        language = "en"

    if conversation_id is not None:
        conversation = db.query(ChatConversation).filter(
            ChatConversation.id == conversation_id,
            ChatConversation.user_id == current_user.id
        ).first()

        if conversation is None:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found."
            )
    else:
        conversation = ChatConversation(
            user_id=current_user.id,
            title=f"Leaf analysis: {crop}"[:60],
            language=language
        )

        db.add(conversation)
        db.commit()
        db.refresh(conversation)

    user_description = (
        f"Leaf image uploaded for analysis. "
        f"Crop: {crop}. "
        f"Reported symptoms: {symptoms}."
    )
        # Save the converted image permanently
    CHAT_IMAGE_DIR.mkdir(parents=True, exist_ok=True)

    image_filename = f"{uuid.uuid4().hex}.jpg"
    image_file_path = CHAT_IMAGE_DIR / image_filename
    image_file_path.write_bytes(image_bytes)

    relative_image_path = str(
        Path("uploads") / "chat_images" / image_filename
    )

    user_message = ChatMessage(
        conversation_id=conversation.id,
        user_id=current_user.id,
        role="user",
        content=user_description,
        image_path=relative_image_path
    )       

    db.add(user_message)
    conversation.language = language
    conversation.updated_at = datetime.now(timezone.utc)
    db.commit()

    try:
        ai_response = analyze_leaf_image(
            image_bytes=image_bytes,
            filename=image.filename or "leaf_image.jpg",
            crop=crop,
            symptoms=symptoms,
            language=language
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except RuntimeError as error:
        raise HTTPException(
            status_code=503,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to analyse the image. Please try again."
        )

    assistant_message = ChatMessage(
        conversation_id=conversation.id,
        user_id=current_user.id,
        role="assistant",
        content=ai_response
    )

    db.add(assistant_message)
    conversation.updated_at = datetime.now(timezone.utc)
    db.commit()

    return {
        "conversation_id": conversation.id,
        "crop": crop,
        "assistant_response": ai_response,
        "language": language
    }
@router.get("/images/{message_id}")
def get_chat_image(
    message_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    message = db.query(ChatMessage).filter(
        ChatMessage.id == message_id,
        ChatMessage.user_id == current_user.id,
        ChatMessage.role == "user"
    ).first()

    if message is None or not message.image_path:
        raise HTTPException(
            status_code=404,
            detail="Image not found."
        )

    image_path = (
        Path(__file__).resolve().parent / message.image_path
    ).resolve()

    if not image_path.is_relative_to(CHAT_IMAGE_DIR.resolve()):
        raise HTTPException(
            status_code=403,
            detail="Invalid image path."
        )

    if not image_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Image file not found."
        )

    return FileResponse(
        path=image_path,
        media_type="image/jpeg"
    )