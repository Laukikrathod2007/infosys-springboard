"""
FastAPI Dependencies: Database, Authentication, and Role-Based Access Control (RBAC)
"""

from typing import List
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from sqlalchemy.orm import Session
from backend.app.core.config import settings
from backend.app.core.database import get_auth_db
from backend.app.models.database_models import Case, User, UserRole

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_STR}/auth/login")

# Roles that may read every case. Radiologists only see cases they uploaded.
CROSS_CASE_READ_ROLES = {UserRole.ADMIN, UserRole.RESEARCHER, UserRole.DATA_SCIENTIST}


def get_current_user(db: Session = Depends(get_auth_db), token: str = Depends(oauth2_scheme)) -> User:
    """Validates JWT access token and retrieves active authenticated user."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate clinical session credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id = payload.get("sub")
        if user_id is None:
            raise credentials_exception
        user_pk = int(user_id)
    except (JWTError, ValueError):
        raise credentials_exception

    user = db.query(User).filter(User.id == user_pk).first()
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User account is inactive or not found.")
    return user


def require_roles(allowed_roles: List[str]):
    """Dependency enforcing role-based access checks."""
    def role_checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required role(s): {allowed_roles}. Current role: {current_user.role}"
            )
        return current_user
    return role_checker


def can_access_case(user: User, case: Case) -> bool:
    return bool(user.role in CROSS_CASE_READ_ROLES or case.created_by_id == user.id)


def get_accessible_case(case_uid: str, db: Session, user: User) -> Case:
    """Loads a case, answering 404 for both missing and not-owned cases so IDs cannot be probed."""
    case = db.query(Case).filter(Case.case_uid == case_uid).first()
    if case is None or not can_access_case(user, case):
        raise HTTPException(status_code=404, detail="Case not found.")
    return case
