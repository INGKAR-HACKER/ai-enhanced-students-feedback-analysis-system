"""Verify a provider key privately before enabling local AI."""
import getpass
import os
from pathlib import Path
import sys

from dotenv import set_key
from app.core.config import get_settings
from app.ai.provider import analyze_feedback, synthesize_feedback, ProviderError


def configure(key: str, env_path: Path):
    if not key.strip():
        raise ValueError("An OpenAI API key is required")
    previous = {name: os.environ.get(name) for name in ("OPENAI_API_KEY", "AI_ENABLED")}
    os.environ.update(OPENAI_API_KEY=key.strip(), AI_ENABLED="true")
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
    if not sys.stdin.isatty():
        raise SystemExit("Run this command in a terminal. The key is entered using a hidden prompt.")
    print("Verify AI using three synthetic comments and one course summary.")
    key = getpass.getpass("OpenAI API key (input is hidden): ")
    try:
        configure(key, Path(__file__).resolve().parents[3] / ".env")
    except (ProviderError, ValueError) as error:
        print(f"AI setup failed: {error}. Local AI configuration was not enabled.")
        return 1
    print("Live multilingual classification and summary verified. AI enabled in the ignored local .env file.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
