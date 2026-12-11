import io
import json
from pathlib import Path

from reportlab.pdfgen import canvas

from app import create_app


def _make_pdf_bytes(text: str) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    c.drawString(72, 720, text)
    c.save()
    return buf.getvalue()


def _signup(client, email: str):
    resp = client.post(
        "/api/auth/signup",
        json={
            "full_name": "Hardening User",
            "email": email,
            "password": "StrongPassword123!",
            "accept_terms": True,
        },
    )
    assert resp.status_code == 201
    return resp.get_json()["csrf_token"]


def test_document_extract_rate_limit_auth_csrf_and_isolation(tmp_path):
    app = create_app(
        ratelimit_enabled=True,
        document_extract_rate_limit="2 per minute",
        ratelimit_storage_uri="memory://",
        auth_db_path=str(tmp_path / "rl_docs.db"),
    )
    user_a = app.test_client()
    user_b = app.test_client()
    unauth = app.test_client()

    # Unauthenticated remains 401
    csrf_u = unauth.get("/api/auth/csrf").get_json()["csrf_token"]
    assert (
        unauth.post(
            "/api/documents/extract",
            data={"file": (io.BytesIO(_make_pdf_bytes("Some project requirements")), "req.pdf")},
            headers={"X-CSRF-Token": csrf_u},
            content_type="multipart/form-data",
        ).status_code
        == 401
    )

    csrf_a = _signup(user_a, "rla@example.com")
    csrf_b = _signup(user_b, "rlb@example.com")

    # Missing CSRF remains 403
    assert (
        user_a.post(
            "/api/documents/extract",
            data={"file": (io.BytesIO(_make_pdf_bytes("Some project requirements")), "req.pdf")},
            content_type="multipart/form-data",
        ).status_code
        == 403
    )

    # First 2 requests for User A succeed
    for _ in range(2):
        ok = user_a.post(
            "/api/documents/extract",
            data={"file": (io.BytesIO(_make_pdf_bytes("Build a React web portal")), "req.pdf")},
            headers={"X-CSRF-Token": csrf_a},
            content_type="multipart/form-data",
        )
        assert ok.status_code == 200

    # 3rd request for User A hits 429
    limited = user_a.post(
        "/api/documents/extract",
        data={"file": (io.BytesIO(_make_pdf_bytes("Build a React web portal")), "req.pdf")},
        headers={"X-CSRF-Token": csrf_a},
        content_type="multipart/form-data",
    )
    assert limited.status_code == 429

    # User B has an independent quota and succeeds
    ok_b = user_b.post(
        "/api/documents/extract",
        data={"file": (io.BytesIO(_make_pdf_bytes("Build a React web portal")), "req.pdf")},
        headers={"X-CSRF-Token": csrf_b},
        content_type="multipart/form-data",
    )
    assert ok_b.status_code == 200


def test_export_rate_limit_and_user_isolation(tmp_path):
    app = create_app(
        ratelimit_enabled=True,
        export_rate_limit="2 per minute",
        ratelimit_storage_uri="memory://",
        auth_db_path=str(tmp_path / "rl_export.db"),
    )
    user_a = app.test_client()
    user_b = app.test_client()
    csrf_a = _signup(user_a, "exp_a@example.com")
    csrf_b = _signup(user_b, "exp_b@example.com")

    created = user_a.post(
        "/api/analyses",
        json={
            "sourceText": "Build a portal with login.",
            "analysis": {"project_title": "Portal"},
        },
        headers={"X-CSRF-Token": csrf_a},
    )
    rec_id = created.get_json()["record"]["id"]

    # User B cannot export User A's record
    assert (
        user_b.post(
            f"/api/analyses/{rec_id}/export",
            json={"format": "pdf"},
            headers={"X-CSRF-Token": csrf_b},
        ).status_code
        == 404
    )

    for _ in range(2):
        ok = user_a.post(
            f"/api/analyses/{rec_id}/export",
            json={"format": "pdf"},
            headers={"X-CSRF-Token": csrf_a},
        )
        assert ok.status_code == 200

    limited = user_a.post(
        f"/api/analyses/{rec_id}/export",
        json={"format": "pdf"},
        headers={"X-CSRF-Token": csrf_a},
    )
    assert limited.status_code == 429


def test_csp_header_present_and_safe(tmp_path):
    app = create_app(
        ratelimit_enabled=True,
        auth_db_path=str(tmp_path / "csp.db"),
    )
    assert "limiter" in app.extensions
    client = app.test_client()
    resp = client.get("/api/health")
    assert resp.status_code == 200
    csp = resp.headers.get("Content-Security-Policy", "")
    assert "default-src 'self'" in csp
    assert "script-src 'self'" in csp
    assert "object-src 'none'" in csp
    assert "frame-ancestors 'none'" in csp
    assert "unsafe-eval" not in csp


def test_separate_json_and_document_payload_limits(tmp_path):
    app = create_app(
        ratelimit_enabled=False,
        max_json_content_length=1024,
        auth_db_path=str(tmp_path / "size_limits.db"),
    )
    client = app.test_client()
    csrf = _signup(client, "limits@example.com")

    # Normal small JSON works
    ok_json = client.post(
        "/api/analyses",
        json={"sourceText": "Small valid request.", "analysis": {"project_title": "Small"}},
        headers={"X-CSRF-Token": csrf},
    )
    assert ok_json.status_code == 201

    # Oversized JSON (> 1024 bytes) gets 413
    oversized_json = client.post(
        "/api/analyze",
        data=json.dumps({"request_text": "A" * 2048}),
        content_type="application/json",
        headers={"X-CSRF-Token": csrf},
    )
    assert oversized_json.status_code == 413

    # Document upload > 1024 bytes still succeeds because /api/documents/extract uses 5 MB cap
    pdf_bytes = _make_pdf_bytes("Requirement document content " + ("detail " * 40))
    assert len(pdf_bytes) > 1024
    ok_doc = client.post(
        "/api/documents/extract",
        data={"file": (io.BytesIO(pdf_bytes), "spec.pdf")},
        headers={"X-CSRF-Token": csrf},
        content_type="multipart/form-data",
    )
    assert ok_doc.status_code == 200

    # Oversized document (> 5 MB) still rejected with 400
    too_big = b"%PDF-1.4\n" + (b"X" * (5 * 1024 * 1024 + 50))
    bad_doc = client.post(
        "/api/documents/extract",
        data={"file": (io.BytesIO(too_big), "huge.pdf")},
        headers={"X-CSRF-Token": csrf},
        content_type="multipart/form-data",
    )
    assert bad_doc.status_code == 400


def test_render_yaml_uses_single_worker_threaded_gunicorn():
    render_yaml = Path(__file__).resolve().parents[2] / "render.yaml"
    content = render_yaml.read_text(encoding="utf-8")
    assert "gunicorn run:app --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 120" in content
