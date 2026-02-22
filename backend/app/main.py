import base64
import secrets

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, Response
from typing import Dict
from pathlib import Path
from starlette.middleware.base import BaseHTTPMiddleware

from app.api import routes
from app.config import settings
from app.database import init_db
from app.rate_limit import setup_rate_limiting


class BasicAuthMiddleware(BaseHTTPMiddleware):
    """HTTP Basic Auth middleware. Enabled when SITE_USERNAME and SITE_PASSWORD are set."""

    async def dispatch(self, request: Request, call_next):
        # Skip auth if credentials not configured (local dev)
        if not settings.site_username or not settings.site_password:
            return await call_next(request)

        auth = request.headers.get("Authorization")
        if auth and auth.startswith("Basic "):
            try:
                decoded = base64.b64decode(auth[6:]).decode("utf-8")
                username, password = decoded.split(":", 1)
                username_ok = secrets.compare_digest(username, settings.site_username)
                password_ok = secrets.compare_digest(password, settings.site_password)
                if username_ok and password_ok:
                    return await call_next(request)
            except Exception:
                pass

        return Response(
            status_code=401,
            headers={"WWW-Authenticate": 'Basic realm="Marketplace Image Editor"'},
            content="Unauthorized",
        )

# Create FastAPI app
app = FastAPI(
    title="Marketplace Image Editor",
    description="Automated image transformation for different marketplace requirements",
    version="1.0.0",
)

# Password protection (enabled when SITE_USERNAME + SITE_PASSWORD are set)
app.add_middleware(BasicAuthMiddleware)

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
