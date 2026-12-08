import json
import httpx
import pytest
from app.ai import provider
from app.ai.configure import configure_local
from app.core.config import get_settings, Settings
from dotenv import dotenv_values


def test_local_configuration_needs_no_cloud_key():
    settings=Settings(_env_file=None,ai_enabled=True,ai_provider="ollama",openai_api_key="",ollama_model="qwen3:1.7b")
    assert settings.ai_configured
    assert settings.ai_model=="qwen3:1.7b"


def test_local_request_uses_schema_and_never_sends_cloud_key(monkeypatch):
    settings=get_settings()
    monkeypatch.setattr(settings,"ai_provider","ollama")
    monkeypatch.setattr(settings,"ai_enabled",True)
    monkeypatch.setattr(settings,"openai_api_key","secret-that-must-stay-local")
    captured={}
    def post(url,**kwargs):
        captured.update(url=url,**kwargs)
        return httpx.Response(200,json={"done":True,"done_reason":"stop","message":{"content":json.dumps({"sentiment":"positive","confidence":None,"topics":["Teaching quality"],"language":"en"})}})
    monkeypatch.setattr(provider.httpx,"post",post)
    result=provider.analyze_feedback("Helpful explanations and practical tutorials.")
    assert result.sentiment=="positive"
    assert captured["url"]=="http://127.0.0.1:11434/api/chat"
    assert captured["json"]["format"]==provider.Analysis.model_json_schema()
    assert captured["json"]["stream"] is False
    assert captured["json"]["think"] is False
    assert "secret-that-must-stay-local" not in str(captured)


@pytest.mark.parametrize("reply,code",[
    (httpx.Response(404,json={"error":"model missing"}),"ollama_model_missing"),
    (httpx.Response(200,json={"done":False,"message":{"content":"{}"}}),"invalid_provider_output"),
    (httpx.Response(200,json={"done":True,"done_reason":"length","message":{"content":"{}"}}),"invalid_provider_output"),
    (httpx.Response(200,json={"done":True,"message":{"content":"not JSON"}}),"invalid_provider_output"),
])
def test_local_failures_have_no_fake_fallback(monkeypatch,reply,code):
    monkeypatch.setattr(get_settings(),"ai_provider","ollama")
    monkeypatch.setattr(get_settings(),"ai_enabled",True)
    monkeypatch.setattr(provider.httpx,"post",lambda *a,**kw:reply)
    with pytest.raises(provider.ProviderError,match=code):
        provider.analyze_feedback("This is a feedback comment")


def test_local_setup_failure_keeps_ai_disabled(tmp_path,monkeypatch):
    env=tmp_path/".env"
    env.write_text("AI_ENABLED=false\nAI_PROVIDER=openai\n")
    monkeypatch.setattr("app.ai.configure.analyze_feedback",lambda text:(_ for _ in ()).throw(provider.ProviderError("ollama_unreachable")))
    with pytest.raises(provider.ProviderError):configure_local(env)
    assert dotenv_values(env)["AI_ENABLED"]=="false"
    assert dotenv_values(env)["AI_PROVIDER"]=="openai"
