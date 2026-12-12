from flask import Blueprint, current_app, jsonify, request, session
from pydantic import ValidationError

from app.schemas import AnalyzeRequest
from app.services import (
    AnalysisService,
    AnalysisValidationError,
    GeminiAPIError,
    GeminiConfigurationError,
    GeminiTimeoutError,
)

analyze_bp = Blueprint("analyze", __name__)


@analyze_bp.post("/api/analyze")
def analyze_request():
    """Analyze a pasted client request and return validated structured JSON."""
    if current_app.config.get("AUTH_REQUIRED", True) and not session.get("user_id"):
        return (
            jsonify(
                {
                    "error": "Authentication required",
                    "message": "Please sign in to analyse client requests.",
                }
            ),
            401,
        )

    payload = request.get_json(silent=True)
    if payload is None or not isinstance(payload, dict):
        return (
            jsonify(
                {
                    "error": "Invalid request body",
                    "message": "Please send a valid JSON object containing 'request_text'.",
                }
            ),
            400,
        )

    try:
        parsed_req = AnalyzeRequest.model_validate(payload)
    except ValidationError as exc:
        errs = exc.errors()
        if any("analysis_type" in (err.get("loc") or ()) for err in errs):
            return (
                jsonify(
                    {
                        "error": "Unsupported analysis type",
                        "message": "analysis_type must be one of: quick, standard, or deep.",
                    }
                ),
                422,
            )
        first_msg = errs[0].get("msg", "Invalid client request input.")
        # Strip Pydantic's 'Value error, ' prefix if present
        cleaned_msg = first_msg.replace("Value error, ", "")
        return (
            jsonify(
                {
                    "error": "Validation failed",
                    "message": cleaned_msg,
                }
            ),
            400,
        )

    service: AnalysisService = current_app.extensions["analysis_service"]

    try:
        result = service.analyze_request(
            parsed_req.request_text,
            analysis_type=parsed_req.analysis_type,
            user_id=session.get("user_id"),
        )
        return jsonify(result.model_dump()), 200
    except GeminiConfigurationError as exc:
        return (
            jsonify(
                {
                    "error": "AI service not configured",
                    "message": str(exc),
                }
            ),
            503,
        )
    except GeminiTimeoutError as exc:
        return (
            jsonify(
                {
                    "error": "AI service timeout",
                    "message": str(exc),
                }
            ),
            504,
        )
    except GeminiAPIError as exc:
        return (
            jsonify(
                {
                    "error": "AI service unavailable",
                    "message": str(exc),
                }
            ),
            502,
        )
    except AnalysisValidationError as exc:
        return (
            jsonify(
                {
                    "error": "Analysis verification failed",
                    "message": str(exc),
                    "details": exc.errors,
                }
            ),
            422,
        )
    except (ValueError, TypeError, KeyError, AttributeError, RuntimeError, OSError):
        return (
            jsonify(
                {
                    "error": "Internal server error",
                    "message": "An unexpected error occurred while analyzing the request.",
                }
            ),
            500,
        )
