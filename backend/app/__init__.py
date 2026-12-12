import hmac
import logging
import secrets
import sqlite3
from datetime import timedelta
from pathlib import Path

from config.settings import settings
from flask import Flask, jsonify, request, send_from_directory, session
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from werkzeug.middleware.proxy_fix import ProxyFix

from app.routes import analyses_bp, analyze_bp, auth_bp, documents_bp, health_bp
from app.services import AnalysesService, AnalysisService, GeminiClient
from app.services.auth_service import AuthService
from app.services.demo_service import DemoService

try:
    import psycopg

    _DB_ERRORS: tuple[type[BaseException], ...] = (sqlite3.Error, psycopg.Error)
except ImportError:  # pragma: no cover
    _DB_ERRORS = (sqlite3.Error,)

_INSECURE_SECRETS = frozenset(
    {
        "",
        "briefready-local-dev-secret-change-in-prod",
        "change-this-to-a-long-random-secret-key",
        "secret",
        "dev",
        "changeme",
        "your-secret-key",
    }
)


def _resolve_secret_key(env_name: str, configured_secret: str) -> str:
    """Validate production secrets and generate an ephemeral dev key if needed."""
    cleaned = configured_secret.strip()
    if env_name == "production":
        if cleaned.lower() in _INSECURE_SECRETS or len(cleaned) < 32:
            raise RuntimeError(
                "FLASK_SECRET_KEY must be explicitly configured with a strong random value "
                "(at least 32 characters) when FLASK_ENV=production."
            )
        return cleaned
    return cleaned or secrets.token_hex(32)


def create_app(
    gemini_client: GeminiClient | None = None,
    ratelimit_enabled: bool | None = None,
    analyze_rate_limit: str | None = None,
    document_extract_rate_limit: str | None = None,
    export_rate_limit: str | None = None,
    auth_login_rate_limit: str | None = None,
    auth_signup_rate_limit: str | None = None,
    auth_password_rate_limit: str | None = None,
    ratelimit_storage_uri: str | None = None,
    auth_required: bool | None = None,
    auth_db_path: str | None = None,
    database_url: str | None = None,
    flask_env: str | None = None,
    secret_key: str | None = None,
    session_cookie_secure: bool | None = None,
    session_cookie_samesite: str | None = None,
    frontend_dist_dir: str | Path | None = None,
    max_json_content_length: int | None = None,
    demo_account_enabled: bool | None = None,
    demo_account_email: str | None = None,
    demo_account_password: str | None = None,
    demo_account_name: str | None = None,
) -> Flask:
    """Create and configure the Flask application."""
    effective_env = (
        settings.FLASK_ENV if flask_env is None else flask_env
    ).strip().lower()
    raw_secret = settings.FLASK_SECRET_KEY if secret_key is None else secret_key
    resolved_secret = _resolve_secret_key(effective_env, raw_secret)

    if session_cookie_secure is not None:
        cookie_secure = bool(session_cookie_secure)
    elif settings.SESSION_COOKIE_SECURE is not None:
        cookie_secure = settings.SESSION_COOKIE_SECURE
    else:
        cookie_secure = effective_env == "production"

    if session_cookie_samesite is not None:
        cookie_samesite = session_cookie_samesite
    elif settings.SESSION_COOKIE_SAMESITE is not None:
        cookie_samesite = settings.SESSION_COOKIE_SAMESITE
    else:
        cookie_samesite = "Lax"

    app = Flask(__name__, static_folder=None)
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
    app.secret_key = resolved_secret
    app.config["MAX_CONTENT_LENGTH"] = settings.MAX_CONTENT_LENGTH
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = cookie_samesite
    app.config["SESSION_COOKIE_SECURE"] = cookie_secure
    app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=14)
    app.config["AUTH_REQUIRED"] = (
        settings.AUTH_REQUIRED if auth_required is None else auth_required
    )

    CORS(
        app,
        resources={r"/api/*": {"origins": settings.CORS_ORIGINS}},
        supports_credentials=True,
    )

    client = gemini_client or GeminiClient()
    app.extensions["gemini_client"] = client
    app.extensions["analysis_service"] = AnalysisService(gemini_client=client)
    effective_db_url = (
        database_url
        if database_url is not None
        else ("" if auth_db_path is not None else settings.DATABASE_URL)
    )
    if (
        effective_env == "production"
        and auth_db_path is None
        and not (effective_db_url or "").strip()
    ):
        raise RuntimeError(
            "DATABASE_URL must be configured when FLASK_ENV=production. "
            "Without DATABASE_URL, user accounts and analyses would be stored in ephemeral local SQLite "
            "and lost whenever the server restarts or spins down."
        )
    db_path = auth_db_path or settings.AUTH_DB_PATH
    app.extensions["auth_service"] = AuthService(
        db_path=db_path, database_url=effective_db_url
    )
    app.extensions["analyses_service"] = AnalysesService(
        db_path=db_path, database_url=effective_db_url
    )
    demo_service = DemoService(
        auth_service=app.extensions["auth_service"],
        analyses_service=app.extensions["analyses_service"],
        enabled=demo_account_enabled,
        email=demo_account_email,
        password=demo_account_password,
        full_name=demo_account_name,
    )
    try:
        demo_service.ensure_demo_account_and_samples()
    except (OSError, RuntimeError, ValueError, TypeError, *_DB_ERRORS):
        logging.getLogger(__name__).exception(
            "Judge demo account provisioning failed during startup; continuing app boot."
        )
    app.extensions["demo_service"] = demo_service

    app.register_blueprint(health_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(analyses_bp)
    app.register_blueprint(analyze_bp)
    app.register_blueprint(documents_bp)

    _CSRF_EXEMPT_PATHS = frozenset({"/api/auth/login", "/api/auth/signup"})
    json_size_limit = (
        settings.MAX_JSON_CONTENT_LENGTH
        if max_json_content_length is None
        else max_json_content_length
    )

    @app.before_request
    def enforce_json_payload_limit():
        if request.method not in ("POST", "PUT", "PATCH"):
            return None
        if not request.path.startswith("/api/"):
            return None
        if request.path == "/api/documents/extract":
            return None
        content_len = request.content_length
        if content_len is not None and content_len > json_size_limit:
            return (
                jsonify(
                    {
                        "error": "Payload too large",
                        "message": "The submitted JSON payload exceeds the maximum allowed size.",
                    }
                ),
                413,
            )
        if content_len is None and len(request.get_data(cache=True)) > json_size_limit:
            return (
                jsonify(
                    {
                        "error": "Payload too large",
                        "message": "The submitted JSON payload exceeds the maximum allowed size.",
                    }
                ),
                413,
            )
        return None

    @app.before_request
    def enforce_csrf_protection():
        if request.method not in ("POST", "PUT", "PATCH", "DELETE"):
            return None
        if not request.path.startswith("/api/"):
            return None
        if request.path in _CSRF_EXEMPT_PATHS:
            return None
        if not session.get("user_id"):
            return None

        expected = session.get("csrf_token")
        provided = request.headers.get("X-CSRF-Token", "")
        if (
            not expected
            or not provided
            or not hmac.compare_digest(str(expected), str(provided))
        ):
            return (
                jsonify(
                    {
                        "error": "CSRF validation failed",
                        "message": "Missing or invalid CSRF token. Please refresh and try again.",
                    }
                ),
                403,
            )
        return None

    is_ratelimit_enabled = (
        settings.RATELIMIT_ENABLED
        if ratelimit_enabled is None
        else ratelimit_enabled
    )
    limit_str = (
        settings.ANALYZE_RATE_LIMIT
        if analyze_rate_limit is None
        else analyze_rate_limit
    )

    storage_uri = (
        settings.RATELIMIT_STORAGE_URI
        if ratelimit_storage_uri is None
        else ratelimit_storage_uri
    )
    login_limit = (
        settings.AUTH_LOGIN_RATE_LIMIT
        if auth_login_rate_limit is None
        else auth_login_rate_limit
    )
    signup_limit = (
        settings.AUTH_SIGNUP_RATE_LIMIT
        if auth_signup_rate_limit is None
        else auth_signup_rate_limit
    )
    password_limit = (
        settings.AUTH_PASSWORD_RATE_LIMIT
        if auth_password_rate_limit is None
        else auth_password_rate_limit
    )
    extract_limit = (
        settings.DOCUMENT_EXTRACT_RATE_LIMIT
        if document_extract_rate_limit is None
        else document_extract_rate_limit
    )
    brief_export_limit = (
        settings.EXPORT_RATE_LIMIT
        if export_rate_limit is None
        else export_rate_limit
    )

    def _user_or_ip_rate_limit_key() -> str:
        uid = session.get("user_id")
        return f"user:{uid}" if uid else get_remote_address()

    limiter = Limiter(
        key_func=get_remote_address,
        storage_uri=storage_uri,
        enabled=is_ratelimit_enabled,
        app=app,
    )
    limiter.exempt(app.view_functions["health.health_check"])
    app.view_functions["analyze.analyze_request"] = limiter.limit(limit_str)(
        app.view_functions["analyze.analyze_request"]
    )
    app.view_functions["auth.login"] = limiter.limit(login_limit)(
        app.view_functions["auth.login"]
    )
    app.view_functions["auth.signup"] = limiter.limit(signup_limit)(
        app.view_functions["auth.signup"]
    )
    app.view_functions["auth.change_password"] = limiter.limit(password_limit)(
        app.view_functions["auth.change_password"]
    )
    app.view_functions["documents.extract_uploaded_document"] = limiter.limit(
        extract_limit, key_func=_user_or_ip_rate_limit_key
    )(app.view_functions["documents.extract_uploaded_document"])
    app.view_functions["analyses.export_analysis_brief"] = limiter.limit(
        brief_export_limit, key_func=_user_or_ip_rate_limit_key
    )(app.view_functions["analyses.export_analysis_brief"])
    app.extensions["limiter"] = limiter

    @app.after_request
    def apply_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault(
            "Referrer-Policy", "strict-origin-when-cross-origin"
        )
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; "
            "script-src 'self'; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com data:; "
            "img-src 'self' data: blob:; "
            "connect-src 'self'; "
            "object-src 'none'; "
            "base-uri 'self'; "
            "frame-ancestors 'none'",
        )
        if effective_env == "production":
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
            )
        return response

    @app.errorhandler(429)
    def rate_limit_exceeded(_error):
        if request.path.startswith("/api/auth"):
            return (
                jsonify(
                    {
                        "error": "Too many attempts",
                        "message": "Too many authentication attempts. Please wait a moment and try again.",
                    }
                ),
                429,
            )
        return (
            jsonify(
                {
                    "error": "Rate limit exceeded",
                    "message": "Too many analysis requests. Please wait a moment and try again.",
                }
            ),
            429,
        )

    @app.errorhandler(413)
    def payload_too_large(_error):
        return (
            jsonify(
                {
                    "error": "Payload too large",
                    "message": "The submitted request exceeds the maximum allowed payload size.",
                }
            ),
            413,
        )

    @app.errorhandler(404)
    def not_found(_error):
        return (
            jsonify(
                {
                    "error": "Not found",
                    "message": "The requested API endpoint does not exist.",
                }
            ),
            404,
        )

    dist_dir = (
        Path(frontend_dist_dir)
        if frontend_dist_dir is not None
        else Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
    )

    @app.get("/", defaults={"path": ""})
    @app.route(
        "/<path:path>",
        methods=["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE"],
    )
    def serve_frontend(path: str):
        if path == "api" or path.startswith("api/"):
            return (
                jsonify(
                    {
                        "error": "Not found",
                        "message": "The requested API endpoint does not exist.",
                    }
                ),
                404,
            )

        if request.method not in ("GET", "HEAD"):
            return (
                jsonify(
                    {
                        "error": "Not found",
                        "message": "The requested endpoint does not exist.",
                    }
                ),
                404,
            )

        if not dist_dir.is_dir():
            return (
                jsonify(
                    {
                        "error": "Frontend not built",
                        "message": "Frontend build artifacts were not found in frontend/dist.",
                    }
                ),
                404,
            )

        if path:
            resolved_dist = dist_dir.resolve()
            requested = (dist_dir / path).resolve()
            try:
                requested.relative_to(resolved_dist)
            except ValueError:
                return jsonify({"error": "Not found", "message": "Invalid path."}), 404

            if requested.is_file():
                return send_from_directory(resolved_dist, path)

            if "." in Path(path).name:
                return (
                    jsonify({"error": "Not found", "message": "Asset not found."}),
                    404,
                )

        index_file = dist_dir / "index.html"
        if index_file.is_file():
            return send_from_directory(dist_dir.resolve(), "index.html")
        return (
            jsonify(
                {
                    "error": "Frontend not built",
                    "message": "index.html was not found in frontend/dist.",
                }
            ),
            404,
        )

    return app
