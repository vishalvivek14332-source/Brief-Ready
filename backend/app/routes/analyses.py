from flask import Blueprint, current_app, jsonify, request, session

from app.services.analyses_service import AnalysesService

analyses_bp = Blueprint("analyses", __name__)


def _require_user_id():
    user_id = session.get("user_id")
    if not user_id:
        return None, (
            jsonify(
                {
                    "error": "Authentication required",
                    "message": "Please sign in to access your analyses.",
                }
            ),
            401,
        )
    return user_id, None


@analyses_bp.get("/api/analyses")
def list_analyses():
    """List paginated analyses belonging strictly to the authenticated user."""
    user_id, err = _require_user_id()
    if err is not None:
        return err

    try:
        limit = int(request.args.get("limit", 50))
        offset = int(request.args.get("offset", 0))
    except (TypeError, ValueError):
        return (
            jsonify(
                {
                    "error": "Invalid pagination parameters",
                    "message": "limit and offset must be integers.",
                }
            ),
            400,
        )

    service: AnalysesService = current_app.extensions["analyses_service"]
    records, total = service.list_for_user(user_id, limit=limit, offset=offset)
    return (
        jsonify(
            {
                "analyses": records,
                "total": total,
                "limit": max(1, min(limit, 100)),
                "offset": max(0, offset),
            }
        ),
        200,
    )


@analyses_bp.post("/api/analyses")
def create_analysis_record():
    """Persist a completed analysis record for the authenticated user."""
    user_id, err = _require_user_id()
    if err is not None:
        return err

    payload = request.get_json(silent=True)
    if payload is None or not isinstance(payload, dict):
        return (
            jsonify(
                {
                    "error": "Invalid request body",
                    "message": "Please provide a valid JSON analysis payload.",
                }
            ),
            400,
        )

    if not isinstance(payload.get("analysis"), dict) or not isinstance(
        payload.get("sourceText"), str
    ):
        return (
            jsonify(
                {
                    "error": "Validation failed",
                    "message": "Both 'sourceText' and 'analysis' are required.",
                }
            ),
            400,
        )

    service: AnalysesService = current_app.extensions["analyses_service"]
    record = service.create_for_user(user_id, payload)
    return jsonify({"record": record}), 201


@analyses_bp.get("/api/analyses/<analysis_id>")
def get_analysis_record(analysis_id: str):
    """Retrieve a single analysis record owned by the authenticated user."""
    user_id, err = _require_user_id()
    if err is not None:
        return err

    service: AnalysesService = current_app.extensions["analyses_service"]
    record = service.get_for_user(user_id, analysis_id)
    if record is None:
        return (
            jsonify(
                {
                    "error": "Analysis not found",
                    "message": "The requested analysis does not exist.",
                }
            ),
            404,
        )
    return jsonify({"record": record}), 200


@analyses_bp.patch("/api/analyses/<analysis_id>")
def update_analysis_record(analysis_id: str):
    """Update edited brief, deliverables, or question states for an owned analysis."""
    user_id, err = _require_user_id()
    if err is not None:
        return err

    payload = request.get_json(silent=True)
    if payload is None or not isinstance(payload, dict):
        return (
            jsonify(
                {
                    "error": "Invalid request body",
                    "message": "Please provide a valid JSON update payload.",
                }
            ),
            400,
        )

    service: AnalysesService = current_app.extensions["analyses_service"]
    record = service.update_for_user(user_id, analysis_id, payload)
    if record is None:
        return (
            jsonify(
                {
                    "error": "Analysis not found",
                    "message": "The requested analysis does not exist.",
                }
            ),
            404,
        )
    return jsonify({"record": record}), 200


@analyses_bp.delete("/api/analyses/<analysis_id>")
def delete_analysis_record(analysis_id: str):
    """Delete a single analysis record owned by the authenticated user."""
    user_id, err = _require_user_id()
    if err is not None:
        return err

    service: AnalysesService = current_app.extensions["analyses_service"]
    deleted = service.delete_for_user(user_id, analysis_id)
    if not deleted:
        return (
            jsonify(
                {
                    "error": "Analysis not found",
                    "message": "The requested analysis does not exist.",
                }
            ),
            404,
        )
    return jsonify({"deleted": True, "id": analysis_id}), 200


@analyses_bp.delete("/api/analyses")
def delete_all_user_analyses():
    """Delete all analyses belonging strictly to the authenticated user."""
    user_id, err = _require_user_id()
    if err is not None:
        return err

    service: AnalysesService = current_app.extensions["analyses_service"]
    count = service.delete_all_for_user(user_id)
    return jsonify({"deleted_count": count}), 200
