from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.core.security import current_user, require, audit
from app.models.entities import User, Survey, SurveyQuestion, SurveyResponse, SurveyAnswer
from app.schemas.contracts import SurveyInput, SurveyUpdate, SurveySubmission
from app.services.common import get_or_404, record

router = APIRouter(prefix="/surveys", tags=["Surveys"])


@router.get("")
def listing(page: int = Query(1, ge=1), user: User = Depends(require("student", "admin")), db: Session = Depends(get_db)):
    stmt = select(Survey)
    if user.role.name != "admin":
        stmt = stmt.where(Survey.active.is_(True))
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.order_by(Survey.created_at.desc()).offset((page-1)*20).limit(20)).all()
    own = set(db.scalars(select(SurveyResponse.survey_id).where(SurveyResponse.student_id == user.id)).all())
    counts = dict(db.execute(select(SurveyResponse.survey_id, func.count()).group_by(SurveyResponse.survey_id)).all())
    return {"items": [{**record(s), "submitted": s.id in own, "response_count": counts.get(s.id,0), "closed": bool(s.closes_on and s.closes_on < date.today())} for s in rows], "total": total}


@router.get("/{identifier}")
def detail(identifier: str, user: User = Depends(require("student", "admin")), db: Session = Depends(get_db)):
    survey = get_or_404(db, Survey, identifier)
    if not survey.active and user.role.name != "admin":
        raise HTTPException(404, "Survey is closed")
    questions = db.scalars(select(SurveyQuestion).where(SurveyQuestion.survey_id == identifier).order_by(SurveyQuestion.position)).all()
    return {**record(survey), "questions": [record(q) for q in questions], "submitted": bool(db.scalar(select(SurveyResponse.id).where(SurveyResponse.survey_id == identifier, SurveyResponse.student_id == user.id)))}


@router.post("", status_code=201)
def create(data: SurveyInput, user: User = Depends(require("admin")), db: Session = Depends(get_db)):
    survey = Survey(title=data.title, description=data.description, closes_on=data.closes_on, created_by=user.id)
    db.add(survey)
    db.flush()
    db.add_all([SurveyQuestion(survey_id=survey.id, position=i, **question.model_dump()) for i, question in enumerate(data.questions)])
    audit(db, user, "survey.create", "survey", survey.id)
    db.commit()
    return record(survey)


@router.put("/{identifier}")
def update(identifier: str, data: SurveyUpdate, user: User = Depends(require("admin")), db: Session = Depends(get_db)):
    survey = get_or_404(db, Survey, identifier)
    for key, value in data.model_dump().items():
        setattr(survey, key, value)
    audit(db, user, "survey.update", "survey", identifier)
    db.commit()
    return record(survey)


@router.delete("/{identifier}")
def remove(identifier: str, user: User = Depends(require("admin")), db: Session = Depends(get_db)):
    survey = get_or_404(db, Survey, identifier)
    audit(db, user, "survey.delete", "survey", identifier)
    db.delete(survey)
    db.commit()
    return {"message": "Survey and its responses deleted"}


@router.post("/{identifier}/responses", status_code=201)
def respond(identifier: str, data: SurveySubmission, user: User = Depends(require("student")), db: Session = Depends(get_db)):
    survey = get_or_404(db, Survey, identifier)
    if not survey.active or (survey.closes_on and survey.closes_on < date.today()):
        raise HTTPException(409, "This survey is closed")
    questions = db.scalars(select(SurveyQuestion).where(SurveyQuestion.survey_id == identifier)).all()
    if set(data.answers) - {q.id for q in questions}:
        raise HTTPException(422, "Answers contain unknown questions")
    for question in questions:
        value = data.answers.get(question.id)
        if value is None or value == "":
            if question.required:
                raise HTTPException(422, f"Answer required: {question.prompt}")
            continue
        if question.kind == "rating" and (type(value) is not int or not 1 <= value <= 5):
            raise HTTPException(422, "Survey ratings must be integers from 1 to 5")
        if question.kind == "choice" and value not in question.options:
            raise HTTPException(422, "Choose one of the listed options")
        if question.kind == "text" and (not isinstance(value, str) or len(value) > 3000):
            raise HTTPException(422, "Text answers must be at most 3000 characters")
    response = SurveyResponse(survey_id=identifier, student_id=user.id)
    db.add(response)
    db.flush()
    db.add_all([SurveyAnswer(response_id=response.id, question_id=q.id, value={"value": data.answers[q.id]}) for q in questions if q.id in data.answers and data.answers[q.id] != ""])
    audit(db, user, "survey.respond", "survey", identifier)
    db.commit()
    return {"message": "Survey response saved"}


@router.get("/{identifier}/results")
def results(identifier: str, user: User = Depends(require("admin")), db: Session = Depends(get_db)):
    get_or_404(db, Survey, identifier)
    questions = db.scalars(select(SurveyQuestion).where(SurveyQuestion.survey_id == identifier).order_by(SurveyQuestion.position)).all()
    count = db.scalar(select(func.count()).select_from(SurveyResponse).where(SurveyResponse.survey_id == identifier))
    result = []
    for question in questions:
        values = [a.value.get("value") for a in db.scalars(select(SurveyAnswer).where(SurveyAnswer.question_id == question.id)).all()]
        frequencies = {str(v): values.count(v) for v in set(values)} if question.kind != "text" else {}
        result.append({**record(question), "answered": len(values), "distribution": frequencies, "average": round(sum(values)/len(values),2) if question.kind == "rating" and values else None, "text_answers": values[:100] if question.kind == "text" else []})
    return {"response_count": count, "questions": result}
