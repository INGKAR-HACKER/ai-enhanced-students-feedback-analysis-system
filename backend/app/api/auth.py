import secrets
import smtplib
import ssl
from email.message import EmailMessage
from datetime import timedelta
from urllib.parse import quote
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select, delete
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.core.config import get_settings
from app.core.security import public_user, hash_password, verify_password, issue_session, current_user, clear_cookies, audit, digest, throttle, DUMMY_HASH
from app.models.entities import User, Role, Student, Notification, AuthSession, PasswordReset, now
from app.schemas.contracts import Register, Login, Profile, ChangePassword, Forgot, Reset

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", status_code=201)
def register(data: Register, request: Request, response: Response, db: Session = Depends(get_db)):
    throttle(db, request, str(data.email), "register")
    email = str(data.email).lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "An account with this email already exists")
    role = db.scalar(select(Role).where(Role.name == "student"))
    if not role:
        raise HTTPException(503, "Initialize database roles before accepting registrations")
    user = User(email=email, name=data.name, password_hash=hash_password(data.password), role_id=role.id)
    db.add(user)
    db.flush()
    db.add(Student(user_id=user.id, student_number="ST-" + user.id[:12].upper()))
    db.add(Notification(user_id=user.id, title="Welcome to Campus Insight", message="Enroll in a course to share your learning experience."))
    audit(db, user, "auth.register", "user", user.id)
    issue_session(db, user, response)
    db.commit()
    db.refresh(user)
    return public_user(user)


@router.post("/login")
def login(data: Login, request: Request, response: Response, db: Session = Depends(get_db)):
    throttle(db, request, str(data.email))
    user = db.scalar(select(User).where(User.email == str(data.email).lower()))
    valid = verify_password(data.password, user.password_hash if user else DUMMY_HASH)
    if not user or not valid or not user.active:
        raise HTTPException(401, "Email or password is incorrect")
    if token := request.cookies.get("campus_session"):
        db.execute(delete(AuthSession).where(AuthSession.token_hash == digest(token)))
    issue_session(db, user, response)
    audit(db, user, "auth.login", "user", user.id)
    db.commit()
    return public_user(user)


@router.get("/me")
def me(user: User = Depends(current_user)):
    return public_user(user)


@router.post("/logout")
def logout(request: Request, response: Response, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.delete(request.state.auth_session)
    audit(db, user, "auth.logout", "user", user.id)
    db.commit()
    clear_cookies(response)
    return {"message": "Signed out"}


@router.put("/profile")
def profile(data: Profile, user: User = Depends(current_user), db: Session = Depends(get_db)):
    for key, value in data.model_dump().items():
        setattr(user, key, value)
    audit(db, user, "profile.update", "user", user.id)
    db.commit()
    return public_user(user)


@router.post("/password")
def password(data: ChangePassword, response: Response, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not verify_password(data.current_password, user.password_hash):
        raise HTTPException(400, "Current password is incorrect")
    user.password_hash = hash_password(data.new_password)
    db.execute(delete(AuthSession).where(AuthSession.user_id == user.id))
    audit(db, user, "auth.password_change", "user", user.id)
    db.commit()
    clear_cookies(response)
    return {"message": "Password changed. Sign in again on all devices"}


@router.post("/forgot-password")
def forgot(data: Forgot, request: Request, db: Session = Depends(get_db)):
    settings = get_settings()
    throttle(db, request, str(data.email), "reset")
    if not settings.smtp_host:
        raise HTTPException(503, "Password reset email is not configured. Contact your university administrator")
    user = db.scalar(select(User).where(User.email == str(data.email).lower(), User.active.is_(True)))
    if user:
        token = secrets.token_urlsafe(48)
        db.execute(delete(PasswordReset).where(PasswordReset.user_id == user.id))
        db.add(PasswordReset(user_id=user.id, token_hash=digest(token), expires_at=now() + timedelta(minutes=30)))
        db.commit()
        message = EmailMessage()
        message["Subject"] = "Reset your Campus Insight password"
        message["From"] = settings.smtp_from
        message["To"] = user.email
        message.set_content(f"Reset your password within 30 minutes:\n{settings.frontend_url}/reset-password#token={quote(token)}\n\nIf you did not request this, ignore this email.")
        try:
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as smtp:
                if settings.smtp_tls:
                    smtp.starttls(context=ssl.create_default_context())
                if settings.smtp_user:
                    smtp.login(settings.smtp_user, settings.smtp_password)
                smtp.send_message(message)
        except (OSError, smtplib.SMTPException):
            # Same public response for existent/nonexistent accounts; retry after operator fixes SMTP.
            db.execute(delete(PasswordReset).where(PasswordReset.user_id == user.id))
            audit(db, None, "auth.reset_delivery_failed", "user", user.id)
            db.commit()
    return {"message": "If an active account exists, a reset link will be sent. Contact support if it does not arrive"}


@router.post("/reset-password")
def reset(data: Reset, db: Session = Depends(get_db)):
    reset = db.scalar(select(PasswordReset).where(PasswordReset.token_hash == digest(data.token), PasswordReset.used.is_(False), PasswordReset.expires_at > now()).with_for_update())
    if not reset:
        raise HTTPException(400, "Reset link is invalid or expired")
    user = db.get(User, reset.user_id)
    user.password_hash = hash_password(data.password)
    reset.used = True
    db.execute(delete(AuthSession).where(AuthSession.user_id == user.id))
    audit(db, user, "auth.password_reset", "user", user.id)
    db.commit()
    return {"message": "Password reset. You can sign in now"}
