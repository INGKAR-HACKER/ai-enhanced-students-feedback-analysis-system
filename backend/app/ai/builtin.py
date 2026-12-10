"""Two real CPU models, run sequentially to bound cloud memory use."""
import copy
import json
import re
from pathlib import Path
import subprocess
import sys
import threading
import time

import httpx

_lock = threading.Lock()


def classify(comments):
    from app.core.config import get_settings
    from app.ai.provider import Analysis, ProviderError
    settings = get_settings()
    try:
        process = subprocess.run(
            [sys.executable, "-m", "app.ai.builtin_encoder"],
            input=json.dumps({"directory": settings.builtin_ai_dir, "comments": comments}),
            capture_output=True, text=True, timeout=240,
        )
        if process.returncode:
            raise ValueError("Classifier unavailable")
        results = json.loads(process.stdout)
        if len(results) != len(comments):
            raise ValueError("Classifier count mismatch")
        for result in results:
            Analysis.model_validate(result["analysis"])
            if not isinstance(result["patterns"], list):
                raise ValueError("Missing neural classifications")
        return results
    except (subprocess.SubprocessError, OSError, ValueError, KeyError, TypeError):
        raise ProviderError("builtin_classifier_failed", True) from None


def constrained_schema(schema, reports):
    """Constrain citations and factual lists to actual neural classifications."""
    result = copy.deepcopy(schema)
    strengths = sorted({item for report in reports for item in report["reported_strengths"]})
    concerns = sorted({item for report in reports for item in report["reported_concerns"]})
    for field, allowed in (("strengths", strengths), ("concerns", concerns)):
        result["properties"][field]["maxItems"] = min(3, len(allowed))
        if allowed:
            result["properties"][field]["items"] = {"type": "string", "enum": allowed}
    result["properties"]["recommendations"]["maxItems"] = 1
    identifiers = [report["id"] for report in reports if report["reported_concerns"]] or [report["id"] for report in reports]
    recommendation = result["$defs"]["Recommendation"]["properties"]
    recommendation["evidence_ids"]["items"] = {"type": "string", "enum": identifiers}
    recommendation["evidence_ids"]["maxItems"] = min(2, len(identifiers))
    return result


def generate(reports):
    from app.ai.provider import ProviderError, Synthesis
    from app.core.config import get_settings
    settings = get_settings()
    process = None
    schema = constrained_schema(Synthesis.model_json_schema(), reports)
    has_concerns = any(report["reported_concerns"] for report in reports)
    instruction = "There ARE reported concerns. Describe those concerns in the summary. Recommend a concrete improvement addressing one of them." if has_concerns else "There are no classified concerns. Summarize the supplied strengths and recommend preserving one or gathering more detailed feedback."
    command = [settings.builtin_llama_server, "--model", str(Path(settings.builtin_ai_dir) / "generator.gguf"), "--host", "127.0.0.1", "--port", "8083", "--ctx-size", "2048", "--batch-size", "32", "--ubatch-size", "16", "--threads", "1", "--threads-batch", "1", "--parallel", "1", "--n-gpu-layers", "0", "--jinja", "--no-warmup", "--no-webui", "--no-repack", "--fit", "off", "--log-disable"]
    try:
        # The encoder process has exited before the generator is started. Neither
        # model is loaded into the web process or left consuming RAM between jobs.
        process = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        with httpx.Client(base_url="http://127.0.0.1:8083", timeout=httpx.Timeout(240, connect=2), trust_env=False) as client:
            for _ in range(150):
                if process.poll() is not None:
                    raise ValueError("Generator stopped")
                try:
                    if client.get("/health", timeout=1).status_code == 200:
                        break
                except httpx.HTTPError:
                    pass
                time.sleep(0.2)
            else:
                raise ValueError("Generator did not start")
            response = client.post("/v1/chat/completions", json={
                "messages": [
                    {"role": "system", "content": "Write a concise English summary of these classified university feedback reports. " + instruction + " Use only supplied strengths and concerns. Give ONE practical recommendation with a concrete action and cite input IDs. Do not invent facts or counts. Return JSON: summary, strengths, concerns, recommendations. Recommendation: title, action, evidence_ids. Maximum 160 words."},
                    {"role": "user", "content": json.dumps(reports)},
                ],
                "response_format": {"type": "json_schema", "json_schema": {"name": "synthesis", "strict": True, "schema": schema}},
                "max_tokens": 500, "temperature": 0,
            })
            response.raise_for_status()
            choice = response.json()["choices"][0]
            if choice["finish_reason"] != "stop":
                raise ValueError("Incomplete output")
            result = Synthesis.model_validate_json(choice["message"]["content"])
            if has_concerns and re.search(r"\bno (?:reported |identified |significant )?(?:concerns|issues|problems)\b", result.summary, re.I):
                raise ValueError("Summary contradicts reported concerns")
            if not set(result.strengths) <= {item for report in reports for item in report["reported_strengths"]}:
                raise ValueError("Unsupported strength")
            if not set(result.concerns) <= {item for report in reports for item in report["reported_concerns"]}:
                raise ValueError("Unsupported concern")
            allowed = {report["id"] for report in reports}
            if any(not set(item.evidence_ids) <= allowed for item in result.recommendations):
                raise ValueError("Unsupported evidence")
            return result
    except (httpx.HTTPError, subprocess.SubprocessError, OSError, ValueError, KeyError, TypeError, IndexError):
        raise ProviderError("builtin_generation_failed", True) from None
    finally:
        if process:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


def analyze(body):
    from app.ai.provider import Analysis, redact
    with _lock:
        return Analysis.model_validate(classify([redact(body)])[0]["analysis"])


def summarize(comments):
    from app.ai.provider import Analysis, redact
    with _lock:
        # Keep generation bounded for the 512 MB cloud demonstration. The neural
        # classifier sees redacted excerpts; the generator sees its English
        # pattern labels, not personal details or untrusted raw instructions.
        results = classify([redact(body)[:2000] for _, body in comments])
        reports = []
        mapping = {}
        for index, ((identifier, _), result) in enumerate(zip(comments, results), 1):
            alias = "c" + str(index)
            mapping[alias] = identifier
            reports.append({"id": alias, "reported_strengths": list(dict.fromkeys(item["description"] for item in result["patterns"] if item["sentiment"] == "positive"))[:2], "reported_concerns": list(dict.fromkeys(item["description"] for item in result["patterns"] if item["sentiment"] == "negative"))[:2]})
        result = generate(reports)
        for recommendation in result.recommendations:
            recommendation.evidence_ids = [mapping[alias] for alias in recommendation.evidence_ids]
        result._source_analyses = {identifier: Analysis.model_validate(row["analysis"]) for (identifier, _), row in zip(comments, results)}
        return result
