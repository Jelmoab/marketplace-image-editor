from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    """Application settings"""

    # App info
    app_name: str = "Marketplace Image Editor API"
    app_version: str = "1.0.0"

    # Server
    host: str = "0.0.0.0"
    port: int = 8000

    # Database
    database_url: str = "sqlite:///./marketplace.db"

    # Storage paths
    base_dir: Path = Path(__file__).parent.parent
    storage_dir: Path = base_dir / "storage"
    uploads_dir: Path = storage_dir / "uploads"
    processed_dir: Path = storage_dir / "processed"
    examples_dir: Path = storage_dir / "examples"

    # File constraints
    max_file_size_mb: int = 10
    allowed_extensions: set = {".jpg", ".jpeg", ".png", ".webp", ".avif"}

    # Processing
    background_removal_model: str = "u2net"
    processor_backend: str = "nano_banana_pro"  # "nano_banana_pro" or "rembg"
    gemini_api_key: str = ""

    # Site authentication (set via env vars to enable password protection)
    site_username: str = ""
    site_password: str = ""

    # CORS origins
    cors_origins: list = [
        "http://localhost:5173",
        "http://localhost:3000",
        "https://stitchdemo.com",
        "https://www.stitchdemo.com",
    ]

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
