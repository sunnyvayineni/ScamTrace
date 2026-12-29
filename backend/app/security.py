"""Passwords, login tokens, API keys, and one-way codes for private values."""
import base64
import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta

import jwt
from fastapi import Depends, Header, HTTPException, Request
from sqlalchemy import select, update
from sqlalchemy.dialects import postgresql, sqlite
from sqlalchemy.orm import Session

from .config import get_settings
from .db import get_db, is_sqlite
from .models import ApiKey, KeyUsage, User, now

SCRYPT = {"n": 2**14, "r": 8, "p": 1}


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, **SCRYPT)
    return f"{base64.b64encode(salt).decode()}${base64.b64encode(digest).decode()}"


def verify_password(password: str, stored: str) -> bool:
    salt, digest = (base64.b64decode(part) for part in stored.split("$"))
    return hmac.compare_digest(hashlib.scrypt(password.encode(), salt=salt, **SCRYPT), digest)


# Checked when an email is unknown, so a wrong email takes as long as a wrong password.
DUMMY_HASH = hash_password(secrets.token_hex(8))


def one_way(kind: str, value: str) -> str:
    """Same input gives the same code, but the code cannot be turned back without our secret key."""
    return hmac.new(get_settings().secret_key.encode(), f"{kind}:{value}".encode(), hashlib.sha256).hexdigest()


def make_token(user: User) -> str:
    settings = get_settings()
    expires = datetime.now(UTC) + timedelta(hours=settings.token_hours)
    return jwt.encode({"sub": user.id, "exp": expires, "v": user.token_version}, settings.secret_key, algorithm="HS256")


def optional_user(authorization: str | None = Header(None), db: Session = Depends(get_db)) -> User | None:
    if not authorization or not authorization.startswith("Bearer "):
        return None
    try:
        payload = jwt.decode(authorization[7:], get_settings().secret_key, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(401, "Your login has expired. Please log in again.") from None
    user = db.get(User, payload["sub"])
    if not user or payload.get("v") != user.token_version:
        raise HTTPException(401, "You have been logged out. Please log in again.")
    return user


def current_user(user: User | None = Depends(optional_user)) -> User:
    if not user:
        raise HTTPException(401, "Please log in first.")
    return user


def moderator(user: User = Depends(current_user)) -> User:
    if user.role != "moderator":
        raise HTTPException(403, "Only moderators can do this.")
    return user


def new_api_key() -> tuple[str, str, str]:
    key = "st_" + secrets.token_urlsafe(30)
    return key, key[:10], hashlib.sha256(key.encode()).hexdigest()


def api_key(x_api_key: str | None = Header(None), db: Session = Depends(get_db)) -> ApiKey | None:
    if not x_api_key:
        return None
    found = db.scalar(select(ApiKey).where(ApiKey.key_hash == hashlib.sha256(x_api_key.encode()).hexdigest(), ApiKey.revoked_at.is_(None)))
    if not found:
        raise HTTPException(401, "This API key is not valid.")
    db.execute(update(ApiKey).where(ApiKey.id == found.id).values(calls=ApiKey.calls + 1, last_used_at=now()))
    insert = (sqlite if is_sqlite else postgresql).insert(KeyUsage)
    db.execute(insert.values(key_id=found.id, day=now().date(), calls=1).on_conflict_do_update(index_elements=["key_id", "day"], set_={"calls": KeyUsage.calls + 1}))
    db.commit()
    return found


def client_address(request: Request) -> str:
    if get_settings().trust_proxy and (forwarded := request.headers.get("x-forwarded-for")):
        return forwarded.split(",")[-1].strip()   # the last entry is added by our own proxy, earlier ones can be forged
    return request.client.host if request.client else "unknown"
