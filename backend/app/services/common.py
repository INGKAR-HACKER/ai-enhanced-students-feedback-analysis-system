from fastapi import HTTPException
from sqlalchemy import select, delete
from app.models.entities import SystemSetting, Offering, AISummary


def get_or_404(db, model, identifier):
    value = db.get(model, identifier)
    if not value:
        raise HTTPException(404, "Record not found")
    return value


def record(entity):
    return {column.name: getattr(entity, column.name) for column in entity.__table__.columns}


def policy(db):
    setting = db.get(SystemSetting, "policy")
    return setting.value if setting else {"feedback_edit_days": 7, "moderation_required": False, "ai_minimum_feedback": 3}


def check_offering(db, offering_id, user):
    offering = get_or_404(db, Offering, offering_id)
    if user.role.name == "teacher" and offering.teacher_id != user.id:
        raise HTTPException(403, "This course is not assigned to you")
    return offering


def invalidate_summaries(db, offering_id):
    db.execute(delete(AISummary).where(AISummary.offering_id == offering_id))
