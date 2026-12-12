import httpx
from config.settings import settings
from flask import Blueprint, current_app, jsonify, session
from google import genai
from google.genai import errors as genai_errors
from google.genai import types

health_bp = Blueprint("health", __name__)


@health_bp.get("/api/health")
def health_check():
    """Return backend health status without exposing secrets."""
    gemini_client = current_app.extensions.get("gemini_client")
    gemini_configured = gemini_client.is_configured() if gemini_client else False
    model_name = getattr(gemini_client, "model", settings.GEMINI_MODEL) if gemini_client else settings.GEMINI_MODEL
    auth_service = current_app.extensions.get("auth_service")
    db_dialect = getattr(auth_service, "dialect", "unknown") if auth_service else "unknown"
    return (
        jsonify(
            {
                "status": "ok",
                "service": "BriefReady API",
                "gemini_configured": gemini_configured,
                "ai_provider": "Google Gemini",
                "gemini_model": model_name,
                "database_backend": db_dialect,
            }
        ),
        200,
    )


@health_bp.post("/api/health/gemini")
def test_gemini_connection():
    """Verify live Gemini connectivity using lightweight model metadata lookup."""
    if current_app.config.get("AUTH_REQUIRED", True) and not session.get("user_id"):
        return (
            jsonify(
                {
                    "error": "Authentication required",
                    "message": "Please sign in to test the Gemini connection.",
                }
            ),
            401,
        )

    gemini_client = current_app.extensions.get("gemini_client")
    if not gemini_client or not gemini_client.is_configured():
        return (
            jsonify(
                {
                    "connected": False,
                    "error": "AI service not configured",
                    "message": "GEMINI_API_KEY is not configured on the backend server.",
                }
            ),
            503,
        )

    try:
        client = genai.Client(
            api_key=gemini_client.api_key,
            http_options=types.HttpOptions(timeout=10000),
        )
        model_info = client.models.get(model=gemini_client.model)
        return (
            jsonify(
                {
                    "connected": True,
                    "provider": "Google Gemini",
                    "model": gemini_client.model,
                    "display_name": getattr(model_info, "display_name", gemini_client.model),
                    "message": "Successfully connected to the Google Gemini API.",
                }
            ),
            200,
        )
    except (
        genai_errors.APIError,
        httpx.HTTPError,
        TimeoutError,
        ConnectionError,
        OSError,
        ValueError,
        RuntimeError,
    ):
        return (
            jsonify(
                {
                    "connected": False,
                    "error": "Gemini connection failed",
                    "message": "Unable to reach the Google Gemini API right now. Check your backend network or API key.",
                }
            ),
            502,
        )
