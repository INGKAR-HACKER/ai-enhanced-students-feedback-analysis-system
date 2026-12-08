"""Durable PostgreSQL queue with leases, bounded retries and stale-result protection."""
import argparse
import time
from datetime import timedelta
from sqlalchemy import select, delete, or_, and_
from app.core.config import get_settings
from app.database.session import SessionLocal
from app.models.entities import AIJob, Feedback, SentimentAnalysis, AISummary, AIRecommendation, Enrollment, Notification, now
from app.ai.provider import analyze_feedback,synthesize_feedback,ProviderError


def run_once(session_factory=SessionLocal):
    if not get_settings().ai_configured:
        return False
    with session_factory() as db:
        lease_minutes = 15 if get_settings().ai_provider == "builtin" else 5
        job=db.scalar(select(AIJob).where(or_(and_(AIJob.status=="pending",AIJob.available_at<=now()),and_(AIJob.status=="processing",AIJob.locked_at<now()-timedelta(minutes=lease_minutes)))).order_by(AIJob.available_at).with_for_update(skip_locked=True).limit(1))
        if not job:
            return False
        job.status="processing";job.locked_at=now();job.attempts+=1
        lease=job.locked_at
        job_id,feedback_id,summary_id,version=job.id,job.feedback_id,job.summary_id,job.source_version
        if feedback_id:
            subject=db.get(Feedback,feedback_id)
            if not subject or subject.version!=version or subject.moderation_status!="approved":
                job.status="blocked";db.commit();return True
            subject.ai_status="processing"
            payload=subject.body
        else:
            subject=db.get(AISummary,summary_id)
            if not subject:
                db.delete(job);db.commit();return True
            subject.status="processing"
            payload=db.execute(select(Feedback.id,Feedback.body).where(Feedback.id.in_(subject.source_feedback_ids),Feedback.moderation_status=="approved")).all()
            if len(payload)!=len(subject.source_feedback_ids):
                job.status=subject.status="failed";job.error_code="source_changed";db.commit();return True
        db.commit()
    result,error=None,None
    try:
        result=analyze_feedback(payload) if feedback_id else synthesize_feedback(payload)
    except ProviderError as exc:
        error=exc
    except Exception:
        error=ProviderError("unexpected_processing_failure",True)
    with session_factory() as db:
        job=db.scalar(select(AIJob).where(AIJob.id==job_id).with_for_update())
        if not job or job.source_version!=version or job.status!="processing" or job.locked_at!=lease:
            return True
        subject=db.get(Feedback,feedback_id) if feedback_id else db.get(AISummary,summary_id)
        if not subject or (feedback_id and (subject.version!=version or subject.moderation_status!="approved")):
            return True
        if error:
            retry=error.retryable and job.attempts<4
            job.status="pending" if retry else "failed"
            job.available_at=now()+timedelta(seconds=min(600,30*2**job.attempts))
            job.error_code=error.code
            if feedback_id: subject.ai_status=job.status
            else: subject.status=job.status
        else:
            job.status="completed";job.error_code=""
            if feedback_id:
                db.execute(delete(SentimentAnalysis).where(SentimentAnalysis.feedback_id==feedback_id))
                db.add(SentimentAnalysis(feedback_id=feedback_id,source_version=version,model=get_settings().ai_model,**result.model_dump()))
                subject.ai_status="completed"
            else:
                subject.status="completed";subject.summary=result.summary;subject.strengths=result.strengths;subject.concerns=result.concerns
                db.execute(delete(AIRecommendation).where(AIRecommendation.summary_id==summary_id))
                db.add_all([AIRecommendation(summary_id=summary_id,**r.model_dump()) for r in result.recommendations])
                db.add(Notification(user_id=subject.requested_by,title="AI course summary ready",message="Your feedback summary and evidence-based recommendations are ready for human review."))
        db.commit()
    return True


def main():
    parser=argparse.ArgumentParser();parser.add_argument("--once",action="store_true");args=parser.parse_args()
    if args.once:
        print("Processed one job" if run_once() else "No runnable jobs or AI is unconfigured")
        return
    print("AI worker running; API keys and feedback bodies are never logged",flush=True)
    while True:
        try:
            worked=run_once()
        except Exception:
            print("Worker database operation failed; retrying",flush=True);worked=False
        if not worked: time.sleep(5)


if __name__=="__main__": main()
