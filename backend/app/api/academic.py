from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, or_
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.core.security import current_user, require, audit
from app.models.entities import User, Faculty, Department, Semester, Course, Offering, Enrollment, Feedback, FeedbackRating, FeedbackCategory, Notification
from app.schemas.contracts import FacultyInput, DepartmentInput, SemesterInput, CourseInput, OfferingInput, EnrollmentInput
from app.services.common import get_or_404, record, check_offering

router = APIRouter(tags=["Academic data"])
admin = require("admin")


def validate_relations(db, model, values):
    for field, related in (("faculty_id", Faculty), ("department_id", Department), ("course_id", Course), ("semester_id", Semester)):
        if field in values:
            get_or_404(db, related, values[field])
    if model is Offering:
        teacher = get_or_404(db, User, values["teacher_id"])
        if teacher.role.name != "teacher" or not teacher.active:
            raise HTTPException(422, "Assign an active teacher account")


def register_crud(path, model, contract):
    def listing(q: str = Query("", max_length=150), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200), user: User = Depends(admin), db: Session = Depends(get_db)):
        stmt = select(model)
        if q and hasattr(model, "name"):
            stmt = stmt.where(model.name.ilike(f"%{q}%"))
        total = db.scalar(select(func.count()).select_from(stmt.subquery()))
        rows = db.scalars(stmt.order_by(model.created_at.desc()).offset((page-1)*page_size).limit(page_size)).all()
        return {"items": [record(x) for x in rows], "total": total, "page": page, "page_size": page_size}

    def create(data: contract, user: User = Depends(admin), db: Session = Depends(get_db)):
        values = data.model_dump()
        validate_relations(db, model, values)
        entity = model(**values)
        db.add(entity)
        db.flush()
        audit(db, user, f"{path}.create", path, entity.id)
        db.commit()
        return record(entity)

    def update(identifier: str, data: contract, user: User = Depends(admin), db: Session = Depends(get_db)):
        entity = get_or_404(db, model, identifier)
        values = data.model_dump()
        validate_relations(db, model, values)
        if model is Offering:
            count = db.scalar(select(func.count()).select_from(Enrollment).where(Enrollment.offering_id == identifier))
            if count and any(getattr(entity, key) != values[key] for key in ("course_id", "semester_id")):
                raise HTTPException(409, "An offering with enrollments cannot change course or semester")
            active = db.scalar(select(func.count()).select_from(Enrollment).where(Enrollment.offering_id == identifier, Enrollment.active.is_(True)))
            if values["capacity"] < active:
                raise HTTPException(409, "Capacity cannot be below active enrollment")
        for key, value in values.items():
            setattr(entity, key, value)
        audit(db, user, f"{path}.update", path, identifier)
        db.commit()
        return record(entity)

    def remove(identifier: str, user: User = Depends(admin), db: Session = Depends(get_db)):
        entity = get_or_404(db, model, identifier)
        audit(db, user, f"{path}.delete", path, identifier)
        db.delete(entity)
        db.commit()
        return {"message": "Record deleted"}

    router.add_api_route(f"/admin/{path}", listing, methods=["GET"], name=f"list_{path}")
    router.add_api_route(f"/admin/{path}", create, methods=["POST"], status_code=201, name=f"create_{path}")
    router.add_api_route(f"/admin/{path}/{{identifier}}", update, methods=["PUT"], name=f"update_{path}")
    router.add_api_route(f"/admin/{path}/{{identifier}}", remove, methods=["DELETE"], name=f"delete_{path}")


for path, model, contract in [("faculties", Faculty, FacultyInput), ("departments", Department, DepartmentInput), ("semesters", Semester, SemesterInput), ("courses", Course, CourseInput), ("offerings", Offering, OfferingInput)]:
    register_crud(path, model, contract)


@router.get("/reference")
def reference(user: User = Depends(current_user), db: Session = Depends(get_db)):
    result = {}
    for key, model in [("faculties", Faculty), ("departments", Department), ("semesters", Semester), ("categories", FeedbackCategory)]:
        result[key] = [record(x) for x in db.scalars(select(model).order_by(model.created_at)).all()]
    if user.role.name == "admin":
        result["courses"] = [record(x) for x in db.scalars(select(Course).order_by(Course.code)).all()]
        result["teachers"] = [{"id": u.id, "name": u.name} for u in db.scalars(select(User).where(User.active.is_(True))).all() if u.role.name == "teacher"]
    return result


@router.get("/courses")
def courses(q: str = Query("", max_length=150), semester_id: str = "", department_id: str = "", enrolled: bool = False,
            page: int = Query(1, ge=1), page_size: int = Query(12, ge=1, le=200), user: User = Depends(current_user), db: Session = Depends(get_db)):
    counts = select(Enrollment.offering_id, func.count().label("enrolled_count")).where(Enrollment.active.is_(True)).group_by(Enrollment.offering_id).subquery()
    averages = select(Enrollment.offering_id, func.avg(FeedbackRating.score).label("average_rating"), func.count(func.distinct(Feedback.id)).label("feedback_count")).join(Feedback, Feedback.enrollment_id == Enrollment.id).join(FeedbackRating, FeedbackRating.feedback_id == Feedback.id).where(Feedback.moderation_status == "approved").group_by(Enrollment.offering_id).subquery()
    stmt = select(Offering, Course, User.name, Semester, Department.name, counts.c.enrolled_count, averages.c.average_rating, averages.c.feedback_count).join(Course, Course.id == Offering.course_id).join(User, User.id == Offering.teacher_id).join(Semester, Semester.id == Offering.semester_id).join(Department, Department.id == Course.department_id).outerjoin(counts, counts.c.offering_id == Offering.id).outerjoin(averages, averages.c.offering_id == Offering.id)
    if user.role.name == "teacher":
        stmt = stmt.where(Offering.teacher_id == user.id)
    own = {}
    if user.role.name == "student":
        own = {e.offering_id: (e.id, f_id) for e, f_id in db.execute(select(Enrollment, Feedback.id).outerjoin(Feedback, Feedback.enrollment_id == Enrollment.id).where(Enrollment.student_id == user.id, Enrollment.active.is_(True))).all()}
        if enrolled:
            stmt = stmt.where(Offering.id.in_(list(own)))
    if q:
        stmt = stmt.where(or_(Course.name.ilike(f"%{q}%"), Course.code.ilike(f"%{q}%"), User.name.ilike(f"%{q}%")))
    if semester_id:
        stmt = stmt.where(Offering.semester_id == semester_id)
    if department_id:
        stmt = stmt.where(Course.department_id == department_id)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    items = []
    for offering, course, teacher, semester, department, count, avg, feedback_count in db.execute(stmt.order_by(Semester.starts_on.desc(), Course.code).offset((page-1)*page_size).limit(page_size)).all():
        items.append({**record(offering), "name": course.name, "code": course.code, "description": course.description, "credits": course.credits,
                      "department": department, "department_id": course.department_id, "teacher": teacher, "semester": semester.name, "enrollment_open": semester.enrollment_open,
                      "feedback_open": semester.feedback_open, "enrolled_count": count or 0, "feedback_count": feedback_count or 0, "average_rating": round(float(avg), 2) if avg else None,
                      "enrollment_id": own.get(offering.id, (None, None))[0], "feedback_id": own.get(offering.id, (None, None))[1]})
    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.post("/enrollments", status_code=201)
def enroll(data: EnrollmentInput, user: User = Depends(require("student", "admin")), db: Session = Depends(get_db)):
    student_id = data.student_id if user.role.name == "admin" else user.id
    if data.student_id and data.student_id != user.id and user.role.name != "admin":
        raise HTTPException(403, "Enrollments must belong to your account")
    student = get_or_404(db, User, student_id)
    if student.role.name != "student" or not student.active:
        raise HTTPException(422, "Select an active student")
    offering = db.scalar(select(Offering).where(Offering.id == data.offering_id).with_for_update())
    if not offering:
        raise HTTPException(404, "Course offering not found")
    semester = db.get(Semester, offering.semester_id)
    if not semester.enrollment_open and user.role.name != "admin":
        raise HTTPException(409, "Enrollment is closed for this semester")
    existing = db.scalar(select(Enrollment).where(Enrollment.student_id == student_id, Enrollment.offering_id == offering.id))
    if existing and existing.active:
        raise HTTPException(409, "Already enrolled in this course")
    count = db.scalar(select(func.count()).select_from(Enrollment).where(Enrollment.offering_id == offering.id, Enrollment.active.is_(True)))
    if count >= offering.capacity:
        raise HTTPException(409, "This course has reached its enrollment capacity")
    entity = existing or Enrollment(student_id=student_id, offering_id=offering.id)
    entity.active = True
    db.add(entity)
    db.flush()
    db.add(Notification(user_id=student_id, title="Course enrollment confirmed", message=f"You are enrolled in {db.get(Course, offering.course_id).name}."))
    audit(db, user, "enrollment.create", "enrollment", entity.id)
    db.commit()
    return record(entity)


@router.get("/admin/enrollments")
def enrollments(q: str = Query("", max_length=150), page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=200), user: User = Depends(admin), db: Session = Depends(get_db)):
    stmt = select(Enrollment, User.name, User.email, Course.name, Semester.name).join(User, User.id == Enrollment.student_id).join(Offering, Offering.id == Enrollment.offering_id).join(Course, Course.id == Offering.course_id).join(Semester, Semester.id == Offering.semester_id)
    if q:
        stmt = stmt.where(or_(User.name.ilike(f"%{q}%"), User.email.ilike(f"%{q}%"), Course.name.ilike(f"%{q}%")))
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    return {"items": [{**record(e), "student": name, "email": email, "course": course, "semester": semester} for e, name, email, course, semester in db.execute(stmt.order_by(Enrollment.created_at.desc()).offset((page-1)*page_size).limit(page_size)).all()], "total": total}


@router.delete("/enrollments/{identifier}")
def withdraw(identifier: str, user: User = Depends(require("student", "admin")), db: Session = Depends(get_db)):
    enrollment = get_or_404(db, Enrollment, identifier)
    if user.role.name == "student" and enrollment.student_id != user.id:
        raise HTTPException(403, "This enrollment is not yours")
    enrollment.active = False
    audit(db, user, "enrollment.withdraw", "enrollment", identifier)
    db.commit()
    return {"message": "Enrollment withdrawn; historical feedback is retained"}


@router.get("/notifications")
def notifications(page: int = Query(1, ge=1), user: User = Depends(current_user), db: Session = Depends(get_db)):
    total = db.scalar(select(func.count()).select_from(Notification).where(Notification.user_id == user.id))
    unread = db.scalar(select(func.count()).select_from(Notification).where(Notification.user_id == user.id, Notification.read.is_(False)))
    items = db.scalars(select(Notification).where(Notification.user_id == user.id).order_by(Notification.created_at.desc()).offset((page-1)*20).limit(20)).all()
    return {"items": [record(n) for n in items], "total": total, "unread": unread}


@router.patch("/notifications/{identifier}/read")
def read_notification(identifier: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    notification = get_or_404(db, Notification, identifier)
    if notification.user_id != user.id:
        raise HTTPException(403, "This notification is not yours")
    notification.read = True
    db.commit()
    return record(notification)
