import hashlib
import uuid
from datetime import UTC, datetime, timedelta
from enum import StrEnum

import bcrypt
import jwt

from app.core.config import settings

MAX_PASSWORD_BYTES = 72


class TokenType(StrEnum):
    ACCESS = "access"
    REFRESH = "refresh"


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    encoded = password.encode()
    return len(encoded) <= MAX_PASSWORD_BYTES and bcrypt.checkpw(encoded, password_hash.encode())


def hash_token(token: str) -> str:
    """Deterministic hash for single-use bearer tokens (email verification, password reset).

    Not bcrypt: these are high-entropy random tokens (secrets.token_urlsafe), not
    low-entropy passwords, so a fast deterministic hash used purely as a DB lookup
    key is appropriate and matches how RefreshToken.jti is already handled.
    """
    return hashlib.sha256(token.encode()).hexdigest()


def create_access_token(user_id: str, email: str, role: str) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": user_id,
        "email": email,
        "role": role,
        "type": TokenType.ACCESS,
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_access_ttl_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def create_refresh_token(user_id: str) -> tuple[str, str, datetime]:
    """Returns (token, jti, expires_at) — jti is persisted server-side for revocation/rotation."""
    now = datetime.now(UTC)
    jti = str(uuid.uuid4())
    expires_at = now + timedelta(days=settings.jwt_refresh_ttl_days)
    payload = {
        "sub": user_id,
        "type": TokenType.REFRESH,
        "jti": jti,
        "iat": now,
        "exp": expires_at,
    }
    token = jwt.encode(payload, settings.jwt_secret, algorithm="HS256")
    return token, jti, expires_at


def decode_token(token: str) -> dict:
    """Raises jwt.PyJWTError on invalid/expired tokens — callers translate to ApiError."""
    return jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
