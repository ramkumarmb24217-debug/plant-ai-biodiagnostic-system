
from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    DateTime,
    ForeignKey,
    Text,
    Boolean
)
from sqlalchemy.orm import relationship

from backend.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    profile_photo = Column(Text, nullable=True)
    district = Column(String(100), nullable=True, index=True)
    state = Column(String(100), nullable=True, index=True)

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    diagnoses = relationship(
        "DiagnosisHistory",
        back_populates="user",
        cascade="all, delete-orphan"
    )


class DiagnosisHistory(Base):
    __tablename__ = "diagnosis_history"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    filename = Column(String(255), nullable=True)
    image_path = Column(String(500), nullable=True)

    disease_name = Column(String(255), nullable=False)
    plant_name = Column(String(255), nullable=True)

    confidence_score = Column(Float, default=0.0)
    inference_time_ms = Column(Float, default=0.0)

    status_code = Column(String(100), nullable=True)
    is_confident = Column(Integer, default=0)

    top3_predictions = Column(Text, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True
    )

    user = relationship(
        "User",
        back_populates="diagnoses"
    )
# ============================================================
# PLANTAI CHATBOT DATABASE MODELS
# ============================================================

class ChatConversation(Base):
    __tablename__ = "chat_conversations"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    title = Column(
        String(200),
        default="New Agricultural Chat",
        nullable=False
    )

    language = Column(
        String(10),
        default="en",
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True
    )


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)

    conversation_id = Column(
        Integer,
        ForeignKey("chat_conversations.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    role = Column(
        String(20),
        nullable=False
    )

    content = Column(
        Text,
        nullable=False
    )
    image_path = Column(String(500), nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True
    )
    # ============================================================
# PLANTAI PLANT TRACKER MODELS
# ============================================================

class TrackedPlant(Base):
    __tablename__ = "tracked_plants"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    plant_name = Column(String(255), nullable=False)
    plant_type = Column(String(255), nullable=True)

    tracking_start_date = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    status = Column(
        String(50),
        default="active",
        nullable=False
    )

    notes = Column(Text, nullable=True)

    progress_records = relationship(
        "PlantProgress",
        back_populates="plant",
        cascade="all, delete-orphan"
    )
    diagnosis_id = Column(
      Integer,
      ForeignKey("diagnosis_history.id", ondelete="SET NULL"),
      nullable=True
  )



class PlantProgress(Base):
    __tablename__ = "plant_progress"

    id = Column(Integer, primary_key=True, index=True)

    plant_id = Column(
        Integer,
        ForeignKey("tracked_plants.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    diagnosis_id = Column(
        Integer,
        ForeignKey("diagnosis_history.id", ondelete="SET NULL"),
        nullable=True
    )

    image_path = Column(String(500), nullable=True)

    disease_name = Column(String(255), nullable=True)

    severity_score = Column(Float, nullable=True)

    progress_status = Column(
        String(50),
        default="baseline",
        nullable=False
    )

    treatment_applied = Column(Text, nullable=True)

    observations = Column(Text, nullable=True)

    recorded_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True
    )

    plant = relationship(
        "TrackedPlant",
        back_populates="progress_records"
    )

# ============================================================
# PLANT CARE TRACKING MODEL
# ============================================================

class PlantCareLog(Base):
    __tablename__ = "plant_care_logs"

    id = Column(Integer, primary_key=True, index=True)

    plant_id = Column(
        Integer,
        ForeignKey("tracked_plants.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    care_type = Column(
        String(100),
        nullable=False
    )

    description = Column(
        Text,
        nullable=True
    )

    quantity = Column(
        String(100),
        nullable=True
    )

    notes = Column(
        Text,
        nullable=True
    )

    recorded_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True
    )

    plant = relationship("TrackedPlant")

class PlantCareReminder(Base):
    __tablename__ = "plant_care_reminders"

    id = Column(Integer, primary_key=True, index=True)

    plant_id = Column(
        Integer,
        ForeignKey("tracked_plants.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    care_type = Column(String(100), nullable=False)

    reminder_at = Column(
        DateTime(timezone=True),
        nullable=False,
        index=True
    )

    notes = Column(Text, nullable=True)

    is_completed = Column(
        Boolean,
        default=False,
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    plant = relationship("TrackedPlant")

# ============================================================
# FARMER COMMUNITY MODELS
# ============================================================
from sqlalchemy import UniqueConstraint

class FarmerFollow(Base):
    __tablename__ = "farmer_follows"
    __table_args__ = (UniqueConstraint("follower_id", "following_id", name="uq_farmer_follow"),)

    id = Column(Integer, primary_key=True, index=True)
    follower_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    following_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


class CommunityPost(Base):
    __tablename__ = "community_posts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    content = Column(Text, nullable=False)
    image_path = Column(String(500), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, index=True)


class CommunityPostLike(Base):
    __tablename__ = "community_post_likes"
    __table_args__ = (UniqueConstraint("post_id", "user_id", name="uq_community_post_like"),)

    id = Column(Integer, primary_key=True, index=True)
    post_id = Column(Integer, ForeignKey("community_posts.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


class CommunityPostComment(Base):
    __tablename__ = "community_post_comments"

    id = Column(Integer, primary_key=True, index=True)
    post_id = Column(Integer, ForeignKey("community_posts.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    content = Column(String(1200), nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, index=True)


class FarmerMessage(Base):
    __tablename__ = "farmer_messages"

    id = Column(Integer, primary_key=True, index=True)
    sender_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    recipient_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    content = Column(String(4000), nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, index=True)
    read_at = Column(DateTime(timezone=True), nullable=True)


# ============================================================
# CROP-BASED FARMER GROUPS
# ============================================================
class FarmerGroup(Base):
    __tablename__ = "farmer_groups"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)
    crop = Column(String(80), nullable=False, index=True)
    description = Column(String(500), nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


class FarmerGroupMembership(Base):
    __tablename__ = "farmer_group_memberships"
    __table_args__ = (UniqueConstraint("group_id", "user_id", name="uq_farmer_group_member"),)

    id = Column(Integer, primary_key=True, index=True)
    group_id = Column(Integer, ForeignKey("farmer_groups.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    joined_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


class FarmerGroupPost(Base):
    __tablename__ = "farmer_group_posts"

    id = Column(Integer, primary_key=True, index=True)
    group_id = Column(Integer, ForeignKey("farmer_groups.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    content = Column(String(2000), nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, index=True)


# ============================================================
# FARMER MARKETPLACE LISTINGS
# ============================================================
class FarmerMarketplaceListing(Base):
    __tablename__ = "farmer_marketplace_listings"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(140), nullable=False)
    category = Column(String(40), nullable=False, index=True)
    description = Column(Text, nullable=False)
    quantity = Column(Float, nullable=False)
    unit = Column(String(30), nullable=False)
    price = Column(Float, nullable=False)
    district = Column(String(100), nullable=True, index=True)
    state = Column(String(100), nullable=True, index=True)
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, index=True)
