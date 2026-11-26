"""
FastAPI Enterprise Application Entrypoint
Mounts clinical API routers, initializes SQLite/PostgreSQL schema, and attaches audit telemetry.
"""

import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from backend.app.core.config import settings
from backend.app.core.database import engine, Base, auth_engine, AuthBase, ensure_schema
from backend.app.api.v1 import auth, cases, analysis, reports, health
from backend.app.core.logger import logger, log_development_action
from backend.app.api.v1.auth import seed_default_users

# Initialize Both Separate Databases: Clinical Database and Auth Database
ensure_schema(engine, Base)
ensure_schema(auth_engine, AuthBase)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Seed default clinician accounts into auth_users.db
    seed_default_users()
    log_development_action(
        milestone="M1_SYSTEM_BOOT",
        module="FASTAPI_BACKEND",
        action_description=f"Server initialized with version {settings.VERSION}. DB tables mounted across clinical and auth DBs.",
        status="ONLINE"
    )
    logger.info(f"System started in {settings.ENVIRONMENT} mode (API docs {'enabled' if settings.api_docs_enabled else 'disabled'}).")
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Clinical Decision-Support Platform for Artery Segmentation, Centerline Extraction, and CAD-RADS Stenosis Detection.",
    openapi_url=f"{settings.API_V1_STR}/openapi.json" if settings.api_docs_enabled else None,
    docs_url=f"{settings.API_V1_STR}/docs" if settings.api_docs_enabled else None,
    redoc_url=f"{settings.API_V1_STR}/redoc" if settings.api_docs_enabled else None,
    lifespan=lifespan,
)

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    "Content-Security-Policy": "default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com; script-src 'self' 'unsafe-inline'; frame-ancestors 'none'",
}


@app.middleware("http")
async def add_request_context_and_security_headers(request: Request, call_next):
    request_id = request.headers.get("x-request-id", "")[:64] or uuid.uuid4().hex[:16]
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    for header, value in SECURITY_HEADERS.items():
        response.headers.setdefault(header, value)
    if request.url.path.startswith(f"{settings.API_V1_STR}/") and not request.url.path.endswith("/health"):
        response.headers.setdefault("Cache-Control", "no-store")
    if not settings.is_development:
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return response


# CORS Configuration for React Frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static Files & Clinician Dashboard
STATIC_DIR = Path(__file__).resolve().parent / "static"
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

@app.get("/", include_in_schema=False)
def serve_dashboard():
    index_file = STATIC_DIR / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    return {"message": f"Welcome to {settings.PROJECT_NAME}", "docs": f"{settings.API_V1_STR}/docs"}

# Include API v1 Routers
app.include_router(health.router, prefix=settings.API_V1_STR)
app.include_router(auth.router, prefix=settings.API_V1_STR)
app.include_router(cases.router, prefix=settings.API_V1_STR)
app.include_router(analysis.router, prefix=settings.API_V1_STR)
app.include_router(reports.router, prefix=settings.API_V1_STR)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.app.main:app", host="0.0.0.0", port=8000, reload=True)
