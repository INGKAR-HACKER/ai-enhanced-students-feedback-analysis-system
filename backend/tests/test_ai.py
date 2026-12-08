import json
import httpx
import pytest
from app.ai import provider
from app.ai.provider import ProviderError,analyze_feedback,synthesize_feedback,redact
from app.core.config import get_settings
from app.models.entities import Feedback,AIJob,SentimentAnalysis
from app.ai.worker import run_once
from sqlalchemy import select
from test_workflows import university,login,submit
from conftest import csrf


def response(payload):
    return httpx.Response(200,json={"status":"completed","output":[{"content":[{"type":"output_text","text":json.dumps(payload)}]}]})


def test_redaction_and_unconfigured(monkeypatch):
    assert "example.edu" not in redact("Email me at student@example.edu, +7 777 123 45 67")
    assert "777 123" not in redact("+7 777 123 45 67")
    monkeypatch.setattr(get_settings(),"ai_enabled",False)
    with pytest.raises(ProviderError,match="unconfigured"):analyze_feedback("Useful practical lessons")


@pytest.mark.parametrize("language,text",[("en","Clear teaching but excessive workload"),("ru","Материал понятный, но заданий слишком много"),("kk","Сабақ түсінікті, бірақ тапсырмалар тым көп")])
def test_multilingual_contract(monkeypatch,language,text):
    monkeypatch.setattr(get_settings(),"ai_enabled",True);monkeypatch.setattr(get_settings(),"openai_api_key","test-key-never-real")
    captured={}
    def post(url,**kwargs):
        captured.update(kwargs["json"])
        return response({"sentiment":"neutral","confidence":None,"topics":["Workload"],"language":language})
    monkeypatch.setattr(provider.httpx,"post",post)
    result=analyze_feedback(text)
    assert result.language==language
    assert text in captured["input"][1]["content"]
    assert captured["store"] is False
    assert captured["text"]["format"]["strict"] is True


def test_provider_failure_and_invalid_evidence(monkeypatch):
    monkeypatch.setattr(get_settings(),"ai_enabled",True);monkeypatch.setattr(get_settings(),"openai_api_key","test")
    monkeypatch.setattr(provider.httpx,"post",lambda *a,**kw:httpx.Response(429))
    with pytest.raises(ProviderError) as error:analyze_feedback("Feedback comment")
    assert error.value.retryable
    monkeypatch.setattr(provider.httpx,"post",lambda *a,**kw:response({"summary":"Students report clear explanations and ask for improved assessment rubrics.","strengths":["Explanations"],"concerns":["Rubrics"],"recommendations":[{"title":"Publish rubrics","action":"Publish worked rubric examples before the next assessment.","evidence_ids":["invented-id"]}]}))
    with pytest.raises(ProviderError,match="invalid_evidence_ids"):synthesize_feedback([("actual-id","Please clarify the rubric")])


def test_queue_worker_persists_validated_analysis(client,db,university,monkeypatch):
    monkeypatch.setattr(get_settings(),"ai_enabled",True);monkeypatch.setattr(get_settings(),"openai_api_key","test")
    monkeypatch.setattr(provider.httpx,"post",lambda *a,**kw:response({"sentiment":"positive","confidence":None,"topics":["Teaching quality"],"language":"en"}))
    login(client,"student");identifier,_=submit(client,db,university["offerings"][0])
    from sqlalchemy.orm import sessionmaker
    factory=sessionmaker(bind=db.get_bind(),expire_on_commit=False)
    assert run_once(factory)
    db.expire_all()
    assert db.get(Feedback,identifier).ai_status=="completed"
    assert db.scalar(select(SentimentAnalysis).where(SentimentAnalysis.feedback_id==identifier)).sentiment=="positive"
    assert db.scalar(select(AIJob).where(AIJob.feedback_id==identifier)).status=="completed"
    login(client,"otherteacher")
    assert client.get(f"/api/ai/summaries?offering_id={university['offerings'][0].id}").status_code==403


def test_unconfigured_summary_has_no_fake_results(client,db,university,monkeypatch):
    monkeypatch.setattr(get_settings(),"ai_enabled",False)
    login(client,"teacher")
    assert client.post("/api/ai/summaries",headers=csrf(client),json={"offering_id":university["offerings"][0].id}).status_code==503
    assert client.get("/api/ai/summaries").json()["items"]==[]


@pytest.mark.parametrize("status,body,code,retryable", [
    (401, {"error":{"code":"invalid_api_key","message":"secret-value-must-not-leak"}}, "provider_invalid_api_key", False),
    (401, {}, "provider_authentication_failed", False),
    (403, {"error":{"code":"insufficient_permissions"}}, "provider_access_denied", False),
    (403, {"error":{"code":"unsupported_country_region_territory"}}, "provider_region_unsupported", False),
    (429, {"error":{"code":"credit_balance_exhausted"}}, "provider_quota_exhausted", False),
    (429, {"error":{"type":"insufficient_quota"}}, "provider_quota_exhausted", False),
    (429, {}, "rate_limited", True),
    (503, {}, "provider_unavailable", True),
    (404, {"error":{"code":"model_not_found"}}, "provider_model_unavailable", False),
])
def test_provider_errors_are_actionable_and_never_echo_secrets(status,body,code,retryable):
    error=provider.response_error(httpx.Response(status,json=body))
    assert error.code==code
    assert error.retryable is retryable
    assert error.http_status==status
    assert "secret-value" not in str(error)


def test_non_json_provider_error_does_not_hide_access_failure():
    error=provider.response_error(httpx.Response(403,text="Forbidden"))
    assert error.code=="provider_access_denied"
