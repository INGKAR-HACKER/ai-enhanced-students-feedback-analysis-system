import pytest
from dotenv import dotenv_values
from app.ai import configure as setup
from app.ai.provider import ProviderError


def test_failed_verification_does_not_enable_or_save_key(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text("AI_ENABLED=false\nDATABASE_URL=unchanged\n")
    monkeypatch.setattr(setup, "analyze_feedback", lambda body: (_ for _ in ()).throw(ProviderError("provider_credentials_rejected")))
    original = env_file.read_text()
    with pytest.raises(ProviderError):
        setup.configure("test-credential", env_file)
    assert env_file.read_text() == original


def test_setup_verifies_all_languages_and_summary_before_enabling(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text("AI_ENABLED=false\nDATABASE_URL=unchanged\n")
    comments = []
    monkeypatch.setattr(setup, "analyze_feedback", lambda body: comments.append(body))
    monkeypatch.setattr(setup, "synthesize_feedback", lambda rows: {"sources": [r[0] for r in rows]})
    _, summary = setup.configure("test-credential", env_file)
    assert len(comments) == 3
    assert summary["sources"] == ["setup-en", "setup-ru", "setup-kk"]
    values = dotenv_values(env_file)
    assert values["OPENAI_API_KEY"] == "test-credential"
    assert values["AI_ENABLED"] == "true"
    assert values["DATABASE_URL"] == "unchanged"
    assert env_file.stat().st_mode & 0o777 == 0o600
