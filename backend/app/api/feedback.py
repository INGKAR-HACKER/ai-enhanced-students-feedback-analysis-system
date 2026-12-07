from datetime import date, datetime, time, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, delete, or_
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.core.config import get_settings
from app.core.security import current_user, require, audit
from app.models.entities import User, Enrollment, Offering, Course, Semester, Feedback, FeedbackRating, FeedbackCategory, SentimentAnalysis, AIJob, Notification, now
from app.schemas.contracts import FeedbackInput, Moderation
from app.services.common import get_or_404, policy, check_offering, invalidate_summaries

router = APIRouter(prefix="/feedback", tags=["Feedback"])


def scoped_feedback(user):
    stmt = select(Feedback, Enrollment, Offering, Course, Semester, User.name).join(Enrollment, Enrollment.id == Feedback.enrollment_id).join(Offering, Offering.id == Enrollment.offering_id).join(Course, Course.id == Offering.course_id).join(Semester, Semester.id == Offering.semester_id).join(User, User.id == Enrollment.student_id)
    if user.role.name == "student":
        stmt = stmt.where(Enrollment.student_id == user.id)
    elif user.role.name == "teacher":
        stmt = stmt.where(Offering.teacher_id == user.id, Feedback.moderation_status == "approved")
    return stmt


def serialize_rows(db, rows, user):
    ids = [row[0].id for row in rows]
    rating_map, analysis_map = {}, {}
    if ids:
        for rating, category in db.execute(select(FeedbackRating, FeedbackCategory.name).join(FeedbackCategory, FeedbackCategory.id == FeedbackRating.category_id).where(FeedbackRating.feedback_id.in_(ids))).all():
            rating_map.setdefault(rating.feedback_id, []).append({"category_id": rating.category_id, "category": category, "score": rating.score})
        analysis_map = {x.feedback_id: x for x in db.scalars(select(SentimentAnalysis).where(SentimentAnalysis.feedback_id.in_(ids))).all()}
    items = []
    for feedback, enrollment, offering, course, semester, student in rows:
        analysis = analysis_map.get(feedback.id)
        item = {"id": feedback.id, "body": feedback.body, "anonymous": feedback.anonymous, "author": "Anonymous student" if feedback.anonymous else student,
                "offering_id": offering.id, "course": course.name, "code": course.code, "semester": semester.name, "semester_id": semester.id,
                "created_at": feedback.created_at, "updated_at": feedback.updated_at, "moderation_status": feedback.moderation_status, "moderation_reason": feedback.moderation_reason,
                "ai_status": feedback.ai_status, "ratings": rating_map.get(feedback.id, []), "is_seed": feedback.is_seed,
                "sentiment": analysis.sentiment if analysis else None, "confidence": analysis.confidence if analysis else None,
                "topics": analysis.topics if analysis else [], "analysis_model": analysis.model if analysis else None}
        # Ownership identifiers are never serialized for staff, including on anonymous feedback.
        if user.role.name == "student":
            item["enrollment_id"] = enrollment.id
            item["can_edit"] = semester.feedback_open and now() <= feedback.created_at + timedelta(days=policy(db)["feedback_edit_days"])
        items.append(item)
    return items


@router.get("")
def listing(q: str = Query("", max_length=150), offering_id: str = "", semester_id: str = "", sentiment: str = "", status: str = "",
            from_date: date | None = None, to_date: date | None = None, sort: str = "newest", page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
            user: User = Depends(current_user), db: Session = Depends(get_db)):
    stmt = scoped_feedback(user)
    if offering_id:
        check_offering(db, offering_id, user)
        stmt = stmt.where(Offering.id == offering_id)
    if semester_id:
        stmt = stmt.where(Offering.semester_id == semester_id)
    if q:
        stmt = stmt.where(or_(Feedback.body.ilike(f"%{q}%"), Course.name.ilike(f"%{q}%")))
    if sentiment:
        if sentiment not in ("positive", "neutral", "negative"):
            raise HTTPException(422, "Invalid sentiment")
        stmt = stmt.where(Feedback.id.in_(select(SentimentAnalysis.feedback_id).where(SentimentAnalysis.sentiment == sentiment)))
    if status and user.role.name == "admin":
        stmt = stmt.where(Feedback.moderation_status == status)
    if from_date:
        stmt = stmt.where(Feedback.created_at >= datetime.combine(from_date, time.min, timezone.utc))
    if to_date:
        stmt = stmt.where(Feedback.created_at < datetime.combine(to_date + timedelta(days=1), time.min, timezone.utc))
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.execute(stmt.order_by(Feedback.created_at.asc() if sort == "oldest" else Feedback.created_at.desc()).offset((page-1)*page_size).limit(page_size)).all()
    return {"items": serialize_rows(db, rows, user), "total": total, "page": page, "page_size": page_size}


@router.get("/{identifier}")
def detail(identifier: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.execute(scoped_feedback(user).where(Feedback.id == identifier)).first()
    if not row:
        raise HTTPException(404, "Feedback not found")
    return serialize_rows(db, [row], user)[0]


def validate_feedback(db, data, user, existing=None):
    enrollment = get_or_404(db, Enrollment, data.enrollment_id)
    if enrollment.student_id != user.id:
        raise HTTPException(403, "You can only evaluate your own enrollment")
    if existing and existing.enrollment_id != enrollment.id:
        raise HTTPException(422, "Feedback cannot be moved to another course")
    offering = db.get(Offering, enrollment.offering_id)
    semester = db.get(Semester, offering.semester_id)
    if not semester.feedback_open or (not existing and not enrollment.active):
        raise HTTPException(409, "Feedback is closed for this enrollment")
    if existing and now() > existing.created_at + timedelta(days=policy(db)["feedback_edit_days"]):
        raise HTTPException(409, "The feedback editing window has closed")
    expected = set(db.scalars(select(FeedbackCategory.id)).all())
    received = [rating.category_id for rating in data.ratings]
    if len(set(received)) != len(received) or set(received) != expected:
        raise HTTPException(422, "Provide one rating for each feedback category")
    return enrollment, offering


def store_feedback(db, data, user, existing=None):
    enrollment, offering = validate_feedback(db, data, user, existing)
    feedback = existing or Feedback(enrollment_id=enrollment.id)
    feedback.body = data.body
    feedback.anonymous = data.anonymous
    feedback.updated_at = now()
    feedback.moderation_status = "pending" if policy(db)["moderation_required"] else "approved"
    feedback.moderation_reason = ""
    feedback.ai_status = "pending" if get_settings().ai_configured and feedback.moderation_status == "approved" else "unconfigured" if not get_settings().ai_configured else "blocked"
    if existing:
        feedback.version += 1
        db.execute(delete(FeedbackRating).where(FeedbackRating.feedback_id == feedback.id))
        db.execute(delete(SentimentAnalysis).where(SentimentAnalysis.feedback_id == feedback.id))
        db.execute(delete(AIJob).where(AIJob.feedback_id == feedback.id))
    db.add(feedback)
    db.flush()
    for rating in data.ratings:
        db.add(FeedbackRating(feedback_id=feedback.id, **rating.model_dump()))
    db.add(AIJob(feedback_id=feedback.id, source_version=feedback.version, status=feedback.ai_status))
    invalidate_summaries(db, offering.id)
    db.add(Notification(user_id=user.id, title="Feedback saved", message="Your feedback and ratings were saved. Staff cannot see your identity when you select anonymous feedback."))
    audit(db, user, "feedback.update" if existing else "feedback.create", "feedback", feedback.id)
    db.commit()
    return {"id": feedback.id, "ai_status": feedback.ai_status, "moderation_status": feedback.moderation_status}


@router.post("", status_code=201)
def create(data: FeedbackInput, user: User = Depends(require("student")), db: Session = Depends(get_db)):
    return store_feedback(db, data, user)


@router.put("/{identifier}")
def update(identifier: str, data: FeedbackInput, user: User = Depends(require("student")), db: Session = Depends(get_db)):
    feedback = get_or_404(db, Feedback, identifier)
    enrollment = db.get(Enrollment, feedback.enrollment_id)
    if enrollment.student_id != user.id:
        raise HTTPException(403, "This feedback is not yours")
    return store_feedback(db, data, user, feedback)


@router.delete("/{identifier}")
def remove(identifier: str, user: User = Depends(require("student")), db: Session = Depends(get_db)):
    feedback = get_or_404(db, Feedback, identifier)
    enrollment = db.get(Enrollment, feedback.enrollment_id)
    if enrollment.student_id != user.id:
        raise HTTPException(403, "This feedback is not yours")
    semester = db.get(Semester, db.get(Offering, enrollment.offering_id).semester_id)
    if not semester.feedback_open or now() > feedback.created_at + timedelta(days=policy(db)["feedback_edit_days"]):
        raise HTTPException(409, "The feedback editing window has closed")
    invalidate_summaries(db, enrollment.offering_id)
    audit(db, user, "feedback.delete", "feedback", identifier)
    db.delete(feedback)
    db.commit()
    return {"message": "Feedback deleted"}


@router.patch("/{identifier}/moderation")
def moderate(identifier: str, data: Moderation, user: User = Depends(require("admin")), db: Session = Depends(get_db)):
    feedback = get_or_404(db, Feedback, identifier)
    enrollment = db.get(Enrollment, feedback.enrollment_id)
    feedback.moderation_status = data.status
    feedback.moderation_reason = data.reason
    feedback.version += 1
    feedback.ai_status = "pending" if data.status == "approved" and get_settings().ai_configured else "blocked" if data.status != "approved" else "unconfigured"
    db.execute(delete(SentimentAnalysis).where(SentimentAnalysis.feedback_id == identifier))
    db.execute(delete(AIJob).where(AIJob.feedback_id == identifier))
    db.add(AIJob(feedback_id=identifier, source_version=feedback.version, status=feedback.ai_status))
    invalidate_summaries(db, enrollment.offering_id)
    db.add(Notification(user_id=enrollment.student_id, title="Feedback moderation update", message=f"Your feedback is now {data.status}. Reason: {data.reason}"))
    audit(db, user, "feedback.moderate", "feedback", identifier)
    db.commit()
    return {"message": "Moderation saved", "status": data.status}
