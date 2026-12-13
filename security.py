import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from fastapi import HTTPException, Request, Response

from .config import get_settings
from .db import get_db

COOKIE = "sid"
_ph = PasswordHasher()
DUMMY_HASH = _ph.hash("timing-equaliser")  # verified when the email is unknown, so timing doesn't leak accounts


def hash_pw(p: str) -> str:
    return _ph.hash(p)


def verify_pw(h: str, p: str) -> bool:
    try:
        return _ph.verify(h, p)
    except (VerifyMismatchError, InvalidHashError):
        return False


def _digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


async def create_session(user_id) -> str:
    s, now = get_settings(), datetime.now(timezone.utc)
    token = secrets.token_urlsafe(32)
    # Only a hash is stored: a database leak does not leak usable session tokens.
    await get_db().sessions.insert_one({
        "token_hash": _digest(token), "user_id": user_id,
        "created_at": now, "expires_at": now + timedelta(hours=s.session_ttl_hours),
    })
    return token


def set_session_cookie(resp: Response, token: str) -> None:
    s = get_settings()
    resp.set_cookie(COOKIE, token, max_age=s.session_ttl_hours * 3600, httponly=True,
                    secure=s.is_prod, samesite="lax", path="/")


async def end_session(request: Request, resp: Response) -> None:
    token = request.cookies.get(COOKIE)
    if token:
        await get_db().sessions.delete_one({"token_hash": _digest(token)})
    resp.delete_cookie(COOKIE, path="/")


async def current_user(request: Request) -> dict:
    """FastAPI dependency: every private route declares Depends(current_user)."""
    token = request.cookies.get(COOKIE)
    if not token or len(token) > 100:
        raise HTTPException(401, "Not authenticated")
    db = get_db()
    sess = await db.sessions.find_one({"token_hash": _digest(token), "expires_at": {"$gt": datetime.now(timezone.utc)}})
    if not sess:
        raise HTTPException(401, "Not authenticated")
    user = await db.users.find_one({"_id": sess["user_id"]}, {"password_hash": 0})
    if not user:
        raise HTTPException(401, "Not authenticated")
    return user
