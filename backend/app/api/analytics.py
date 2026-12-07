from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func, case
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.core.security import current_user
from app.models.entities import User, Role, Course, Department, Offering, Semester, Enrollment, Feedback, FeedbackRating, FeedbackCategory, SentimentAnalysis, Notification, Survey, SurveyResponse, now
from app.services.common import check_offering

router = APIRouter(tags=["Analytics"])


def analytics_data(db, user, semester_id="", offering_id="", department_id="", category_id="", from_date=None, to_date=None):
    offerings = select(Offering.id).join(Course, Course.id == Offering.course_id)
    if user.role.name == "teacher":
        offerings = offerings.where(Offering.teacher_id == user.id)
    elif user.role.name == "student":
        offerings = offerings.where(Offering.id.in_(select(Enrollment.offering_id).where(Enrollment.student_id == user.id)))
    if semester_id:
        offerings = offerings.where(Offering.semester_id == semester_id)
    if offering_id:
        check_offering(db, offering_id, user)
        offerings = offerings.where(Offering.id == offering_id)
    if department_id:
        offerings = offerings.where(Course.department_id == department_id)
    enrollments = select(Enrollment.id).where(Enrollment.offering_id.in_(offerings))
    if user.role.name == "student":
        enrollments = enrollments.where(Enrollment.student_id == user.id)
    feedback_ids = select(Feedback.id).where(Feedback.enrollment_id.in_(enrollments), Feedback.moderation_status == "approved")
    if from_date:
        feedback_ids = feedback_ids.where(Feedback.created_at >= datetime.combine(from_date, time.min, timezone.utc))
    if to_date:
        feedback_ids = feedback_ids.where(Feedback.created_at < datetime.combine(to_date+timedelta(days=1), time.min, timezone.utc))
    ratings = select(FeedbackRating).where(FeedbackRating.feedback_id.in_(feedback_ids))
    if category_id:
        ratings = ratings.where(FeedbackRating.category_id == category_id)
    rating_ids = ratings.with_only_columns(FeedbackRating.id)
    count = lambda stmt: db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    average = db.scalar(select(func.avg(FeedbackRating.score)).where(FeedbackRating.id.in_(rating_ids)))
    teaching_id = db.scalar(select(FeedbackCategory.id).where(FeedbackCategory.name == "Teaching quality"))
    teacher_average = db.scalar(select(func.avg(FeedbackRating.score)).where(FeedbackRating.feedback_id.in_(feedback_ids), FeedbackRating.category_id == teaching_id))
    total_feedback = count(feedback_ids)
    total_enrollments = count(enrollments)
    by_feedback = select(func.avg(FeedbackRating.score).label("avg")).where(FeedbackRating.id.in_(rating_ids)).group_by(FeedbackRating.feedback_id).subquery()
    satisfied = db.scalar(select(func.count()).select_from(by_feedback).where(by_feedback.c.avg >= 4)) or 0
    student_stmt = select(func.count()).select_from(User).join(Role, Role.id == User.role_id).where(Role.name == "student", User.active.is_(True))
    teacher_stmt = select(func.count()).select_from(User).join(Role, Role.id == User.role_id).where(Role.name == "teacher", User.active.is_(True))
    total_students = db.scalar(student_stmt) if user.role.name == "admin" else db.scalar(select(func.count(func.distinct(Enrollment.student_id))).where(Enrollment.id.in_(enrollments)))
    total_teachers = db.scalar(teacher_stmt) if user.role.name == "admin" else db.scalar(select(func.count(func.distinct(Offering.teacher_id))).where(Offering.id.in_(offerings)))
    active_enrollments = db.scalar(select(func.count()).select_from(Enrollment).where(Enrollment.id.in_(enrollments), Enrollment.active.is_(True)))
    pending_feedback = db.scalar(select(func.count()).select_from(Enrollment).where(Enrollment.id.in_(enrollments), Enrollment.active.is_(True), ~Enrollment.id.in_(select(Feedback.enrollment_id))))
    metrics = {"total_students": total_students, "total_teachers": total_teachers, "total_courses": db.scalar(select(func.count(func.distinct(Offering.course_id))).where(Offering.id.in_(offerings))),
               "total_feedback": total_feedback, "average_rating": round(float(average),2) if average is not None else None, "average_teacher_rating": round(float(teacher_average),2) if teacher_average is not None else None,
               "satisfaction": round(satisfied/total_feedback*100,1) if total_feedback else None, "participation": round(total_feedback/total_enrollments*100,1) if total_enrollments else 0,
               "enrollments": total_enrollments, "active_enrollments": active_enrollments, "pending_feedback": pending_feedback,
               "unread_notifications": db.scalar(select(func.count()).select_from(Notification).where(Notification.user_id == user.id, Notification.read.is_(False)))}
    sentiment_counts = dict(db.execute(select(SentimentAnalysis.sentiment, func.count()).where(SentimentAnalysis.feedback_id.in_(feedback_ids)).group_by(SentimentAnalysis.sentiment)).all())
    sentiments = [{"name": name, "value": sentiment_counts.get(name,0)} for name in ("positive","neutral","negative")]
    ai_status = [{"name": name, "value": value} for name,value in db.execute(select(Feedback.ai_status,func.count()).where(Feedback.id.in_(feedback_ids)).group_by(Feedback.ai_status)).all()]
    month = func.date_trunc("month", Feedback.created_at)
    trends = [{"month": dt.strftime("%b %Y"), "submissions": n, "rating": round(float(avg),2)} for dt,n,avg in db.execute(select(month,func.count(func.distinct(Feedback.id)),func.avg(FeedbackRating.score)).join(FeedbackRating,FeedbackRating.feedback_id==Feedback.id).where(Feedback.id.in_(feedback_ids),FeedbackRating.id.in_(rating_ids)).group_by(month).order_by(month)).all()]
    comparisons = []
    stmt = select(Offering.id,Course.code,Course.name,Semester.name,User.name,func.count(func.distinct(Feedback.id)),func.avg(FeedbackRating.score)).join(Course,Course.id==Offering.course_id).join(Semester,Semester.id==Offering.semester_id).join(User,User.id==Offering.teacher_id).join(Enrollment,Enrollment.offering_id==Offering.id).join(Feedback,Feedback.enrollment_id==Enrollment.id).join(FeedbackRating,FeedbackRating.feedback_id==Feedback.id).where(Feedback.id.in_(feedback_ids),FeedbackRating.id.in_(rating_ids)).group_by(Offering.id,Course.code,Course.name,Semester.name,User.name).order_by(func.avg(FeedbackRating.score).desc())
    for identifier,code,name,semester,teacher,n,avg in db.execute(stmt).all():
        comparisons.append({"id":identifier,"code":code,"name":name,"semester":semester,"teacher":teacher,"feedback_count":n,"rating":round(float(avg),2)})
    categories = [{"name":name,"rating":round(float(avg),2),"count":n} for name,avg,n in db.execute(select(FeedbackCategory.name,func.avg(FeedbackRating.score),func.count()).join(FeedbackRating,FeedbackRating.category_id==FeedbackCategory.id).where(FeedbackRating.feedback_id.in_(feedback_ids)).group_by(FeedbackCategory.name).order_by(FeedbackCategory.name)).all()]
    departments = [{"name":name,"rating":round(float(avg),2),"feedback_count":n} for name,avg,n in db.execute(select(Department.name,func.avg(FeedbackRating.score),func.count(func.distinct(Feedback.id))).join(Course,Course.department_id==Department.id).join(Offering,Offering.course_id==Course.id).join(Enrollment,Enrollment.offering_id==Offering.id).join(Feedback,Feedback.enrollment_id==Enrollment.id).join(FeedbackRating,FeedbackRating.feedback_id==Feedback.id).where(Feedback.id.in_(feedback_ids),FeedbackRating.id.in_(rating_ids)).group_by(Department.name)).all()]
    semesters = [{"name":name,"rating":round(float(avg),2),"feedback_count":n} for name,avg,n,start in db.execute(select(Semester.name,func.avg(FeedbackRating.score),func.count(func.distinct(Feedback.id)),Semester.starts_on).join(Offering,Offering.semester_id==Semester.id).join(Enrollment,Enrollment.offering_id==Offering.id).join(Feedback,Feedback.enrollment_id==Enrollment.id).join(FeedbackRating,FeedbackRating.feedback_id==Feedback.id).where(Feedback.id.in_(feedback_ids),FeedbackRating.id.in_(rating_ids)).group_by(Semester.name,Semester.starts_on).order_by(Semester.starts_on)).all()]
    topics = Counter()
    for values in db.scalars(select(SentimentAnalysis.topics).where(SentimentAnalysis.feedback_id.in_(feedback_ids), SentimentAnalysis.sentiment=="negative")).all():
        topics.update(values)
    sentiment_trends = [{"month":dt.strftime("%b %Y"),"sentiment":sentiment,"count":n} for dt,sentiment,n in db.execute(select(month,SentimentAnalysis.sentiment,func.count()).join(SentimentAnalysis,SentimentAnalysis.feedback_id==Feedback.id).where(Feedback.id.in_(feedback_ids)).group_by(month,SentimentAnalysis.sentiment).order_by(month)).all()]
    surveys = []
    if user.role.name == "admin":
        surveys = [{"id":identifier,"name":title,"responses":n,"eligible_students":total_students,"participation":round(n/total_students*100,1) if total_students else 0} for identifier,title,n in db.execute(select(Survey.id,Survey.title,func.count(SurveyResponse.id)).outerjoin(SurveyResponse,SurveyResponse.survey_id==Survey.id).group_by(Survey.id,Survey.title)).all()]
    return {"metrics":metrics,"sentiment":sentiments,"ai_status":ai_status,"trends":trends,"courses":comparisons,"categories":categories,"departments":departments,"semesters":semesters,"problems":[{"name":name,"count":n} for name,n in topics.most_common(10)],"sentiment_trends":sentiment_trends,"surveys":surveys,"generated_at":now(),"scope":user.role.name,"filters":{"semester_id":semester_id,"offering_id":offering_id,"department_id":department_id,"category_id":category_id,"from_date":from_date,"to_date":to_date},"methodology":"Satisfaction is the percentage of approved feedback with a mean category score of at least 4/5. Sentiment includes completed AI analyses only. Model confidence is not calibrated probability."}


@router.get("/analytics")
def analytics(semester_id:str="",offering_id:str="",department_id:str="",category_id:str="",from_date:date|None=None,to_date:date|None=None,user:User=Depends(current_user),db:Session=Depends(get_db)):
    return analytics_data(db,user,semester_id,offering_id,department_id,category_id,from_date,to_date)
