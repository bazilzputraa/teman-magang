from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import Request, Response
from jose import JWTError, jwt

from app.config import ADMIN_EMAILS, SESSION_SECRET_KEY

SESSION_COOKIE = "teman_magang_session"
ALGORITHM = "HS256"
EXPIRE_DAYS = 30


def create_session_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(days=EXPIRE_DAYS)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SESSION_SECRET_KEY, algorithm=ALGORITHM)


def decode_session_token(token: str) -> Optional[dict]:
    try:
        return jwt.decode(token, SESSION_SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        return None


def set_session_cookie(response: Response, session: dict):
    token = create_session_token(session)
    response.set_cookie(
        key=SESSION_COOKIE,
        value=token,
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=EXPIRE_DAYS * 24 * 3600,
    )


def clear_session_cookie(response: Response):
    response.delete_cookie(
        key=SESSION_COOKIE,
        httponly=True,
        secure=False,
        samesite="lax",
    )


def get_current_user(request: Request) -> Optional[dict]:
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        return None
    return decode_session_token(token)


def is_admin_email(email: str) -> bool:
    return email in ADMIN_EMAILS
