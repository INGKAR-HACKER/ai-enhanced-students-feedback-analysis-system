from fastapi import APIRouter,Depends,HTTPException,Query
from sqlalchemy import select,func,or_
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.core.config import get_settings
from app.core.security import require,audit
from app.models.entities import User,Offering,Enrollment,Feedback,AISummary,AIRecommendation,AIJob,now
from app.schemas.contracts import SummaryRequest
from app.services.common import check_offering,record,policy,get_or_404

router=APIRouter(prefix="/ai",tags=["Artificial intelligence"],dependencies=[Depends(require("teacher","admin"))])


@router.get("/status")
def status(db:Session=Depends(get_db),user:User=Depends(require("teacher","admin"))):
    jobs=select(AIJob.status,func.count())
    if user.role.name=="teacher":
        ids=select(Feedback.id).join(Enrollment,Enrollment.id==Feedback.enrollment_id).join(Offering,Offering.id==Enrollment.offering_id).where(Offering.teacher_id==user.id)
        summaries=select(AISummary.id).join(Offering,Offering.id==AISummary.offering_id).where(Offering.teacher_id==user.id)
        jobs=jobs.where(or_(AIJob.feedback_id.in_(ids),AIJob.summary_id.in_(summaries)))
    return {"configured":get_settings().ai_configured,"provider":get_settings().ai_provider,"builtin":get_settings().ai_provider=="builtin","local":get_settings().ai_provider=="ollama","model":get_settings().ai_model if get_settings().ai_configured else None,"queue":dict(db.execute(jobs.group_by(AIJob.status)).all()),"minimum_feedback":policy(db)["ai_minimum_feedback"],"disclaimer":"AI-generated interpretations are advisory and must be reviewed by a person. Confidence is not calibrated probability."}


@router.get("/summaries")
def summaries(offering_id:str="",page:int=Query(1,ge=1),user:User=Depends(require("teacher","admin")),db:Session=Depends(get_db)):
    stmt=select(AISummary).join(Offering,Offering.id==AISummary.offering_id)
    if user.role.name=="teacher":stmt=stmt.where(Offering.teacher_id==user.id)
    if offering_id:
        check_offering(db,offering_id,user);stmt=stmt.where(Offering.id==offering_id)
    total=db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows=db.scalars(stmt.order_by(AISummary.created_at.desc()).offset((page-1)*10).limit(10)).all()
    ids=[r.id for r in rows];recommendations={}
    for r in db.scalars(select(AIRecommendation).where(AIRecommendation.summary_id.in_(ids))).all():recommendations.setdefault(r.summary_id,[]).append(record(r))
    return {"items":[{**record(r),"recommendations":recommendations.get(r.id,[])} for r in rows],"total":total}


@router.post("/summaries",status_code=202)
def request_summary(data:SummaryRequest,user:User=Depends(require("teacher","admin")),db:Session=Depends(get_db)):
    check_offering(db,data.offering_id,user)
    if not get_settings().ai_configured:
        raise HTTPException(503,"AI analysis is unconfigured. Configure a local Ollama model or a valid cloud provider key and enable AI")
    existing=db.scalar(select(AISummary).where(AISummary.offering_id==data.offering_id,AISummary.status.in_(["pending","processing"])))
    if existing:return {"id":existing.id,"status":existing.status}
    minimum=policy(db)["ai_minimum_feedback"]
    limit=max(6,minimum) if get_settings().ai_provider=="builtin" else max(20,minimum) if get_settings().ai_provider=="ollama" else 100
    feedback=db.scalars(select(Feedback).join(Enrollment,Enrollment.id==Feedback.enrollment_id).where(Enrollment.offering_id==data.offering_id,Feedback.moderation_status=="approved").order_by(Feedback.created_at.desc()).limit(limit)).all()
    if len(feedback)<minimum:raise HTTPException(409,f"At least {minimum} approved comments are required for a summary")
    summary=AISummary(offering_id=data.offering_id,requested_by=user.id,source_feedback_ids=[f.id for f in feedback],source_count=len(feedback),model=get_settings().ai_model)
    db.add(summary);db.flush();db.add(AIJob(summary_id=summary.id));audit(db,user,"ai.summary_request","summary",summary.id);db.commit()
    return {"id":summary.id,"status":summary.status}


@router.get("/jobs")
def jobs(page:int=Query(1,ge=1),user:User=Depends(require("admin")),db:Session=Depends(get_db)):
    total=db.scalar(select(func.count()).select_from(AIJob))
    rows=db.scalars(select(AIJob).order_by(AIJob.created_at.desc()).offset((page-1)*20).limit(20)).all()
    return {"items":[record(j) for j in rows],"total":total}


@router.post("/jobs/{identifier}/retry")
def retry(identifier:str,user:User=Depends(require("admin")),db:Session=Depends(get_db)):
    if not get_settings().ai_configured:raise HTTPException(503,"Configure and enable AI before retrying")
    job=get_or_404(db,AIJob,identifier)
    if job.status in ("pending","processing"):raise HTTPException(409,"This job is already queued or processing")
    if job.feedback_id:
        feedback=db.get(Feedback,job.feedback_id)
        if feedback.moderation_status!="approved":raise HTTPException(409,"Only approved feedback can be analyzed")
        feedback.ai_status="pending";job.source_version=feedback.version
    else:db.get(AISummary,job.summary_id).status="pending"
    job.status="pending";job.attempts=0;job.available_at=now();job.error_code="";audit(db,user,"ai.retry","ai_job",identifier);db.commit()
    return {"message":"Analysis queued"}


@router.post("/queue")
def queue_feedback(user:User=Depends(require("admin")),db:Session=Depends(get_db)):
    if not get_settings().ai_configured:raise HTTPException(503,"Configure and enable AI first")
    rows=db.scalars(select(Feedback).where(Feedback.moderation_status=="approved",Feedback.ai_status.in_(["unconfigured","failed"])).order_by(Feedback.created_at.desc()).limit(100)).all()
    for feedback in rows:
        job=db.scalar(select(AIJob).where(AIJob.feedback_id==feedback.id))
        if not job:db.add(AIJob(feedback_id=feedback.id,source_version=feedback.version))
        else:job.status="pending";job.attempts=0;job.available_at=now();job.source_version=feedback.version
        feedback.ai_status="pending"
    audit(db,user,"ai.queue_batch","ai_job",len(rows));db.commit()
    return {"queued":len(rows),"message":"Up to 100 approved comments queued; run the durable worker to process them"}
