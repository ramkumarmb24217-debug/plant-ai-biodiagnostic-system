
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# Store the database inside the backend directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_PATH = os.path.join(BASE_DIR, "plantai.db")

DATABASE_URL = f"sqlite:///{DATABASE_PATH}"

# SQLite engine
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False
)

# Database session factory
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

# Base class for database models
Base = declarative_base()


# Dependency for FastAPI database sessions
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Create database tables
# Create database tables and safely update existing databases

def init_db():
    Base.metadata.create_all(bind=engine)

    # Safely update existing database columns
    with engine.connect() as connection:

        # Check users table
        result = connection.exec_driver_sql(
            "PRAGMA table_info(users)"
        )
        existing_columns = [row[1] for row in result.fetchall()]

        if "profile_photo" not in existing_columns:
            connection.exec_driver_sql(
                "ALTER TABLE users ADD COLUMN profile_photo TEXT"
            )

        if "district" not in existing_columns:
            connection.exec_driver_sql("ALTER TABLE users ADD COLUMN district VARCHAR(100)")

        if "state" not in existing_columns:
            connection.exec_driver_sql("ALTER TABLE users ADD COLUMN state VARCHAR(100)")

        # Check chat_messages table
        result = connection.exec_driver_sql(
            "PRAGMA table_info(chat_messages)"
        )
        existing_columns = [row[1] for row in result.fetchall()]

        if "image_path" not in existing_columns:
            connection.exec_driver_sql(
                "ALTER TABLE chat_messages ADD COLUMN image_path VARCHAR(500)"
            )
                # Check tracked_plants table
        result = connection.exec_driver_sql(
            "PRAGMA table_info(tracked_plants)"
        )
        existing_columns = [row[1] for row in result.fetchall()]

        if "diagnosis_id" not in existing_columns:
            connection.exec_driver_sql(
                """
                ALTER TABLE tracked_plants
                ADD COLUMN diagnosis_id INTEGER
                REFERENCES diagnosis_history(id)
                ON DELETE SET NULL
                """
            )

        # Check plant_progress table
        result = connection.exec_driver_sql(
            "PRAGMA table_info(plant_progress)"
        )
        existing_columns = [row[1] for row in result.fetchall()]

        if "diagnosis_id" not in existing_columns:
            connection.exec_driver_sql(
                """
                ALTER TABLE plant_progress
                ADD COLUMN diagnosis_id INTEGER
                REFERENCES diagnosis_history(id)
                ON DELETE SET NULL
                """
            )
        connection.commit()
