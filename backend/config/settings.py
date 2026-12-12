import os
from pathlib import Path
from typing import ClassVar

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class Settings:
    """Application configuration loaded from environment variables."""

    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "").strip()
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
    GEMINI_TIMEOUT_MS: int = int(os.getenv("GEMINI_TIMEOUT_MS", "20000"))
    ANALYSIS_DEADLINE_SECONDS: float = float(
        os.getenv("ANALYSIS_DEADLINE_SECONDS", "45")
    )
    RATELIMIT_ENABLED: bool = (
        os.getenv("RATELIMIT_ENABLED", "true").strip().lower() == "true"
    )
    RATELIMIT_STORAGE_URI: str = os.getenv("RATELIMIT_STORAGE_URI", "memory://").strip()
    ANALYZE_RATE_LIMIT: str = os.getenv("ANALYZE_RATE_LIMIT", "10 per minute").strip()
    DOCUMENT_EXTRACT_RATE_LIMIT: str = os.getenv(
        "DOCUMENT_EXTRACT_RATE_LIMIT", "15 per minute"
    ).strip()
    EXPORT_RATE_LIMIT: str = os.getenv("EXPORT_RATE_LIMIT", "15 per minute").strip()
    AUTH_LOGIN_RATE_LIMIT: str = os.getenv(
        "AUTH_LOGIN_RATE_LIMIT", "10 per minute"
    ).strip()
    AUTH_SIGNUP_RATE_LIMIT: str = os.getenv(
        "AUTH_SIGNUP_RATE_LIMIT", "5 per minute"
    ).strip()
    AUTH_PASSWORD_RATE_LIMIT: str = os.getenv(
        "AUTH_PASSWORD_RATE_LIMIT", "5 per minute"
    ).strip()
    FLASK_ENV: str = os.getenv("FLASK_ENV", "development").strip().lower()
    FLASK_SECRET_KEY: str = os.getenv("FLASK_SECRET_KEY", "").strip()
    SESSION_COOKIE_SECURE: bool | None = (
        None
        if os.getenv("SESSION_COOKIE_SECURE") is None
        else os.getenv("SESSION_COOKIE_SECURE", "").strip().lower() == "true"
    )
    SESSION_COOKIE_SAMESITE: str | None = (
        os.getenv("SESSION_COOKIE_SAMESITE", "").strip() or None
    )
    AUTH_REQUIRED: bool = (
        os.getenv("AUTH_REQUIRED", "true").strip().lower() == "true"
    )
    DATABASE_URL: str = os.getenv("DATABASE_URL", "").strip()
    AUTH_DB_PATH: str = os.getenv(
        "AUTH_DB_PATH", str(BASE_DIR / "data" / "briefready.db")
    ).strip()
    PORT: int = int(os.getenv("PORT", "5001"))
    CORS_ORIGINS: ClassVar[list[str]] = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")
        if origin.strip()
    ]
    MIN_REQUEST_CHARS: int = int(os.getenv("MIN_REQUEST_CHARS", "15"))
    MAX_REQUEST_CHARS: int = int(os.getenv("MAX_REQUEST_CHARS", "20000"))
    MAX_JSON_CONTENT_LENGTH: int = int(
        os.getenv("MAX_JSON_CONTENT_LENGTH", str(256 * 1024))
    )  # 256 KB limit for ordinary JSON endpoints
    MAX_CONTENT_LENGTH: int = 6 * 1024 * 1024  # 6 MB HTTP payload limit (supports 5 MB PDF/DOCX uploads)
    DEMO_ACCOUNT_ENABLED: bool = (
        os.getenv("DEMO_ACCOUNT_ENABLED", "false").strip().lower() == "true"
    )
    DEMO_ACCOUNT_EMAIL: str = os.getenv("DEMO_ACCOUNT_EMAIL", "").strip().lower()
    DEMO_ACCOUNT_PASSWORD: str = os.getenv("DEMO_ACCOUNT_PASSWORD", "").strip()
    DEMO_ACCOUNT_NAME: str = os.getenv(
        "DEMO_ACCOUNT_NAME", "Competition Judge (Demo)"
    ).strip()


settings = Settings()
