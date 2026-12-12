import secrets

from flask import Blueprint, current_app, jsonify, request, session
from pydantic import ValidationError

from app.schemas.auth import (
    ChangePasswordRequest,
    DeleteAccountRequest,
    LoginRequest,
    SignupRequest,
    UpdateProfileRequest,
)
from app.services.auth_service import (
    AuthService,
    DuplicateEmailError,
    InvalidCredentialsError,
)

auth_bp = Blueprint("auth", __name__)


def _first_validation_error(exc: ValidationError) -> str:
    msg = exc.errors()[0].get("msg", "Invalid input.")
    return msg.replace("Value error, ", "")


@auth_bp.post("/api/auth/signup")
def signup():
    """Register a new BriefReady account and start an authenticated session."""
    payload = request.get_json(silent=True)
    if payload is None or not isinstance(payload, dict):
        return (
            jsonify(
                {
                    "error": "Invalid request body",
                    "message": "Please provide valid JSON registration details.",
                }
            ),
            400,
        )

    try:
        parsed = SignupRequest.model_validate(payload)
    except ValidationError as exc:
        return (
            jsonify(
                {
                    "error": "Validation failed",
                    "message": _first_validation_error(exc),
                }
            ),
            400,
        )

    auth_service: AuthService = current_app.extensions["auth_service"]
    try:
        user = auth_service.register_user(
            parsed.full_name, parsed.email, parsed.password
        )
    except DuplicateEmailError as exc:
        return (
            jsonify(
                {
                    "error": "Email already registered",
                    "message": str(exc),
                }
            ),
            409,
        )

    session.clear()
    session["user_id"] = user["id"]
    session["csrf_token"] = secrets.token_urlsafe(32)
    session.permanent = True
    return jsonify({"user": user, "csrf_token": session["csrf_token"]}), 201


@auth_bp.post("/api/auth/login")
def login():
    """Authenticate an existing user and set an HTTP-only session cookie."""
    payload = request.get_json(silent=True)
    if payload is None or not isinstance(payload, dict):
        return (
            jsonify(
                {
                    "error": "Invalid request body",
                    "message": "Please provide valid JSON login credentials.",
                }
            ),
            400,
        )

    try:
        parsed = LoginRequest.model_validate(payload)
    except ValidationError as exc:
        return (
            jsonify(
                {
                    "error": "Validation failed",
                    "message": _first_validation_error(exc),
                }
            ),
            400,
        )

    auth_service: AuthService = current_app.extensions["auth_service"]
    try:
        user = auth_service.authenticate_user(parsed.email, parsed.password)
    except InvalidCredentialsError as exc:
        return (
            jsonify(
                {
                    "error": "Authentication failed",
                    "message": str(exc),
                }
            ),
            401,
        )

    session.clear()
    session["user_id"] = user["id"]
    session["csrf_token"] = secrets.token_urlsafe(32)
    session.permanent = bool(parsed.remember_me)
    return jsonify({"user": user, "csrf_token": session["csrf_token"]}), 200


@auth_bp.get("/api/auth/csrf")
def get_csrf_token():
    """Return a session-bound synchronizer CSRF token without exposing secrets."""
    token = session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["csrf_token"] = token
    resp = jsonify({"csrf_token": token})
    resp.headers["Cache-Control"] = "no-store"
    return resp, 200


@auth_bp.get("/api/auth/demo")
def get_demo_account():
    """Return public Judge Demo Account credentials when explicitly configured."""
    demo_service = current_app.extensions.get("demo_service")
    payload = (
        demo_service.get_public_demo_config()
        if demo_service is not None
        else {"enabled": False}
    )
    resp = jsonify(payload)
    resp.headers["Cache-Control"] = "no-store"
    return resp, 200


@auth_bp.post("/api/auth/logout")
def logout():
    """Clear the current user session."""
    session.clear()
    return jsonify({"message": "Signed out successfully."}), 200


@auth_bp.get("/api/auth/me")
def me():
    """Return the currently authenticated user, or 401 if not signed in."""
    user_id = session.get("user_id")
    if not user_id:
        return jsonify({"authenticated": False, "user": None}), 401

    auth_service: AuthService = current_app.extensions["auth_service"]
    user = auth_service.get_user_by_id(int(user_id))
    if user is None:
        session.clear()
        return jsonify({"authenticated": False, "user": None}), 401

    return jsonify({"authenticated": True, "user": user}), 200


@auth_bp.patch("/api/auth/profile")
def update_profile():
    """Update the authenticated user's profile information."""
    user_id = session.get("user_id")
    if not user_id:
        return (
            jsonify({"error": "Authentication required", "message": "Please sign in."}),
            401,
        )

    demo_service = current_app.extensions.get("demo_service")
    if demo_service is not None and demo_service.is_demo_user_id(int(user_id)):
        return (
            jsonify(
                {
                    "error": "Demo account protected",
                    "message": "The shared Judge Demo Account profile cannot be modified.",
                }
            ),
            403,
        )

    payload = request.get_json(silent=True)
    if payload is None or not isinstance(payload, dict):
        return (
            jsonify(
                {
                    "error": "Invalid request body",
                    "message": "Please provide valid JSON profile details.",
                }
            ),
            400,
        )

    try:
        parsed = UpdateProfileRequest.model_validate(payload)
    except ValidationError as exc:
        return (
            jsonify(
                {
                    "error": "Validation failed",
                    "message": _first_validation_error(exc),
                }
            ),
            400,
        )

    auth_service: AuthService = current_app.extensions["auth_service"]
    try:
        user = auth_service.update_profile(int(user_id), parsed.full_name, parsed.email)
    except DuplicateEmailError as exc:
        return (
            jsonify({"error": "Email already registered", "message": str(exc)}),
            409,
        )
    except InvalidCredentialsError as exc:
        return (
            jsonify({"error": "Account not found", "message": str(exc)}),
            404,
        )

    return jsonify({"user": user, "message": "Profile updated successfully."}), 200


@auth_bp.post("/api/auth/password")
def change_password():
    """Change the authenticated user's password."""
    user_id = session.get("user_id")
    if not user_id:
        return (
            jsonify({"error": "Authentication required", "message": "Please sign in."}),
            401,
        )

    demo_service = current_app.extensions.get("demo_service")
    if demo_service is not None and demo_service.is_demo_user_id(int(user_id)):
        return (
            jsonify(
                {
                    "error": "Demo account protected",
                    "message": "The shared Judge Demo Account profile cannot be modified.",
                }
            ),
            403,
        )

    payload = request.get_json(silent=True)
    if payload is None or not isinstance(payload, dict):
        return (
            jsonify(
                {
                    "error": "Invalid request body",
                    "message": "Please provide current and new passwords.",
                }
            ),
            400,
        )

    try:
        parsed = ChangePasswordRequest.model_validate(payload)
    except ValidationError as exc:
        return (
            jsonify(
                {
                    "error": "Validation failed",
                    "message": _first_validation_error(exc),
                }
            ),
            400,
        )

    auth_service: AuthService = current_app.extensions["auth_service"]
    try:
        auth_service.change_password(
            int(user_id), parsed.current_password, parsed.new_password
        )
    except InvalidCredentialsError as exc:
        return (
            jsonify({"error": "Password verification failed", "message": str(exc)}),
            401,
        )

    return jsonify({"message": "Password changed successfully."}), 200


@auth_bp.delete("/api/auth/account")
def delete_account():
    """Permanently delete the authenticated user's account after password check."""
    user_id = session.get("user_id")
    if not user_id:
        return (
            jsonify({"error": "Authentication required", "message": "Please sign in."}),
            401,
        )

    demo_service = current_app.extensions.get("demo_service")
    if demo_service is not None and demo_service.is_demo_user_id(int(user_id)):
        return (
            jsonify(
                {
                    "error": "Demo account protected",
                    "message": "The shared Judge Demo Account profile cannot be modified.",
                }
            ),
            403,
        )

    payload = request.get_json(silent=True)
    if payload is None or not isinstance(payload, dict):
        return (
            jsonify(
                {
                    "error": "Invalid request body",
                    "message": "Please provide your password to confirm deletion.",
                }
            ),
            400,
        )

    try:
        parsed = DeleteAccountRequest.model_validate(payload)
    except ValidationError as exc:
        return (
            jsonify(
                {
                    "error": "Validation failed",
                    "message": _first_validation_error(exc),
                }
            ),
            400,
        )

    auth_service: AuthService = current_app.extensions["auth_service"]
    try:
        auth_service.delete_account(int(user_id), parsed.password)
    except InvalidCredentialsError as exc:
        return (
            jsonify({"error": "Password verification failed", "message": str(exc)}),
            401,
        )

    session.clear()
    return jsonify({"message": "Account deleted successfully."}), 200
