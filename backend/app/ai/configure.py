"""Verify a provider key privately before enabling local AI."""
import getpass
import os
from pathlib import Path
import sys
import json
import argparse
from datetime import datetime, timezone

from dotenv import set_key
from app.core.config import get_settings
from app.ai.provider import analyze_feedback, synthesize_feedback, ProviderError


COMMENTS = [
    ("setup-en", "The teacher explains concepts clearly. Assessment instructions need more examples."),
    ("setup-ru", "Преподаватель понятно объясняет материал, но критерии оценивания нужно уточнить."),
    ("setup-kk", "Сабақ түсінікті, бірақ бағалау талаптарын нақтылау қажет."),
]


def configure_local(env_path: Path):
    names = ("AI_ENABLED", "AI_PROVIDER")
    previous = {name: os.environ.get(name) for name in names}
    os.environ.update(AI_ENABLED="true", AI_PROVIDER="ollama")
    get_settings.cache_clear()
    try:
        analyses = [analyze_feedback(body) for _, body in COMMENTS]
        summary = synthesize_feedback(COMMENTS)
        settings = get_settings()
        values = {"AI_PROVIDER": "ollama", "AI_ENABLED": "true", "OLLAMA_URL": settings.ollama_url, "OLLAMA_MODEL": settings.ollama_model}
        env_path.touch(mode=0o600, exist_ok=True)
        env_path.chmod(0o600)
        for name, value in values.items():
            set_key(str(env_path), name, value)
        env_path.chmod(0o600)
        return analyses, summary
    finally:
        for name, value in previous.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
        get_settings.cache_clear()


def configure(key: str, env_path: Path):
    key = key.strip()
    if len(key) > 1 and key[0] == key[-1] and key[0] in ("'", '"'):
        key = key[1:-1].strip()
    if not key.strip():
        raise ValueError("An OpenAI API key is required")
    if any(c.isspace() for c in key) or "*" in key or "…" in key or "..." in key:
        raise ValueError("Paste the complete secret key without spaces or masked characters")
    previous = {name: os.environ.get(name) for name in ("OPENAI_API_KEY", "AI_ENABLED", "AI_PROVIDER")}
    os.environ.update(OPENAI_API_KEY=key.strip(), AI_ENABLED="true", AI_PROVIDER="openai")
    get_settings.cache_clear()
    try:
        comments = [
            ("setup-en", "The teacher explains concepts clearly. Assessment instructions need more examples."),
            ("setup-ru", "Преподаватель понятно объясняет материал, но критерии оценивания нужно уточнить."),
            ("setup-kk", "Сабақ түсінікті, бірақ бағалау талаптарын нақтылау қажет."),
        ]
        analyses = [analyze_feedback(body) for _, body in comments]
        summary = synthesize_feedback(comments)
        # Persist only after classification and evidence-backed synthesis succeed.
        env_path.touch(mode=0o600, exist_ok=True)
        env_path.chmod(0o600)
        set_key(str(env_path), "OPENAI_API_KEY", key.strip())
        set_key(str(env_path), "AI_ENABLED", "true")
        set_key(str(env_path), "AI_PROVIDER", "openai")
        env_path.chmod(0o600)
        return analyses, summary
    finally:
        for name, value in previous.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
        get_settings.cache_clear()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--local", action="store_true", help="Verify Ollama without an API key")
    args = parser.parse_args()
    if args.local:
        print("Verifying the local model on English, Russian, Kazakh and a course summary...", flush=True)
        try:
            configure_local(Path(__file__).resolve().parents[3] / ".env")
        except ProviderError as error:
            print(f"Local AI verification failed: {error.code}. Configuration was not enabled.")
            return 1
        print("Local AI verified and enabled. No cloud API key is required.")
        return 0
    if not sys.stdin.isatty():
        raise SystemExit("Run this command in a terminal. The key is entered using a hidden prompt.")
    print("Verify AI using three synthetic comments and one course summary.")
    root = Path(__file__).resolve().parents[3]
    help_text = {
        "provider_invalid_api_key": "The API rejected this key. Copy the full newly created secret from https://platform.openai.com/api-keys. A key name or masked value will not work.",
        "provider_authentication_failed": "Authentication failed. Check that the key is active and belongs to the selected API project with permission to create Responses.",
        "provider_access_denied": "The provider denied access (HTTP 403). Check the API project and endpoint permissions. This response does not establish that the key itself is invalid.",
        "provider_ip_not_allowed": "The account's IP allowlist rejected this request. Contact the API project administrator.",
        "provider_region_unsupported": "The provider reports that this region is unsupported. Check its official supported-country information or contact support.",
        "provider_quota_exhausted": "API credits or an account/project limit are exhausted. The API account owner must review billing or limits. Repeated requests will not resolve this error.",
        "rate_limited": "The provider rate limit was reached. Wait before retrying.",
        "provider_model_unavailable": "The configured model is unavailable to this project. Ask the project administrator to check OPENAI_MODEL and model access.",
        "provider_unreachable": "The provider could not be reached. Check the connection and try again.",
    }
    try:
        while True:
            key = getpass.getpass("OpenAI API key (input is hidden): ")
            try:
                configure(key, root / ".env")
            except (ProviderError, ValueError) as error:
                code = error.code if isinstance(error, ProviderError) else "key_input_invalid"
                status = getattr(error, "http_status", None)
                diagnostic = {"status": "failed", "code": code, "http_status": status, "checked_at": datetime.now(timezone.utc).isoformat()}
                (root / ".ai-setup-status.json").write_text(json.dumps(diagnostic))
                print(f"AI setup failed: {code}" + (f" (HTTP {status})" if status else ""))
                print(help_text.get(code, str(error) if isinstance(error, ValueError) else "The provider request failed. Share only this diagnostic code with support."))
                print("AI was not enabled. Your key was not saved or printed.")
                if input("Press Return to try again, or enter q to quit: ").strip().lower() == "q":
                    return 1
                continue
            finally:
                key = ""
            (root / ".ai-setup-status.json").write_text(json.dumps({"status": "verified", "checked_at": datetime.now(timezone.utc).isoformat()}))
            print("Live multilingual classification and summary verified. AI enabled in the ignored local .env file.")
            return 0
    except (KeyboardInterrupt, EOFError):
        print("\nSetup cancelled. Unverified keys were not saved.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
