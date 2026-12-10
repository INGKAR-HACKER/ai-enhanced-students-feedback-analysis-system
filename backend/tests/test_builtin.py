import json
from pathlib import Path
from types import SimpleNamespace
import pytest

from app.ai import builtin
from app.ai.builtin_encoder import language
from app.ai.provider import Analysis, Synthesis, ProviderError
from app.core.config import Settings


def test_builtin_is_unconfigured_without_model_files(tmp_path):
    assert not Settings(_env_file=None, ai_provider="builtin", ai_enabled=True, builtin_ai_dir=str(tmp_path)).ai_configured


def test_builtin_requires_no_api_key_when_all_artifacts_exist(tmp_path):
    for name in ("encoder.onnx", "sentencepiece.bpe.model", "generator.gguf", "llama-server"):
        (tmp_path / name).write_text("test artifact")
    settings = Settings(_env_file=None, ai_provider="builtin", ai_enabled=True, builtin_ai_dir=str(tmp_path), builtin_llama_server=str(tmp_path / "llama-server"), openai_api_key="")
    assert settings.ai_configured


def test_generator_schema_cannot_invent_strengths_or_sources():
    reports = [{"id": "c1", "reported_strengths": [], "reported_concerns": ["Unclear grading criteria"]}, {"id": "c2", "reported_strengths": ["Clear explanations"], "reported_concerns": []}]
    schema = builtin.constrained_schema(Synthesis.model_json_schema(), reports)
    assert schema["properties"]["strengths"]["items"]["enum"] == ["Clear explanations"]
    assert schema["properties"]["concerns"]["items"]["enum"] == ["Unclear grading criteria"]
    assert schema["$defs"]["Recommendation"]["properties"]["evidence_ids"]["items"]["enum"] == ["c1"]
    assert schema["properties"]["recommendations"]["maxItems"] == 1


def test_neural_classifier_failure_has_no_fabricated_fallback(monkeypatch):
    monkeypatch.setattr(builtin.subprocess, "run", lambda *a, **k: SimpleNamespace(returncode=1, stdout=""))
    with pytest.raises(ProviderError, match="builtin_classifier_failed"):
        builtin.classify(["The rubric is unclear"])


def test_aliases_are_mapped_back_to_actual_feedback_ids(monkeypatch):
    monkeypatch.setattr(builtin, "classify", lambda texts: [{"analysis": {"sentiment":"negative","confidence":None,"topics":["Assessment fairness"],"language":"en"}, "patterns": [{"sentiment": "negative", "description": "Unclear criteria"}]} for _ in texts])
    monkeypatch.setattr(builtin, "generate", lambda reports: Synthesis(summary="Students report unclear grading criteria.", strengths=[], concerns=["Unclear criteria"], recommendations=[{"title": "Clarify grading", "action": "Publish a marking rubric before assignments.", "evidence_ids": ["c1"]}]))
    result = builtin.summarize([("real-source-uuid", "Unclear rubric")])
    assert result.recommendations[0].evidence_ids == ["real-source-uuid"]
    assert result._source_analyses["real-source-uuid"].sentiment == "negative"
    assert "_source_analyses" not in result.model_dump()
    assert "_source_analyses" not in Synthesis.model_json_schema()["properties"]


@pytest.mark.parametrize("text,expected", [("Clear lessons", "en"), ("Понятные объяснения", "ru"), ("Түсінікті сабақтар", "kk"), ("你好", "other")])
def test_supported_script_language_labels(text, expected):
    assert language(text) == expected
