"""
API v1: Authentication & User Management Endpoints
Operates against dedicated separate auth database (auth_users.db) for credentials, RBAC, and Google OAuth.
"""

from typing import cast
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from backend.app.core.database import get_auth_db, AuthSessionLocal
from backend.app.core.config import settings
from backend.app.core.security import verify_password, get_password_hash, create_access_token, login_throttle
from backend.app.models.database_models import User
from backend.app.schemas.schemas import UserCreate, UserResponse, Token
from backend.app.api.deps import get_current_user
from backend.app.core.logger import log_clinical_audit, logger

router = APIRouter(prefix="/auth", tags=["Authentication & Access Control"])

def bootstrap_admin_user():
    """Creates the first administrator from environment variables when none exists."""
    if not (settings.BOOTSTRAP_ADMIN_EMAIL and settings.BOOTSTRAP_ADMIN_PASSWORD):
        return
    db = AuthSessionLocal()
    try:
        if db.query(User).filter(User.email == settings.BOOTSTRAP_ADMIN_EMAIL).first():
            return
        db.add(User(
            email=settings.BOOTSTRAP_ADMIN_EMAIL,
            hashed_password=get_password_hash(settings.BOOTSTRAP_ADMIN_PASSWORD),
            full_name="Platform Administrator",
            role="admin",
            auth_provider="local",
        ))
        db.commit()
        logger.info("Bootstrap administrator account created.")
    finally:
        db.close()


def seed_default_users():
    """Seeds demo accounts in development/test; creates the bootstrap admin elsewhere."""
    if not settings.is_development:
        logger.warning("Demo account seeding is disabled outside development and test environments.")
        bootstrap_admin_user()
        return
    db = AuthSessionLocal()
    try:
        demo_accounts = [
            {
                "email": "dr.laukik@cardio.ai",
                "full_name": "Dr. Laukik Rathod, MD",
                "role": "radiologist",
                "password": "Password123!",
                "medical_license": "MD-CARDIO-8890"
            },
            {
                "email": "researcher@cardio.ai",
                "full_name": "Dr. Alex Morgan, PhD",
                "role": "medical_researcher",
                "password": "Password123!",
                "medical_license": "RES-VAL-2026"
            },
            {
                "email": "ai.scientist@cardio.ai",
                "full_name": "Elena Rostova, MSc",
                "role": "data_scientist",
                "password": "Password123!",
                "medical_license": "DS-EXP-2026"
            }
        ]

        for acc in demo_accounts:
            existing = db.query(User).filter(User.email == acc["email"]).first()
            if not existing:
                u = User(
                    email=acc["email"],
                    hashed_password=get_password_hash(acc["password"]),
                    full_name=acc["full_name"],
                    role=acc["role"],
                    medical_license=acc["medical_license"],
                    auth_provider="local"
                )
                db.add(u)
                db.commit()
                logger.info(f"Seeded demo account: {acc['email']}")
    finally:
        db.close()

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register_user(user_in: UserCreate, db: Session = Depends(get_auth_db)):
    """Registers a new researcher account in dedicated auth_users.db (disabled in production by default)."""
    if not settings.public_registration_enabled:
        raise HTTPException(status_code=403, detail="Self-registration is disabled. Contact an administrator.")
    existing = db.query(User).filter(User.email == user_in.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="A clinician with this email already exists.")

    new_user = User(
        email=user_in.email,
        hashed_password=get_password_hash(user_in.password),
        full_name=user_in.full_name,
        # Public self-registration must never grant privileged clinical/admin roles.
        role="medical_researcher",
        medical_license=user_in.medical_license,
        auth_provider="local"
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    log_clinical_audit(user_id=str(new_user.id), role=cast(str, new_user.role), action="USER_REGISTERED", case_id="N/A", details="Provider: local")
    return new_user

@router.post("/login", response_model=Token)
async def login_for_access_token(
    request: Request,
    db: Session = Depends(get_auth_db)
):
    """
    Flexible authentication endpoint:
    Accepts BOTH standard JSON body {"email": "...", "password": "..."}
    AND form-encoded OAuth2PasswordRequestForm {"username": "...", "password": "..."}.
    """
    email = None
    password = None

    # Check Content-Type to parse accordingly
    content_type = request.headers.get("content-type", "")
    if "application/json" in content_type:
        try:
            body = await request.json()
            email = body.get("email") or body.get("username")
            password = body.get("password")
        except Exception:
            raise HTTPException(status_code=400, detail="Malformed JSON body.")
    else:
        # Form data fallback (e.g., Swagger UI)
        form = await request.form()
        email = form.get("username") or form.get("email")
        password = form.get("password")

    if not isinstance(email, str) or not isinstance(password, str) or not email.strip() or not password:
        raise HTTPException(status_code=400, detail="Email and password must be non-empty strings.")
    email = email.strip()

    client_host = request.client.host if request.client else "unknown"
    locked_for = login_throttle.seconds_locked(email, client_host)
    if locked_for:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many failed sign-in attempts. Try again later.",
            headers={"Retry-After": str(locked_for)},
        )

    user = db.query(User).filter(User.email == email).first()
    if not user or not user.hashed_password or not verify_password(password, cast(str, user.hashed_password)):
        login_throttle.record_failure(email, client_host)
        log_clinical_audit(user_id="unknown", role="anonymous", action="USER_LOGIN_FAILED", case_id="N/A", details=f"email={email[:80]}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect medical email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    login_throttle.reset(email, client_host)
    access_token = create_access_token(subject=user.id, role=cast(str, user.role))
    log_clinical_audit(user_id=str(user.id), role=cast(str, user.role), action="USER_LOGIN_SUCCESS", case_id="N/A")

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "role": user.role,
        "full_name": user.full_name,
        "user": {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
            "auth_provider": user.auth_provider,
            "avatar_url": user.avatar_url
        }
    }

@router.post("/google", status_code=status.HTTP_501_NOT_IMPLEMENTED)
def google_sign_in():
    """Reject unverified client identity claims until server-side OIDC is configured."""
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Google sign-in is unavailable until server-side identity-token verification is configured.",
    )

@router.get("/me", response_model=UserResponse)
def get_current_user_profile(current_user: User = Depends(get_current_user)):
    """Returns profile information for currently active clinical session."""
    return current_user
