from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, or_, delete
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.core.security import require, public_user, hash_password, audit
from app.models.entities import User, Role, Student, Teacher, Department, Enrollment, Offering, AuthSession, AuditLog, SystemSetting
from app.schemas.contracts import UserCreate, UserUpdate, SettingsInput
from app.services.common import get_or_404, record, policy

router = APIRouter(prefix="/admin", tags=["Administration"], dependencies=[Depends(require("admin"))])


@router.get("/users")
def users(role: str = "", q: str = Query("", max_length=150), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200), db: Session = Depends(get_db)):
    stmt = select(User).join(Role, Role.id == User.role_id)
    if role:
        stmt = stmt.where(Role.name == role)
    if q:
        stmt = stmt.where(or_(User.name.ilike(f"%{q}%"), User.email.ilike(f"%{q}%")))
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.order_by(User.created_at.desc()).offset((page-1)*page_size).limit(page_size)).all()
    students = {s.user_id: s.department_id for s in db.scalars(select(Student).where(Student.user_id.in_([u.id for u in rows]))).all()}
    teachers = {s.user_id: s.department_id for s in db.scalars(select(Teacher).where(Teacher.user_id.in_([u.id for u in rows]))).all()}
    return {"items": [{**public_user(u), "department_id": teachers.get(u.id) or students.get(u.id), "created_at": u.created_at} for u in rows], "total": total}


@router.post("/users", status_code=201)
def create_user(data: UserCreate, actor: User = Depends(require("admin")), db: Session = Depends(get_db)):
    if data.department_id:
        get_or_404(db, Department, data.department_id)
    role = db.scalar(select(Role).where(Role.name == data.role))
    user = User(email=str(data.email).lower(), name=data.name, password_hash=hash_password(data.password), role_id=role.id)
    db.add(user)
    db.flush()
    if data.role == "student":
        db.add(Student(user_id=user.id, student_number="ST-"+user.id[:12].upper(), department_id=data.department_id))
    elif data.role == "teacher":
        db.add(Teacher(user_id=user.id, department_id=data.department_id))
    audit(db, actor, "user.create", "user", user.id)
    db.commit()
    db.refresh(user)
    return public_user(user)


@router.put("/users/{identifier}")
def update_user(identifier: str, data: UserUpdate, actor: User = Depends(require("admin")), db: Session = Depends(get_db)):
    user = get_or_404(db, User, identifier)
    if user.id == actor.id and (not data.active or data.role != "admin"):
        raise HTTPException(409, "You cannot remove your own administrator access")
    if data.department_id:
        get_or_404(db, Department, data.department_id)
    role_changed = user.role.name != data.role
    if role_changed:
        if db.scalar(select(func.count()).select_from(Offering).where(Offering.teacher_id == identifier)) or db.scalar(select(func.count()).select_from(Enrollment).where(Enrollment.student_id == identifier)):
            raise HTTPException(409, "An account with teaching assignments or enrollments must retain its role; deactivate it instead")
        db.execute(delete(Student).where(Student.user_id == identifier))
        db.execute(delete(Teacher).where(Teacher.user_id == identifier))
        user.role_id = db.scalar(select(Role.id).where(Role.name == data.role))
        if data.role == "student":
            db.add(Student(user_id=user.id, student_number="ST-"+user.id[:12].upper(), department_id=data.department_id))
        elif data.role == "teacher":
            db.add(Teacher(user_id=user.id, department_id=data.department_id))
    else:
        model = Teacher if data.role == "teacher" else Student
        profile = db.scalar(select(model).where(model.user_id == identifier))
        if profile:
            profile.department_id = data.department_id
    if role_changed or data.active != user.active:
        db.execute(delete(AuthSession).where(AuthSession.user_id == identifier))
    user.name, user.active = data.name, data.active
    audit(db, actor, "user.update", "user", identifier)
    db.commit()
    db.refresh(user)
    return public_user(user)


@router.get("/audit-logs")
def logs(q: str = Query("", max_length=150), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), db: Session = Depends(get_db)):
    stmt = select(AuditLog, User.name).outerjoin(User, User.id == AuditLog.actor_id)
    if q:
        stmt = stmt.where(AuditLog.action.ilike(f"%{q}%"))
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.execute(stmt.order_by(AuditLog.created_at.desc()).offset((page-1)*page_size).limit(page_size)).all()
    return {"items": [{**record(log), "actor": name or "System"} for log, name in rows], "total": total}


@router.get("/settings")
def settings(db: Session = Depends(get_db)):
    return policy(db)


@router.put("/settings")
def update_settings(data: SettingsInput, user: User = Depends(require("admin")), db: Session = Depends(get_db)):
    setting = db.get(SystemSetting, "policy")
    if setting:
        setting.value = data.model_dump()
    else:
        db.add(SystemSetting(key="policy", value=data.model_dump()))
    audit(db, user, "settings.update", "settings", "policy")
    db.commit()
    return data
