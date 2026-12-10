import pytest
from datetime import timedelta
from types import SimpleNamespace
from sqlalchemy import select, update
from sqlalchemy.orm import sessionmaker

from app.ai import worker
from app.ai.provider import Analysis, Synthesis
from app.core.config import get_settings
from app.models.entities import AISummary, AIJob, Enrollment, Feedback, SentimentAnalysis, now
from test_workflows import university, login


def prepare(db, university):
    offering = university["offerings"][0]
    offering.capacity = 5
    feedback = []
    for name in ("student", "otherstudent"):
        enrollment = Enrollment(student_id=university["people"][name].id, offering_id=offering.id)
        db.add(enrollment)
        db.flush()
        item = Feedback(enrollment_id=enrollment.id, body="The marking criteria are confusing. Please provide a clear rubric.", moderation_status="approved", ai_status="unconfigured")
        db.add(item)
        db.flush()
        feedback.append(item)
    summary = AISummary(offering_id=offering.id, requested_by=university["people"]["teacher"].id, source_feedback_ids=[item.id for item in feedback], source_count=2, model="actual-summary-model")
    db.add(summary)
    db.flush()
    db.add(AIJob(summary_id=summary.id))
    db.commit()
    return feedback, summary


def result_for(feedback):
    result = Synthesis(summary="Students report that grading criteria need to be clearer.", strengths=[], concerns=["Unclear criteria"], recommendations=[{"title":"Publish rubrics", "action":"Publish a grading rubric before assignments are submitted.", "evidence_ids":[feedback[0].id]}])
    result._source_analyses = {item.id: Analysis(sentiment="negative", confidence=None, topics=["Assessment fairness"], language="en") for item in feedback}
    return result


def test_completed_summary_populates_sentiment_and_keeps_existing_valid_analysis(client, db, university, monkeypatch):
    monkeypatch.setattr(get_settings(), "ai_enabled", True)
    monkeypatch.setattr(get_settings(), "openai_api_key", "unit-test-only")
    feedback, summary = prepare(db, university)
    existing = SentimentAnalysis(feedback_id=feedback[0].id, sentiment="neutral", confidence=None, topics=["Assessment fairness"], language="en", model="previous-verified-model", source_version=feedback[0].version)
    db.add(existing)
    db.commit()
    monkeypatch.setattr(worker, "synthesize_feedback", lambda payload: result_for(feedback))
    assert worker.run_once(sessionmaker(bind=db.get_bind(), expire_on_commit=False))
    db.expire_all()
    assert db.get(AISummary, summary.id).status == "completed"
    rows = {item.feedback_id: item for item in db.scalars(select(SentimentAnalysis)).all()}
    assert rows[feedback[0].id].model == "previous-verified-model"
    assert rows[feedback[0].id].sentiment == "neutral"
    assert rows[feedback[1].id].sentiment == "negative"
    assert rows[feedback[1].id].source_version == feedback[1].version
    assert rows[feedback[1].id].model == "actual-summary-model"
    assert all(db.get(Feedback, item.id).ai_status == "completed" for item in feedback)
    login(client, "teacher")
    analytics = client.get('/api/analytics', params={'offering_id': summary.offering_id})
    assert analytics.status_code == 200
    assert sum(item["value"] for item in analytics.json()["sentiment"]) == 2


@pytest.mark.parametrize("change", ["edit", "moderation"])
def test_changed_sources_do_not_publish_stale_summary_or_sentiment(db, university, monkeypatch, change):
    monkeypatch.setattr(get_settings(), "ai_enabled", True)
    monkeypatch.setattr(get_settings(), "openai_api_key", "unit-test-only")
    feedback, summary = prepare(db, university)
    result = result_for(feedback)
    def inference(payload):
        values = {"version": feedback[0].version + 1} if change == "edit" else {"moderation_status": "hidden"}
        db.execute(update(Feedback).where(Feedback.id == feedback[0].id).values(**values))
        db.commit()
        return result
    monkeypatch.setattr(worker, "synthesize_feedback", inference)
    assert worker.run_once(sessionmaker(bind=db.get_bind(), expire_on_commit=False))
    db.expire_all()
    assert db.get(AISummary, summary.id).status == "failed"
    assert db.scalar(select(AIJob).where(AIJob.summary_id == summary.id)).error_code == "source_changed"
    assert db.scalars(select(SentimentAnalysis)).all() == []


def test_completed_summary_repair_queues_real_jobs_once_without_inventing_results(db, university, monkeypatch):
    monkeypatch.setattr(get_settings(), "openai_model", "actual-summary-model")
    feedback, summary = prepare(db, university)
    summary.status = "completed"
    db.scalar(select(AIJob).where(AIJob.summary_id == summary.id)).status = "completed"
    db.commit()
    factory = sessionmaker(bind=db.get_bind(), expire_on_commit=False)
    assert worker.recover_summary_sentiments(factory) == 2
    assert worker.recover_summary_sentiments(factory) == 0
    db.expire_all()
    jobs = db.scalars(select(AIJob).where(AIJob.feedback_id.is_not(None))).all()
    assert len(jobs) == 2
    assert all(job.status == "pending" for job in jobs)
    assert all(db.get(Feedback, item.id).ai_status == "pending" for item in feedback)
    assert db.scalars(select(SentimentAnalysis)).all() == []


@pytest.mark.parametrize("age_minutes,processed", [(1, False), (6, True)])
def test_interrupted_builtin_job_recovers_without_reclaiming_recent_work(db, university, monkeypatch, age_minutes, processed):
    monkeypatch.setattr(worker, "get_settings", lambda: SimpleNamespace(ai_configured=True, ai_provider="builtin", ai_model="verified-model"))
    enrollment = Enrollment(student_id=university["people"]["student"].id, offering_id=university["offerings"][0].id)
    db.add(enrollment)
    db.flush()
    feedback = Feedback(enrollment_id=enrollment.id, body="The rubric needs clearer grading criteria.", ai_status="processing", moderation_status="approved")
    db.add(feedback)
    db.flush()
    job = AIJob(feedback_id=feedback.id, source_version=feedback.version, status="processing", locked_at=now()-timedelta(minutes=age_minutes), attempts=1)
    db.add(job)
    db.commit()
    monkeypatch.setattr(worker, "analyze_feedback", lambda text: Analysis(sentiment="negative", confidence=None, topics=["Assessment fairness"], language="en"))
    assert worker.run_once(sessionmaker(bind=db.get_bind(), expire_on_commit=False)) == processed
    db.expire_all()
    assert db.get(AIJob, job.id).status == ("completed" if processed else "processing")
    assert len(db.scalars(select(SentimentAnalysis)).all()) == (1 if processed else 0)
