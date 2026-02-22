from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from typing import Dict
from pathlib import Path

from app.api import routes
from app.config import settings
from app.database import init_db
from app.rate_limit import setup_rate_limiting

# Create FastAPI app
app = FastAPI(
    title="Marketplace Image Editor",
    description="Automated image transformation for different marketplace requirements",
    version="1.0.0",
)

# Configure CORS (needed for local dev; production is same-origin)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Setup rate limiting
setup_rate_limiting(app)

# Mount storage directory for serving processed images
STORAGE_DIR = Path(__file__).parent.parent / "storage"
STORAGE_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/storage", StaticFiles(directory=str(STORAGE_DIR)), name="storage")

# Initialize database tables and seed data
init_db()

# Include API routes
app.include_router(routes.router)

# Serve frontend static files in production
FRONTEND_DIR = Path(__file__).parent.parent.parent / "frontend" / "dist"
if FRONTEND_DIR.exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIR / "assets")), name="frontend-assets")

    @app.get("/{full_path:path}")
    async def serve_spa(request: Request, full_path: str):
        """SPA catch-all: serve static files or index.html for client-side routing."""
        file_path = FRONTEND_DIR / full_path
        if full_path and file_path.exists() and file_path.is_file():
            return FileResponse(str(file_path))
        return FileResponse(str(FRONTEND_DIR / "index.html"))
else:
    @app.get("/")
    async def root() -> Dict[str, str]:
        """Root endpoint with welcome message (dev mode, no built frontend)."""
        return {
            "message": "Welcome to Marketplace Image Editor API",
            "docs": "/docs",
            "health": "/api/health"
        }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=settings.port, reload=True)
