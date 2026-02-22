from sqlalchemy import create_engine, Column, Integer, String, Text, TIMESTAMP, ForeignKey
from sqlalchemy.orm import sessionmaker, relationship, declarative_base
from datetime import datetime
from app.config import settings

# Create database engine
engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False}  # Needed for SQLite
)

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create base class for models
Base = declarative_base()


# Database Models
class ImageType(Base):
    """Image types (model_front, model_back, closeup, etc.)"""
    __tablename__ = "image_types"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, unique=True, nullable=False)
    display_name = Column(String, nullable=False)
    description = Column(Text)
    created_at = Column(TIMESTAMP, default=datetime.utcnow)

    # Relationships
    configurations = relationship("Configuration", back_populates="image_type")


class Configuration(Base):
    """Marketplace + Category + Image Type configurations"""
    __tablename__ = "configurations"

    id = Column(String, primary_key=True)
    marketplace_name = Column(String, nullable=False)
    category = Column(String, nullable=False)  # e.g. "dresses", "jeans"
    image_type_id = Column(Integer, ForeignKey("image_types.id"), nullable=False)
    reference_image_path = Column(String, nullable=False)  # single reference image
    config_json = Column(Text, nullable=False)  # Full config as JSON
    created_at = Column(TIMESTAMP, default=datetime.utcnow)
    updated_at = Column(TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    image_type = relationship("ImageType", back_populates="configurations")
    jobs = relationship("Job", back_populates="configuration", cascade="all, delete-orphan")


class Job(Base):
    """Job tracking for image processing"""
    __tablename__ = "jobs"

    id = Column(String, primary_key=True)
    config_id = Column(String, ForeignKey("configurations.id"), nullable=False)
    original_filename = Column(String, nullable=False)
    status = Column(String, nullable=False)  # pending, processing, completed, failed
    created_at = Column(TIMESTAMP, default=datetime.utcnow)
    completed_at = Column(TIMESTAMP)
    processing_time_ms = Column(Integer)
    error_message = Column(Text)
    input_path = Column(String)
    output_path = Column(String)

    # Relationships
    configuration = relationship("Configuration", back_populates="jobs")


# Dependency to get database session
def get_db():
    """Dependency for getting database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Initialize database
def init_db():
    """Create all tables and seed initial data"""
    Base.metadata.create_all(bind=engine)

    # Seed initial data
    db = SessionLocal()
    try:
        # Check if image types already exist
        if db.query(ImageType).count() == 0:
            image_types = [
                ImageType(name="model_front", display_name="Model Front View", description="Front view with model"),
                ImageType(name="model_back", display_name="Model Back View", description="Back view with model"),
                ImageType(name="closeup", display_name="Close-up", description="Close-up detail shot"),
                ImageType(name="flatlay", display_name="Flat-lay", description="Flat-lay product shot"),
                ImageType(name="side_view", display_name="Side View", description="Side view shot"),
                ImageType(name="detail", display_name="Detail", description="Detail/texture shot"),
                ImageType(name="packshot", display_name="Packshot", description="Packshot/ghost mannequin"),
            ]
            db.add_all(image_types)
            db.commit()
            print("[OK] Seeded image_types table")

    finally:
        db.close()


if __name__ == "__main__":
    print("Initializing database...")
    init_db()
    print("[OK] Database initialized successfully!")
