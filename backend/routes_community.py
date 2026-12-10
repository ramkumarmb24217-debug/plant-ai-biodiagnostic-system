import os
import requests
import statistics
from urllib.parse import urlencode
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import timedelta
import uuid
from pathlib import Path
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import or_, desc, func
from backend.database import get_db
from backend.dependencies import get_current_user
from backend.pathology_db import CLASSES_LIST, get_pathology_details
from backend.models import (
    User, FarmerFollow, CommunityPost, CommunityPostLike,
    CommunityPostComment, FarmerMessage,
    FarmerGroup, FarmerGroupMembership, FarmerGroupPost,
    FarmerMarketplaceListing, DiagnosisHistory
)

router = APIRouter(prefix="/community", tags=["Farmer Community"])
MEDIA_DIR = Path(__file__).resolve().parent / "uploads" / "community"
ALLOWED_TYPES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
MAX_IMAGE_BYTES = 8 * 1024 * 1024

class PostText(BaseModel):
    content: str = Field(min_length=1, max_length=2000)

class CommentText(BaseModel):
    content: str = Field(min_length=1, max_length=1200)

class MessageText(BaseModel):
    content: str = Field(min_length=1, max_length=4000)

class MarketplaceListingCreate(BaseModel):
    title: str = Field(min_length=3, max_length=140)
    category: str = Field(min_length=1, max_length=40)
    description: str = Field(min_length=10, max_length=2000)
    quantity: float = Field(gt=0, le=100000000)
    unit: str = Field(min_length=1, max_length=30)
    price: float = Field(ge=0, le=1000000000)

def _mutual_connection(db: Session, a: int, b: int) -> bool:
    if a == b:
        return False
    ab = db.query(FarmerFollow.id).filter_by(follower_id=a, following_id=b).first()
    ba = db.query(FarmerFollow.id).filter_by(follower_id=b, following_id=a).first()
    return bool(ab and ba)

def _post_data(db: Session, post: CommunityPost, viewer_id: int):
    author = db.query(User).filter(User.id == post.user_id).first()
    likes = db.query(CommunityPostLike).filter_by(post_id=post.id).count()
    comments = db.query(CommunityPostComment).filter_by(post_id=post.id).order_by(CommunityPostComment.created_at.desc()).limit(3).all()
    comment_data = []
    for comment in reversed(comments):
        user = db.query(User).filter(User.id == comment.user_id).first()
        comment_data.append({"id": comment.id, "user_id": comment.user_id, "author": user.name if user else "Farmer", "content": comment.content, "created_at": comment.created_at.isoformat()})
    liked = db.query(CommunityPostLike.id).filter_by(post_id=post.id, user_id=viewer_id).first() is not None
    return {
        "id": post.id, "user_id": post.user_id,
        "author": author.name if author else "Farmer",
        "profile_photo": author.profile_photo if author else None,
        "content": post.content, "image_url": f"/community/media/{post.image_path}" if post.image_path else None,
        "created_at": post.created_at.isoformat(),
        "likes_count": likes, "comments_count": db.query(CommunityPostComment).filter_by(post_id=post.id).count(),
        "liked_by_me": liked, "comments": comment_data
    }

@router.get("/feed")
def get_feed(scope: str = "all", db: Session = Depends(get_db), me: User = Depends(get_current_user)):
    query = db.query(CommunityPost)
    if scope == "following":
        ids = [row.following_id for row in db.query(FarmerFollow).filter_by(follower_id=me.id).all()]
        ids.append(me.id)
        query = query.filter(CommunityPost.user_id.in_(ids))
    posts = query.order_by(CommunityPost.created_at.desc()).limit(60).all()
    return {"posts": [_post_data(db, post, me.id) for post in posts]}

@router.post("/posts")
def create_post(data: PostText, db: Session = Depends(get_db), me: User = Depends(get_current_user)):
    content = data.content.strip()
    if not content:
        raise HTTPException(status_code=400, detail="Write something before posting.")
    post = CommunityPost(user_id=me.id, content=content)
    db.add(post); db.commit(); db.refresh(post)
    return _post_data(db, post, me.id)

@router.post("/posts/photo")
async def create_photo_post(caption: str = Form(""), file: UploadFile = File(...), db: Session = Depends(get_db), me: User = Depends(get_current_user)):
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail="Use a JPG, PNG or WEBP photo.")
    data = await file.read(MAX_IMAGE_BYTES + 1)
    if not data or len(data) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="Photo must be between 1 byte and 8 MB.")
    try:
        from PIL import Image
        from io import BytesIO
        image = Image.open(BytesIO(data)); image.verify()
    except Exception:
        raise HTTPException(status_code=400, detail="This is not a valid image file.")
    caption = caption.strip()
    if len(caption) > 2000:
        raise HTTPException(status_code=400, detail="Caption is too long.")
    MEDIA_DIR.mkdir(parents=True, exist_ok=True)
    filename = uuid.uuid4().hex + ALLOWED_TYPES[file.content_type]
    (MEDIA_DIR / filename).write_bytes(data)
    post = CommunityPost(user_id=me.id, content=caption or "Shared a crop photo.", image_path=filename)
    db.add(post); db.commit(); db.refresh(post)
    return _post_data(db, post, me.id)

@router.get("/media/{filename}")
def community_media(filename: str):
    safe = os.path.basename(filename)
    path = MEDIA_DIR / safe
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Photo not found.")
    return FileResponse(path)

@router.post("/posts/{post_id}/like")
def toggle_like(post_id: int, db: Session = Depends(get_db), me: User = Depends(get_current_user)):
    post = db.query(CommunityPost).filter_by(id=post_id).first()
    if not post: raise HTTPException(status_code=404, detail="Post not found.")
    like = db.query(CommunityPostLike).filter_by(post_id=post_id, user_id=me.id).first()
    if like: db.delete(like); liked = False
    else: db.add(CommunityPostLike(post_id=post_id, user_id=me.id)); liked = True
    db.commit()
    count = db.query(CommunityPostLike).filter_by(post_id=post_id).count()
    return {"liked": liked, "likes_count": count}

@router.post("/posts/{post_id}/comments")
def add_comment(post_id: int, data: CommentText, db: Session = Depends(get_db), me: User = Depends(get_current_user)):
    if not db.query(CommunityPost.id).filter_by(id=post_id).first():
        raise HTTPException(status_code=404, detail="Post not found.")
    comment = CommunityPostComment(post_id=post_id, user_id=me.id, content=data.content.strip())
    db.add(comment); db.commit(); db.refresh(comment)
    return {"id": comment.id, "author": me.name, "content": comment.content, "created_at": comment.created_at.isoformat()}

@router.get("/farmers")
def find_farmers(
    q: str = "",
    district: str = "",
    state: str = "",
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user)
):
    query = db.query(User).filter(User.id != me.id)
    if q.strip():
        term = "%" + q.strip()[:80] + "%"
        query = query.filter(User.name.ilike(term))
    if district.strip():
        query = query.filter(User.district.ilike("%" + district.strip()[:100] + "%"))
    if state.strip():
        query = query.filter(User.state.ilike("%" + state.strip()[:100] + "%"))
    users = query.order_by(User.name.asc()).limit(50).all()
    results = []
    for user in users:
        following = db.query(FarmerFollow.id).filter_by(follower_id=me.id, following_id=user.id).first() is not None
        follows_me = db.query(FarmerFollow.id).filter_by(follower_id=user.id, following_id=me.id).first() is not None
        results.append({"id": user.id, "name": user.name, "profile_photo": user.profile_photo, "district": user.district, "state": user.state, "following": following, "follows_me": follows_me, "connected": following and follows_me})
    return {"farmers": results}

@router.post("/farmers/{farmer_id}/follow")
def toggle_follow(farmer_id: int, db: Session = Depends(get_db), me: User = Depends(get_current_user)):
    if farmer_id == me.id: raise HTTPException(status_code=400, detail="You cannot follow your own account.")
    target = db.query(User).filter_by(id=farmer_id).first()
    if not target: raise HTTPException(status_code=404, detail="Farmer not found.")
    follow = db.query(FarmerFollow).filter_by(follower_id=me.id, following_id=farmer_id).first()
    if follow: db.delete(follow); following = False
    else: db.add(FarmerFollow(follower_id=me.id, following_id=farmer_id)); following = True
    db.commit()
    follows_me = db.query(FarmerFollow.id).filter_by(follower_id=farmer_id, following_id=me.id).first() is not None
    return {"following": following, "connected": following and follows_me}

@router.get("/connections")
def get_connections(db: Session = Depends(get_db), me: User = Depends(get_current_user)):
    ids = [row.following_id for row in db.query(FarmerFollow).filter_by(follower_id=me.id).all()]
    connections = []
    for farmer_id in ids:
        if _mutual_connection(db, me.id, farmer_id):
            user = db.query(User).filter_by(id=farmer_id).first()
            if user: connections.append({"id": user.id, "name": user.name, "profile_photo": user.profile_photo})
    return {"connections": connections}

@router.get("/messages/inbox")
def get_inbox(db: Session = Depends(get_db), me: User = Depends(get_current_user)):
    messages = db.query(FarmerMessage).filter(or_(FarmerMessage.sender_id == me.id, FarmerMessage.recipient_id == me.id)).order_by(FarmerMessage.created_at.desc()).limit(300).all()
    latest = {}
    for msg in messages:
        peer_id = msg.recipient_id if msg.sender_id == me.id else msg.sender_id
        if peer_id not in latest: latest[peer_id] = msg
    inbox = []
    for peer_id, msg in latest.items():
        peer = db.query(User).filter_by(id=peer_id).first()
        if peer and _mutual_connection(db, me.id, peer_id):
            inbox.append({"id": peer.id, "name": peer.name, "profile_photo": peer.profile_photo, "last_message": msg.content, "created_at": msg.created_at.isoformat(), "is_mine": msg.sender_id == me.id})
    return {"conversations": inbox}

@router.get("/messages/{farmer_id}")
def get_messages(farmer_id: int, db: Session = Depends(get_db), me: User = Depends(get_current_user)):
    if not _mutual_connection(db, me.id, farmer_id):
        raise HTTPException(status_code=403, detail="You can chat after you both follow each other.")
    messages = db.query(FarmerMessage).filter(or_(
        (FarmerMessage.sender_id == me.id) & (FarmerMessage.recipient_id == farmer_id),
        (FarmerMessage.sender_id == farmer_id) & (FarmerMessage.recipient_id == me.id)
    )).order_by(FarmerMessage.created_at.asc()).limit(250).all()
    for msg in messages:
        if msg.recipient_id == me.id and msg.read_at is None: msg.read_at = datetime.now(timezone.utc)
    db.commit()
    return {"messages": [{"id": m.id, "sender_id": m.sender_id, "recipient_id": m.recipient_id, "content": m.content, "created_at": m.created_at.isoformat()} for m in messages]}

@router.post("/messages/{farmer_id}")
def send_message(farmer_id: int, data: MessageText, db: Session = Depends(get_db), me: User = Depends(get_current_user)):
    if not _mutual_connection(db, me.id, farmer_id):
        raise HTTPException(status_code=403, detail="You can chat after you both follow each other.")
    content = data.content.strip()
    if not content: raise HTTPException(status_code=400, detail="Message cannot be empty.")
    msg = FarmerMessage(sender_id=me.id, recipient_id=farmer_id, content=content)
    db.add(msg); db.commit(); db.refresh(msg)
    return {"id": msg.id, "sender_id": msg.sender_id, "recipient_id": msg.recipient_id, "content": msg.content, "created_at": msg.created_at.isoformat()}


# ============================================================
# CROP-BASED FARMER GROUPS
# ============================================================
DEFAULT_GROUPS = [
    ("Tomato Growers", "Tomato", "Discuss tomato varieties, leaf diseases, fruit health, irrigation and market practices."),
    ("Rice Farmers", "Rice", "Share paddy cultivation tips, water management, pests and seasonal experiences."),
    ("Sugarcane Community", "Sugarcane", "Discuss sugarcane planting, nutrient management, pests and harvest planning."),
    ("Cotton Growers", "Cotton", "Exchange ideas about cotton crop care, boll pests, disease prevention and yields."),
    ("Maize Farmers", "Maize", "Talk about maize varieties, soil preparation, irrigation and crop protection."),
    ("Vegetable Farmers", "Vegetables", "A shared space for vegetable growers to ask questions and exchange practical advice."),
    ("Organic Farming", "Organic", "Share composting, bio-inputs, soil health and sustainable farming experiences."),
    ("Fruit Growers", "Fruits", "Discuss orchards, fruit tree care, pests, pruning and harvest practices.")
]

def _ensure_default_groups(db: Session):
    existing = {row.name for row in db.query(FarmerGroup.name).all()}
    for name, crop, description in DEFAULT_GROUPS:
        if name not in existing:
            db.add(FarmerGroup(name=name, crop=crop, description=description))
    db.commit()

@router.get("/groups")
def list_farmer_groups(db: Session = Depends(get_db), me: User = Depends(get_current_user)):
    _ensure_default_groups(db)
    groups = db.query(FarmerGroup).order_by(FarmerGroup.crop.asc()).all()
    results = []
    for group in groups:
        count = db.query(FarmerGroupMembership).filter_by(group_id=group.id).count()
        joined = db.query(FarmerGroupMembership.id).filter_by(group_id=group.id, user_id=me.id).first() is not None
        results.append({"id": group.id, "name": group.name, "crop": group.crop, "description": group.description, "members_count": count, "joined": joined})
    return {"groups": results}

@router.post("/groups/{group_id}/join")
def toggle_group_membership(group_id: int, db: Session = Depends(get_db), me: User = Depends(get_current_user)):
    group = db.query(FarmerGroup).filter_by(id=group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Farmer group not found.")
    membership = db.query(FarmerGroupMembership).filter_by(group_id=group_id, user_id=me.id).first()
    if membership:
        db.delete(membership)
        joined = False
    else:
        db.add(FarmerGroupMembership(group_id=group_id, user_id=me.id))
        joined = True
    db.commit()
    count = db.query(FarmerGroupMembership).filter_by(group_id=group_id).count()
    return {"joined": joined, "members_count": count}

@router.get("/groups/{group_id}/posts")
def get_group_posts(group_id: int, db: Session = Depends(get_db), me: User = Depends(get_current_user)):
    group = db.query(FarmerGroup).filter_by(id=group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Farmer group not found.")
    membership = db.query(FarmerGroupMembership.id).filter_by(group_id=group_id, user_id=me.id).first()
    if not membership:
        raise HTTPException(status_code=403, detail="Join this group to view its discussions.")
    posts = db.query(FarmerGroupPost).filter_by(group_id=group_id).order_by(FarmerGroupPost.created_at.desc()).limit(100).all()
    output = []
    for post in posts:
        author = db.query(User).filter_by(id=post.user_id).first()
        output.append({"id": post.id, "content": post.content, "author": author.name if author else "Farmer", "created_at": post.created_at.isoformat()})
    return {"posts": output}

@router.post("/groups/{group_id}/posts")
def create_group_post(group_id: int, data: PostText, db: Session = Depends(get_db), me: User = Depends(get_current_user)):
    group = db.query(FarmerGroup).filter_by(id=group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Farmer group not found.")
    membership = db.query(FarmerGroupMembership.id).filter_by(group_id=group_id, user_id=me.id).first()
    if not membership:
        raise HTTPException(status_code=403, detail="Join this group before posting.")
    content = data.content.strip()
    if not content:
        raise HTTPException(status_code=400, detail="Write something before posting.")
    post = FarmerGroupPost(group_id=group_id, user_id=me.id, content=content)
    db.add(post)
    db.commit()
    db.refresh(post)
    return {"id": post.id, "content": post.content, "author": me.name, "created_at": post.created_at.isoformat()}


# ============================================================
# FARMER MARKETPLACE: listings and seller discovery
# ============================================================
MARKETPLACE_CATEGORIES = {"Crops", "Seeds", "Fertilizers", "Equipment", "Other"}


def _marketplace_listing_data(db: Session, listing: FarmerMarketplaceListing, viewer_id: int):
    seller = db.query(User).filter_by(id=listing.user_id).first()
    following = db.query(FarmerFollow.id).filter_by(follower_id=viewer_id, following_id=listing.user_id).first() is not None
    follows_me = db.query(FarmerFollow.id).filter_by(follower_id=listing.user_id, following_id=viewer_id).first() is not None
    return {
        "id": listing.id, "title": listing.title, "category": listing.category,
        "description": listing.description, "quantity": listing.quantity,
        "unit": listing.unit, "price": listing.price,
        "district": listing.district, "state": listing.state,
        "seller_id": listing.user_id, "seller_name": seller.name if seller else "Farmer",
        "seller_photo": seller.profile_photo if seller else None,
        "following": following, "connected": following and follows_me,
        "is_mine": listing.user_id == viewer_id,
        "created_at": listing.created_at.isoformat()
    }


@router.get("/marketplace/listings")
def list_marketplace_listings(
    q: str = "", category: str = "", district: str = "", mine: bool = False,
    db: Session = Depends(get_db), me: User = Depends(get_current_user)
):
    query = db.query(FarmerMarketplaceListing).filter(FarmerMarketplaceListing.is_active.is_(True))
    if mine:
        query = query.filter(FarmerMarketplaceListing.user_id == me.id)
    if q.strip():
        term = "%" + q.strip()[:100] + "%"
        query = query.filter(or_(FarmerMarketplaceListing.title.ilike(term), FarmerMarketplaceListing.description.ilike(term)))
    if category.strip() and category.strip() in MARKETPLACE_CATEGORIES:
        query = query.filter(FarmerMarketplaceListing.category == category.strip())
    if district.strip():
        query = query.filter(FarmerMarketplaceListing.district.ilike("%" + district.strip()[:100] + "%"))
    listings = query.order_by(FarmerMarketplaceListing.created_at.desc()).limit(100).all()
    return {"listings": [_marketplace_listing_data(db, item, me.id) for item in listings]}


@router.post("/marketplace/listings")
def create_marketplace_listing(
    data: MarketplaceListingCreate, db: Session = Depends(get_db), me: User = Depends(get_current_user)
):
    category = data.category.strip()
    if category not in MARKETPLACE_CATEGORIES:
        raise HTTPException(status_code=400, detail="Choose a valid marketplace category.")
    title = data.title.strip()
    description = data.description.strip()
    unit = data.unit.strip()
    if not title or not description or not unit:
        raise HTTPException(status_code=400, detail="Complete all listing fields.")
    listing = FarmerMarketplaceListing(
        user_id=me.id, title=title, category=category, description=description,
        quantity=data.quantity, unit=unit, price=data.price,
        district=me.district, state=me.state
    )
    db.add(listing)
    db.commit()
    db.refresh(listing)
    return _marketplace_listing_data(db, listing, me.id)


@router.delete("/marketplace/listings/{listing_id}")
def delete_marketplace_listing(
    listing_id: int, db: Session = Depends(get_db), me: User = Depends(get_current_user)
):
    listing = db.query(FarmerMarketplaceListing).filter_by(id=listing_id, user_id=me.id).first()
    if not listing:
        raise HTTPException(status_code=404, detail="Your listing was not found.")
    listing.is_active = False
    db.commit()
    return {"message": "Listing removed successfully."}


# ============================================================
# AGMARKNET MARKET PRICE INSIGHTS
# ============================================================
MANDI_API_BASE = "https://api.dharun.dev/v1/mandi"
MANDI_API_SOURCE = "Agmarknet via data.gov.in (Government Open Data License - India)"


def _fetch_mandi_rows(params):
    try:
        response = requests.get(MANDI_API_BASE, params=params, timeout=12)
        response.raise_for_status()
        payload = response.json()
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail="Market price service is temporarily unavailable. Please try again later.") from exc
    except ValueError as exc:
        raise HTTPException(status_code=502, detail="Market price service returned an unreadable response.") from exc
    if isinstance(payload, dict) and payload.get("error"):
        error = payload["error"]
        message = error.get("message") if isinstance(error, dict) else str(error)
        raise HTTPException(status_code=502, detail=message or "Market price service error.")
    rows = payload.get("data", []) if isinstance(payload, dict) else payload
    if isinstance(rows, dict):
        rows = rows.get("records", rows.get("data", []))
    return rows if isinstance(rows, list) else []


def _number_value(row, *keys):
    for key in keys:
        value = row.get(key)
        try:
            if value not in (None, ""):
                return float(str(value).replace(",", ""))
        except (TypeError, ValueError):
            continue
    return None


def _normalise_mandi_row(row):
    return {
        "state": row.get("state") or row.get("State") or "",
        "district": row.get("district") or row.get("District") or "",
        "market": row.get("market") or row.get("Market") or row.get("market_name") or "",
        "commodity": row.get("commodity") or row.get("Commodity") or "",
        "variety": row.get("variety") or row.get("Variety") or "",
        "date": row.get("arrival_date") or row.get("date") or row.get("Arrival_Date") or "",
        "min_price": _number_value(row, "min_price", "Min_Price", "minPrice"),
        "max_price": _number_value(row, "max_price", "Max_Price", "maxPrice"),
        "modal_price": _number_value(row, "modal_price", "Modal_Price", "modalPrice"),
        "unit": "₹ / quintal"
    }


@router.get("/market-insights")
def get_market_insights(
    commodity: str = "Tomato",
    state: str = "",
    district: str = "",
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user)
):
    commodity = commodity.strip()[:80]
    state = (state.strip() or me.state or "Karnataka")[:100]
    district = (district.strip() or me.district or "")[:100]
    if not commodity:
        raise HTTPException(status_code=400, detail="Choose a crop or commodity.")
    params = {"commodity": commodity, "state": state, "limit": 100}
    if district:
        params["district"] = district
    latest_rows = _fetch_mandi_rows(params)
    latest = [_normalise_mandi_row(row) for row in latest_rows if isinstance(row, dict)]
    latest = [row for row in latest if row["modal_price"] is not None]
    latest.sort(key=lambda row: (row["district"], row["market"]))
    if not latest:
        return {
            "commodity": commodity, "state": state, "district": district,
            "prices": [], "history": [], "forecast": None,
            "message": "No recent mandi price records were found for these filters. Try another crop, state or district.",
            "source": MANDI_API_SOURCE, "unit": "₹ / quintal"
        }

    # Collect recent reported daily modal prices. Only reported observations are used.
    today = datetime.now().date()
    daily = {}
    dated_requests = {}
    for offset in range(14):
        day = today - timedelta(days=offset)
        day_params = dict(params)
        day_params["date"] = day.isoformat()
        dated_requests[day.isoformat()] = day_params
    # Fetch recent reporting dates concurrently to keep dashboard loading time bounded.
    with ThreadPoolExecutor(max_workers=7) as executor:
        futures = {
            executor.submit(_fetch_mandi_rows, day_params): date
            for date, day_params in dated_requests.items()
        }
        for future in as_completed(futures):
            date = futures[future]
            try:
                rows = future.result()
            except HTTPException:
                continue
            values = []
            for raw in rows:
                if not isinstance(raw, dict):
                    continue
                item = _normalise_mandi_row(raw)
                if item["modal_price"] is not None:
                    values.append(item["modal_price"])
            if values:
                daily[date] = round(statistics.mean(values), 2)

    history = [{"date": date, "average_modal_price": price} for date, price in sorted(daily.items())]
    forecast = None
    if len(history) >= 5:
        # Transparent linear trend estimate; this is not a trained ML model.
        xs = [datetime.strptime(point["date"], "%Y-%m-%d").date().toordinal() for point in history]
        ys = [point["average_modal_price"] for point in history]
        x_mean = statistics.mean(xs)
        y_mean = statistics.mean(ys)
        denominator = sum((x - x_mean) ** 2 for x in xs)
        slope = sum((x - x_mean) * (y - y_mean) for x, y in zip(xs, ys)) / denominator if denominator else 0
        target_date = today + timedelta(days=7)
        estimate = max(0, y_mean + slope * (target_date.toordinal() - x_mean))
        forecast = {
            "estimated_modal_price": round(estimate, 2),
            "target_date": target_date.isoformat(),
            "trend": "rising" if slope > 0.5 else "falling" if slope < -0.5 else "stable",
            "daily_change_estimate": round(slope, 2),
            "observations": len(history),
            "method": "7-calendar-day linear trend estimate from recent reported mandi modal prices",
            "confidence": "Low — short and potentially incomplete price history"
        }

    return {
        "commodity": commodity, "state": state, "district": district,
        "prices": latest[:100], "history": history, "forecast": forecast,
        "latest_report_date": max((row["date"] for row in latest if row["date"]), default=""),
        "message": "" if latest else "No price records available.",
        "source": MANDI_API_SOURCE, "unit": "₹ / quintal"
    }


# ============================================================
# WEATHER-BASED FARMING ADVISORY (Open-Meteo)
# ============================================================
WEATHER_SOURCE = "Open-Meteo Forecast API and Geocoding API"


def _weather_get(url, params):
    try:
        response = requests.get(url, params=params, timeout=12)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail="Weather service is temporarily unavailable. Please try again.") from exc
    except ValueError as exc:
        raise HTTPException(status_code=502, detail="Weather service returned invalid data.") from exc


def _weather_description(code):
    descriptions = {
        0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
        45: "Fog", 48: "Depositing rime fog",
        51: "Light drizzle", 53: "Moderate drizzle", 55: "Dense drizzle",
        56: "Freezing drizzle", 57: "Dense freezing drizzle",
        61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
        66: "Freezing rain", 67: "Heavy freezing rain",
        71: "Slight snowfall", 73: "Moderate snowfall", 75: "Heavy snowfall",
        77: "Snow grains", 80: "Rain showers", 81: "Moderate rain showers",
        82: "Violent rain showers", 85: "Snow showers", 86: "Heavy snow showers",
        95: "Thunderstorm", 96: "Thunderstorm with hail", 99: "Thunderstorm with heavy hail"
    }
    return descriptions.get(int(code), "Weather conditions unavailable")


@router.get("/weather-advisory")
def get_weather_advisory(
    location: str = "",
    crop: str = "General",
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user)
):
    location = (location.strip() or ", ".join(part for part in [me.district, me.state] if part))[:120]
    if not location:
        raise HTTPException(status_code=400, detail="Enter your district or nearest town to get a local forecast.")
    crop = crop.strip()[:60] or "General"

    geo = _weather_get(
        "https://geocoding-api.open-meteo.com/v1/search",
        {"name": location, "count": 5, "language": "en", "format": "json", "countryCode": "IN"}
    )
    places = geo.get("results") or []
    if not places:
        raise HTTPException(status_code=404, detail="We could not find that place. Try a nearby town or district name.")
    # Prefer exact district/city name match; otherwise use the first Indian result.
    place = next((p for p in places if str(p.get("name", "")).casefold() == location.split(",")[0].strip().casefold()), places[0])
    forecast = _weather_get(
        "https://api.open-meteo.com/v1/forecast",
        {
            "latitude": place["latitude"], "longitude": place["longitude"],
            "current": "temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,rain,weather_code,wind_speed_10m",
            "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,precipitation_sum,et0_fao_evapotranspiration",
            "forecast_days": 7, "timezone": "auto"
        }
    )
    current = forecast.get("current") or {}
    daily = forecast.get("daily") or {}
    times = daily.get("time") or []
    days = []
    for i, day in enumerate(times):
        def at(key):
            values = daily.get(key) or []
            return values[i] if i < len(values) else None
        days.append({
            "date": day, "weather_code": at("weather_code"),
            "condition": _weather_description(at("weather_code") if at("weather_code") is not None else -1),
            "temperature_max": at("temperature_2m_max"),
            "temperature_min": at("temperature_2m_min"),
            "rain_probability": at("precipitation_probability_max"),
            "rainfall_mm": at("precipitation_sum"),
            "et0_mm": at("et0_fao_evapotranspiration")
        })

    humidity = current.get("relative_humidity_2m")
    rain_now = current.get("precipitation") or 0
    next_two = days[:2]
    near_rain = any((d.get("rain_probability") or 0) >= 60 or (d.get("rainfall_mm") or 0) >= 5 for d in next_two)
    high_et0 = any((d.get("et0_mm") or 0) >= 5 for d in next_two)
    if near_rain:
        irrigation = {"level": "Delay and reassess", "message": "Rain is forecast soon. Check soil moisture and avoid unnecessary irrigation; heavy rain can cause waterlogging."}
    elif high_et0:
        irrigation = {"level": "Check soil moisture", "message": "Higher evaporative demand is forecast. Check soil moisture and crop stage before deciding whether to irrigate."}
    else:
        irrigation = {"level": "Monitor soil moisture", "message": "No strong rainfall signal is shown for the next two days. Check soil moisture before scheduling irrigation."}

    if (humidity is not None and humidity >= 85) and (rain_now > 0 or near_rain):
        disease = {"level": "Elevated weather-related fungal pressure", "message": "High humidity with wet conditions can favor some fungal diseases. Inspect leaves and stems for spots, mildew or rot; this is a weather-risk signal, not a diagnosis."}
    elif (humidity is not None and humidity >= 75) or near_rain:
        disease = {"level": "Moderate weather-related disease pressure", "message": "Humidity or rain may create favorable conditions for some diseases. Monitor the crop and maintain field airflow where appropriate."}
    else:
        disease = {"level": "No strong weather signal", "message": "Current weather does not show a strong humidity-and-wetness signal. Continue routine crop scouting."}

    rain_alert = any((d.get("rain_probability") or 0) >= 70 for d in days)
    heat_alert = any((d.get("temperature_max") or 0) >= 38 for d in days)
    return {
        "location": {
            "name": place.get("name"), "admin1": place.get("admin1"),
            "country": place.get("country"), "latitude": place.get("latitude"),
            "longitude": place.get("longitude"), "timezone": forecast.get("timezone")
        },
        "crop": crop,
        "current": {
            "temperature_c": current.get("temperature_2m"),
            "feels_like_c": current.get("apparent_temperature"),
            "humidity_percent": humidity, "rainfall_mm": current.get("precipitation"),
            "wind_kmh": current.get("wind_speed_10m"),
            "condition": _weather_description(current.get("weather_code") if current.get("weather_code") is not None else -1),
            "time": current.get("time")
        },
        "daily": days,
        "alerts": {"rain": rain_alert, "heat": heat_alert},
        "advisories": {"irrigation": irrigation, "disease_weather_risk": disease},
        "source": WEATHER_SOURCE,
        "disclaimer": "Weather-based general guidance only. Local field conditions, soil type, crop stage and irrigation method must guide farm decisions. Disease risk is not a plant diagnosis."
    }


# ============================================================
# PERSONALIZED CROP DISEASE EARLY-WARNING
# Combines forecast weather signals with the signed-in user's
# own confident diagnosis history. It is not a disease diagnosis.
# ============================================================
@router.get("/early-warning")
def get_disease_early_warning(
    location: str = "",
    crop: str = "General",
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user)
):
    weather = get_weather_advisory(location=location, crop=crop, db=db, me=me)

    recent = (
        db.query(DiagnosisHistory)
        .filter(
            DiagnosisHistory.user_id == me.id,
            DiagnosisHistory.is_confident == 1
        )
        .order_by(DiagnosisHistory.created_at.desc())
        .limit(20)
        .all()
    )

    disease_counts = {}
    for record in recent:
        disease = (record.disease_name or "").strip()
        if not disease or disease.casefold() in {"healthy", "invalid image", "unknown", "no disease"}:
            continue
        key = disease
        disease_counts[key] = disease_counts.get(key, 0) + 1

    ranked = sorted(disease_counts.items(), key=lambda item: (-item[1], item[0].casefold()))
    humidity = (weather.get("current") or {}).get("humidity_percent")
    irrigation_message = (weather.get("advisories") or {}).get("irrigation", {}).get("message", "")
    disease_weather = (weather.get("advisories") or {}).get("disease_weather_risk", {})
    risk_level = disease_weather.get("level", "No weather signal")

    if "Elevated" in risk_level:
        alert_level = "watch"
        headline = "Wet-weather disease watch"
        action = "Inspect susceptible leaves and stems more frequently, especially after rain. Look for new spots, mildew, lesions or rotting and compare with your recent scan history."
    elif "Moderate" in risk_level:
        alert_level = "monitor"
        headline = "Monitor crop conditions"
        action = "Check leaf surfaces and lower foliage during routine field visits. Avoid overhead irrigation where practical and maintain airflow."
    else:
        alert_level = "normal"
        headline = "Routine crop scouting"
        action = "Continue regular field inspections. A low weather signal does not rule out disease; check plants for visible symptoms."

    return {
        "location": weather.get("location"),
        "crop": crop,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "alert_level": alert_level,
        "headline": headline,
        "action": action,
        "weather_risk": disease_weather,
        "current_weather": weather.get("current"),
        "daily_forecast": weather.get("daily"),
        "rain_alert": (weather.get("alerts") or {}).get("rain", False),
        "heat_alert": (weather.get("alerts") or {}).get("heat", False),
        "irrigation_guidance": (weather.get("advisories") or {}).get("irrigation"),
        "recent_diagnosis_count": len(recent),
        "diagnosis_history_basis": "Only your own recent confident PlantAI scans are included.",
        "frequent_diagnoses": [
            {"disease_name": name, "count": count}
            for name, count in ranked[:5]
        ],
        "personal_history_note": (
            "Your recent scan history is available as a field-inspection watchlist."
            if ranked else "No recent confident disease diagnoses were found in your account. This warning uses weather signals only."
        ),
        "disclaimer": "This is an early-warning aid, not a prediction that a disease is present or will occur. Weather and past scans cannot confirm current infection. Inspect plants and use the Plant Scanner for a new image-based assessment. Seek local agricultural expert advice before treatment."
    }


# ============================================================
# CROP TREATMENT AND RECOVERY GUIDANCE
# Uses the project's reviewed pathology guidance templates.
# No pesticide product or dose is prescribed.
# ============================================================
@router.get("/treatment-catalog")
def get_treatment_catalog(
    me: User = Depends(get_current_user)
):
    return {
        "classes": CLASSES_LIST,
        "note": "Choose the exact PlantAI model class shown in your diagnosis result."
    }


@router.get("/treatment-guidance")
def get_treatment_guidance(
    model_class: str,
    me: User = Depends(get_current_user)
):
    selected = model_class.strip()
    if selected not in CLASSES_LIST:
        raise HTTPException(status_code=404, detail="Choose a disease class from the PlantAI diagnosis list.")
    details = get_pathology_details(selected)
    return {
        "model_class": selected,
        "plant_name": details.get("plant_name", "Unknown plant"),
        "disease_name": details.get("disease_name", "Unclassified leaf condition"),
        "status": details.get("status", "Needs review"),
        "severity": details.get("severity", "Undetermined"),
        "description": details.get("description", ""),
        "causes": details.get("causes", []),
        "symptoms": details.get("symptoms", []),
        "organic_treatment": details.get("organic_treatment", []),
        "chemical_treatment": details.get("chemical_treatment", []),
        "fertilizers": details.get("fertilizers", []),
        "pesticides": details.get("pesticides", []),
        "prevention": details.get("prevention", []),
        "guidance_note": details.get("guidance_note", ""),
        "safety_notice": "PlantAI image classification is not a confirmed diagnosis. Do not apply pesticides or fungicides based only on this result. Use only products registered for the crop and disease in your region, follow the product label and consult a local agricultural expert."
    }
