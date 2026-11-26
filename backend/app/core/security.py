"""
Security & Authentication Utilities
Password hashing (bcrypt), JWT creation, and a small in-process login throttle.
"""

import threading
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional, Tuple, Union

from jose import jwt
from passlib.context import CryptContext

from backend.app.core.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# bcrypt only reads the first 72 bytes; reject longer inputs instead of silently truncating.
MAX_PASSWORD_BYTES = 72


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifies a plain-text password against the stored bcrypt hash."""
    if len(plain_password.encode("utf-8")) > MAX_PASSWORD_BYTES:
        return False
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Generates a secure bcrypt hash for a password."""
    if len(password.encode("utf-8")) > MAX_PASSWORD_BYTES:
        raise ValueError("Password must be at most 72 bytes.")
    return pwd_context.hash(password)


def create_access_token(subject: Union[str, Any], role: str, expires_delta: Optional[timedelta] = None) -> str:
    """Creates a signed JWT token containing user subject ID and role."""
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    return jwt.encode({"exp": expire, "sub": str(subject), "role": role}, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


class LoginThrottle:
    """
    Locks a (email, client) pair after repeated failures.

    State is per process. Behind multiple workers each worker counts separately, so the
    effective limit is `workers x LOGIN_MAX_FAILURES`; use a shared store (Redis) or an
    edge rate limiter if stricter guarantees are required.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._failures: Dict[Tuple[str, str], Tuple[int, float]] = {}

    @staticmethod
    def _key(email: str, client: str) -> Tuple[str, str]:
        return (email.strip().lower(), client)

    def seconds_locked(self, email: str, client: str) -> int:
        with self._lock:
            count, last = self._failures.get(self._key(email, client), (0, 0.0))
            if count < settings.LOGIN_MAX_FAILURES:
                return 0
            remaining = settings.LOGIN_LOCKOUT_SECONDS - (time.monotonic() - last)
            if remaining <= 0:
                self._failures.pop(self._key(email, client), None)
                return 0
            return int(remaining) + 1

    def record_failure(self, email: str, client: str) -> None:
        with self._lock:
            key = self._key(email, client)
            count, _ = self._failures.get(key, (0, 0.0))
            self._failures[key] = (count + 1, time.monotonic())

    def reset(self, email: str, client: str) -> None:
        with self._lock:
            self._failures.pop(self._key(email, client), None)

    def clear(self) -> None:
        with self._lock:
            self._failures.clear()


login_throttle = LoginThrottle()
