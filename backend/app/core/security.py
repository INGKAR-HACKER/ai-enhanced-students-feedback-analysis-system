import hashlib
import secrets
from datetime import timedelta
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, InvalidHashError
from fastapi import Depends, HTTPException, Request, Response
from sqlalchemy import select, delete, func
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.database.session import get_db
from app.models.entities import User, AuthSession, AuthAttempt, AuditLog, now

hasher = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=2)
DUMMY_HASH = hasher.hash("timing-equalization-password")


def digest(value: str):
    return hashlib.sha256(value.encode()).hexdigest()


def hash_password(password: str):
    return hasher.hash(password)


def verify_password(password: str, hashed: str):
    try:
        return hasher.verify(hashed, password)
    except (VerificationError, InvalidHashError):
        return False


def public_user(user: User):
    return {"id": user.id, "name": user.name, "email": user.email, "role": user.role.name,
            "active": user.active, "bio": user.bio, "language": user.language, "theme": user.theme, "is_seed": user.is_seed}


def audit(db, user, action, entity, entity_id):
    db.add(AuditLog(actor_id=user.id if user else None, action=action, entity=entity, entity_id=str(entity_id)))


def issue_session(db: Session, user: User, response: Response):
    settings = get_settings()
    token, csrf = secrets.token_urlsafe(48), secrets.token_urlsafe(32)
    expires = now() + timedelta(hours=settings.session_hours)
    db.add(AuthSession(user_id=user.id, token_hash=digest(token), csrf_hash=digest(csrf), expires_at=expires))
    options = dict(secure=settings.cookie_secure, samesite="lax", max_age=settings.session_hours * 3600, path="/")
    response.set_cookie("campus_session", token, httponly=True, **options)
    response.set_cookie("campus_csrf", csrf, httponly=False, **options)


def clear_cookies(response):
    for name in ("campus_session", "campus_csrf"):
        response.delete_cookie(name, path="/", secure=get_settings().cookie_secure, samesite="lax")


def current_user(request: Request, db: Session = Depends(get_db)):
    token = request.cookies.get("campus_session", "")
    session = db.scalar(select(AuthSession).where(AuthSession.token_hash == digest(token), AuthSession.expires_at > now()))
    if not session:
        raise HTTPException(401, "Please sign in to continue")
    user = db.get(User, session.user_id)
    if not user or not user.active:
        raise HTTPException(401, "This account is inactive")
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        csrf = request.headers.get("X-CSRF-Token", "")
        if not csrf or not secrets.compare_digest(digest(csrf), session.csrf_hash):
            raise HTTPException(403, "Security token missing or expired. Refresh and try again")
    request.state.auth_session = session
    return user


def require(*roles):
    def check(user: User = Depends(current_user)):
        if user.role.name not in roles:
            raise HTTPException(403, "You do not have permission for this action")
        return user
    return check


def throttle(db: Session, request: Request, email: str, purpose="login"):
    cutoff = now() - timedelta(minutes=15)
    ip = request.client.host if request.client else "unknown"
    # Do not trust client-supplied forwarding headers; all attempts also share an email bucket.
    buckets = [(digest(f"{purpose}:email:{email.lower()}"), 10), (digest(f"{purpose}:ip:{ip}"), 100)]
    for key, limit in buckets:
        count = db.scalar(select(func.count()).select_from(AuthAttempt).where(AuthAttempt.key == key, AuthAttempt.created_at > cutoff))
        if count >= limit:
            raise HTTPException(429, "Too many attempts. Try again in 15 minutes", headers={"Retry-After": "900"})
    db.execute(delete(AuthAttempt).where(AuthAttempt.created_at < now() - timedelta(days=1)))
    for key, _ in buckets:
        db.add(AuthAttempt(key=key))
    db.commit()
